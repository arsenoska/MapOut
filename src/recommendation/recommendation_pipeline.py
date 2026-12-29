"""AI recommendation pipeline."""

import numpy as np

from src.recommendation.multi_interest_recommender import (
    calculate_interest_rankings
)
from src.recommendation.shared_pipeline import (
    run_recommendation_pipeline
)


def recommend_attractions(
    attractions,
    attraction_embeddings,
    category_embeddings,
    user_interests,
    model,
    alpha=0.4,
    min_relevance=0.65,
    *,
    match_filter=None
):
    """Generate recommendations using neural relevance scoring."""

    if len(attractions) != len(attraction_embeddings):
        raise ValueError(
            "Attractions and embeddings must have equal lengths."
        )

    def rank_allowed_attractions(allowed, interests):
        """Preserve embedding alignment and calculate AI scores."""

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

        rankings = calculate_interest_rankings(
            allowed,
            allowed_embeddings,
            category_embeddings,
            interests,
            model,
            alpha=alpha
        )

        if match_filter is None:
            return rankings

        # Filter each interest separately before coverage and balancing.
        return {
            interest: [row for row in ranking if match_filter(row, interest)]
            for interest, ranking in rankings.items()
        }

    return run_recommendation_pipeline(
        attractions,
        user_interests,
        rank_allowed_attractions,
        min_relevance=min_relevance
    )
