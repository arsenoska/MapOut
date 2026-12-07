import time

from src.dataset.data_loader import load_attractions, DATA_PATH

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings,
    rank_attractions_hybrid,
    matches_specific_interest
)


ALPHA = 0.2
MIN_RELEVANCE = 0.65
EPSILON = 1e-7


# Load attractions
attractions = load_attractions(DATA_PATH)

# Load the pretrained model
model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True
)

# Load cached attraction embeddings
attraction_embeddings = load_or_generate_embeddings(
    attractions,
    model
)

# Generate category embeddings
category_embeddings = generate_category_embeddings(model)


TEST_CASES = [
    # General interests
    {
        "query": "historical landmarks"
    },
    {
        "query": "beautiful natural landscapes"
    },
    {
        "query": "traditional local food"
    },
    {
        "query": "hiking"
    },
    {
        "query": "swimming"
    },
    {
        "query": "outdoor adventures"
    },

    # Indirect expressions of interests
    {
        "query": "learn how people lived hundreds of years ago"
    },
    {
        "query": "spend a day surrounded by mountains"
    },
    {
        "query": "taste authentic local dishes"
    },

    # General tourist preferences
    {
        "query": "peaceful places"
    },
    {
        "query": "fun activities for children"
    },
    {
        "query": "romantic places with beautiful views"
    },
    {
        "query": "authentic Macedonian traditions"
    },
    {
        "query": "village life"
    },

    # Specific attraction requirements
    {
        "query": "museums",
        "expected_specific_match": True
    },
    {
        "query": "restaurants",
        "expected_specific_match": True
    },
    {
        "query": "churches",
        "expected_specific_match": True
    },
    {
        "query": "monasteries",
        "expected_specific_match": True
    },
    {
        "query": "beaches",
        "expected_specific_match": True
    },
    {
        "query": "waterfalls",
        "expected_specific_match": True
    },

    # Unsupported specific attraction requirements
    {
        "query": "aquariums",
        "expected_specific_match": False
    },
    {
        "query": "amusement parks",
        "expected_specific_match": False
    }
]


passed = 0
execution_times = []

all_ids = {
    attraction["id"]
    for attraction in attractions
}


