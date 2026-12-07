import time
from statistics import mean

from evaluation.recommendation.evaluate_dataset_versions import (
    DATA_DIR,
    OUTPUT_DIR,
    SCENARIOS,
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


ALPHAS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
THRESHOLDS = [0.60, 0.65, 0.70, 0.75, 0.80]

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
    summary = []

    for dataset_name, attractions in datasets.items():

        print("\n" + "=" * 90)
        print(f"{dataset_name} - {len(attractions)} attractions")
        print("=" * 90)

        attraction_embeddings = load_or_generate_embeddings(
            attractions,
            model
        )

        for alpha in ALPHAS:

            for threshold in THRESHOLDS:

                configuration_results = []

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
                        alpha=alpha,
                        min_relevance=threshold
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
                        "scenario_id": f"R{index:02d}",
                        "scenario": name,
                        "query": query,
                        "alpha": alpha,
                        "threshold": threshold,
                        "category_precision_at_5": round(p5, 4),
                        "category_precision_at_10": round(p10, 4),
                        "system_interest_coverage": round(
                            coverage, 4
                        ),
                        "recommendation_count": len(ranked),
                        "recommendation_ratio": round(
                            len(ranked) / len(attractions), 4
                        ),
                        "status": result["recommendation_status"],
                        "execution_time_ms": round(elapsed_ms, 3)
                    }

                    results.append(row)
                    configuration_results.append(row)

                config = {
                    "dataset": dataset_name,
                    "alpha": alpha,
                    "threshold": threshold,
                    "avg_precision_at_5": round(
                        mean(
                            r["category_precision_at_5"]
                            for r in configuration_results
                        ), 4
                    ),
                    "avg_precision_at_10": round(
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
                    "avg_recommendation_ratio": round(
                        mean(
                            r["recommendation_ratio"]
                            for r in configuration_results
                        ), 4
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
                }

                summary.append(config)

                print(
                    f"Alpha: {alpha:.1f} | "
                    f"Threshold: {threshold:.2f} | "
                    f"P@5: {config['avg_precision_at_5']:.2%} | "
                    f"P@10: {config['avg_precision_at_10']:.2%} | "
                    f"Coverage: "
                    f"{config['avg_system_interest_coverage']:.2%} | "
                    f"Results: "
                    f"{config['avg_recommendation_count']:.1f} | "
                    f"No matches: {config['no_match_scenarios']}"
                )

    save_csv(
        OUTPUT_DIR / "parameter_results.csv",
        results
    )

    save_csv(
        OUTPUT_DIR / "parameter_summary.csv",
        summary
    )

    for dataset_name in DATASETS:

        configurations = [
            row for row in summary
            if row["dataset"] == dataset_name
        ]

        configurations.sort(
            key=lambda row: (
                row["avg_precision_at_5"],
                row["avg_precision_at_10"],
                row["avg_system_interest_coverage"]
            ),
            reverse=True
        )

        print("\n" + "=" * 90)
        print(f"TOP 5 CONFIGURATIONS - {dataset_name}")
        print("=" * 90)

        for index, row in enumerate(
            configurations[:5],
            start=1
        ):

            print(
                f"{index}. "
                f"Alpha: {row['alpha']:.1f} | "
                f"Threshold: {row['threshold']:.2f} | "
                f"P@5: {row['avg_precision_at_5']:.2%} | "
                f"P@10: {row['avg_precision_at_10']:.2%} | "
                f"Coverage: "
                f"{row['avg_system_interest_coverage']:.2%} | "
                f"Results: {row['avg_recommendation_count']:.1f} | "
                f"No matches: {row['no_match_scenarios']}"
            )

    print(f"\nTotal evaluations: {len(results)}")
    print(f"Total configurations: {len(summary)}")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
