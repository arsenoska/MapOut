"""Evaluate MapOut's original and neuro-symbolic CSP planners.

Standard comparison:
    python -m evaluation.compare_planners

Relevance threshold evaluation:
    python -m evaluation.compare_planners --thresholds
"""

import argparse
import csv
import re
import time

from pathlib import Path
from statistics import mean

from sentence_transformers import SentenceTransformer

from src.dataset.data_loader import load_attractions
from src.planning.csp_planner import generate_csp_itinerary

from src.recommendation.neural_recommender import (
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings
)

from src.recommendation.recommendation_pipeline import recommend_attractions


OUTPUT_DIR = Path(__file__).resolve().parent

RECOMMENDATION_DIR = OUTPUT_DIR.parent / "recommendation"

CSV_PATH = OUTPUT_DIR / "neuro_symbolic_comparison.csv"

REPORT_PATH = OUTPUT_DIR / "neuro_symbolic_comparison_report.md"

THRESHOLD_CSV_PATH = (
    RECOMMENDATION_DIR / "relevance_threshold_evaluation.csv"
)

THRESHOLD_REPORT_PATH = (
    RECOMMENDATION_DIR / "relevance_threshold_evaluation.md"
)


ALPHA = 0.2
MIN_RELEVANCE = 0.65
MAX_TRANSFER_MINUTES = 40.0

THRESHOLDS = [
    0.60,
    0.65,
    0.70,
    0.75,
    0.80
]


# Evaluation scenarios.
# Expected categories are manually defined independently
# of the neural recommendation scores.

SCENARIOS = [
    {
        "id": "T1",
        "destination": "Ohrid",
        "days": 2,
        "hours": 5,
        "query": "History and Nature",
        "categories": ["History", "Nature"],
        "excluded_terms": []
    },
    {
        "id": "T2",
        "destination": "Ohrid",
        "days": 2,
        "hours": 5,
        "query": (
            "Historical landmarks and beautiful landscapes "
            "but no churches or monasteries"
        ),
        "categories": ["History", "Nature"],
        "excluded_terms": [
            "church", "monastery", "monasteries",
            "cathedral", "chapel"
        ]
    },
    {
        "id": "T3",
        "destination": "Skopje",
        "days": 2,
        "hours": 6,
        "query": "I enjoy museums and traditional food",
        "categories": ["Museum", "Food"],
        "excluded_terms": []
    },
    {
        "id": "T4",
        "destination": "Mavrovo",
        "days": 2,
        "hours": 5,
        "query": "I love nature but no hiking or skiing",
        "categories": ["Nature"],
        "excluded_terms": [
            "hiking", "hike", "trail",
            "trekking", "ski", "skiing"
        ]
    },
    {
        "id": "T5",
        "destination": "Bitola",
        "days": 1,
        "hours": 5,
        "query": "History and cultural heritage",
        "categories": ["History", "Culture"],
        "excluded_terms": []
    },
    {
        "id": "T6",
        "destination": "Kruševo",
        "days": 1,
        "hours": 4,
        "query": "I enjoy history but no museums",
        "categories": ["History"],
        "excluded_terms": ["museum", "museums"]
    },
    {
        "id": "T7",
        "destination": "Struga",
        "days": 1,
        "hours": 5,
        "query": "Peaceful places and beautiful landscapes",
        "categories": ["Relaxation", "Nature"],
        "excluded_terms": []
    },
    {
        "id": "T8",
        "destination": "Tetovo",
        "days": 2,
        "hours": 4,
        "query": "Culture and Nature",
        "categories": ["Culture", "Nature"],
        "excluded_terms": []
    },
    {
        "id": "T9",
        "destination": "Gostivar",
        "days": 2,
        "hours": 3,
        "query": "History, Nature and Culture",
        "categories": ["History", "Nature", "Culture"],
        "excluded_terms": []
    },
    {
        "id": "T10",
        "destination": "Ohrid",
        "days": 2,
        "hours": 5,
        "query": (
            "History and Nature. "
            "I don't want churces or monasteries"
        ),
        "categories": ["History", "Nature"],
        "excluded_terms": [
            "church", "monastery", "monasteries",
            "cathedral", "chapel"
        ]
    }
]


def get_categories(attraction):
    """Return normalized attraction categories."""

    categories = attraction.get("categories", [])

    if isinstance(categories, str):
        categories = categories.split("|")

    return {
        str(category).strip().lower()
        for category in categories
        if str(category).strip()
    }


def get_selected_attractions(result):
    """Extract all scheduled attractions."""

    return [
        attraction
        for day in result["days"]
        for attraction in day["attractions"]
    ]


def get_destination_attractions(attractions, destination):
    """Select attractions belonging to the destination."""

    return [
        attraction
        for attraction in attractions
        if str(attraction.get("city", "")).strip().lower()
        == destination.lower()
    ]


