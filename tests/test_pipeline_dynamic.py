"""Offline compatibility checks; source data and PostgreSQL are never changed."""

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from school_scraping import canonical_v4_mapper as udise_mapper
from school_scraping import saras_canonical_v4_mapper as saras_mapper
from school_scraping import standardize_school_data as standardizer
from school_scraping import validate_canonical_v4 as udise_validator
from school_scraping import validate_saras_canonical_v4 as saras_validator
from database.import_json_to_postgres import classify_file
from school_scraping.datasets import (
    academic_year, discover_saras_datasets, discover_udise_datasets,
    validation_datasets,
)


ROOT = Path(__file__).resolve().parents[1]


class DatasetDiscoveryTests(unittest.TestCase):
    def test_new_states_and_original_cities_use_existing_layout(self):
        with tempfile.TemporaryDirectory() as temporary:
            data = Path(temporary)
            for place in ("Delhi", "Punjab", "Haryana"):
                folder = data / place / "2025-26"
                folder.mkdir(parents=True)
                (folder / "school_1.json").write_text("{}", encoding="utf-8")
                (folder / "_summary.json").write_text("{}", encoding="utf-8")
            (data / "Punjab" / "2026-27").mkdir()
            (data / "CBSE_SARAS" / "punjab" / "schools").mkdir(parents=True)
            folders = discover_udise_datasets(data)
            self.assertEqual(set(folders), {"delhi", "punjab", "haryana"})
            self.assertEqual(set(discover_udise_datasets(data, "2026-27")), {"punjab"})
            self.assertEqual(set(discover_saras_datasets(data)), {"punjab"})
            checks = validation_datasets("udise", {"delhi": 237}, data)
            self.assertEqual(checks["delhi"]["expected"], 237)
            self.assertEqual(checks["punjab"]["expected"], 1)
            self.assertEqual(checks["haryana"]["canonical"],
                             data / "canonical_v4" / "udise" / "haryana")

    def test_year_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            academic_year("../../outside")

    def test_archive_classification_for_dynamic_states_and_legacy_paths(self):
        examples = [
            ("data/Punjab/2026-27/school.json", {}, ("raw", "UDISE", "Punjab", "2026-27")),
            ("data/CBSE_SARAS/haryana/schools/a.json", {}, ("raw", "CBSE_SARAS", "Haryana", None)),
            ("data/Delhi/2025-26/a.json", {}, ("raw", "UDISE", "Delhi", "2025-26")),
            ("data/canonical_v4/udise/punjab/schools/a.json", {}, ("canonical", "UDISE", "Punjab", None)),
            ("data/CBSE_SARAS/delhi/schools/a.json", {"metadata": {"district": True}},
             ("raw", "CBSE_SARAS", "Delhi", None)),
        ]
        for path, raw, expected in examples:
            with self.subTest(path=path):
                self.assertEqual(classify_file(path, raw), expected)



def synthetic_raw_records():
    """Construct fixtures from scratch; numeric tokens do not identify source records."""
    udise_code = "99" + "0" * 8 + "1"
    affiliation = "99" + "0" * 4 + "1"
    year = "2090-91"
    udise = {
        "metadata": {"academic_year": year, "udise_code": udise_code,
                     "school_name": "Synthetic UDISE Compatibility School"},
        "school_summary": {"udiseschCode": udise_code,
                           "schoolName": "Synthetic UDISE Compatibility School",
                           "stateName": "PUNJAB", "districtName": "Synthetic District",
                           "pincode": 141001, "address": "Synthetic Summary Road"},
        "school_profile": {"address": "Synthetic Profile Road", "boardSecName": "CBSE"},
        "student_teacher_statistics": {"totalBoy": 4, "totalGirl": 6, "totalCount": 10},
        "infrastructure_facilities": {"rampsYn": 1},
        "report_card": {"totalTeacher": 2},
        "school_history": [],
    }
    saras = {
        "metadata": {"affiliation_number": affiliation, "state": "PUNJAB"},
        "listing_data": {"affiliation_number": affiliation},
        "school_details": {"Affiliation Number": affiliation,
                           "Name of Institution": "Synthetic SARAS Compatibility School",
                           "State": "PUNJAB", "District": "Synthetic District",
                           "Postal Address": "Synthetic SARAS Road", "Pin Code": "141001"},
        "links": [],
    }
    return {"udise": (udise_code, udise), "saras": (affiliation, saras)}


