import time

from src.dataset.data_loader import load_attractions

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings,
    rank_attractions_hybrid
)


# Evaluation scenarios and expected categories
SCENARIOS = [
    (
        "History",
        "I enjoy historical buildings and medieval architecture",
        {"History"}
    ),
    (
        "Nature",
        "I love peaceful lakes, waterfalls and beautiful landscapes",
        {"Nature"}
    ),
    (
        "Adventure",
        "I enjoy hiking, mountain trails and outdoor adventures",
        {"Adventure"}
    ),
    (
        "Food",
        "I want to explore traditional Macedonian food and local restaurants",
        {"Food"}
    ),
    (
        "Art and Culture",
        "I am interested in art, museums and cultural heritage",
        {"Art", "Museum", "Culture"}
    ),
    (
        "Relaxation",
        "I want a relaxing holiday away from crowded cities",
        {"Relaxation"}
    ),
    (
        "Shopping",
        "I want to buy souvenirs and explore traditional markets",
        {"Shopping"}
    ),
    (
        "Beach",
        "I enjoy swimming and sunbathing",
        {"Beach"}
    ),
    (
        "Archaeology",
        "I want to discover ancient civilisations and archaeological ruins",
        {"Archaeology", "History"}
    ),
    (
        "Family",
        "I am travelling with children",
        {"Family"}
    ),
    (
        "Literature",
        "I enjoy poetry and literature",
        {"Literature"}
    ),
    (
        "Music",
        "I am interested in music and famous musicians",
        {"Music"}
    )
]


# Hybrid scoring configurations
ALPHAS = [1.0, 0.8, 0.6, 0.4, 0.2, 0.0]


def is_relevant(attraction, expected_categories):
    """Check whether an attraction matches expected interests."""

    categories = {
        category.strip()
        for category in attraction["categories"].split("|")
    }

    return bool(categories & expected_categories)


def precision_at_k(ranked, expected_categories, k):
    """Calculate Precision@K."""

    relevant_count = sum(
        is_relevant(attraction, expected_categories)
        for attraction in ranked[:k]
    )

    return relevant_count / k


def main():

    attractions = load_attractions()

    model = SentenceTransformer(
        MODEL_NAME,
        local_files_only=True
    )

    attraction_embeddings = load_or_generate_embeddings(
        attractions,
        model
    )

    category_embeddings = generate_category_embeddings(model)

    summary = []

    for alpha in ALPHAS:

        precision_5_scores = []
        precision_10_scores = []
        execution_times = []

        print("\n" + "=" * 75)
        print(
            f"Alpha: {alpha:.1f} | "
            f"Neural: {alpha:.0%} | "
            f"Category: {1-alpha:.0%}"
        )
        print("=" * 75)

        for name, query, expected_categories in SCENARIOS:

            start = time.perf_counter()

            ranked = rank_attractions_hybrid(
                attractions,
                attraction_embeddings,
                category_embeddings,
                query,
                model,
                alpha=alpha
            )

            elapsed = time.perf_counter() - start

            p5 = precision_at_k(
                ranked,
                expected_categories,
                5
            )

            p10 = precision_at_k(
                ranked,
                expected_categories,
                10
            )

            precision_5_scores.append(p5)
            precision_10_scores.append(p10)
            execution_times.append(elapsed)

            print(
                f"{name:<18} | "
                f"P@5: {p5:.0%} | "
                f"P@10: {p10:.0%} | "
                f"Top: {ranked[0]['name']}"
            )

        avg_p5 = sum(precision_5_scores) / len(SCENARIOS)
        avg_p10 = sum(precision_10_scores) / len(SCENARIOS)
        avg_time = sum(execution_times) / len(SCENARIOS)

        summary.append(
            (alpha, avg_p5, avg_p10, avg_time)
        )

    print("\n" + "=" * 75)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 75)

    print(
        f"{'Alpha':<10}"
        f"{'Neural':<12}"
        f"{'Category':<12}"
        f"{'Avg P@5':<12}"
        f"{'Avg P@10':<12}"
        f"{'Time (ms)':<12}"
    )

    for alpha, p5, p10, elapsed in summary:

        print(
            f"{alpha:<10.1f}"
            f"{alpha:<12.0%}"
            f"{1-alpha:<12.0%}"
            f"{p5:<12.2%}"
            f"{p10:<12.2%}"
            f"{elapsed * 1000:<12.2f}"
        )


if __name__ == "__main__":
    main()