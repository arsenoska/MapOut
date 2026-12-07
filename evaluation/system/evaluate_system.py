import csv
import hashlib
import time
from pathlib import Path

from sentence_transformers import SentenceTransformer

from src.dataset.data_loader import (
    load_attractions,
    get_active_dataset_path
)
from src.planning.csp_planner import generate_csp_itinerary
from src.recommendation.neural_recommender import (
    MODEL_NAME,
    CATEGORY_DESCRIPTIONS,
    generate_category_embeddings
)
from src.recommendation.recommendation_pipeline import (
    recommend_attractions
)
from evaluation.neuro_symbolic.compare_planners import (
    get_destination_embeddings,
    evaluate_result,
    get_selected_attractions,
    get_categories
)

OUTPUT = Path(__file__).resolve().parent / "week10"

ALPHA = 0.4
THRESHOLD = 0.65

SCENARIOS = [
    ("E01", "Bitola", 2, 5,
     "History and Museum",
     ["History", "Museum"]),

    ("E02", "Resen", 2, 4,
     "Nature and Culture",
     ["Nature", "Culture"]),

    ("E03", "Kruševo", 2, 5,
     "History and Adventure",
     ["History", "Adventure"]),

    ("E04", "Prilep", 3, 5,
     "Culture and Archaeology",
     ["Culture", "Archaeology"]),

    ("E05", "Strumica", 2, 6,
     "Nature and Relaxation",
     ["Nature", "Relaxation"]),

    ("E06", "Ohrid", 2, 5,
     "Historical landmarks but no religious buildings",
     ["History"]),

    ("E07", "Mavrovo", 2, 5,
     "Natural landscapes but no hiking or climbing",
     ["Nature"]),

    ("E08", "Bitola", 2, 5,
     "Museums and art galleries but no shopping",
     ["Museum", "Art"]),

    ("E09", "Skopje", 2, 5,
     "Peaceful gardens and cultural attractions",
     ["Relaxation", "Nature", "Culture"]),

    ("E10", "Tetovo", 2, 5,
     "Historical landmarks and traditional food",
     ["History", "Food"]),

    ("E11", "Štip", 1, 1,
     "History",
     ["History"]),

    ("E12", "Gradsko", 10, 5,
     "History and Culture",
     ["History", "Culture"]),

    ("E13", "Gostivar", 1, 4,
     "Aquariums",
     ["Family", "Entertainment", "Nature"]),

    ("E14", "Skopje", 1, 5,
     "Museums but no museums",
     ["Museum"]),

    ("E15", "Berovo", 1, 5,
     "No " + ", no ".join(CATEGORY_DESCRIPTIONS),
     [])
]

EXPECTED_EMPTY = {"E13", "E14", "E15"}


def save_csv(rows, filename):

    if not rows:
        return

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with open(
        OUTPUT / filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)


