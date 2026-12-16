
import csv
from pathlib import Path
from collections import defaultdict


OPERATIONS_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "operations"
)


def read_csv(path):
    """Read an operational CSV file."""

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Operational file not found: {path}"
        )

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def group_by_attraction(rows):
    """Group multiple records by attraction ID."""

    grouped = defaultdict(list)

    for row in rows:

        attraction_id = int(row["id"])

        grouped[attraction_id].append(row)

    return dict(grouped)


def load_operational_data(directory=None):
    """Load operational information for attractions."""

    directory = (
        Path(directory)
        if directory is not None
        else OPERATIONS_DIR
    )

    operations = read_csv(
        directory / "attraction_operations.csv"
    )

    schedules = read_csv(
        directory / "opening_schedule.csv"
    )

    prices = read_csv(
        directory / "admission_prices.csv"
    )

    exceptions = read_csv(
        directory / "schedule_exceptions.csv"
    )

    sources = read_csv(
        directory / "source_register.csv"
    )

    operations_by_id = {}

    for row in operations:

        attraction_id = int(row["id"])

        if attraction_id in operations_by_id:
            raise ValueError(
                f"Duplicate operational ID: {attraction_id}"
            )

        operations_by_id[attraction_id] = row

    return {
        "operations": operations_by_id,
        "schedules": group_by_attraction(schedules),
        "prices": group_by_attraction(prices),
        "exceptions": group_by_attraction(exceptions),
        "sources": {
            row["source_id"]: row
            for row in sources
        }
    }


def get_attraction_operations(data, attraction_id):
    """Retrieve all operational information for one attraction."""

    attraction_id = int(attraction_id)

    return {
        "operations": data["operations"].get(
            attraction_id
        ),
        "schedules": data["schedules"].get(
            attraction_id, []
        ),
        "prices": data["prices"].get(
            attraction_id, []
        ),
        "exceptions": data["exceptions"].get(
            attraction_id, []
        )
    }
