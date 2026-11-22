"""Compare MapOut's Week 5 baseline with the current CSP planner.

Run from the project root:
    python -m evaluation.compare_planners

This comparison preserves the original Week 5 planner's behavior.
The two planners have different constraints, so their results
must be interpreted with those differences in mind.
"""

import csv
import time
from pathlib import Path

from src.data_loader import load_attractions
from src.planner import generate_itinerary
from src.csp_planner import generate_csp_itinerary
from tests.benchmark_csp import SCENARIOS


OUTPUT_PATH = Path(__file__).resolve().parent / "planner_comparison.csv"

# A generous budget minimizes budget-related exclusions.
# Unknown prices are still excluded by the Week 5 planner.
BASELINE_BUDGET_EUR = 10000.0


def prepare_baseline_attractions(raw_attractions):
    """Convert CSV strings into values expected by the Week 5 planner."""
    prepared = []

    for attraction in raw_attractions:
        item = attraction.copy()

        item["categories"] = [
            category.strip()
            for category in item["categories"].split("|")
            if category.strip()
        ]

        try:
            item["visit_duration_min"] = int(
                float(item["visit_duration_min"])
            )
        except (TypeError, ValueError):
            continue

        raw_cost = str(item["estimated_cost_eur"]).strip()

        if raw_cost.lower() in ("", "unknown", "none", "n/a"):
            item["estimated_cost_eur"] = None
        else:
            try:
                item["estimated_cost_eur"] = float(raw_cost)
            except ValueError:
                item["estimated_cost_eur"] = None

        prepared.append(item)

    return prepared


def run_comparison(raw_attractions, baseline_attractions, scenario, test_id):
    destination, days, hours, interests = scenario
    total_minutes = days * hours * 60

    print("\n" + "=" * 65)
    print(f"{test_id}: {destination}")
    print(f"Days: {days} | Hours/day: {hours}")
    print(f"Interests: {', '.join(interests)}")

    # Original Week 5 baseline: one combined time allowance.
    start = time.perf_counter()

    baseline_itinerary, baseline_cost, baseline_visit_minutes = (
        generate_itinerary(
            attractions=baseline_attractions,
            destination=destination,
            interests=interests,
            budget=BASELINE_BUDGET_EUR,
            available_minutes=total_minutes,
        )
    )

    baseline_seconds = time.perf_counter() - start

    # Current CSP planner: separate daily time allowances and routing.
    start = time.perf_counter()

    csp_result = generate_csp_itinerary(
        attractions=raw_attractions,
        destination=destination,
        interests=interests,
        days=days,
        minutes_per_day=hours * 60,
        starting_point=None,
    )

    csp_seconds = time.perf_counter() - start

    csp_day_minutes = [
        day["minutes"]
        for day in csp_result["days"]
    ]

    csp_imbalance = (
        max(csp_day_minutes) - min(csp_day_minutes)
        if csp_day_minutes else 0.0
    )

    csp_daily_limits_ok = all(
        minutes <= hours * 60 + 0.001
        for minutes in csp_day_minutes
    )

    baseline_names = [
        attraction["name"]
        for attraction in baseline_itinerary
    ]

    csp_names = [
        attraction["name"]
        for day in csp_result["days"]
        for attraction in day["attractions"]
    ]

    print("\nWEEK 5 BASELINE")
    print(f"Execution time: {baseline_seconds:.6f} seconds")
    print(f"Attractions selected: {len(baseline_itinerary)}")
    print(f"Visit time: {baseline_visit_minutes:.1f} minutes")
    print(f"Estimated admission cost: €{baseline_cost:.2f}")
    print("Walking time: Not calculated")
    print("Daily scheduling: Not supported")

    print("\nCURRENT CSP PLANNER")
    print(f"Execution time: {csp_seconds:.6f} seconds")
    print(f"Attractions selected: {csp_result['total_attractions']}")
    print(f"Visit time: {csp_result['total_visit_minutes']:.1f} minutes")
    print(f"Walking time: {csp_result['total_travel_minutes']:.1f} minutes")
    print(f"Route distance: {csp_result['total_distance_km']:.2f} km")
    print(f"Daily imbalance: {csp_imbalance:.1f} minutes")
    print(f"Daily time limits respected: {csp_daily_limits_ok}")
    print(f"Search limit reached: {csp_result['search_limit_reached']}")

    print("\nATTRACTIONS SELECTED")
    print("Baseline:", ", ".join(baseline_names) or "None")
    print("CSP:", ", ".join(csp_names) or "None")

    return {
        "test_id": test_id,
        "destination": destination,
        "days": days,
        "hours_per_day": hours,
        "interests": ", ".join(interests),
        "baseline_attractions": len(baseline_itinerary),
        "csp_attractions": csp_result["total_attractions"],
        "baseline_execution_seconds": round(baseline_seconds, 6),
        "csp_execution_seconds": round(csp_seconds, 6),
        "baseline_visit_minutes": baseline_visit_minutes,
        "csp_visit_minutes": csp_result["total_visit_minutes"],
        "csp_walking_minutes": round(
            csp_result["total_travel_minutes"], 1
        ),
        "csp_route_distance_km": round(
            csp_result["total_distance_km"], 2
        ),
        "csp_daily_imbalance_minutes": round(csp_imbalance, 1),
        "csp_daily_limits_respected": csp_daily_limits_ok,
        "csp_search_limit_reached": csp_result["search_limit_reached"],
    }


def main():
    raw_attractions = load_attractions()
    baseline_attractions = prepare_baseline_attractions(
        raw_attractions
    )

    print("===== MapOut: Week 5 vs. CSP Planner =====")
    print(f"Dataset size: {len(raw_attractions)} attractions")
    print(f"Baseline budget: €{BASELINE_BUDGET_EUR:.2f}")
    print("Starting location: None")
    print("Transport: Walking")
    print("Note: CSP execution may include ORS/cache overhead.")
    print("Note: The baseline does not model walking or daily routes.")

    results = []

    for index, scenario in enumerate(SCENARIOS, start=1):
        test_id = f"T{index}"

        try:
            result = run_comparison(
                raw_attractions,
                baseline_attractions,
                scenario,
                test_id,
            )
            results.append(result)

        except (ValueError, RuntimeError) as error:
            print(f"\n{test_id} failed: {error}")

    if results:
        with open(
            OUTPUT_PATH,
            "w",
            encoding="utf-8",
            newline="",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(results[0].keys()),
            )
            writer.writeheader()
            writer.writerows(results)

        print("\n" + "=" * 65)
        print("COMPARISON SUMMARY")
        print("=" * 65)

        for result in results:
            print(
                f"{result['test_id']} {result['destination']}: "
                f"Baseline {result['baseline_attractions']} attractions "
                f"vs. CSP {result['csp_attractions']} attractions"
            )

        print(f"\nResults saved to: {OUTPUT_PATH}")

    print("\n===== Comparison Complete =====")


if __name__ == "__main__":
    main()
