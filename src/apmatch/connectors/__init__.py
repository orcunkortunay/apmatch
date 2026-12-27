from __future__ import annotations

import importlib

from ..config import CompanyProfile, ConfigError
from .base import Connector, DataError
from .tables import CsvConnector, SqliteConnector

BUILTIN = {"csv": CsvConnector, "sql": SqliteConnector}


def connect(profile: CompanyProfile) -> Connector:
    name = profile.data.connector
    if name in BUILTIN:
        return BUILTIN[name](profile)
    module, _, attribute = name.partition(":")
    if not attribute:
        raise ConfigError(f"unknown connector '{name}'. Use csv, sql or 'module:Class'")
    try:
        return getattr(importlib.import_module(module), attribute)(profile)
    except (ImportError, AttributeError) as exc:
        raise ConfigError(f"cannot load connector '{name}': {exc}") from exc


__all__ = ["Connector", "DataError", "connect"]
