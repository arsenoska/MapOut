from pathlib import Path
import csv
import hashlib
import re

source = Path(
    "MapOut_V4_research/data/versions/attractions_v4_enriched.csv"
)

target = Path(
    "evaluation/recommendation/week12/attractions_v4_experiment.csv"
)

expected = (
    "5f2712761ea05ee00b8c2174f7369229"
    "d077dc1b6df0990c468325fb5a1294ab"
)

if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
    raise ValueError("Unexpected V4 research dataset.")

with source.open(encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    columns = reader.fieldnames
    rows = list(reader)

if len(rows) != 2515:
    raise ValueError("Unexpected dataset size.")

if len({row["id"] for row in rows}) != len(rows):
    raise ValueError("Duplicate attraction IDs.")

cleaned = 0

for row in rows:
    if (
        row["city"] == "Gostivar"
        and row["description_status"] == "auto_generated"
    ):
        description, count = re.subn(
            r" The map pin is [^.]*?(?:\.\d+)?[^.]*?"
            r"clock tower(?: in a straight line)?\.",
            "",
            row["description"]
        )

        if count:
            if not description.strip():
                raise ValueError("Empty description after cleaning.")

            row["description"] = description
            cleaned += count

if cleaned != 57:
    raise ValueError("Unexpected number of cleaned descriptions.")

with target.open("w", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=columns,
        lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(rows)

checksum = hashlib.sha256(target.read_bytes()).hexdigest()

print("PASS: Original V4 research dataset verified.")
print("Total attractions:", len(rows))
print("Destinations:", len({r["city"] for r in rows}))
print("Descriptions cleaned:", cleaned)
print("Attractions removed: 0")
print("SHA-256:", checksum)
print("Saved to:", target)
