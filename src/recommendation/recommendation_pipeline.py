
import numpy as np

from src.recommendation.preference_parser import parse_preferences
from src.recommendation.preference_filter import filter_attractions
from src.recommendation.interest_extractor import extract_interests

from src.recommendation.multi_interest_recommender import (
    calculate_interest_rankings,
    build_balanced_ranking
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
    Generate personalised recommendations using neural
    ranking and symbolic preference rules.

    Interest rankings are calculated once and reused
    to avoid redundant AI processing.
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

    # Step 1: Interpret user preferences.
    preferences = parse_preferences(user_interests)

    positive_preferences = preferences["positive_preferences"]
    negative_preferences = preferences["negative_preferences"]

    # Step 2: Extract individual interests.
    interests = extract_interests(positive_preferences)

    # Step 3: Apply negative preference rules.
    allowed, excluded = filter_attractions(
        attractions,
        negative_preferences
    )

    # Step 4: Preserve attraction-embedding alignment.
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

    # Step 5: Calculate interest rankings only once.
    interest_rankings = {}

    if allowed and interests:

        interest_rankings = calculate_interest_rankings(
            allowed,
            allowed_embeddings,
            category_embeddings,
            interests,
            model,
            alpha=alpha
        )

    # Step 6: Identify sufficiently supported interests
    # directly from the previously calculated rankings.
    eligible_interests = [
        interest
        for interest in interests
        if any(
            attraction["_hybrid_score"] >= min_relevance
            for attraction in interest_rankings.get(
                interest, []
            )
        )
    ]

    unsupported_interests = [
        interest
        for interest in interests
        if interest not in eligible_interests
    ]

    # Step 7: Generate the final recommendations.
    ranked = []

    if interests and not eligible_interests:

        # No positive interests can be satisfied.
        recommendation_status = "no_matches"

    elif not allowed:

        recommendation_status = "no_matches"

    elif not interests:

        # Negative-only requests do not require
        # positive semantic relevance scores.
        recommendation_status = "negative_only"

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

    else:

        # Reuse existing scores and build the balanced
        # ranking using only supported interests.
        ranked = build_balanced_ranking(
            allowed,
            interest_rankings,
            eligible_interests,
            min_relevance=min_relevance
        )

        if unsupported_interests:

            recommendation_status = "partial_matches"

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

    # Step 9: Return recommendations and metadata.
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
