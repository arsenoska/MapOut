
import csv
import os
from src.dataset import v4_bundle
from pathlib import Path


# Dataset paths
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

DATA_PATH = DATA_DIR / "attractions.csv"

OPERATIONAL_DATA_PATH = (
    DATA_DIR / "versions" / "attractions_v3_enriched.csv"
)

ENRICHED_DATA_PATH = (
    DATA_DIR / "versions" / "attractions_v2_enriched.csv"
)

BASIC_DATA_PATH = (
    DATA_DIR / "versions" / "attractions_v2_basic.csv"
)


def get_active_dataset_path():
    choice = os.environ.get("MAPOUT_DATASET", "auto").strip().lower()
    if choice in ("auto", "v4") and v4_bundle.BUNDLE.exists():
        return v4_bundle.verify(v4_bundle.BUNDLE)
    if choice == "v4":
        from src.dataset.v4_preview import checked_catalog
        return checked_catalog()
    if choice == "v3":
        if not OPERATIONAL_DATA_PATH.is_file():
            raise FileNotFoundError(OPERATIONAL_DATA_PATH)
        return OPERATIONAL_DATA_PATH
    if choice != "auto":
        raise ValueError("MAPOUT_DATASET must be auto, v3 or v4.")


    # Prefer the newest validated dataset
    if OPERATIONAL_DATA_PATH.is_file():
        return OPERATIONAL_DATA_PATH

    # Fall back to the previous enriched dataset
    if ENRICHED_DATA_PATH.is_file():
        return ENRICHED_DATA_PATH

    # Fall back to the basic expanded dataset
    if BASIC_DATA_PATH.is_file():
        return BASIC_DATA_PATH

    # Original dataset as a final fallback
    return DATA_PATH


def load_attractions(data_path=None):

    if data_path is None:
        data_path = get_active_dataset_path()

    data_path = Path(data_path)

    if not data_path.is_file():
        raise FileNotFoundError(
            f"Dataset file not found: {data_path}"
        )

    with open(
        data_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = [
            "id",
            "name",
            "city",
            "region",
            "categories",
            "latitude",
            "longitude",
            "estimated_cost_eur",
            "visit_duration_min",
            "availability",
            "source"
        ]

        if not reader.fieldnames or any(
            column not in reader.fieldnames
            for column in required_columns
        ):
            raise ValueError(
                "CSV file is missing one or more required columns!"
            )

        return list(reader)
