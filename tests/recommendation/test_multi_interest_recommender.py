import time
from collections import Counter

from src.dataset.data_loader import load_attractions, DATA_PATH
from src.recommendation.preference_parser import parse_preferences
from src.recommendation.preference_filter import filter_attractions
from src.recommendation.interest_extractor import extract_interests

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings
)

from src.recommendation.multi_interest_recommender import (
    rank_multiple_interests
)


ALPHA = 0.2

TOP_K = 10


# Load dataset
attractions = load_attractions(DATA_PATH)

# Load neural model
model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True
)

# Load attraction embeddings
attraction_embeddings = load_or_generate_embeddings(
    attractions,
    model
)

# Generate category embeddings
category_embeddings = generate_category_embeddings(model)


TEST_QUERIES = [
    "I enjoy museums and traditional food",

    "I enjoy historical landmarks and beautiful natural landscapes",

    "I want to visit museums and try traditional local food",

    "I love hiking, swimming and outdoor adventures",

    "I am interested in art, museums and cultural heritage",

    "I want to explore villages and experience local traditions",

    "I enjoy nature but I don't like hiking",

    "I want to explore historical places but not churches or monasteries",

    "I would love to spend a day surrounded by mountains and fresh air",

    "I want to taste authentic local dishes",

    "I enjoy shopping, museums and traditional food",

    "I love nature and history but not churches or monasteries"
]


passed = 0

execution_times = []


for index, query in enumerate(TEST_QUERIES, start=1):

    start = time.perf_counter()

    # Interpret user preferences
    preferences = parse_preferences(query)

    # Extract individual positive interests
    interests = extract_interests(
        preferences["positive_preferences"]
    )

    # Apply negative preferences
    allowed, excluded = filter_attractions(
        attractions,
        preferences["negative_preferences"]
    )

    # Preserve attraction-embedding alignment
    allowed_ids = {
        attraction["id"]
        for attraction in allowed
    }

    allowed_indices = [
        i
        for i, attraction in enumerate(attractions)
        if attraction["id"] in allowed_ids
    ]

    allowed_embeddings = attraction_embeddings[
        allowed_indices
    ]

    # Generate balanced recommendations
    ranked = rank_multiple_interests(
        allowed,
        allowed_embeddings,
        category_embeddings,
        interests,
        model,
        alpha=ALPHA
    )

    elapsed = time.perf_counter() - start

    execution_times.append(elapsed)

    top_results = ranked[:TOP_K]

    # Count how often each interest contributes
    interest_distribution = Counter(
        attraction["_matched_interest"]
        for attraction in top_results
    )

    # Check for duplicate recommendations
    ranked_ids = [
        attraction["id"]
        for attraction in ranked
    ]

    no_duplicates = (
        len(ranked_ids) == len(set(ranked_ids))
    )

    # Check that excluded attractions do not appear
    excluded_ids = {
        attraction["id"]
        for attraction in excluded
    }

    exclusions_respected = (
        not set(ranked_ids).intersection(excluded_ids)
    )

    # Check that all interests receive representation
    eligible_interests = [
        interest
        for interest in interests
        if any(
            attraction["_interest_scores"][interest] >= 0.65
            for attraction in ranked
        )
    ]

    coverage_correct = all(
        interest in interest_distribution
        for interest in eligible_interests
    )

    # Check that every allowed attraction is ranked
    complete_ranking = (
        set(ranked_ids) == allowed_ids
    )

    # Check balanced ranking positions
    positions_correct = all(
        attraction["_balanced_rank"] == position
        for position, attraction in enumerate(
            ranked,
            start=1
        )
    )

    success = (
        no_duplicates
        and exclusions_respected
        and coverage_correct
        and complete_ranking
        and positions_correct
    )

    if success:
        passed += 1

    print("\n" + "=" * 85)

    print(
        f"Test {index}: "
        f"{'PASSED' if success else 'FAILED'}"
    )

    print("=" * 85)

    print(f"Original query: {query}")

    print(f"Extracted interests: {interests}")
    print(f"Eligible interests: {eligible_interests}")

    print(
        f"Negative preferences: "
        f"{preferences['negative_preferences']}"
    )

    print(f"Total attractions: {len(attractions)}")
    print(f"Allowed attractions: {len(allowed)}")
    print(f"Excluded attractions: {len(excluded)}")

    print(f"Execution time: {elapsed * 1000:.2f} ms")

    print("\nTop 10 balanced recommendations:")

    for attraction in top_results:

        print(
            f"{attraction['_balanced_rank']}. "
            f"{attraction['name']} | "
            f"Interest: {attraction['_matched_interest']} | "
            f"Hybrid: {attraction['_hybrid_score']:.4f}"
        )

    print("\nInterest distribution:")

    for interest in interests:

        count = interest_distribution.get(interest, 0)

        print(f" - {interest}: {count}")

    print("\nValidation checks:")

    print(f" - No duplicates: {no_duplicates}")

    print(
        f" - Exclusions respected: "
        f"{exclusions_respected}"
    )

    print(
        f" - All interests represented: "
        f"{coverage_correct}"
    )

    print(f" - Complete ranking: {complete_ranking}")

    print(f" - Correct positions: {positions_correct}")


average_time = (
    sum(execution_times) / len(execution_times)
)


print("\n" + "=" * 85)
print("FINAL TEST SUMMARY")
print("=" * 85)

print(f"Total tests: {len(TEST_QUERIES)}")
print(f"Passed: {passed}")
print(f"Failed: {len(TEST_QUERIES) - passed}")

print(
    f"Success rate: "
    f"{passed / len(TEST_QUERIES):.2%}"
)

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

assert passed == len(TEST_QUERIES), (
    "Multi-interest recommendation tests failed."
)