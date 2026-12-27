"""Version-pinned OSPS Baseline field catalog."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

CATALOG_VERSION = "2026.08.28"
CATALOG_SOURCE = "https://baseline.openssf.org/versions/2026-08-28.html"


def load_catalog() -> dict[str, Any]:
    """Load the catalog shipped with this release; never fetch changing data at runtime."""
    resource = files("badgeproof").joinpath("data/catalog.json")
    return json.loads(resource.read_text(encoding="utf-8"))


def all_rules() -> dict[str, dict[str, str]]:
    """Return all known criterion keys and their maturity level."""
    catalog = load_catalog()
    result: dict[str, dict[str, str]] = {}
    for level, keys in catalog["levels"].items():
        for key in keys:
            original = key.upper().replace("OSPS_", "OSPS-").replace("_", "-")
            parts = original.split("-")
            original_id = f"{parts[0]}-{parts[1]}-{parts[2]}.{parts[3]}"
            result[key] = {"level": level, "original_id": original_id}
    return result


def rules_for_level(level: str) -> dict[str, dict[str, str]]:
    """Return criteria for a maturity level, including all lower levels."""
    order = {"baseline-1": 1, "baseline-2": 2, "baseline-3": 3}
    if level not in order:
        raise ValueError(f"unsupported section: {level}")
    return {
        key: rule
        for key, rule in all_rules().items()
        if order[rule["level"]] <= order[level]
    }
