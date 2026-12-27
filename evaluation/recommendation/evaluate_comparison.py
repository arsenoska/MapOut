import csv
import json
import sys

from math import isfinite
from pathlib import Path
from statistics import mean

from .experiment_metrics import (
    evaluate_query,
    failure_rate
)


METHODS = ("baseline", "ai")


def read(path):
    """Read experimental CSV data."""

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write(path, rows, columns):
    """Save evaluation results."""

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(rows)


def labels(text):
    """Convert separated interest labels into a set."""

    return {
        value.strip().casefold()
        for value in text.split("|")
        if value.strip()
    }


def summarize(rows):
    """Calculate average results for one method."""

    result = {
        "scenarios": len(rows),

        "failure_rate": failure_rate(rows),

        "violations": sum(
            row["exclusion_violations"]
            for row in rows
        ),

        "mean_ms": mean(
            row["ms"]
            for row in rows
        )
    }

    metrics = (
        "precision_at_5",
        "ndcg_at_5",
        "interest_coverage"
    )

    for key in metrics:

        # Exclude metrics that are not applicable.
        values = [
            row[key]
            for row in rows
            if row[key] is not None
        ]

        result[key] = (
            mean(values)
            if values else None
        )

        # Record how many scenarios contributed.
        result[key + "_count"] = len(values)

    return result


def evaluate(folder):
    """Evaluate both methods using reviewed results."""

    queries = json.loads(
        (folder / "queries.json").read_text(
            encoding="utf-8-sig"
        )
    )

    ids = {
        query["scenario_id"]
        for query in queries
    }

    if not ids or len(ids) != len(queries):

        raise ValueError(
            "Empty or duplicate scenarios"
        )

    # Load independently defined expected outcomes.
    expected = read(
        folder / "expected_outcomes.csv"
    )

    targets = {
        row["scenario_id"]: row
        for row in expected
    }

    if (
        set(targets) != ids
        or len(expected) != len(ids)
    ):

        raise ValueError(
            "Expected one outcome per scenario"
        )

    # Every scenario must have results from both methods.
    pairs = {
        (scenario, method)
        for scenario in ids
        for method in METHODS
    }

    summaries = read(
        folder / "scenario_results.csv"
    )

    info = {
        (
            row["scenario_id"],
            row["method"]
        ): row
        for row in summaries
    }

    if (
        set(info) != pairs
        or len(summaries) != len(pairs)
    ):

        raise ValueError(
            "Expected one result per scenario and method"
        )

    # Load the original recommendation rankings.
    rankings = {
        key: []
        for key in pairs
    }

    for row in read(folder / "raw_rankings.csv"):

        key = (
            row["scenario_id"],
            row["method"]
        )

        rankings[key].append((
            int(row["rank"]),
            row["attraction_id"]
        ))

    # Load manually reviewed recommendations.
    pools = {
        scenario: {}
        for scenario in ids
    }

    for row in read(folder / "reviewed_assessment.csv"):

        scenario = row["scenario_id"]
        item = row["attraction_id"]

        grade = row["relevance_grade"].strip()
        flag = row["exclusion_violation"].strip()

        if (
            grade not in ("0", "1", "2")
            or flag not in ("0", "1")
        ):

            raise ValueError(
                f"Incomplete or invalid review "
                f"for {scenario}/{item}"
            )

        if item in pools[scenario]:

            raise ValueError(
                f"Duplicate review for {scenario}/{item}"
            )

        pools[scenario][item] = (
            int(grade),
            labels(row["covered_interests"]),
            flag == "1"
        )

    details = []

    for query in queries:

        scenario = query["scenario_id"]

        # Check whether every top-five recommendation
        # has been reviewed exactly once.
        pool_ids = {
            item
            for method in METHODS
            for _, item in sorted(
                rankings[scenario, method]
            )[:5]
        }

        if pool_ids != set(pools[scenario]):

            raise ValueError(
                f"Review pool mismatch for {scenario}"
            )

        for method in METHODS:

            row = info[scenario, method]

            ranked = sorted(
                rankings[scenario, method]
            )

            count = int(
                row["recommendation_count"]
            )

            positions = [
                position
                for position, _ in ranked
            ]

            if positions != list(range(1, count + 1)):

                raise ValueError(
                    f"Invalid ranks for {scenario}/{method}"
                )

            if (
                row["query"] != query["query"]
                or row["destination"]
                != query["destination"]
            ):

                raise ValueError(
                    f"Query mismatch for {scenario}/{method}"
                )

            ms = float(
                row["average_execution_ms"]
            )

            if not isfinite(ms) or ms <= 0:

                raise ValueError(
                    f"Invalid time for {scenario}/{method}"
                )

            expected_status = targets[scenario][
                "expected_status"
            ].strip()

            # Reuse the existing evaluation metrics.
            metrics = evaluate_query(
                [
                    item
                    for _, item in ranked
                ],
                pools[scenario],
                labels(targets[scenario]["targets"]),
                row["status"],
                expected_status
            )

            details.append({
                **query,
                "method": method,
                "expected": expected_status,
                "actual": row["status"],
                "ms": ms,
                **metrics
            })

    # Generate overall and scenario-specific comparisons.
    table = []

    types = sorted({
        query["scenario_type"]
        for query in queries
    })

    for group in ["overall"] + types:

        for method in METHODS:

            rows = [
                row
                for row in details
                if row["method"] == method
                and (
                    group == "overall"
                    or row["scenario_type"] == group
                )
            ]

            table.append({
                "group": group,
                "method": method,
                **summarize(rows)
            })

    # Save individual results.
    write(
        folder / "query_metrics.csv",
        details,
        list(details[0])
    )

    # Save the comparison table.
    write(
        folder / "comparison.csv",
        table,
        list(table[0])
    )

    # Preserve unsuccessful scenarios for error analysis.
    failures = [
        row
        for row in details
        if row["failed"]
    ]

    write(
        folder / "failures.csv",
        failures,
        list(details[0])
    )

    return table


if __name__ == "__main__":

    for row in evaluate(Path(sys.argv[1]))[:2]:

        print(row)