def evaluate_relevance(attractions, expected_categories):
    """Measure category-based relevance and coverage."""

    expected = {
        category.lower()
        for category in expected_categories
    }

    relevant_count = 0
    covered_categories = set()

    for attraction in attractions:

        matches = get_categories(attraction) & expected

        if matches:
            relevant_count += 1
            covered_categories.update(matches)

    relevance = (
        relevant_count / len(attractions) * 100
        if attractions else 0.0
    )

    coverage = (
        len(covered_categories) / len(expected) * 100
        if expected else 0.0
    )

    return {
        "relevant_attractions": relevant_count,
        "relevance_percent": relevance,
        "coverage_percent": coverage,
        "covered_categories": sorted(covered_categories),
        "missing_categories": sorted(
            expected - covered_categories
        )
    }


def evaluate_exclusions(attractions, excluded_terms):
    """Independently check explicit exclusion violations."""

    violations = []

    for attraction in attractions:

        name = str(
            attraction.get("name", "")
        ).lower()

        categories = " ".join(
            get_categories(attraction)
        )

        text = f"{name} {categories}"

        for term in excluded_terms:

            if re.search(
                r"\b" + re.escape(term.lower()) + r"\b",
                text
            ):
                violations.append(attraction["name"])
                break

    return violations


def evaluate_constraints(result, scenario):
    """Check itinerary feasibility."""

    daily_limit = scenario["hours"] * 60

    attractions = get_selected_attractions(result)

    ids = [
        str(attraction["id"])
        for attraction in attractions
    ]

    duplicate_count = len(ids) - len(set(ids))

    daily_violations = sum(
        day["minutes"] > daily_limit + 0.001
        for day in result["days"]
    )

    destination_violations = sum(
        str(attraction.get("city", "")).strip().lower()
        != scenario["destination"].lower()
        for attraction in attractions
    )

    transfer_violations = 0
    unavailable_transfers = 0

    for day in result["days"]:

        for leg in day.get("stop_legs", []):

            if leg.get("from") is None:
                continue

            walking = leg.get("walking_minutes")

            if walking is None:
                unavailable_transfers += 1

            elif walking > MAX_TRANSFER_MINUTES + 0.001:
                transfer_violations += 1

    day_count_correct = (
        len(result["days"]) == scenario["days"]
    )

    feasible = (
        daily_violations == 0
        and duplicate_count == 0
        and destination_violations == 0
        and transfer_violations == 0
        and unavailable_transfers == 0
        and day_count_correct
    )

    return {
        "daily_violations": daily_violations,
        "duplicate_count": duplicate_count,
        "destination_violations": destination_violations,
        "transfer_violations": transfer_violations,
        "unavailable_transfers": unavailable_transfers,
        "day_count_correct": day_count_correct,
        "feasible": feasible
    }


def evaluate_result(
    result,
    scenario,
    planner_name,
    planning_seconds,
    recommendation_seconds=0.0,
    threshold=None
):
    """Calculate common metrics for both planners."""

    attractions = get_selected_attractions(result)

    relevance = evaluate_relevance(
        attractions,
        scenario["categories"]
    )

    exclusions = evaluate_exclusions(
        attractions,
        scenario["excluded_terms"]
    )

    constraints = evaluate_constraints(
        result,
        scenario
    )

    day_minutes = [
        day["minutes"]
        for day in result["days"]
    ]

    imbalance = (
        max(day_minutes) - min(day_minutes)
        if day_minutes else 0.0
    )

    available_minutes = (
        scenario["days"] * scenario["hours"] * 60
    )

    utilization = (
        sum(day_minutes) / available_minutes * 100
    )

    empty_itinerary = len(attractions) == 0

    empty_days = sum(
        not day["attractions"]
        for day in result["days"]
    )

    return {
        "test_id": scenario["id"],
        "destination": scenario["destination"],
        "planner": planner_name,
        "threshold": threshold,
        "query": scenario["query"],

        "expected_categories": ", ".join(
            scenario["categories"]
        ),

        "days": scenario["days"],
        "hours_per_day": scenario["hours"],
        "attractions_selected": len(attractions),

        "relevant_attractions": relevance[
            "relevant_attractions"
        ],

        "category_relevance_percent": round(
            relevance["relevance_percent"], 2
        ),

        "interest_coverage_percent": round(
            relevance["coverage_percent"], 2
        ),

        "covered_categories": ", ".join(
            relevance["covered_categories"]
        ),

        "missing_categories": ", ".join(
            relevance["missing_categories"]
        ),

        "exclusion_violations": len(exclusions),

        "excluded_attractions_visited": "; ".join(
            exclusions
        ),

        "visit_minutes": result["total_visit_minutes"],

        "walking_minutes": round(
            result["total_travel_minutes"], 2
        ),

        "distance_km": round(
            result["total_distance_km"], 2
        ),

        "daily_imbalance_minutes": round(
            imbalance, 2
        ),

        "time_utilization_percent": round(
            utilization, 2
        ),

        "daily_constraint_violations": constraints[
            "daily_violations"
        ],

        "duplicate_attractions": constraints[
            "duplicate_count"
        ],

        "destination_violations": constraints[
            "destination_violations"
        ],

        "transfer_violations": constraints[
            "transfer_violations"
        ],

        "unavailable_transfers": constraints[
            "unavailable_transfers"
        ],

        "day_count_correct": constraints[
            "day_count_correct"
        ],

        "feasible": constraints["feasible"],

        "empty_itinerary": empty_itinerary,

        "empty_days": empty_days,

        "usable_itinerary": (
            constraints["feasible"]
            and not empty_itinerary
            and len(exclusions) == 0
        ),

        "search_limit_reached": result.get(
            "search_limit_reached", False
        ),

        "candidate_limit_applied": result.get(
            "candidate_limit_applied", False
        ),

        "recommendation_seconds": round(
            recommendation_seconds, 6
        ),

        "planning_seconds": round(
            planning_seconds, 6
        ),

        "total_execution_seconds": round(
            recommendation_seconds + planning_seconds, 6
        ),

        "attraction_names": "; ".join(
            attraction["name"]
            for attraction in attractions
        )
    }


