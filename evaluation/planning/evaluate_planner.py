"""Week 10 controlled planner evaluation. Run from the project root."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from statistics import mean, median
from collections import Counter

from sentence_transformers import SentenceTransformer
from src.dataset.data_loader import load_attractions, get_active_dataset_path
from src.planning.csp_planner import generate_csp_itinerary
from src.recommendation.neural_recommender import MODEL_NAME, generate_category_embeddings
from src.recommendation.recommendation_pipeline import recommend_attractions
from evaluation.neuro_symbolic.compare_planners import (
    get_destination_embeddings, evaluate_result, summarize_rows, save_csv,
    get_selected_attractions, get_categories,
)

OUTPUT = Path(__file__).resolve().parent / 'week10'
ALPHA = 0.4
THRESHOLD = 0.65
SCENARIOS = [
    ('P01', 'Gostivar', 1, 4, 'History and Culture', ['History', 'Culture']),
    ('P02', 'Gostivar', 2, 5, 'Nature and History', ['Nature', 'History']),
    ('P03', 'Tetovo', 2, 5, 'Nature and Culture', ['Nature', 'Culture']),
    ('P04', 'Tetovo', 3, 6, 'History, Nature and Adventure', ['History', 'Nature', 'Adventure']),
    ('P05', 'Ohrid', 2, 5, 'History and Culture', ['History', 'Culture']),
    ('P06', 'Ohrid', 3, 6, 'History, Nature and Relaxation', ['History', 'Nature', 'Relaxation']),
    ('P07', 'Ohrid', 4, 6, 'Culture, Beach and Food', ['Culture', 'Beach', 'Food']),
    ('P08', 'Skopje', 3, 6, 'History, Museum and Shopping', ['History', 'Museum', 'Shopping']),
    ('P09', 'Tetovo', 2, 5, 'Nature but no hiking', ['Nature']),
    ('P10', 'Kratovo', 2, 5, 'I enjoy historical landmarks and beautiful nature.', ['History', 'Nature']),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True, choices=['baseline', 'improved'])
    label = parser.parse_args().label
    path = get_active_dataset_path()
    attractions = load_attractions(path)
    if len(attractions) != 1150 or path.name != 'attractions_v2_enriched.csv':
        raise ValueError('Evaluation requires the expanded enriched dataset.')
    fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    model = SentenceTransformer(MODEL_NAME, local_files_only=True)
    category_embeddings = generate_category_embeddings(model)
    cache = {}
    rows = []
    failures = []
    print(f'Planner evaluation: {label} | Dataset: {len(attractions)} | alpha={ALPHA} | threshold={THRESHOLD}')
    for sid, city, days, hours, query, categories in SCENARIOS:
        scenario = dict(id=sid, destination=city, days=days, hours=hours,
                        query=query, categories=categories,
                        excluded_terms=['hiking', 'hike', 'trekking'] if sid == 'P09' else [])
        try:
            records, embeddings = get_destination_embeddings(attractions, city, model, cache)
            start = time.perf_counter()
            rec = recommend_attractions(attractions=records, attraction_embeddings=embeddings,
                category_embeddings=category_embeddings, user_interests=query, model=model,
                alpha=ALPHA, min_relevance=THRESHOLD)
            rec_seconds = time.perf_counter() - start
            ranked = rec['recommendations']
            kwargs = dict(attractions=ranked, destination=city, interests=rec['interests'],
                          days=days, minutes_per_day=hours*60, starting_point=None,
                          use_neural=True, min_relevance=THRESHOLD)
            generate_csp_itinerary(**kwargs)  # warm routing cache
            timings = []
            for _ in range(3):
                start = time.perf_counter()
                result = generate_csp_itinerary(**kwargs)
                timings.append(time.perf_counter() - start)
            selected = get_selected_attractions(result)
            row = evaluate_result(result, scenario, label, median(timings), rec_seconds, THRESHOLD)
            # Do not publish attraction names or detailed source records.
            row.pop('attraction_names', None)
            row.pop('excluded_attractions_visited', None)
            expected = [c.lower() for c in categories]
            counts = Counter(c for a in selected for c in get_categories(a) if c in expected)
            row.update(dataset_sha256=fingerprint, available_attractions=len(records),
                       ranked_attractions=len(ranked), matching_attractions=result['total_matching_attractions'],
                       candidates_considered=result['csp_candidates_considered'],
                       search_nodes=result['search_nodes_explored'],
                       average_neural_score=round(mean(a['_best_interest_score'] for a in selected), 4) if selected else 0,
                       category_counts=json.dumps({c: counts[c] for c in expected}),
                       category_balance_percent=round(100*min(counts[c] for c in expected)/max(counts.values()),2) if counts else 0,
                       visit_utilization_percent=round(100*result['total_visit_minutes']/(days*hours*60),2),
                       daily_minutes=json.dumps([d['minutes'] for d in result['days']]),
                       recommendation_fingerprint=hashlib.sha256(json.dumps(ranked, sort_keys=True, default=str).encode()).hexdigest())
            rows.append(row)
            print(f"{sid} {city}: {len(selected)} stops | coverage {row['interest_coverage_percent']:.1f}% | utilization {row['time_utilization_percent']:.1f}% | feasible {row['feasible']} | candidates {row['candidates_considered']} | limit {row['search_limit_reached']}")
        except (ValueError, RuntimeError) as error:
            failures.append(sid)
            print(f'{sid} FAILED: {error}')
    if rows:
        save_csv(rows, OUTPUT / f'{label}_results.csv')
        summary = summarize_rows(rows)
        for key in ['category_balance_percent', 'visit_utilization_percent', 'average_neural_score', 'daily_imbalance_minutes', 'planning_seconds']:
            summary['avg_'+key] = mean(r[key] for r in rows)
        summary.update(label=label, failed_scenarios=len(failures), search_limits=sum(r['search_limit_reached'] for r in rows))
        save_csv([summary], OUTPUT / f'{label}_summary.csv')
        for key, value in summary.items():
            print(f'{key}: {value:.4f}' if isinstance(value, float) else f'{key}: {value}')
    print(f'Completed: {len(rows)}/{len(SCENARIOS)} | Failed: {failures}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
