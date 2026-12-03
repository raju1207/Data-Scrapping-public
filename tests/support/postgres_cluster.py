"""No implicit PostgreSQL lifecycle operations are available in public tests.

Provision a disposable target only through separately approved external setup.
Integration tests require an explicit DSN and its verified opt-in target manifest.
The legacy callable names remain to fail closed for accidental callers.
"""


def start_cluster(workspace, port=None):
    raise RuntimeError(
        "Automatic cluster startup is unavailable. Separately approve and provision "
        "a disposable target, then supply its explicit DSN and verified target manifest."
    )


def stop_cluster(workspace):
    raise RuntimeError(
        "Automatic cluster shutdown is unavailable. Cluster lifecycle actions require "
        "separately approved external administration of the explicit disposable target."
    )
