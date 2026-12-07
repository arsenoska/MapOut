import time

import numpy as np

from src.dataset.data_loader import load_attractions, DATA_PATH

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings,
    matches_specific_interest
)

from src.recommendation.preference_filter import filter_attractions

from src.recommendation.recommendation_pipeline import recommend_attractions


ALPHA = 0.2
MIN_RELEVANCE = 0.65


# Load dataset
attractions = load_attractions(DATA_PATH)

# Load neural model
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
    {
        "query": "I enjoy nature but I don't like hiking",
        "expected_excluded": 4,
        "expected_status": "supported"
    },
    {
        "query": (
            "I want to explore historical places "
            "but not churches or monasteries"
        ),
        "expected_excluded": 16,
        "expected_status": "supported"
    },
    {
        "query": "I love history but I don't want museums",
        "expected_excluded": 12,
        "expected_status": "supported"
    },
    {
        "query": "I love nature but not hiking, climbing or skiing",
        "expected_excluded": 7,
        "expected_status": "supported"
    },
    {
        "query": "I enjoy museums and traditional food",
        "expected_excluded": 0,
        "expected_status": "supported"
    },
    {
        "query": "I want beautiful landscapes but no beaches",
        "expected_excluded": 6,
        "expected_status": "supported"
    },
    {
        "query": "I don't want museums",
        "expected_excluded": 12,
        "expected_status": "negative_only"
    },
    {
        "query": "I prefer peaceful places away from busy cities",
        "expected_excluded": 0,
        "expected_status": "supported"
    },

    # Completely unsupported interests
    {
        "query": "Aquariums and amusement parks",
        "destination": "Gostivar",
        "expected_excluded": 0,
        "expected_status": "no_matches",
        "expected_supported": [],
        "expected_unsupported": [
            "aquariums",
            "amusement parks"
        ]
    },

    # Partially supported interests
    {
        "query": "Nature and amusement parks",
        "destination": "Gostivar",
        "expected_excluded": 0,
        "expected_status": "partial_matches",
        "expected_supported": ["nature"],
        "expected_unsupported": ["amusement parks"]
    },

    # Specific attraction type with valid matches
    {
        "query": "I want to visit museums",
        "expected_excluded": 0,
        "expected_status": "supported",
        "expected_supported": ["museums"],
        "expected_unsupported": []
    },

    # Positive interest conflicts with an exclusion
    {
        "query": "I enjoy museums but no museums",
        "expected_excluded": 12,
        "expected_status": "no_matches",
        "expected_supported": [],
        "expected_unsupported": ["museums"]
    }
]


passed = 0
execution_times = []


