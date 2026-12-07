import time
from statistics import mean

from evaluation.recommendation.evaluate_dataset_versions import (
    DATA_DIR,
    OUTPUT_DIR,
    category_precision_at_k,
    check_dataset_alignment,
    save_csv
)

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


SCENARIOS = [
    (
        "V01", "Historical attractions",
        "I want to visit medieval fortresses and castles",
        {"History"}
    ),
    (
        "V02", "Relaxation",
        "I enjoy quiet parks and relaxing gardens",
        {"Relaxation", "Nature"}
    ),
    (
        "V03", "Literature",
        "I want to visit libraries and literary museums",
        {"Literature", "Museum"}
    ),
    (
        "V04", "Traditional shopping",
        "I enjoy traditional markets and local handicrafts",
        {"Shopping"}
    ),
    (
        "V05", "Nature and history",
        "I want to explore nature and historical landmarks",
        {"Nature", "History"}
    ),
    (
        "V06", "Museums with exclusions",
        "I enjoy museums but no churches or monasteries",
        {"Museum"}
    ),
    (
        "V07", "Outdoor activities with exclusions",
        "I want outdoor activities but no hiking",
        {"Adventure", "Nature"}
    ),
    (
        "V08", "Family activities",
        "I am travelling with children and want amusement parks",
        {"Family", "Entertainment"}
    ),
    (
        "V09", "Food and culture",
        "I enjoy traditional food and cultural heritage",
        {"Food", "Culture"}
    ),
    (
        "V10", "Aquariums",
        "I want to visit aquariums",
        {"Family", "Entertainment", "Nature"}
    )
]


CONFIGURATIONS = {
    "Previous": 0.2,
    "Proposed": 0.4
}

THRESHOLD = 0.65

DATASETS = {
    "V2 Basic": "attractions_v2_basic.csv",
    "V2 Enriched": "attractions_v2_enriched.csv"
}


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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

    category_embeddings = generate_category_embeddings(model)

    model.encode(
        "Travel recommendations",
        normalize_embeddings=True
    )

    results = []
    recommendations_log = []
    summary = []

    for dataset_name, attractions in datasets.items():

        attraction_embeddings = load_or_generate_embeddings(
            attractions,
            model
        )

        for configuration, alpha in CONFIGURATIONS.items():

            print("\n" + "=" * 90)
            print(
                f"{dataset_name} | {configuration} | "
                f"Alpha: {alpha} | Threshold: {THRESHOLD}"
            )
            print("=" * 90)

            configuration_results = []

            for scenario_id, name, query, categories in SCENARIOS:

                start = time.perf_counter()

                result = recommend_attractions(
                    attractions,
                    attraction_embeddings,
                    category_embeddings,
                    query,
                    model,
                    alpha=alpha,
                    min_relevance=THRESHOLD
                )

                elapsed_ms = (
                    time.perf_counter() - start
                ) * 1000

                ranked = result["recommendations"]

                p5 = category_precision_at_k(
                    ranked, categories, 5
                )

                p10 = category_precision_at_k(
                    ranked, categories, 10
                )

                interests = result["interests"]
                eligible = result["eligible_interests"]

                coverage = (
                    len(eligible) / len(interests)
                    if interests else 0.0
                )

                excluded_ids = {
                    item["id"]
                    for item in result["excluded_attractions"]
                }

                filter_violations = sum(
                    item["id"] in excluded_ids
                    for item in ranked
                )

                row = {
                    "dataset": dataset_name,
                    "configuration": configuration,
                    "alpha": alpha,
                    "threshold": THRESHOLD,
                    "scenario_id": scenario_id,
                    "scenario": name,
                    "query": query,
                    "category_precision_at_5": round(p5, 4),
                    "category_precision_at_10": round(p10, 4),
                    "system_interest_coverage": round(
                        coverage, 4
                    ),
                    "recommendation_count": len(ranked),
                    "excluded_count": result["excluded_count"],
                    "filter_violations": filter_violations,
                    "status": result["recommendation_status"],
                    "eligible_interests": " | ".join(eligible),
                    "unsupported_interests": " | ".join(
                        result["unsupported_interests"]
                    ),
                    "execution_time_ms": round(elapsed_ms, 3)
                }

                results.append(row)
                configuration_results.append(row)

                print(
                    f"{scenario_id} | {name:<32} | "
                    f"P@5: {p5:>6.0%} | "
                    f"Results: {len(ranked):>4} | "
                    f"Excluded: {result['excluded_count']:>4} | "
                    f"Status: {result['recommendation_status']}"
                )

                for rank, attraction in enumerate(
                    ranked[:5], start=1
                ):

                    recommendations_log.append({
                        "dataset": dataset_name,
                        "configuration": configuration,
                        "scenario_id": scenario_id,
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
                        "relevance_score": round(
                            attraction["_best_interest_score"], 4
                        ),
                        "manual_relevance": "",
                        "manual_exclusion_violation": "",
                        "review_notes": ""
                    })

            summary.append({
                "dataset": dataset_name,
                "configuration": configuration,
                "alpha": alpha,
                "threshold": THRESHOLD,
                "avg_category_precision_at_5": round(
                    mean(
                        r["category_precision_at_5"]
                        for r in configuration_results
                    ), 4
                ),
                "avg_category_precision_at_10": round(
                    mean(
                        r["category_precision_at_10"]
                        for r in configuration_results
                    ), 4
                ),
                "avg_system_interest_coverage": round(
                    mean(
                        r["system_interest_coverage"]
                        for r in configuration_results
                    ), 4
                ),
                "avg_recommendation_count": round(
                    mean(
                        r["recommendation_count"]
                        for r in configuration_results
                    ), 2
                ),
                "total_filter_violations": sum(
                    r["filter_violations"]
                    for r in configuration_results
                ),
                "no_match_scenarios": sum(
                    r["status"] == "no_matches"
                    for r in configuration_results
                ),
                "avg_execution_time_ms": round(
                    mean(
                        r["execution_time_ms"]
                        for r in configuration_results
                    ), 3
                )
            })

    save_csv(
        OUTPUT_DIR / "verification_results.csv",
        results
    )

    save_csv(
        OUTPUT_DIR / "verification_recommendations.csv",
        recommendations_log
    )

    save_csv(
        OUTPUT_DIR / "verification_summary.csv",
        summary
    )

    print("\n" + "=" * 100)
    print("RECOMMENDATION VERIFICATION SUMMARY")
    print("=" * 100)

    print(
        f"{'Dataset':<15}"
        f"{'Config':<12}"
        f"{'P@5':>10}"
        f"{'P@10':>10}"
        f"{'Coverage':>12}"
        f"{'Violations':>12}"
        f"{'No matches':>12}"
    )

    for row in summary:

        print(
            f"{row['dataset']:<15}"
            f"{row['configuration']:<12}"
            f"{row['avg_category_precision_at_5']:>10.2%}"
            f"{row['avg_category_precision_at_10']:>10.2%}"
            f"{row['avg_system_interest_coverage']:>12.2%}"
            f"{row['total_filter_violations']:>12}"
            f"{row['no_match_scenarios']:>12}"
        )

    print(f"\nTotal evaluations: {len(results)}")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