def print_result(result):
    """Display individual evaluation results."""

    print(f"\n{result['planner'].upper()}")

    if result["threshold"] is not None:
        print(
            f"Threshold: {result['threshold']:.2f}"
        )

    print(
        "Attractions selected:",
        result["attractions_selected"]
    )

    print(
        "Category relevance:",
        f"{result['category_relevance_percent']:.2f}%"
    )

    print(
        "Interest coverage:",
        f"{result['interest_coverage_percent']:.2f}%"
    )

    print(
        "Covered categories:",
        result["covered_categories"] or "None"
    )

    print(
        "Missing categories:",
        result["missing_categories"] or "None"
    )

    print(
        "Exclusion violations:",
        result["exclusion_violations"]
    )

    if result["excluded_attractions_visited"]:

        print(
            "Unwanted attractions:",
            result["excluded_attractions_visited"]
        )

    print(
        "Walking time:",
        f"{result['walking_minutes']:.2f} minutes"
    )

    print(
        "Route distance:",
        f"{result['distance_km']:.2f} km"
    )

    print(
        "Time utilization:",
        f"{result['time_utilization_percent']:.2f}%"
    )

    print(
        "Feasible itinerary:",
        result["feasible"]
    )

    print(
        "Empty itinerary:",
        result["empty_itinerary"]
    )

    print(
        "Empty days:",
        result["empty_days"]
    )

    print(
        "Usable itinerary:",
        result["usable_itinerary"]
    )

    print(
        "Recommendation time:",
        f"{result['recommendation_seconds']:.6f} s"
    )

    print(
        "Planning time:",
        f"{result['planning_seconds']:.6f} s"
    )

    print(
        "Total execution time:",
        f"{result['total_execution_seconds']:.6f} s"
    )

    print(
        "Selected attractions:",
        result["attraction_names"] or "None"
    )


def print_scenario(scenario, destination_attractions):
    """Display scenario information."""

    print("\n" + "=" * 75)

    print(
        f"{scenario['id']}: "
        f"{scenario['destination']}"
    )

    print(
        f"Days: {scenario['days']} | "
        f"Hours/day: {scenario['hours']}"
    )

    print("Query:", scenario["query"])

    print(
        "Available attractions:",
        len(destination_attractions)
    )


def get_destination_embeddings(
    attractions,
    destination,
    model,
    destination_cache
):
    """Load or generate embeddings once per destination."""

    destination_attractions = get_destination_attractions(
        attractions,
        destination
    )

    if destination not in destination_cache:

        destination_cache[destination] = (
            load_or_generate_embeddings(
                destination_attractions,
                model
            )
        )

    return (
        destination_attractions,
        destination_cache[destination]
    )


def run_original(destination_attractions, scenario):
    """Run the original category-based CSP planner."""

    start = time.perf_counter()

    result = generate_csp_itinerary(
        attractions=destination_attractions,
        destination=scenario["destination"],
        interests=scenario["categories"],
        days=scenario["days"],
        minutes_per_day=scenario["hours"] * 60,
        starting_point=None,
        use_neural=False
    )

    planning_seconds = (
        time.perf_counter() - start
    )

    return evaluate_result(
        result=result,
        scenario=scenario,
        planner_name="Original CSP",
        planning_seconds=planning_seconds
    )


