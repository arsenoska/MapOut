import csv
import time
import argparse

from pathlib import Path
from statistics import mean

from src.dataset.data_loader import load_attractions

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings
)

from src.recommendation.recommendation_pipeline import (
    recommend_attractions
)

from evaluation.recommendation.evaluate_hybrid_weights import (
    SCENARIOS,
    is_relevant
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "versions"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "evaluation"
    / "recommendation"
    / "week10"
)


DATASETS = {
    "V1 Original": "attractions_v1.csv",
    "V2 Basic": "attractions_v2_basic.csv",
    "V2 Enriched": "attractions_v2_enriched.csv"
}


ALPHA = 0.2
MIN_RELEVANCE = 0.65


def category_precision_at_k(
    recommendations,
    expected_categories,
    k
):
    relevant = sum(
        is_relevant(attraction, expected_categories)
        for attraction in recommendations[:k]
    )

    return relevant / k


def save_csv(path, rows):

    if not rows:
        return

    with open(
        path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)


def check_dataset_alignment(basic, enriched):

    basic_records = {
        str(record["id"]): record
        for record in basic
    }

    enriched_records = {
        str(record["id"]): record
        for record in enriched
    }

    if basic_records.keys() != enriched_records.keys():
        raise ValueError(
            "Basic and enriched datasets have different IDs."
        )

    for attraction_id, basic_record in basic_records.items():

        enriched_record = enriched_records[attraction_id]

        for field, value in basic_record.items():

            if enriched_record.get(field) != value:
                raise ValueError(
                    f"Dataset mismatch: ID {attraction_id}, "
                    f"field {field}"
                )

    print(
        "Dataset alignment verified: "
        "basic and enriched core fields are identical."
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--label",
        default="baseline",
        choices=["baseline", "improved"]
    )

    args = parser.parse_args()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    datasets = {
        name: load_attractions(DATA_DIR / filename)
        for name, filename in DATASETS.items()
    }

    check_dataset_alignment(
        datasets["V2 Basic"],
        datasets["V2 Enriched"]
    )

    print("\nLoading neural model...")

    model = SentenceTransformer(
        MODEL_NAME,
        local_files_only=True
    )

    category_embeddings = generate_category_embeddings(
        model
    )

    # Warm up the model before measuring execution time.
    model.encode(
        "Travel recommendations",
        normalize_embeddings=True
    )

    results = []
    recommendations_log = []
    summary = []

    for dataset_name, attractions in datasets.items():

        print("\n" + "=" * 80)
        print(dataset_name)
        print(f"Attractions: {len(attractions)}")
        print("=" * 80)

        attraction_embeddings = load_or_generate_embeddings(
            attractions,
            model
        )

        dataset_results = []

        for index, scenario in enumerate(
            SCENARIOS,
            start=1
        ):

            name, query, expected_categories = scenario

            start = time.perf_counter()

            result = recommend_attractions(
                attractions,
                attraction_embeddings,
                category_embeddings,
                query,
                model,
                alpha=ALPHA,
                min_relevance=MIN_RELEVANCE
            )

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            ranked = result["recommendations"]

            p5 = category_precision_at_k(
                ranked,
                expected_categories,
                5
            )

            p10 = category_precision_at_k(
                ranked,
                expected_categories,
                10
            )

            interests = result["interests"]
            eligible = result["eligible_interests"]

            coverage = (
                len(eligible) / len(interests)
                if interests else 0.0
            )

            row = {
                "dataset": dataset_name,
                "dataset_size": len(attractions),
                "scenario_id": f"R{index:02d}",
                "scenario": name,
                "query": query,
                "alpha": ALPHA,
                "threshold": MIN_RELEVANCE,
                "category_precision_at_5": round(p5, 4),
                "category_precision_at_10": round(p10, 4),
                "system_interest_coverage": round(coverage, 4),
                "recommendation_count": len(ranked),
                "status": result["recommendation_status"],
                "eligible_interests": " | ".join(eligible),
                "unsupported_interests": " | ".join(
                    result["unsupported_interests"]
                ),
                "execution_time_ms": round(elapsed_ms, 3)
            }

            results.append(row)
            dataset_results.append(row)

            for rank, attraction in enumerate(
                ranked[:10],
                start=1
            ):

                recommendations_log.append({
                    "dataset": dataset_name,
                    "scenario_id": f"R{index:02d}",
                    "scenario": name,
                    "query": query,
                    "rank": rank,
                    "attraction_id": attraction["id"],
                    "attraction_name": attraction["name"],
                    "city": attraction["city"],
                    "categories": attraction["categories"],
                    "primary_type": attraction.get(
                        "primary_type", ""
                    ),
                    "description": attraction.get(
                        "description", ""
                    ),
                    "best_interest": attraction.get(
                        "_best_interest", ""
                    ),
                    "relevance_score": round(
                        attraction["_best_interest_score"],
                        4
                    ),
                    "category_match": int(
                        is_relevant(
                            attraction,
                            expected_categories
                        )
                    ),
                    "manual_relevance": "",
                    "review_notes": ""
                })

            print(
                f"{name:<18} | "
                f"P@5: {p5:>6.0%} | "
                f"P@10: {p10:>6.0%} | "
                f"Results: {len(ranked):>4} | "
                f"Time: {elapsed_ms:.2f} ms"
            )

        summary.append({
            "dataset": dataset_name,
            "dataset_size": len(attractions),
            "scenarios": len(dataset_results),
            "avg_category_precision_at_5": round(
                mean(
                    r["category_precision_at_5"]
                    for r in dataset_results
                ),
                4
            ),
            "avg_category_precision_at_10": round(
                mean(
                    r["category_precision_at_10"]
                    for r in dataset_results
                ),
                4
            ),
            "avg_system_interest_coverage": round(
                mean(
                    r["system_interest_coverage"]
                    for r in dataset_results
                ),
                4
            ),
            "avg_recommendation_count": round(
                mean(
                    r["recommendation_count"]
                    for r in dataset_results
                ),
                2
            ),
            "avg_execution_time_ms": round(
                mean(
                    r["execution_time_ms"]
                    for r in dataset_results
                ),
                3
            ),
            "no_match_scenarios": sum(
                r["status"] == "no_matches"
                for r in dataset_results
            )
        })

    save_csv(
        OUTPUT_DIR / f"{args.label}_results.csv",
        results
    )

    save_csv(
        OUTPUT_DIR / f"{args.label}_recommendations.csv",
        recommendations_log
    )

    save_csv(
        OUTPUT_DIR / f"{args.label}_summary.csv",
        summary
    )

    print("\n" + "=" * 90)
    print("DATASET COMPARISON SUMMARY")
    print("=" * 90)

    print(
        f"{'Dataset':<18}"
        f"{'Size':>8}"
        f"{'P@5':>12}"
        f"{'P@10':>12}"
        f"{'Coverage':>12}"
        f"{'Time (ms)':>14}"
    )

    for row in summary:

        print(
            f"{row['dataset']:<18}"
            f"{row['dataset_size']:>8}"
            f"{row['avg_category_precision_at_5']:>12.2%}"
            f"{row['avg_category_precision_at_10']:>12.2%}"
            f"{row['avg_system_interest_coverage']:>12.2%}"
            f"{row['avg_execution_time_ms']:>14.2f}"
        )

    print(f"\nTotal evaluations: {len(results)}")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
