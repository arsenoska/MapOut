from src.recommendation.neural_recommender import rank_attractions_hybrid
from src.recommendation.balanced_ranking import build_balanced_ranking


def calculate_interest_rankings(
    attractions,
    attraction_embeddings,
    category_embeddings,
    interests,
    model,
    alpha=0.4
):
    """
    Calculate attraction rankings once for each unique interest.
    """

    if len(attractions) != len(attraction_embeddings):
        raise ValueError(
            "Attractions and embeddings must have equal lengths."
        )

    if not attractions or not interests:
        return {}

    interests = list(dict.fromkeys(interests))

    interest_rankings = {}

    for interest in interests:

        interest_rankings[interest] = rank_attractions_hybrid(
            attractions,
            attraction_embeddings,
            category_embeddings,
            interest,
            model,
            alpha=alpha
        )

    return interest_rankings


def rank_multiple_interests(
    attractions,
    attraction_embeddings,
    category_embeddings,
    interests,
    model,
    alpha=0.4,
    min_relevance=0.65
):
    """
    Generate balanced recommendations.

    This function preserves compatibility with existing
    planners, tests and evaluation scripts.
    """

    if len(attractions) != len(attraction_embeddings):
        raise ValueError(
            "Attractions and embeddings must have equal lengths."
        )

    if not 0 <= min_relevance <= 1:
        raise ValueError(
            "Minimum relevance must be between 0 and 1."
        )

    if not attractions or not interests:
        return []

    interest_rankings = calculate_interest_rankings(
        attractions,
        attraction_embeddings,
        category_embeddings,
        interests,
        model,
        alpha=alpha
    )

    return build_balanced_ranking(
        attractions,
        interest_rankings,
        interests,
        min_relevance=min_relevance
    )