def run_neural(
    destination_attractions,
    attraction_embeddings,
    category_embeddings,
    scenario,
    model,
    threshold=MIN_RELEVANCE
):
    """Run the neuro-symbolic CSP with a configurable threshold."""

    start = time.perf_counter()

    recommendations = recommend_attractions(
        attractions=destination_attractions,
        attraction_embeddings=attraction_embeddings,
        category_embeddings=category_embeddings,
        user_interests=scenario["query"],
        model=model,
        alpha=ALPHA,
        min_relevance=threshold
    )

    recommendation_seconds = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    result = generate_csp_itinerary(
        attractions=recommendations["recommendations"],
        destination=scenario["destination"],
        interests=recommendations["interests"],
        days=scenario["days"],
        minutes_per_day=scenario["hours"] * 60,
        starting_point=None,
        use_neural=True,
        min_relevance=threshold
    )

    planning_seconds = (
        time.perf_counter() - start
    )

    return evaluate_result(
        result=result,
        scenario=scenario,
        planner_name="Neuro-symbolic CSP",
        planning_seconds=planning_seconds,
        recommendation_seconds=recommendation_seconds,
        threshold=threshold
    )


def run_comparison(
    attractions,
    scenario,
    model,
    category_embeddings,
    destination_cache,
    neural_first=False
):
    """Compare both planners under the same scenario."""

    destination_attractions, attraction_embeddings = (
        get_destination_embeddings(
            attractions,
            scenario["destination"],
            model,
            destination_cache
        )
    )

    print_scenario(
        scenario,
        destination_attractions
    )

    def original():
        return run_original(
            destination_attractions,
            scenario
        )

    def neural():
        return run_neural(
            destination_attractions,
            attraction_embeddings,
            category_embeddings,
            scenario,
            model,
            threshold=MIN_RELEVANCE
        )

    # Alternate execution order to reduce systematic
    # first-run routing/cache advantages.

    if neural_first:
        neural_result = neural()
        original_result = original()

    else:
        original_result = original()
        neural_result = neural()

    print_result(original_result)
    print_result(neural_result)

    return [
        original_result,
        neural_result
    ]


def summarize_rows(rows):
    """Calculate aggregate metrics for a group of results."""

    if not rows:
        return None

    return {

        "scenarios": len(rows),

        "avg_attractions": mean(
            row["attractions_selected"]
            for row in rows
        ),

        "avg_relevance": mean(
            row["category_relevance_percent"]
            for row in rows
        ),

        "avg_coverage": mean(
            row["interest_coverage_percent"]
            for row in rows
        ),

        "exclusion_violations": sum(
            row["exclusion_violations"]
            for row in rows
        ),

        "feasible_itineraries": sum(
            row["feasible"]
            for row in rows
        ),

        "usable_itineraries": sum(
            row["usable_itinerary"]
            for row in rows
        ),

        "empty_itineraries": sum(
            row["empty_itinerary"]
            for row in rows
        ),

        "empty_days": sum(
            row["empty_days"]
            for row in rows
        ),

        "duplicate_attractions": sum(
            row["duplicate_attractions"]
            for row in rows
        ),

        "daily_violations": sum(
            row["daily_constraint_violations"]
            for row in rows
        ),

        "destination_violations": sum(
            row["destination_violations"]
            for row in rows
        ),

        "transfer_violations": sum(
            row["transfer_violations"]
            for row in rows
        ),

        "unavailable_transfers": sum(
            row["unavailable_transfers"]
            for row in rows
        ),

        "avg_walking": mean(
            row["walking_minutes"]
            for row in rows
        ),

        "avg_distance": mean(
            row["distance_km"]
            for row in rows
        ),

        "avg_utilization": mean(
            row["time_utilization_percent"]
            for row in rows
        ),

        "avg_recommendation_time": mean(
            row["recommendation_seconds"]
            for row in rows
        ),

        "avg_execution_time": mean(
            row["total_execution_seconds"]
            for row in rows
        )
    }


def summarize(results):
    """Calculate aggregate metrics for each planner."""

    summary = {}

    for planner in [
        "Original CSP",
        "Neuro-symbolic CSP"
    ]:

        rows = [
            row for row in results
            if row["planner"] == planner
        ]

        if rows:
            summary[planner] = summarize_rows(rows)

    return summary


def save_csv(results, path):
    """Save detailed evaluation results."""

    if not results:
        return

    with open(
        path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys())
        )

        writer.writeheader()
        writer.writerows(results)


