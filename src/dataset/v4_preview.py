"""Experimental opt-in V4 runtime. Both inputs are read-only."""
from hashlib import sha256
from pathlib import Path

from src.dataset.operations_loader import load_operational_data
from src.dataset import v4_bundle
from src.planning.opening_hours import find_visit_slot

ROOT = Path(__file__).resolve().parents[2]
CATALOG = (v4_bundle.BUNDLE / v4_bundle.NAME if v4_bundle.BUNDLE.exists()
           else v4_bundle.PREPARED)
OPERATIONS = (v4_bundle.BUNDLE / "operations" if v4_bundle.BUNDLE.exists()
              else v4_bundle.RESEARCH_OPS)
CATALOG_HASH = "971cb652e28c5e899f195a34f15807eb6acbb6788b4dae129957296470aaf613"


def checked_catalog():
    if not CATALOG.is_file() or sha256(CATALOG.read_bytes()).hexdigest() != CATALOG_HASH:
        raise ValueError("V4 preview requires the prepared 2,515-place V4 CSV.")
    if not OPERATIONS.is_dir():
        raise ValueError("V4 preview requires MapOut_V4_research/data/operations.")
    return CATALOG


def checked_operations(rows, directory=None):
    data = load_operational_data(directory or OPERATIONS)
    names = {int(r["id"]): r["name"] for r in rows}
    ops = data["operations"]
    if len(names) != len(rows) or names.keys() != ops.keys():
        raise ValueError("V4 catalogue and operations IDs differ.")
    if any(ops[i]["name"] != name for i, name in names.items()):
        raise ValueError("V4 operational place names differ.")
    for key in ("prices", "exceptions", "schedules"):
        if data[key].keys() - names.keys():
            raise ValueError(f"Unknown V4 attraction in {key}.")
    return data


def available_candidates(rows, data, days):
    """Require a possible visit on at least one day before ranking.
    The planner checks again with actual arrival times and travel.
    """
    return [
        row for row in rows
        if any(
            find_visit_slot(data, row["id"], day["date"], day["start_minute"],
                            int(row["visit_duration_min"]), day["end_minute"])
            is not None for day in days
        )
    ]
