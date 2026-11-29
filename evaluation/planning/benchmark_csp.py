
"""Benchmark MapOut's current CSP itinerary planner.

Run from the project root:
    python -m tests.benchmark_csp

Requires the same ORS configuration as main.py.
"""

import time

from src.dataset.data_loader import load_attractions
from src.planning.csp_planner import generate_csp_itinerary


SCENARIOS = [
    ("Ohrid", 2, 6, ["History", "Culture"]),
    ("Skopje", 2, 7, ["History", "Culture"]),
    ("Bitola", 2, 6, ["History", "Culture"]),
    ("Ohrid", 3, 7, ["History", "Culture", "Nature"]),
]


def benchmark_scenario(attractions, destination, days, hours, interests):
    print("\n" + "=" * 60)
    print(f"Destination: {destination}")
    print(f"Days: {days} | Hours/day: {hours}")
    print(f"Interests: {', '.join(interests)}")

    start = time.perf_counter()

    result = generate_csp_itinerary(
        attractions=attractions,
        destination=destination,
        interests=interests,
        days=days,
        minutes_per_day=hours * 60,
        starting_point=None,
    )

    elapsed = time.perf_counter() - start

    day_counts = [
        len(day["attractions"])
        for day in result["days"]
    ]

    day_minutes = [
        day["minutes"]
        for day in result["days"]
    ]

    imbalance = (
        max(day_minutes) - min(day_minutes)
        if day_minutes else 0
    )

    print(f"Execution time: {elapsed:.3f} seconds")
    print(
        "Matching attractions:",
        result["total_matching_attractions"],
    )
    print(
        "Candidates considered:",
        result["csp_candidates_considered"],
    )
    print(
        "Candidate limit applied:",
        result["candidate_limit_applied"],
    )
    print(
        "Search nodes explored:",
        result["search_nodes_explored"],
    )
    print(
        "Search limit reached:",
        result["search_limit_reached"],
    )
    print(
        "Total attractions selected:",
        result["total_attractions"],
    )
    print("Attractions per day:", day_counts)
    print(
        "Scheduled minutes per day:",
        [round(value, 1) for value in day_minutes],
    )
    print(f"Daily time imbalance: {imbalance:.1f} minutes")
    print(
        "Total walking time:",
        f'{result["total_travel_minutes"]:.1f} minutes',
    )
    print(
        "Total route distance:",
        f'{result["total_distance_km"]:.2f} km',
    )

    if result["search_limit_reached"]:
        print("WARNING: Search stopped at the node limit.")

    if result["candidate_limit_applied"]:
        print("NOTE: Some matching attractions were not considered.")


def main():
    attractions = load_attractions()

    print("===== MapOut CSP Performance Benchmark =====")
    print("Starting location: None")
    print("Note: First runs may include route API/cache overhead.")

    for destination, days, hours, interests in SCENARIOS:
        try:
            benchmark_scenario(
                attractions,
                destination,
                days,
                hours,
                interests,
            )
        except (ValueError, RuntimeError) as error:
            print(
                f"\nBenchmark failed for {destination}: {error}"
            )

    print("\n===== Benchmark Complete =====")


if __name__ == "__main__":
    main()
