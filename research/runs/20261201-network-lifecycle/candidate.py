"""Experimental resource-ownership boundary, independent of telemetry cleanup."""
from contextlib import ExitStack


def resource_scope():
    return ExitStack()