for index, test_case in enumerate(TEST_CASES, start=1):

    query = test_case["query"]

    start = time.perf_counter()

    ranked = rank_attractions_hybrid(
        attractions,
        attraction_embeddings,
        category_embeddings,
        query,
        model,
        alpha=ALPHA
    )

    elapsed = time.perf_counter() - start

    execution_times.append(elapsed)

    ranked_ids = {
        attraction["id"]
        for attraction in ranked
    }

    # Verify that the raw ranking retains every attraction
    complete_ranking = (
        ranked_ids == all_ids
        and len(ranked) == len(attractions)
    )

    # Verify unique attraction IDs
    no_duplicates = (
        len(ranked_ids) == len(ranked)
    )

    # Verify descending hybrid scores
    correct_order = all(
        ranked[position]["_hybrid_score"]
        >= ranked[position + 1]["_hybrid_score"]
        for position in range(len(ranked) - 1)
    )

    # Verify normalized score ranges
    valid_score_ranges = all(
        -EPSILON <= attraction[score_name] <= 1 + EPSILON
        for attraction in ranked
        for score_name in (
            "_neural_score",
            "_symbolic_score",
            "_hybrid_score"
        )
    )

    # Verify the hybrid scoring formula
    correct_hybrid_formula = all(
        abs(
            attraction["_hybrid_score"]
            - (
                ALPHA * attraction["_neural_score"]
                + (1 - ALPHA) * attraction["_symbolic_score"]
                if attraction["_specific_interest_match"]
                else 0.0
            )
        ) <= EPSILON
        for attraction in ranked
    )

    # Verify that unsupported specific matches receive zero
    specific_rules_respected = all(
        attraction["_hybrid_score"] == 0.0
        for attraction in ranked
        if not matches_specific_interest(
            attraction,
            query
        )
    )

    # Verify that stored matching metadata is correct
    specific_metadata_correct = all(
        attraction["_specific_interest_match"]
        == matches_specific_interest(
            attraction,
            query
        )
        for attraction in ranked
    )

    # Identify attractions with sufficient relevance
    relevant = [
        attraction
        for attraction in ranked
        if attraction["_hybrid_score"] >= MIN_RELEVANCE
    ]

    expected_specific_match = test_case.get(
        "expected_specific_match"
    )

    if expected_specific_match is True:

        expected_match_correct = (
            len(relevant) > 0
            and all(
                attraction["_specific_interest_match"]
                for attraction in relevant
            )
        )

    elif expected_specific_match is False:

        expected_match_correct = (
            len(relevant) == 0
            and all(
                attraction["_hybrid_score"] == 0.0
                for attraction in ranked
            )
        )

    else:

        # General interests are exploratory quality tests.
        # Their relevance is not treated as ground truth.
        expected_match_correct = True

    checks = {
        "Complete ranking": complete_ranking,
        "No duplicate attractions": no_duplicates,
        "Correct descending order": correct_order,
        "Valid score ranges": valid_score_ranges,
        "Correct hybrid scoring formula": correct_hybrid_formula,
        "Specific interest rules respected": specific_rules_respected,
        "Correct specific matching metadata": specific_metadata_correct,
        "Expected specific matches": expected_match_correct
    }

    success = all(checks.values())

    if success:
        passed += 1

    print("\n" + "=" * 75)
    print(f"Test {index}: {'PASSED' if success else 'FAILED'}")
    print("=" * 75)

    print(f"User interest: {query}")

    print(
        f"Weights: {ALPHA:.0%} Neural | "
        f"{1 - ALPHA:.0%} Category"
    )

    print(f"Minimum relevance: {MIN_RELEVANCE:.2f}")
    print(f"Total ranked attractions: {len(ranked)}")
    print(f"Relevant attractions: {len(relevant)}")

    print(
        f"Execution time: "
        f"{elapsed * 1000:.2f} ms"
    )

    if relevant:

        print("\nTop 10 relevant attractions:")

        for position, attraction in enumerate(
            relevant[:10],
            start=1
        ):

            print(
                f"{position}. {attraction['name']} | "
                f"Neural: {attraction['_neural_score']:.4f} | "
                f"Symbolic: {attraction['_symbolic_score']:.4f} | "
                f"Hybrid: {attraction['_hybrid_score']:.4f}"
            )

    else:

        print("\nNo sufficiently relevant attractions found.")

    print("\nValidation checks:")

    for check_name, check_result in checks.items():

        print(
            f" - {check_name}: "
            f"{'PASS' if check_result else 'FAIL'}"
        )


# Final performance summary
average_time = sum(execution_times) / len(execution_times)

print("\n" + "=" * 75)
print("FINAL PERFORMANCE SUMMARY")
print("=" * 75)

print(f"Total attractions: {len(attractions)}")
print(f"Total tests: {len(TEST_CASES)}")
print(f"Passed: {passed}")
print(f"Failed: {len(TEST_CASES) - passed}")
print(f"Success rate: {passed / len(TEST_CASES):.2%}")

print(f"Neural weight: {ALPHA:.0%}")
print(f"Category weight: {1 - ALPHA:.0%}")
print(f"Minimum relevance: {MIN_RELEVANCE:.2f}")

print(
    f"Average execution time: "
    f"{average_time * 1000:.2f} ms"
)

print(
    f"Minimum execution time: "
    f"{min(execution_times) * 1000:.2f} ms"
)

print(
    f"Maximum execution time: "
    f"{max(execution_times) * 1000:.2f} ms"
)

assert passed == len(TEST_CASES), (
    "Hybrid recommender tests failed."
)