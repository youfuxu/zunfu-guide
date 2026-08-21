"""Shared, dependency-free loaders for the site's JSON-compatible YAML data files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def load_data(filename: str) -> dict[str, Any]:
    path = ROOT / "data" / filename
    return json.loads(path.read_text(encoding="utf-8"))


def load_service() -> dict[str, Any]:
    return load_data("service.yml")


def load_catalog() -> dict[str, Any]:
    return load_data("catalog.yml")


def load_calendar() -> dict[str, Any]:
    return load_data("calendar.yml")