def print_summary(metrics):
    """Display aggregate evaluation metrics."""

    print(
        f"Completed scenarios: "
        f"{metrics['scenarios']}/{len(SCENARIOS)}"
    )

    print(
        f"Average attractions: "
        f"{metrics['avg_attractions']:.2f}"
    )

    print(
        f"Average category relevance: "
        f"{metrics['avg_relevance']:.2f}%"
    )

    print(
        f"Average interest coverage: "
        f"{metrics['avg_coverage']:.2f}%"
    )

    print(
        f"Total exclusion violations: "
        f"{metrics['exclusion_violations']}"
    )

    print(
        f"Feasible itineraries: "
        f"{metrics['feasible_itineraries']}/"
        f"{metrics['scenarios']}"
    )

    print(
        f"Usable itineraries: "
        f"{metrics['usable_itineraries']}/"
        f"{metrics['scenarios']}"
    )

    print(
        f"Empty itineraries: "
        f"{metrics['empty_itineraries']}"
    )

    print(
        f"Empty days: "
        f"{metrics['empty_days']}"
    )

    print(
        f"Duplicate attractions: "
        f"{metrics['duplicate_attractions']}"
    )

    print(
        f"Daily constraint violations: "
        f"{metrics['daily_violations']}"
    )

    print(
        f"Destination violations: "
        f"{metrics['destination_violations']}"
    )

    print(
        f"Transfer violations: "
        f"{metrics['transfer_violations']}"
    )

    print(
        f"Unavailable transfers: "
        f"{metrics['unavailable_transfers']}"
    )

    print(
        f"Average walking time: "
        f"{metrics['avg_walking']:.2f} minutes"
    )

    print(
        f"Average route distance: "
        f"{metrics['avg_distance']:.2f} km"
    )

    print(
        f"Average time utilization: "
        f"{metrics['avg_utilization']:.2f}%"
    )

    print(
        f"Average recommendation time: "
        f"{metrics['avg_recommendation_time']:.6f} s"
    )

    print(
        f"Average execution time: "
        f"{metrics['avg_execution_time']:.6f} s"
    )


def save_report(
    results,
    summary,
    dataset_size,
    model_seconds,
    failed_scenarios
):
    """Generate a Markdown comparison report."""

    lines = [
        "# MapOut — Neuro-symbolic Evaluation",
        "",
        "## Experimental configuration",
        "",
        f"- Dataset: {dataset_size} attractions",
        f"- Planned scenarios: {len(SCENARIOS)}",
        f"- Completed scenarios: {len(results) // 2}",
        f"- Failed scenarios: {len(failed_scenarios)}",
        f"- Neural model: {MODEL_NAME}",
        f"- Neural weight: {ALPHA}",
        f"- Category weight: {1 - ALPHA}",
        f"- Relevance threshold: {MIN_RELEVANCE}",
        "- Transport mode: Walking",
        "- Starting location: None",
        f"- Model loading time: {model_seconds:.4f} seconds",
        "",
        "## Aggregate results",
        "",
        "| Metric | Original CSP | Neuro-symbolic CSP |",
        "|---|---:|---:|"
    ]

    original = summary["Original CSP"]
    neural = summary["Neuro-symbolic CSP"]

    metrics = [
        ("Completed scenarios", "scenarios", ".0f"),
        ("Average attractions", "avg_attractions", ".2f"),
        ("Average relevance (%)", "avg_relevance", ".2f"),
        ("Average coverage (%)", "avg_coverage", ".2f"),
        ("Exclusion violations", "exclusion_violations", ".0f"),
        ("Feasible itineraries", "feasible_itineraries", ".0f"),
        ("Usable itineraries", "usable_itineraries", ".0f"),
        ("Empty itineraries", "empty_itineraries", ".0f"),
        ("Empty days", "empty_days", ".0f"),
        ("Duplicate attractions", "duplicate_attractions", ".0f"),
        ("Daily violations", "daily_violations", ".0f"),
        ("Destination violations", "destination_violations", ".0f"),
        ("Transfer violations", "transfer_violations", ".0f"),
        ("Unavailable transfers", "unavailable_transfers", ".0f"),
        ("Average walking (min)", "avg_walking", ".2f"),
        ("Average distance (km)", "avg_distance", ".2f"),
        ("Average utilization (%)", "avg_utilization", ".2f"),
        (
            "Average recommendation time (s)",
            "avg_recommendation_time",
            ".6f"
        ),
        (
            "Average execution time (s)",
            "avg_execution_time",
            ".6f"
        )
    ]

    for label, key, fmt in metrics:

        lines.append(
            f"| {label} | "
            f"{format(original[key], fmt)} | "
            f"{format(neural[key], fmt)} |"
        )

    lines.extend([
        "",
        "## Individual scenario results",
        "",
        "| Test | Destination | Planner | Attractions | "
        "Relevance | Coverage | Exclusions | Feasible | Usable |",
        "|---|---|---|---:|---:|---:|---:|---|---|"
    ])

    for row in results:

        lines.append(
            f"| {row['test_id']} | "
            f"{row['destination']} | "
            f"{row['planner']} | "
            f"{row['attractions_selected']} | "
            f"{row['category_relevance_percent']:.2f}% | "
            f"{row['interest_coverage_percent']:.2f}% | "
            f"{row['exclusion_violations']} | "
            f"{row['feasible']} | "
            f"{row['usable_itinerary']} |"
        )

    lines.extend([
        "",
        "## Failed scenarios",
        ""
    ])

    if failed_scenarios:

        for failure in failed_scenarios:
            lines.append(f"- {failure}")

    else:
        lines.append("None.")

    lines.extend([
        "",
        "## Evaluation methodology and limitations",
        "",
        "- Both planners use the same dataset, destinations, "
        "daily time limits and walking constraints.",
        "- The original CSP receives manually mapped categories.",
        "- The neuro-symbolic CSP receives natural language queries.",
        "- The original CSP does not support negative preferences.",
        "- Category relevance is based on dataset labels, "
        "not neural similarity scores.",
        "- Category relevance is a proxy for relevance, "
        "not a human judgment of recommendation quality.",
        "- Interest coverage measures expected categories "
        "represented in the final itinerary.",
        "- Exclusions are evaluated using manually defined terms "
        "against attraction names and categories.",
        "- Exclusion checks cannot detect properties "
        "missing from the dataset.",
        "- Feasibility measures routing and scheduling constraints "
        "separately from preference satisfaction.",
        "- An empty itinerary can satisfy scheduling constraints.",
        "- A usable itinerary is defined here as nonempty, "
        "feasible and free of detected exclusion violations.",
        "- Execution times exclude model initialization "
        "and embedding preparation.",
        "- Routing API and cache overhead affect execution times.",
        "- Failed scenarios are excluded from aggregate results.",
        "- Results describe these scenarios and do not establish "
        "general superiority of either planner.",
        "- Opening hours and real-world accessibility "
        "are not independently validated.",
        ""
    ])

    REPORT_PATH.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def initialize_evaluation():
    """Load the dataset and neural model once."""

    attractions = load_attractions()

    print(
        f"Dataset size: {len(attractions)} attractions"
    )

    print(
        f"Evaluation scenarios: {len(SCENARIOS)}"
    )

    print("\nLoading neural model...")

    start = time.perf_counter()

    model = SentenceTransformer(
        MODEL_NAME,
        local_files_only=True
    )

    model_seconds = (
        time.perf_counter() - start
    )

    print(
        f"Model loading time: "
        f"{model_seconds:.4f} seconds"
    )

    category_embeddings = generate_category_embeddings(
        model
    )

    return (
        attractions,
        model,
        category_embeddings,
        model_seconds
    )


