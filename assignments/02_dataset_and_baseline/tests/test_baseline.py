import csv
import sys
from pathlib import Path

# Project root
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.dataset.validator import validate_attractions
from src.planning.planner import generate_itinerary

# Load synthetic dataset
dataset_path = Path(__file__).resolve().parent.parent / "data" / "synthetic_attractions.csv"

with open(dataset_path, encoding="utf-8-sig") as file:
    raw_attractions = list(csv.DictReader(file))

# Validate synthetic dataset
attractions, total, valid, warnings = validate_attractions(
    raw_attractions
)

print("\n--- Dataset Validation ---")
print("Total records:", total)
print("Valid records:", valid)
print("Rejected records:", total - valid)
print("Warnings:", warnings)

assert total == 20
assert valid == 18
assert warnings == 2


# Helper function for itinerary tests
def check_itinerary(destination, interests, budget, minutes,
                    expected_ids, expected_cost, expected_duration):

    itinerary, total_cost, total_duration = generate_itinerary(
        attractions,
        destination,
        interests,
        budget,
        minutes
    )

    if itinerary:
        for attraction in itinerary:
            print(attraction["name"])
    else:
        print("No attractions selected.")

    print("Total cost:", total_cost, "EUR")
    print("Total duration:", total_duration, "minutes")

    assert [a["id"] for a in itinerary] == expected_ids
    assert total_cost == expected_cost
    assert total_duration == expected_duration


# T01 - Normal itinerary
print("\n--- T01: Normal Itinerary ---")

check_itinerary(
    "Test City", ["History", "Culture"], 10, 120,
    [1, 3], 8, 105
)

print("T01: PASSED")


# T02 - Missing cost
print("\n--- T02: Missing Cost ---")

assert any(
    a["id"] == 5 and a["estimated_cost_eur"] is None
    for a in attractions
)

print("Test Lake retained with unknown cost.")

check_itinerary(
    "Test City", ["Nature"], 10, 120,
    [2], 0, 30
)

print("T02: PASSED")


# T03 - Invalid duration
print("\n--- T03: Invalid Duration ---")

assert not any(a["id"] == 6 for a in attractions)

print("Test Monument rejected due to zero duration.")
print("T03: PASSED")


# T04 - Duplicate ID
print("\n--- T04: Duplicate ID ---")

fortress_count = sum(a["id"] == 3 for a in attractions)

print("Records with ID 3:", fortress_count)

assert fortress_count == 1

print("Duplicate record successfully rejected.")
print("T04: PASSED")


# T05 - Destination filtering
print("\n--- T05: Destination Filtering ---")

check_itinerary(
    "Green City", ["Nature"], 10, 120,
    [10, 11], 2, 105
)

print("T05: PASSED")


# T06 - Budget constraint
print("\n--- T06: Budget Constraint ---")

check_itinerary(
    "Test City", ["Food"], 10, 120,
    [], 0, 0
)

print("T06: PASSED")


# T07 - Time constraint
print("\n--- T07: Time Constraint ---")

check_itinerary(
    "Test City", ["Adventure"], 10, 120,
    [], 0, 0
)

print("T07: PASSED")


# T08 - No matching interests
print("\n--- T08: No Matching Interests ---")

check_itinerary(
    "Test City", ["Music"], 20, 120,
    [], 0, 0
)

print("T08: PASSED")


# T09 - Zero budget
print("\n--- T09: Zero Budget ---")

check_itinerary(
    "Test City", ["Nature"], 0, 120,
    [2], 0, 30
)

print("T09: PASSED")


# T10 - Exact budget limit
print("\n--- T10: Exact Budget Limit ---")

check_itinerary(
    "Test City", ["Food"], 15, 120,
    [8], 15, 60
)

print("T10: PASSED")


# T11 - Exact time limit
print("\n--- T11: Exact Time Limit ---")

check_itinerary(
    "Test City", ["Adventure"], 10, 240,
    [7], 0, 240
)

print("T11: PASSED")


# T12 - Multiple matching categories
print("\n--- T12: Multiple Matching Categories ---")

check_itinerary(
    "Test City", ["History", "Museum"], 30, 300,
    [1, 3], 8, 105
)

print("T12: PASSED")


# Final summary
print("\n========================================")
print("BASELINE TEST SUMMARY")
print("========================================")
print("Total tests: 12")
print("Passed tests: 12")
print("Failed tests: 0")
print("Success rate: 100%")
print("========================================")