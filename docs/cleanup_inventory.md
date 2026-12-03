# Source organization and historical cleanup

This public source layout excludes real school data, saved listings, logs/reports, recovery journals, backups, private validation evidence, local IDE settings and legacy archive copies. Originals remain unchanged in their private workspace and are unnecessary for offline review.

## Active entry points

| File | Responsibility |
|---|---|
| `udise_dynamic_scraper.py` | UDISE+ collection |
| `saras_dynamic_scraper.py` | SARAS collection |
| `daily_scheduler.py` | Scheduling and child supervision |

Bare collection/maintenance commands may access sources or write outputs. Use help/dry-run for review; false scheduler/database defaults do not make collectors offline.

## Shared modules

| Module | Responsibility |
|---|---|
| `school_scraping/standardize_school_data.py` | UDISE standardization |
| `school_scraping/canonical_v4_mapper.py` | UDISE Canonical v4/yearly snapshots |
| `school_scraping/saras_canonical_v4_mapper.py` | SARAS Canonical v4 |
| `school_scraping/validate_canonical_v4.py` | UDISE validation |
| `school_scraping/validate_saras_canonical_v4.py` | SARAS validation |
| `database/scrape_pipeline.py` | Shared import pipeline |

Package paths are used by collectors, pipeline and tests. Mapper/loader mains are write-capable maintenance operations, not offline previews.

## Maintenance utilities

The retained `school_scraping/maintenance/` package provides explicit summaries, comparisons and audits. Historical location-specific duplicates were consolidated into `audit_list_vs_raw` and `compare_udise_lists` with location/year/path arguments. Collection/scheduling do not automatically run them.

Use `python -m school_scraping.<module>` or `python -m school_scraping.maintenance.<module>` and inspect help first. Actual processing can regenerate outputs and requires approved inputs/paths. No real input dataset or sample export is included.

## Historical cleanup evidence

The original cleanup record reported 150 passing tests and removal of 10 regenerable cache directories containing 164 compiled files and 3,231,412 bytes. These are historical observations, not candidate actions/results. Private inventories, paths, backups and recovery evidence are excluded.

Preparing this source-only copy does not delete, move or modify original datasets or recovery artifacts. No local IDE configuration or legacy archive is included.

## Offline previews

~~~powershell
python udise_dynamic_scraper.py --state Punjab --state Haryana --dry-run
python saras_dynamic_scraper.py --state Haryana --pincode 134001 --dry-run
python daily_scheduler.py --config config/states_pincodes.json --dry-run
~~~

The retained Haryana example is not approved production scope. Removing `--dry-run` makes entry points operational.

## Database and release boundaries

Use [database-only behavior](database_only.md), [production safety](PRODUCTION_READINESS.md) and [the guarded PostgreSQL proposal](POSTGRESQL_PRODUCTION_SETUP.md). Do not activate writes by copying historical commands or running mapper/import mains just to review code.

The candidate uses fresh history, without inherited original commits. Any future commit/publication requires separate approval and a reviewed manifest. A fresh source-only copy does not retract earlier public exposure.