def main():

    OUTPUT.mkdir(parents=True, exist_ok=True)

    path = get_active_dataset_path()
    attractions = load_attractions(path)

    if len(attractions) != 1150:
        raise ValueError(
            "The expanded dataset is required."
        )

    fingerprint = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    model = SentenceTransformer(
        MODEL_NAME,
        local_files_only=True
    )

    category_embeddings = (
        generate_category_embeddings(model)
    )

    cache = {}
    results = []
    review_rows = []

    print("\n===== MAPOUT SYSTEM EVALUATION =====")
    print(f"Dataset: {len(attractions)} attractions")
    print(f"Scenarios: {len(SCENARIOS)}")
    print(f"Alpha: {ALPHA}")
    print(f"Threshold: {THRESHOLD}\n")

    for sid, city, days, hours, query, categories in SCENARIOS:

        group = (
            "Normal" if int(sid[1:]) <= 5
            else "Complex" if int(sid[1:]) <= 10
            else "Boundary and exceptional"
        )

        scenario = {
            "id": sid,
            "destination": city,
            "days": days,
            "hours": hours,
            "query": query,
            "categories": categories,
            "excluded_terms": {
                "E06": [
                    "church", "monastery",
                    "mosque", "cathedral"
                ],
                "E07": [
                    "hiking", "trekking", "climbing"
                ],
                "E08": [
                    "shopping", "shopping mall"
                ],
                "E14": ["museum"]
            }.get(sid, [])
        }

        try:

            records, embeddings = (
                get_destination_embeddings(
                    attractions,
                    city,
                    model,
                    cache
                )
            )

            start = time.perf_counter()

            recommendation = recommend_attractions(
                attractions=records,
                attraction_embeddings=embeddings,
                category_embeddings=category_embeddings,
                user_interests=query,
                model=model,
                alpha=ALPHA,
                min_relevance=THRESHOLD
            )

            recommendation_seconds = (
                time.perf_counter() - start
            )

            ranked = recommendation["recommendations"]

            start = time.perf_counter()

            itinerary = generate_csp_itinerary(
                attractions=ranked,
                destination=city,
                interests=recommendation["interests"],
                days=days,
                minutes_per_day=hours * 60,
                starting_point=None,
                use_neural=True,
                min_relevance=THRESHOLD
            )

            planning_seconds = (
                time.perf_counter() - start
            )

            metrics = evaluate_result(
                itinerary,
                scenario,
                "Final V3",
                planning_seconds,
                recommendation_seconds
            )

            selected = get_selected_attractions(
                itinerary
            )

            top_five = ranked[:5]

            expected_categories = {
                category.casefold()
                for category in categories
            }

            relevant = sum(
                bool(
                    {
                        category.casefold()
                        for category in get_categories(item)
                    } & expected_categories
                )
                for item in top_five
            )

            if sid in EXPECTED_EMPTY:

                passed = (
                    len(ranked) == 0
                    and len(selected) == 0
                )

            elif sid in {"E11", "E12"}:

                passed = bool(metrics["feasible"])

            else:

                passed = (
                    bool(metrics["feasible"])
                    and len(selected) > 0
                    and metrics["exclusion_violations"] == 0
                )

            metrics.update({
                "group": group,
                "dataset_fingerprint": fingerprint,
                "recommendation_count": len(ranked),
                "category_precision_at_5": (
                    relevant / 5 * 100
                    if categories and sid not in EXPECTED_EMPTY
                    else ""
                ),
                "expected_empty": sid in EXPECTED_EMPTY,
                "automatic_checks_passed": passed,
                "execution_status": "Completed"
            })

            results.append(metrics)

            selected_ids = {
                str(item["id"]) for item in selected
            }

            review_items = {}

            for rank, item in enumerate(top_five, 1):

                review_items[str(item["id"])] = (
                    item, rank
                )

            for item in selected:

                review_items.setdefault(
                    str(item["id"]),
                    (item, "")
                )

            for item, rank in review_items.values():

                review_rows.append({
                    "scenario": sid,
                    "destination": city,
                    "query": query,
                    "rank": rank,
                    "selected_in_itinerary": (
                        str(item["id"]) in selected_ids
                    ),
                    "attraction_id": item["id"],
                    "name": item["name"],
                    "categories": item["categories"],
                    "primary_type": item.get(
                        "primary_type", ""
                    ),
                    "description": item.get(
                        "description", ""
                    ),
                    "manual_relevance": "",
                    "manual_exclusion_violation": "",
                    "review_notes": ""
                })

            print(
                f"{sid} | {city:12} | "
                f"Recommendations: {len(ranked):3} | "
                f"Stops: {len(selected):2} | "
                f"{'PASS' if passed else 'REVIEW'}"
            )

        except Exception as error:

            results.append({
                "scenario_id": sid,
                "destination": city,
                "group": group,
                "execution_status": "Error",
                "automatic_checks_passed": False,
                "error": str(error)
            })

            print(f"{sid} | ERROR: {error}")

    completed = [
        row for row in results
        if row["execution_status"] == "Completed"
    ]

    passed_count = sum(
        bool(row["automatic_checks_passed"])
        for row in completed
    )

    summary = {
        "total_scenarios": len(SCENARIOS),
        "completed_scenarios": len(completed),
        "execution_errors": (
            len(SCENARIOS) - len(completed)
        ),
        "automatic_checks_passed": passed_count,
        "automatic_checks_not_passed": (
            len(SCENARIOS) - passed_count
        ),
        "manual_review_pending": len(review_rows)
    }

    save_csv(results, "system_results.csv")
    save_csv([summary], "system_summary.csv")
    save_csv(review_rows, "manual_review.csv")

    print("\n===== FINAL SUMMARY =====")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nResults saved successfully.")


if __name__ == "__main__":
    main()