for index, test_case in enumerate(TEST_CASES, start=1):

    query = test_case["query"]

    destination = test_case.get("destination")

    # Select destination-specific attractions when required
    if destination:

        selected_indices = [
            position
            for position, attraction in enumerate(attractions)
            if str(attraction.get("city", "")).strip().lower()
            == destination.lower()
        ]

        selected_attractions = [
            attractions[position]
            for position in selected_indices
        ]

        selected_embeddings = attraction_embeddings[
            np.array(selected_indices, dtype=int)
        ]

    else:

        selected_attractions = attractions
        selected_embeddings = attraction_embeddings

    start = time.perf_counter()

    result = recommend_attractions(
        selected_attractions,
        selected_embeddings,
        category_embeddings,
        query,
        model,
        alpha=ALPHA,
        min_relevance=MIN_RELEVANCE
    )

    elapsed = time.perf_counter() - start

    execution_times.append(elapsed)

    recommendations = result["recommendations"]
    excluded = result["excluded_attractions"]

    # Independently obtain the allowed attraction set
    allowed, expected_excluded = filter_attractions(
        selected_attractions,
        result["negative_preferences"]
    )

    all_ids = {
        attraction["id"]
        for attraction in selected_attractions
    }

    allowed_ids = {
        attraction["id"]
        for attraction in allowed
    }

    recommended_ids = {
        attraction["id"]
        for attraction in recommendations
    }

    excluded_ids = {
        attraction["id"]
        for attraction in excluded
    }

    expected_excluded_ids = {
        attraction["id"]
        for attraction in expected_excluded
    }

    # Check that excluded attractions are never recommended
    no_excluded_recommendations = (
        not recommended_ids.intersection(excluded_ids)
    )

    # Verify expected exclusion count and identities
    exclusion_count_correct = (
        result["excluded_count"]
        == test_case["expected_excluded"]
        == len(excluded)
    )

    excluded_ids_correct = (
        excluded_ids == expected_excluded_ids
    )

    # Verify the updated dataset partition
    partition_correct = (
        result["total_attractions"] == len(selected_attractions)
        and result["allowed_count"] == len(allowed)
        and result["allowed_count"] + result["excluded_count"]
        == len(selected_attractions)
        and allowed_ids.union(excluded_ids) == all_ids
        and not allowed_ids.intersection(excluded_ids)
    )

    # Recommendations must be a subset of allowed attractions
    recommendations_allowed = (
        recommended_ids.issubset(allowed_ids)
    )

    # Verify sequential ranking and unique recommendations
    ranking_correct = (
        all(
            attraction["_balanced_rank"] == position
            for position, attraction in enumerate(
                recommendations,
                start=1
            )
        )
        and len(recommended_ids) == len(recommendations)
    )

    # Verify the expected recommendation status
    status_correct = (
        result["recommendation_status"]
        == test_case["expected_status"]
    )

    supported_interests = {
        interest.lower()
        for interest in result["eligible_interests"]
    }

    unsupported_interests = {
        interest.lower()
        for interest in result["unsupported_interests"]
    }

    extracted_interests = {
        interest.lower()
        for interest in result["interests"]
    }

    # Every extracted interest must be classified
    interest_partition_correct = (
        supported_interests.union(unsupported_interests)
        == extracted_interests
        and not supported_interests.intersection(
            unsupported_interests
        )
    )

    expected_supported = test_case.get("expected_supported")

    supported_interests_correct = (
        expected_supported is None
        or supported_interests == {
            interest.lower()
            for interest in expected_supported
        }
    )

    expected_unsupported = test_case.get("expected_unsupported")

    unsupported_interests_correct = (
        expected_unsupported is None
        or unsupported_interests == {
            interest.lower()
            for interest in expected_unsupported
        }
    )

    # Verify relevance and specific attraction requirements
    if result["interests"]:

        relevance_correct = all(
            attraction["_best_interest_score"] >= MIN_RELEVANCE
            for attraction in recommendations
        )

        specific_matches_correct = all(
            matches_specific_interest(
                attraction,
                interest
            )
            for attraction in recommendations
            for interest, score in attraction["_interest_scores"].items()
            if score >= MIN_RELEVANCE
        )

        supported_scores_only = all(
            {
                interest.lower()
                for interest in attraction["_interest_scores"]
            }.issubset(supported_interests)
            for attraction in recommendations
        )

    else:

        # Negative-only requests retain all allowed attractions
        relevance_correct = (
            recommended_ids == allowed_ids
        )

        specific_matches_correct = True

        supported_scores_only = all(
            not attraction["_interest_scores"]
            for attraction in recommendations
        )

    # Verify that supported interests have eligible recommendations
    supported_coverage_correct = all(
        any(
            attraction["_interest_scores"].get(interest, 0)
            >= MIN_RELEVANCE
            for attraction in recommendations
        )
        for interest in result["eligible_interests"]
    )

    # Verify empty/non-empty behaviour
    if result["recommendation_status"] == "no_matches":

        recommendation_availability_correct = (
            len(recommendations) == 0
        )

    else:

        recommendation_availability_correct = (
            len(recommendations) > 0
        )

    checks = {
        "No excluded recommendations": no_excluded_recommendations,
        "Correct exclusion count": exclusion_count_correct,
        "Correct excluded identities": excluded_ids_correct,
        "Correct dataset partition": partition_correct,
        "Recommendations are allowed": recommendations_allowed,
        "Correct ranking and no duplicates": ranking_correct,
        "Correct recommendation status": status_correct,
        "Correct interest partition": interest_partition_correct,
        "Correct supported interests": supported_interests_correct,
        "Correct unsupported interests": unsupported_interests_correct,
        "Relevance threshold respected": relevance_correct,
        "Specific attraction requirements respected": specific_matches_correct,
        "Only supported interest scores retained": supported_scores_only,
        "Supported interest coverage": supported_coverage_correct,
        "Correct recommendation availability": recommendation_availability_correct
    }

    success = all(checks.values())

    if success:
        passed += 1

    print("\n" + "=" * 75)
    print(f"Test {index}: {'PASSED' if success else 'FAILED'}")
    print("=" * 75)

    print(f"Original query: {query}")
    print(f"Destination: {destination or 'All destinations'}")

    print(f"Positive query: {result['positive_query']}")

    print(
        f"Positive preferences: "
        f"{result['positive_preferences']}"
    )

    print(
        f"Negative preferences: "
        f"{result['negative_preferences']}"
    )

    print(f"Extracted interests: {result['interests']}")

    print(
        f"Supported interests: "
        f"{result['eligible_interests']}"
    )

    print(
        f"Unsupported interests: "
        f"{result['unsupported_interests']}"
    )

    print(
        f"Recommendation status: "
        f"{result['recommendation_status']}"
    )

    print(f"Total attractions: {result['total_attractions']}")
    print(f"Allowed attractions: {result['allowed_count']}")
    print(f"Excluded attractions: {result['excluded_count']}")
    print(f"Recommended attractions: {len(recommendations)}")

    print(f"Execution time: {elapsed * 1000:.2f} ms")

    if excluded:

        print("\nExcluded attractions:")

        for attraction in excluded:

            print(
                f" - {attraction['name']} | "
                f"Reason: {attraction['_exclusion_reason']}"
            )

    if recommendations:

        print("\nTop 10 recommendations:")

        for rank, attraction in enumerate(
            recommendations[:10],
            start=1
        ):

            print(
                f"{rank}. {attraction['name']} | "
                f"Interest: {attraction['_matched_interest']} | "
                f"Neural: {attraction['_neural_score']:.4f} | "
                f"Symbolic: {attraction['_symbolic_score']:.4f} | "
                f"Hybrid: {attraction['_hybrid_score']:.4f}"
            )

    else:

        print("\nNo matching attractions found.")

    print("\nValidation checks:")

    for check_name, check_result in checks.items():

        print(
            f" - {check_name}: "
            f"{'PASS' if check_result else 'FAIL'}"
        )


average_time = sum(execution_times) / len(execution_times)


print("\n" + "=" * 75)
print("FINAL TEST SUMMARY")
print("=" * 75)

print(f"Total tests: {len(TEST_CASES)}")
print(f"Passed: {passed}")
print(f"Failed: {len(TEST_CASES) - passed}")
print(f"Success rate: {passed / len(TEST_CASES):.2%}")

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
    "Recommendation pipeline tests failed."
)