def main():
    """Run the original versus neuro-symbolic comparison."""

    print(
        "===== MapOut: Neuro-symbolic Evaluation ====="
    )

    (
        attractions,
        model,
        category_embeddings,
        model_seconds
    ) = initialize_evaluation()

    destination_cache = {}

    results = []
    failed_scenarios = []

    for index, scenario in enumerate(SCENARIOS):

        try:

            scenario_results = run_comparison(
                attractions=attractions,
                scenario=scenario,
                model=model,
                category_embeddings=category_embeddings,
                destination_cache=destination_cache,
                neural_first=index % 2 == 1
            )

            results.extend(scenario_results)

        except (ValueError, RuntimeError) as error:

            failure = (
                f"{scenario['id']} "
                f"{scenario['destination']}: {error}"
            )

            failed_scenarios.append(failure)

            print(f"\nScenario failed: {failure}")

    if not results:

        print("\nNo completed comparison results.")
        return

    summary = summarize(results)

    print("\n" + "=" * 75)
    print("FINAL COMPARISON SUMMARY")
    print("=" * 75)

    print(
        f"Completed scenarios: "
        f"{len(results) // 2}/{len(SCENARIOS)}"
    )

    print(
        f"Failed scenarios: {len(failed_scenarios)}"
    )

    for planner, metrics in summary.items():

        print(f"\n{planner.upper()}")

        print_summary(metrics)

    save_csv(
        results,
        CSV_PATH
    )

    save_report(
        results,
        summary,
        len(attractions),
        model_seconds,
        failed_scenarios
    )

    print(f"\nCSV results saved to: {CSV_PATH}")
    print(f"Report saved to: {REPORT_PATH}")

    print("\n===== Evaluation Complete =====")


def summarize_thresholds(results):
    """Calculate aggregate metrics for each threshold."""

    summary = {}

    for threshold in THRESHOLDS:

        rows = [
            row for row in results
            if row["threshold"] == threshold
        ]

        if rows:
            summary[threshold] = summarize_rows(rows)

    return summary


def print_threshold_summary(summary):
    """Display the final threshold comparison table."""

    print("\n" + "=" * 115)
    print("FINAL RELEVANCE THRESHOLD COMPARISON")
    print("=" * 115)

    print(
        f"{'Threshold':<12}"
        f"{'Completed':<12}"
        f"{'Avg stops':<12}"
        f"{'Relevance':<13}"
        f"{'Coverage':<12}"
        f"{'Utilization':<14}"
        f"{'Empty':<8}"
        f"{'Feasible':<10}"
        f"{'Usable':<8}"
        f"{'Exclusions':<10}"
    )

    print("-" * 115)

    for threshold in THRESHOLDS:

        metrics = summary.get(threshold)

        if metrics is None:

            print(
                f"{threshold:<12.2f}"
                "No completed scenarios"
            )

            continue

        completed = (
            f"{metrics['scenarios']}/{len(SCENARIOS)}"
        )

        feasible = (
            f"{metrics['feasible_itineraries']}/"
            f"{metrics['scenarios']}"
        )

        usable = (
            f"{metrics['usable_itineraries']}/"
            f"{metrics['scenarios']}"
        )

        print(
            f"{threshold:<12.2f}"
            f"{completed:<12}"
            f"{metrics['avg_attractions']:<12.2f}"
            f"{metrics['avg_relevance']:<12.2f}%"
            f"{metrics['avg_coverage']:<11.2f}%"
            f"{metrics['avg_utilization']:<13.2f}%"
            f"{metrics['empty_itineraries']:<8}"
            f"{feasible:<10}"
            f"{usable:<8}"
            f"{metrics['exclusion_violations']:<10}"
        )

    print("=" * 115)


