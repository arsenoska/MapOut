import numpy as np

from src.recommendation.preference_parser import parse_preferences
from src.recommendation.preference_filter import filter_attractions
from src.recommendation.interest_extractor import extract_interests

from src.recommendation.multi_interest_recommender import (
    rank_multiple_interests
)


def recommend_attractions(
    attractions,
    attraction_embeddings,
    category_embeddings,
    user_interests,
    model,
    alpha=0.4,
    min_relevance=0.65
):
    """
    Generate personalised recommendations using
    neural ranking and symbolic preference rules.
    """

    if len(attractions) != len(attraction_embeddings):
        raise ValueError(
            "Attractions and embeddings must have equal lengths."
        )

    if not 0 < min_relevance <= 1:
        raise ValueError(
            "Minimum relevance must be greater than 0 "
            "and no greater than 1."
        )

    # Step 1: Interpret user preferences
    preferences = parse_preferences(user_interests)

    positive_preferences = preferences["positive_preferences"]
    negative_preferences = preferences["negative_preferences"]

    # Step 2: Extract individual interests
    interests = extract_interests(positive_preferences)

    # Step 3: Apply negative preference rules
    allowed, excluded = filter_attractions(
        attractions,
        negative_preferences
    )

    # Step 4: Preserve attraction-embedding alignment
    allowed_ids = {
        attraction["id"] for attraction in allowed
    }

    allowed_indices = [
        index
        for index, attraction in enumerate(attractions)
        if attraction["id"] in allowed_ids
    ]

    allowed_embeddings = attraction_embeddings[
        np.array(allowed_indices, dtype=int)
    ]

    # Step 5: Generate balanced recommendations
    if not allowed:

        ranked = []

    elif interests:

        ranked = rank_multiple_interests(
            allowed,
            allowed_embeddings,
            category_embeddings,
            interests,
            model,
            alpha=alpha,
            min_relevance=min_relevance
        )

    else:

        # Negative-only requests do not require
        # positive semantic relevance scores.
        ranked = []

        for index, attraction in enumerate(allowed, start=1):

            item = attraction.copy()

            item["_neural_score"] = 0.0
            item["_symbolic_score"] = 0.0
            item["_hybrid_score"] = 0.0

            item["_matched_interest"] = None
            item["_interest_scores"] = {}
            item["_best_interest"] = None
            item["_best_interest_score"] = 0.0
            item["_average_interest_score"] = 0.0
            item["_balanced_rank"] = index
            item["_meets_relevance_threshold"] = False

            ranked.append(item)

    # Step 6: Identify sufficiently supported interests
    eligible_interests = [
        interest
        for interest in interests
        if any(
            attraction["_interest_scores"].get(interest, 0)
            >= min_relevance
            for attraction in ranked
        )
    ]

    unsupported_interests = [
        interest
        for interest in interests
        if interest not in eligible_interests
    ]

    # Step 7: Handle unsupported interests
    if interests and not eligible_interests:

        # No positive interests can be satisfied.
        # Do not generate an unrelated itinerary.
        ranked = []

        recommendation_status = "no_matches"

    elif unsupported_interests:

        # Some interests are supported.
        # Rebuild rankings using only supported interests.
        ranked = rank_multiple_interests(
            allowed,
            allowed_embeddings,
            category_embeddings,
            eligible_interests,
            model,
            alpha=alpha,
            min_relevance=min_relevance
        )

        recommendation_status = "partial_matches"

    elif not allowed:

        recommendation_status = "no_matches"

    elif not interests:

        recommendation_status = "negative_only"

    else:

        recommendation_status = "supported"

    # Step 8: Remove insufficiently relevant recommendations.
    # Negative-only requests retain all allowed attractions.
    if interests:

        ranked = [
            attraction
            for attraction in ranked
            if attraction["_best_interest_score"] >= min_relevance
        ]

        # Restore sequential ranking after filtering.
        for index, attraction in enumerate(ranked, start=1):

            attraction["_balanced_rank"] = index

    # Step 9: Return recommendations and metadata
    return {
        "original_query": user_interests,
        "positive_query": ". ".join(positive_preferences),
        "positive_preferences": positive_preferences,
        "negative_preferences": negative_preferences,
        "interests": interests,
        "eligible_interests": eligible_interests,
        "unsupported_interests": unsupported_interests,
        "recommendation_status": recommendation_status,
        "total_attractions": len(attractions),
        "allowed_count": len(allowed),
        "excluded_count": len(excluded),
        "excluded_attractions": excluded,
        "recommendations": ranked
    }