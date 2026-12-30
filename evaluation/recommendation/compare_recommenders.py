import argparse
import csv
import hashlib
import json
import platform
import random
import subprocess
import time

from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np

from src.dataset.data_loader import load_attractions

from src.recommendation.baseline_recommender import (
    recommend_attractions_baseline
)

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings
)

from src.recommendation.recommendation_pipeline import (
    recommend_attractions
)


ROOT = Path(__file__).resolve().parents[2]

EXPERIMENT_DIR = (
    ROOT
    / "evaluation"
    / "recommendation"
    / "week12"
)

QUERY_PATH = EXPERIMENT_DIR / "test_queries.csv"

ALPHA = 0.4
MIN_RELEVANCE = 0.65
TOP_K = 5
RANDOM_SEED = 42
REPETITIONS = 3


# Separate development queries.
# These are not part of the final experiment.
PILOT_QUERIES = [
    {
        "scenario_id": "P01",
        "scenario_type": "explicit",
        "destination": "Ohrid",
        "query": "History"
    },
    {
        "scenario_id": "P02",
        "scenario_type": "natural",
        "destination": "Skopje",
        "query": "I enjoy visiting historical buildings"
    },
    {
        "scenario_id": "P03",
        "scenario_type": "indirect",
        "destination": "Ohrid",
        "query": "Somewhere peaceful with beautiful views"
    },
    {
        "scenario_id": "P04",
        "scenario_type": "multiple",
        "destination": "Skopje",
        "query": "Museums and traditional markets"
    },
    {
        "scenario_id": "P05",
        "scenario_type": "negative",
        "destination": "Ohrid",
        "query": "I enjoy nature but no hiking"
    },
    {
        "scenario_id": "P06",
        "scenario_type": "difficult",
        "destination": "Tetovo",
        "query": "I want to visit an aquarium"
    }
]


def calculate_checksum(path):
    """Identify the exact dataset used by the experiment."""

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def get_git_commit():
    """Record the source code version."""

    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True
    ).strip()


def has_uncommitted_changes():
    """Check whether tracked project files have changed."""

    status = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--untracked-files=no"
        ],
        cwd=ROOT,
        text=True
    )

    return bool(status.strip())