class RawCompatibilityTests(unittest.TestCase):
    def test_new_udise_year_reaches_provenance_and_yearly_snapshot(self):
        raw = {
            "metadata": {"academic_year": "2026-27", "udise_code": "03010100101"},
            "school_summary": {"udiseschCode": "03010100101", "schoolName": "Sample",
                               "stateName": "PUNJAB", "districtName": "Sample District", "pincode": 140001},
            "school_profile": {}, "student_teacher_statistics": {},
            "infrastructure_facilities": {}, "report_card": {}, "school_history": [],
        }
        original = copy.deepcopy(raw)
        path = ROOT / "data" / "Punjab" / "2026-27" / "school.json"
        record = udise_mapper.map_udise_record(raw, path, "punjab")
        self.assertEqual(record["provenance"]["academic_year"], "2026-27")
        self.assertEqual(record["metadata"]["sources_merged"][0]["academic_year"], "2026-27")
        self.assertEqual(udise_mapper.build_yearly_snapshot(record)["academic_year"], "2026-27")
        self.assertEqual(standardizer.standardize_udise(raw, path, "punjab")["metadata"]["academic_year"], "2026-27")
        self.assertEqual(udise_validator.validate_record_structure(record), [])
        self.assertEqual(raw, original)

        # Legacy records can lack year metadata; the preserved folder supplies it.
        without_year = copy.deepcopy(raw)
        without_year["metadata"].pop("academic_year")
        fallback = udise_mapper.map_udise_record(without_year, path, "punjab")
        self.assertEqual(udise_mapper.build_yearly_snapshot(fallback)["academic_year"], "2026-27")

    def test_snapshot_validator_accepts_the_selected_year(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "_yearly_snapshots.json").write_text(json.dumps([
                {"udise_code": "03010100101", "academic_year": "2026-27", "schema_version": "4.0"}
            ]), encoding="utf-8")
            result = udise_validator.validate_snapshots(
                folder, {"03010100101": {}}, year="2026-27")
            self.assertEqual(result["invalid_year"], [])
            self.assertEqual(result["count"], 1)

    def test_synthetic_raw_samples_map_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(
                standardizer, "ROOT", Path(temporary)):
            data = Path(temporary) / "data"
            for source, (identifier, record) in synthetic_raw_records().items():
                with self.subTest(source=source):
                    path = (data / "Punjab" / "2090-91" / f"school_{identifier}.json"
                            if source == "udise" else
                            data / "CBSE_SARAS" / "punjab" / "schools" / f"school_{identifier}.json")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(record), encoding="utf-8")
                    before = hashlib.sha256(path.read_bytes()).digest()
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    original = copy.deepcopy(raw)
                    if source == "udise":
                        canonical = udise_mapper.map_udise_record(raw, path, "punjab")
                        self.assertEqual(udise_validator.validate_record_structure(canonical), [])
                        normalized = standardizer.standardize_udise(raw, path, "punjab")
                        self.assertEqual(normalized["school_identity"]["udise_code"], identifier)
                    else:
                        canonical = saras_mapper.map_saras_record(raw, path, "punjab")
                        self.assertFalse(saras_validator.REQUIRED_SECTIONS - canonical.keys())
                        normalized = standardizer.standardize_saras(raw, path, "punjab")
                        self.assertEqual(normalized["school_identity"]["cbse_affiliation_number"],
                                         identifier)
                    self.assertEqual(canonical["metadata"]["schema_version"], "4.0")
                    source_provenance = canonical["metadata"]["sources_merged"][0]
                    self.assertEqual(source_provenance["legal_status"], "pending_legal_review")
                    self.assertIsNone(source_provenance.get("license"))
                    self.assertEqual(raw, original)
                    self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), before)

    def test_synthetic_address_conflict_self_check(self):
        result = udise_validator.validate_synthetic_address_conflict()
        self.assertIs(result["synthetic"], True)
        self.assertIs(result["passed"], True, result["issues"])
        self.assertEqual(result["issues"], [])

    def test_address_validator_rejects_loss_of_synthetic_conflict_evidence(self):
        _, raw = synthetic_raw_records()["udise"]
        original = copy.deepcopy(raw)
        path = Path("synthetic") / "Punjab" / "2090-91" / "school.json"
        canonical = udise_mapper.map_udise_record(raw, path, "punjab")
        self.assertEqual(udise_validator.validate_address(raw, canonical), [])
        self.assertEqual(canonical["identity_location"]["address"],
                         raw["school_summary"]["address"])
        self.assertIn(raw["school_profile"]["address"], [
            item["value"] for item in canonical["identity_location"]["alternate_source_addresses"]
        ])
        self.assertIs(canonical["provenance"]["address"]["conflict_detected"], True)
        for case in ("wrong_primary", "missing_alternate", "missing_conflict_flag"):
            with self.subTest(case=case):
                damaged = copy.deepcopy(canonical)
                if case == "wrong_primary":
                    damaged["identity_location"]["address"] = "Another Synthetic Road"
                elif case == "missing_alternate":
                    damaged["identity_location"]["alternate_source_addresses"] = []
                else:
                    damaged["provenance"]["address"]["conflict_detected"] = False
                self.assertTrue(udise_validator.validate_address(raw, damaged))
        self.assertEqual(raw, original)
