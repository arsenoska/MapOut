from src.recommendation.neural_recommender import rank_attractions_hybrid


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


def build_balanced_ranking(
    attractions,
    interest_rankings,
    interests,
    min_relevance=0.65
):
    """
    Build balanced recommendations using previously
    calculated interest rankings without repeated AI scoring.
    """

    if not 0 <= min_relevance <= 1:
        raise ValueError(
            "Minimum relevance must be between 0 and 1."
        )

    if not attractions or not interests:
        return []

    interests = list(dict.fromkeys(interests))

    # Retain only the requested interests.
    interest_rankings = {
        interest: interest_rankings[interest]
        for interest in interests
    }

    attraction_scores = {}

    # Collect existing scores without recalculating them.
    for interest, ranking in interest_rankings.items():

        for attraction in ranking:

            attraction_id = attraction["id"]

            if attraction_id not in attraction_scores:
                attraction_scores[attraction_id] = {}

            attraction_scores[attraction_id][interest] = (
                attraction["_hybrid_score"]
            )

    balanced_ranking = []
    selected_ids = set()

    positions = {
        interest: 0
        for interest in interests
    }

    def add_attraction(attraction, interest):

        item = attraction.copy()
        attraction_id = item["id"]

        scores = attraction_scores[attraction_id]

        item["_matched_interest"] = interest
        item["_interest_scores"] = scores.copy()

        item["_best_interest"] = max(
            scores,
            key=scores.get
        )

        item["_best_interest_score"] = max(
            scores.values()
        )

        item["_average_interest_score"] = (
            sum(scores.values()) / len(scores)
        )

        item["_balanced_rank"] = (
            len(balanced_ranking) + 1
        )

        item["_meets_relevance_threshold"] = (
            item["_hybrid_score"] >= min_relevance
        )

        balanced_ranking.append(item)
        selected_ids.add(attraction_id)

    # Phase 1: Balanced selection of relevant attractions.
    while len(selected_ids) < len(attractions):

        added_this_round = False

        for interest in interests:

            ranking = interest_rankings[interest]

            while positions[interest] < len(ranking):

                attraction = ranking[positions[interest]]

                positions[interest] += 1

                if attraction["id"] in selected_ids:
                    continue

                if attraction["_hybrid_score"] < min_relevance:
                    break

                add_attraction(attraction, interest)

                added_this_round = True

                break

        if not added_this_round:
            break

    # Phase 2: Preserve remaining attractions for planning.
    remaining = {}

    for interest, ranking in interest_rankings.items():

        for attraction in ranking:

            attraction_id = attraction["id"]

            if attraction_id in selected_ids:
                continue

            if (
                attraction_id not in remaining
                or attraction["_hybrid_score"]
                > remaining[attraction_id][0]["_hybrid_score"]
            ):
                remaining[attraction_id] = (
                    attraction,
                    interest
                )

    remaining_ranked = sorted(
        remaining.values(),
        key=lambda pair: pair[0]["_hybrid_score"],
        reverse=True
    )

    for attraction, interest in remaining_ranked:

        add_attraction(attraction, interest)

    return balanced_ranking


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