def calculate_candidate_checksum(candidates):
    """Identify the exact ordered candidate attraction IDs."""

    ids = [
        str(attraction["id"])
        for attraction in candidates
    ]

    content = json.dumps(
        ids,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def load_queries(path):

    with open(
        path,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def save_csv(path, rows, columns):

    with open(
        path,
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


def save_json(path, data):

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )


def get_destination_candidates(
    attractions,
    embeddings,
    destination
):
    """Keep attraction records aligned with their embeddings."""

    indices = [
        index
        for index, attraction in enumerate(attractions)
        if attraction["city"].strip().casefold()
        == destination.strip().casefold()
    ]

    if not indices:
        raise ValueError(
            f"No candidates found for {destination}"
        )

    candidates = [
        attractions[index]
        for index in indices
    ]

    candidate_embeddings = embeddings[
        np.array(indices, dtype=int)
    ]

    return candidates, candidate_embeddings


def validate_recommendations(result, candidates):
    """Check recommendation structure before recording results."""

    recommendations = result["recommendations"]

    valid_ids = {
        str(item["id"])
        for item in candidates
    }

    ids = [
        str(item["id"])
        for item in recommendations
    ]

    if len(ids) != len(set(ids)):
        raise ValueError(
            "Duplicate recommendations detected."
        )

    if not set(ids).issubset(valid_ids):
        raise ValueError(
            "Recommendation outside destination candidates."
        )

    for position, item in enumerate(
        recommendations,
        start=1
    ):

        if item["_balanced_rank"] != position:
            raise ValueError(
                "Incorrect recommendation ranking."
            )


def run_methods(
    candidates,
    candidate_embeddings,
    category_embeddings,
    query,
    model,
    scenario_index
):
    """Run both methods under the same conditions."""

    methods = {
        "baseline": lambda: recommend_attractions_baseline(
            candidates,
            query,
            min_relevance=MIN_RELEVANCE
        ),

        "ai": lambda: recommend_attractions(
            candidates,
            candidate_embeddings,
            category_embeddings,
            query,
            model,
            alpha=ALPHA,
            min_relevance=MIN_RELEVANCE
        )
    }

    results = {}

    timings = {
        "baseline": [],
        "ai": []
    }

    for repetition in range(REPETITIONS):

        order = ["baseline", "ai"]

        # Alternate execution order to reduce timing bias.
        if (scenario_index + repetition) % 2:
            order.reverse()

        for method in order:

            start = time.perf_counter()

            result = methods[method]()

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            timings[method].append(elapsed)

            validate_recommendations(
                result,
                candidates
            )

            # Check whether repeated runs return the same IDs.
            if method in results:

                previous_ids = [
                    item["id"]
                    for item in results[method]["recommendations"]
                ]

                current_ids = [
                    item["id"]
                    for item in result["recommendations"]
                ]

                if previous_ids != current_ids:
                    raise ValueError(
                        f"Inconsistent ranking from {method}"
                    )

            results[method] = result

    return results, timings


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dataset",
        required=True
    )

    parser.add_argument(
        "--mode",
        choices=["pilot", "final"],
        default="pilot"
    )

    args = parser.parse_args()

    dataset_path = Path(args.dataset).resolve()

    if not dataset_path.is_file():
        raise FileNotFoundError(dataset_path)

    if args.mode == "pilot":

        queries = PILOT_QUERIES

    else:

        if has_uncommitted_changes():

            raise RuntimeError(
                "Commit tracked changes before running "
                "the final experiment."
            )

        # Assignment 5 uses a frozen experimental V4 dataset.
        expected_sha256 = (
            "971cb652e28c5e899f195a34f15807eb"
            "6acbb6788b4dae129957296470aaf613"
        )

        if calculate_checksum(dataset_path) != expected_sha256:
            raise ValueError(
                "The final experiment requires the frozen V4 dataset."
            )

        queries = load_queries(QUERY_PATH)

        if len(queries) != 60:
            raise ValueError(
                "Expected 60 experimental scenarios."
            )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    output_dir = (
        EXPERIMENT_DIR
        / "results"
        / f"{args.mode}_{timestamp}"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    attractions = load_attractions(dataset_path)

    attraction_ids = [
        str(item["id"])
        for item in attractions
    ]

    if len(attraction_ids) != len(set(attraction_ids)):
        raise ValueError(
            "Duplicate attraction IDs in dataset."
        )

    print("=" * 65)
    print("MAPOUT RECOMMENDATION COMPARISON")
    print("=" * 65)

    print("Mode:", args.mode)
    print("Dataset:", dataset_path.name)
    print("Attractions:", len(attractions))
    print("Scenarios:", len(queries))

    # Measure initialization separately.
    start = time.perf_counter()

    model = SentenceTransformer(
        MODEL_NAME,
        local_files_only=True
    )

    model_loading_time = time.perf_counter() - start

    start = time.perf_counter()

    embeddings = load_or_generate_embeddings(
        attractions,
        model
    )

    category_embeddings = generate_category_embeddings(
        model
    )

    embedding_time = time.perf_counter() - start

    if len(embeddings) != len(attractions):
        raise ValueError(
            "Attractions and embeddings are misaligned."
        )

    # Warm up the neural model before measurement.
    model.encode(
        "Travel recommendation",
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    configuration = {
        "mode": args.mode,
        "timestamp_utc": timestamp,
        "git_commit": get_git_commit(),
        "uncommitted_tracked_changes": has_uncommitted_changes(),
        "runner_sha256": calculate_checksum(Path(__file__)),
        "ranking_metric_depth": TOP_K,
        "timing_method": "time.perf_counter",
        "execution_order": "alternating",
        "model_initialization_included_in_timing": False,
        "embedding_preparation_included_in_timing": False,
        "dataset": dataset_path.name,
        "dataset_sha256": calculate_checksum(dataset_path),
        "dataset_size": len(attractions),
        "scenario_count": len(queries),
        "model": MODEL_NAME,
        "alpha": ALPHA,
        "category_weight": 1 - ALPHA,
        "minimum_relevance": MIN_RELEVANCE,
        "top_k": TOP_K,
        "repetitions": REPETITIONS,
        "random_seed": RANDOM_SEED,
        "python_version": platform.python_version(),
        "numpy_version": version("numpy"),
        "torch_version": version("torch"),
        "sentence_transformers_version": version(
            "sentence-transformers"
        ),
        "operating_system": platform.platform(),
        "device": str(model.device),
        "model_loading_seconds": model_loading_time,
        "embedding_preparation_seconds": embedding_time,
        "generative_ai_prompt": None
    }

    if args.mode == "final":
        configuration["queries_sha256"] = (
            calculate_checksum(QUERY_PATH)
        )

    save_json(
        output_dir / "configuration.json",
        configuration
    )

    save_json(
        output_dir / "queries.json",
        queries
    )

    raw_results = []
    summaries = []
    assessment_rows = []
    timing_rows = []

    random_generator = random.Random(RANDOM_SEED)

    for index, scenario in enumerate(queries):

        scenario_id = scenario["scenario_id"]
        destination = scenario["destination"]
        query = scenario["query"]

        candidates, candidate_embeddings = (
            get_destination_candidates(
                attractions,
                embeddings,
                destination
            )
        )

        results, timings = run_methods(
            candidates,
            candidate_embeddings,
            category_embeddings,
            query,
            model,
            index
        )

        print("\n" + "-" * 65)
        print(scenario_id, "|", destination)
        print("Query:", query)
        print("Candidates:", len(candidates))

        assessment_pool = {}

        for method in ["baseline", "ai"]:

            result = results[method]

            recommendations = result["recommendations"]

            average_time = (
                sum(timings[method]) / REPETITIONS
            )

            print(
                f"{method.upper():10} | "
                f"{result['recommendation_status']:16} | "
                f"Results: {len(recommendations):3} | "
                f"{average_time:.2f} ms"
            )

            summaries.append({
                "scenario_id": scenario_id,
                "scenario_type": scenario["scenario_type"],
                "destination": destination,
                "query": query,
                "method": method,
                "candidate_count": len(candidates),
                "candidate_sha256": calculate_candidate_checksum(candidates),
                "recommendation_count": len(recommendations),
                "status": result["recommendation_status"],
                "eligible_interests": " | ".join(
                    result["eligible_interests"]
                ),
                "unsupported_interests": " | ".join(
                    result["unsupported_interests"]
                ),
                "average_execution_ms": round(
                    average_time, 6
                )
            })

            for repetition, elapsed in enumerate(
                timings[method],
                start=1
            ):

                timing_rows.append({
                    "scenario_id": scenario_id,
                    "method": method,
                    "repetition": repetition,
                    "execution_ms": round(elapsed, 6)
                })

            # Preserve the complete returned rankings.
            for rank, attraction in enumerate(
                recommendations,
                start=1
            ):

                raw_results.append({
                    "scenario_id": scenario_id,
                    "method": method,
                    "rank": rank,
                    "attraction_id": attraction["id"],
                    "name": attraction["name"],
                    "categories": attraction["categories"],
                    "matched_interest": attraction.get(
                        "_matched_interest"
                    ),
                    "score": float(
                        attraction["_hybrid_score"]
                    )
                })

            # Combine top-five results from both methods.
            for attraction in recommendations[:TOP_K]:

                attraction_id = str(
                    attraction["id"]
                )

                assessment_pool[attraction_id] = {
                    "scenario_id": scenario_id,
                    "destination": destination,
                    "query": query,
                    "attraction_id": attraction_id,
                    "name": attraction["name"],
                    "categories": attraction["categories"],
                    "primary_type": attraction.get(
                        "primary_type", ""
                    ),
                    "description": attraction.get(
                        "description", ""
                    ),
                    "relevance_grade": "",
                    "covered_interests": "",
                    "exclusion_violation": "",
                    "review_note": ""
                }

        # Hide the original method and ranking order.
        pooled = list(assessment_pool.values())

        random_generator.shuffle(pooled)

        assessment_rows.extend(pooled)

    save_csv(
        output_dir / "scenario_results.csv",
        summaries,
        list(summaries[0].keys())
    )

    save_csv(
        output_dir / "execution_times.csv",
        timing_rows,
        list(timing_rows[0].keys())
    )

    save_csv(
        output_dir / "raw_rankings.csv",
        raw_results,
        [
            "scenario_id",
            "method",
            "rank",
            "attraction_id",
            "name",
            "categories",
            "matched_interest",
            "score"
        ]
    )

    save_csv(
        output_dir / "relevance_assessment.csv",
        assessment_rows,
        [
            "scenario_id",
            "destination",
            "query",
            "attraction_id",
            "name",
            "categories",
            "primary_type",
            "description",
            "relevance_grade",
            "covered_interests",
            "exclusion_violation",
            "review_note"
        ]
    )

    print("\n" + "=" * 65)
    print("COMPARISON EXECUTION SUMMARY")
    print("=" * 65)

    print("Scenarios:", len(queries))
    print("Methods:", 2)
    print("Repetitions per method:", REPETITIONS)
    print("Total measured executions:", len(timing_rows))
    print("Ranking records:", len(raw_results))
    print("Recommendations to review:", len(assessment_rows))

    print(
        f"Model loading: {model_loading_time:.3f} seconds"
    )

    print(
        f"Embedding preparation: {embedding_time:.3f} seconds"
    )

    print("Results saved to:", output_dir)


if __name__ == "__main__":
    main()