def save_threshold_report(
    results,
    summary,
    dataset_size,
    model_seconds,
    failed_runs
):
    """Generate a Markdown threshold evaluation report."""

    planned_runs = (
        len(THRESHOLDS) * len(SCENARIOS)
    )

    lines = [
        "# MapOut — Relevance Threshold Evaluation",
        "",
        "## Objective",
        "",
        "Evaluate how the relevance threshold affects "
        "recommendation quality, interest coverage, "
        "itinerary completeness and constraint satisfaction.",
        "",
        "## Experimental configuration",
        "",
        f"- Dataset: {dataset_size} attractions",
        f"- Neural model: {MODEL_NAME}",
        f"- Neural weight: {ALPHA}",
        f"- Category weight: {1 - ALPHA}",
        f"- Thresholds: {THRESHOLDS}",
        f"- Scenarios: {len(SCENARIOS)}",
        f"- Planned runs: {planned_runs}",
        f"- Completed runs: {len(results)}",
        f"- Failed runs: {len(failed_runs)}",
        f"- Model loading time: {model_seconds:.4f} seconds",
        "- Transport mode: Walking",
        "- Starting location: None",
        "",
        "## Aggregate results",
        "",
        "| Threshold | Completed | Avg attractions | "
        "Relevance | Coverage | Utilization | Empty | "
        "Feasible | Usable | Exclusions |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]

    for threshold in THRESHOLDS:

        metrics = summary.get(threshold)

        if metrics is None:

            lines.append(
                f"| {threshold:.2f} | 0 | — | — | — | "
                "— | — | — | — | — |"
            )

            continue

        lines.append(
            f"| {threshold:.2f} | "
            f"{metrics['scenarios']}/{len(SCENARIOS)} | "
            f"{metrics['avg_attractions']:.2f} | "
            f"{metrics['avg_relevance']:.2f}% | "
            f"{metrics['avg_coverage']:.2f}% | "
            f"{metrics['avg_utilization']:.2f}% | "
            f"{metrics['empty_itineraries']} | "
            f"{metrics['feasible_itineraries']} | "
            f"{metrics['usable_itineraries']} | "
            f"{metrics['exclusion_violations']} |"
        )

    lines.extend([
        "",
        "## Constraint and performance results",
        "",
        "| Threshold | Daily violations | Duplicates | "
        "Destination violations | Transfer violations | "
        "Unavailable transfers | Empty days | "
        "Recommendation time (s) | Execution time (s) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    ])

    for threshold, metrics in summary.items():

        lines.append(
            f"| {threshold:.2f} | "
            f"{metrics['daily_violations']} | "
            f"{metrics['duplicate_attractions']} | "
            f"{metrics['destination_violations']} | "
            f"{metrics['transfer_violations']} | "
            f"{metrics['unavailable_transfers']} | "
            f"{metrics['empty_days']} | "
            f"{metrics['avg_recommendation_time']:.6f} | "
            f"{metrics['avg_execution_time']:.6f} |"
        )

    lines.extend([
        "",
        "## Individual scenario results",
        "",
        "| Test | Destination | Threshold | Attractions | "
        "Relevance | Coverage | Utilization | Empty | Usable |",
        "|---|---|---:|---:|---:|---:|---:|---|---|"
    ])

    for row in results:

        lines.append(
            f"| {row['test_id']} | "
            f"{row['destination']} | "
            f"{row['threshold']:.2f} | "
            f"{row['attractions_selected']} | "
            f"{row['category_relevance_percent']:.2f}% | "
            f"{row['interest_coverage_percent']:.2f}% | "
            f"{row['time_utilization_percent']:.2f}% | "
            f"{row['empty_itinerary']} | "
            f"{row['usable_itinerary']} |"
        )

    lines.extend([
        "",
        "## Failed runs",
        ""
    ])

    if failed_runs:

        for failure in failed_runs:
            lines.append(f"- {failure}")

    else:
        lines.append("None.")

    lines.extend([
        "",
        "## Evaluation methodology and limitations",
        "",
        "- All configurations use the same dataset and scenarios.",
        "- The hybrid scoring weights remain unchanged.",
        "- The threshold is applied consistently in the "
        "recommendation pipeline and CSP planner.",
        "- Threshold changes affect interest balancing, "
        "candidate filtering and interest coverage scoring.",
        "- Empty itineraries receive zero relevance and coverage.",
        "- Empty itineraries may satisfy scheduling constraints "
        "but do not provide useful travel plans.",
        "- A usable itinerary is defined here as nonempty, "
        "feasible and free of detected exclusion violations.",
        "- Category relevance is a proxy based on dataset labels.",
        "- Higher category relevance does not necessarily mean "
        "better overall recommendation quality.",
        "- Failed runs are excluded from averages.",
        "- Routing API requests and caching affect execution time.",
        "- The dataset is limited and may not represent "
        "all available attractions.",
        "- The selected threshold should be validated "
        "on additional unseen scenarios.",
        "- Thresholds should be reevaluated when the expanded "
        "dataset is integrated.",
        ""
    ])

    THRESHOLD_REPORT_PATH.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def evaluate_thresholds():
    """Evaluate five relevance thresholds across all scenarios."""

    print(
        "===== MapOut: Relevance Threshold Evaluation ====="
    )

    (
        attractions,
        model,
        category_embeddings,
        model_seconds
    ) = initialize_evaluation()

    print(f"Thresholds: {THRESHOLDS}")

    print(
        f"Total planned runs: "
        f"{len(THRESHOLDS) * len(SCENARIOS)}"
    )

    destination_cache = {}

    results = []
    failed_runs = []

    experiment_start = time.perf_counter()

    for index, scenario in enumerate(SCENARIOS):

        try:

            (
                destination_attractions,
                attraction_embeddings
            ) = get_destination_embeddings(
                attractions,
                scenario["destination"],
                model,
                destination_cache
            )

        except (ValueError, RuntimeError) as error:

            for threshold in THRESHOLDS:

                failure = (
                    f"{scenario['id']} | "
                    f"Threshold {threshold:.2f}: {error}"
                )

                failed_runs.append(failure)

            print(
                f"Could not prepare scenario "
                f"{scenario['id']}: {error}"
            )

            continue

        print_scenario(
            scenario,
            destination_attractions
        )

        # Alternate threshold order to reduce systematic
        # first-run routing/cache advantages.

        threshold_order = (
            THRESHOLDS
            if index % 2 == 0
            else list(reversed(THRESHOLDS))
        )

        for threshold in threshold_order:

            print("\n" + "-" * 75)

            print(
                f"Testing {scenario['id']} | "
                f"Threshold: {threshold:.2f}"
            )

            try:

                result = run_neural(
                    destination_attractions=destination_attractions,
                    attraction_embeddings=attraction_embeddings,
                    category_embeddings=category_embeddings,
                    scenario=scenario,
                    model=model,
                    threshold=threshold
                )

                results.append(result)

                print_result(result)

            except (ValueError, RuntimeError) as error:

                failure = (
                    f"{scenario['id']} | "
                    f"{scenario['destination']} | "
                    f"Threshold {threshold:.2f}: {error}"
                )

                failed_runs.append(failure)

                print(f"Run failed: {failure}")

    experiment_seconds = (
        time.perf_counter() - experiment_start
    )

    if not results:

        print("\nNo completed threshold evaluation results.")

        for failure in failed_runs:
            print(failure)

        return

    summary = summarize_thresholds(results)

    print_threshold_summary(summary)

    print("\nDETAILED THRESHOLD SUMMARIES")

    for threshold, metrics in summary.items():

        print("\n" + "-" * 75)

        print(
            f"RELEVANCE THRESHOLD: {threshold:.2f}"
        )

        print_summary(metrics)

    print("\n" + "=" * 75)

    print(
        f"Completed runs: "
        f"{len(results)}/"
        f"{len(THRESHOLDS) * len(SCENARIOS)}"
    )

    print(
        f"Failed runs: {len(failed_runs)}"
    )

    print(
        f"Total experiment time: "
        f"{experiment_seconds:.2f} seconds"
    )

    save_csv(
        results,
        THRESHOLD_CSV_PATH
    )

    save_threshold_report(
        results=results,
        summary=summary,
        dataset_size=len(attractions),
        model_seconds=model_seconds,
        failed_runs=failed_runs
    )

    print(
        f"\nCSV results saved to: "
        f"{THRESHOLD_CSV_PATH}"
    )

    print(
        f"Report saved to: "
        f"{THRESHOLD_REPORT_PATH}"
    )

    print(
        "\n===== Threshold Evaluation Complete ====="
    )


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="MapOut planner evaluation"
    )

    parser.add_argument(
        "--thresholds",
        action="store_true",
        help="Run the relevance threshold experiment."
    )

    args = parser.parse_args()

    if args.thresholds:
        evaluate_thresholds()

    else:
        main()