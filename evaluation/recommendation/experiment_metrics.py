from math import log2


def dcg(grades):
    """Calculate discounted cumulative gain."""

    return sum(
        (2 ** grade - 1) / log2(rank + 1)
        for rank, grade in enumerate(grades, start=1)
    )


def evaluate_query(
    ranked_ids,
    judgments,
    targets,
    status,
    expected
):
    """
    Evaluate one recommendation method for one query
    using independently reviewed relevance judgments.
    """

    valid_statuses = {
        "supported",
        "partial_matches",
        "no_matches"
    }

    if expected not in valid_statuses:
        raise ValueError("Invalid expected status")

    targets = set(targets)

    if (expected == "no_matches") != (not targets):
        raise ValueError(
            "Targets must be the supported interests"
        )

    # Evaluate the first five recommendations.
    top = [
        str(item)
        for item in ranked_ids[:5]
    ]

    # Prevent duplicate recommendations.
    if len(top) != len(set(top)):
        raise ValueError("Duplicate recommendation")

    # Validate the manual judgments.
    for grade, interests, violation in judgments.values():

        if type(grade) is not int or grade not in (0, 1, 2):
            raise ValueError("Missing or invalid grade")

        if type(violation) is not bool:
            raise ValueError(
                "Missing or invalid exclusion judgment"
            )

        if not set(interests) <= targets:
            raise ValueError("Unknown interest")

        if (
            bool(interests) != (grade > 0)
            or (violation and grade)
        ):
            raise ValueError(
                "Inconsistent relevance judgment"
            )

    # Missing judgments must not silently become zero.
    if any(item not in judgments for item in top):
        raise ValueError("Unjudged recommendation")

    rows = [
        judgments[item]
        for item in top
    ]

    grades = [
        row[0]
        for row in rows
    ]

    # Count recommendations that violate exclusions.
    violations = sum(
        row[2]
        for row in rows
    )

    # Identify represented interests.
    covered = set()

    for _, interests, _ in rows:
        covered.update(interests)

    precision = None
    ndcg = None
    coverage = None

    success = (
        status == expected
        and violations == 0
    )

    if targets:

        # Precision@5
        relevant = sum(
            grade >= 1
            for grade in grades
        )

        precision = relevant / 5

        # Interest coverage
        coverage = len(covered) / len(targets)

        # Calculate the ideal ranking from the combined
        # judgments of both recommendation methods.
        ideal = sorted(
            (
                row[0]
                for row in judgments.values()
            ),
            reverse=True
        )[:5]

        # Normalized discounted cumulative gain.
        denominator = dcg(ideal)

        if denominator:
            ndcg = dcg(grades) / denominator

        # Every supported interest must be represented.
        success = success and covered == targets

    else:

        # Unsupported requests should return no results.
        success = success and not top

    return {
        "precision_at_5": precision,
        "ndcg_at_5": ndcg,
        "interest_coverage": coverage,
        "exclusion_violations": violations,
        "failed": not success
    }


def failure_rate(results):
    """Calculate the proportion of failed scenarios."""

    if not results:
        raise ValueError("No results to evaluate")

    failed = sum(
        row["failed"]
        for row in results
    )

    return failed / len(results)