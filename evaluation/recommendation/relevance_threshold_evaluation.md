# MapOut — Relevance Threshold Evaluation

## Objective

Evaluate how the relevance threshold affects recommendation quality, interest coverage, itinerary completeness and constraint satisfaction.

## Experimental configuration

- Dataset: 114 attractions
- Neural model: all-MiniLM-L6-v2
- Neural weight: 0.2
- Category weight: 0.8
- Thresholds: [0.6, 0.65, 0.7, 0.75, 0.8]
- Scenarios: 10
- Planned runs: 50
- Completed runs: 50
- Failed runs: 0
- Model loading time: 0.2788 seconds
- Transport mode: Walking
- Starting location: None

## Aggregate results

| Threshold | Completed | Avg attractions | Relevance | Coverage | Utilization | Empty | Feasible | Usable | Exclusions |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.60 | 10/10 | 7.10 | 84.37% | 100.00% | 88.95% | 0 | 10 | 10 | 0 |
| 0.65 | 10/10 | 6.80 | 88.39% | 100.00% | 83.67% | 0 | 10 | 10 | 0 |
| 0.70 | 10/10 | 3.30 | 70.89% | 58.33% | 42.58% | 2 | 10 | 8 | 0 |
| 0.75 | 10/10 | 2.30 | 36.67% | 40.00% | 31.61% | 6 | 10 | 4 | 0 |
| 0.80 | 10/10 | 1.30 | 30.00% | 25.00% | 18.48% | 7 | 10 | 3 | 0 |

## Constraint and performance results

| Threshold | Daily violations | Duplicates | Destination violations | Transfer violations | Unavailable transfers | Empty days | Recommendation time (s) | Execution time (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.60 | 0 | 0 | 0 | 0 | 0 | 0 | 0.017501 | 0.060108 |
| 0.65 | 0 | 0 | 0 | 0 | 0 | 0 | 0.017766 | 0.059276 |
| 0.70 | 0 | 0 | 0 | 0 | 0 | 7 | 0.017812 | 0.041939 |
| 0.75 | 0 | 0 | 0 | 0 | 0 | 11 | 0.017580 | 0.030706 |
| 0.80 | 0 | 0 | 0 | 0 | 0 | 12 | 0.016444 | 0.026517 |

## Individual scenario results

| Test | Destination | Threshold | Attractions | Relevance | Coverage | Utilization | Empty | Usable |
|---|---|---:|---:|---:|---:|---:|---|---|
| T1 | Ohrid | 0.60 | 11 | 90.91% | 100.00% | 95.30% | False | True |
| T1 | Ohrid | 0.65 | 10 | 100.00% | 100.00% | 85.30% | False | True |
| T1 | Ohrid | 0.70 | 1 | 100.00% | 50.00% | 7.50% | False | True |
| T1 | Ohrid | 0.75 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T1 | Ohrid | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T2 | Ohrid | 0.80 | 8 | 100.00% | 100.00% | 68.33% | False | True |
| T2 | Ohrid | 0.75 | 8 | 100.00% | 100.00% | 68.33% | False | True |
| T2 | Ohrid | 0.70 | 9 | 88.89% | 100.00% | 89.60% | False | True |
| T2 | Ohrid | 0.65 | 9 | 88.89% | 100.00% | 90.13% | False | True |
| T2 | Ohrid | 0.60 | 9 | 88.89% | 100.00% | 90.13% | False | True |
| T3 | Skopje | 0.60 | 10 | 40.00% | 100.00% | 95.94% | False | True |
| T3 | Skopje | 0.65 | 10 | 40.00% | 100.00% | 95.94% | False | True |
| T3 | Skopje | 0.70 | 10 | 40.00% | 100.00% | 93.36% | False | True |
| T3 | Skopje | 0.75 | 6 | 66.67% | 100.00% | 70.79% | False | True |
| T3 | Skopje | 0.80 | 2 | 100.00% | 50.00% | 25.00% | False | True |
| T4 | Mavrovo | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T4 | Mavrovo | 0.75 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T4 | Mavrovo | 0.70 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T4 | Mavrovo | 0.65 | 4 | 75.00% | 100.00% | 71.87% | False | True |
| T4 | Mavrovo | 0.60 | 4 | 75.00% | 100.00% | 71.87% | False | True |
| T5 | Bitola | 0.60 | 5 | 100.00% | 100.00% | 94.57% | False | True |
| T5 | Bitola | 0.65 | 5 | 100.00% | 100.00% | 94.57% | False | True |
| T5 | Bitola | 0.70 | 5 | 100.00% | 100.00% | 94.57% | False | True |
| T5 | Bitola | 0.75 | 5 | 100.00% | 100.00% | 94.57% | False | True |
| T5 | Bitola | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T6 | Kruševo | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T6 | Kruševo | 0.75 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T6 | Kruševo | 0.70 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T6 | Kruševo | 0.65 | 4 | 100.00% | 100.00% | 68.42% | False | True |
| T6 | Kruševo | 0.60 | 5 | 80.00% | 100.00% | 99.46% | False | True |
| T7 | Struga | 0.60 | 5 | 80.00% | 100.00% | 98.90% | False | True |
| T7 | Struga | 0.65 | 5 | 80.00% | 100.00% | 98.90% | False | True |
| T7 | Struga | 0.70 | 5 | 80.00% | 100.00% | 98.90% | False | True |
| T7 | Struga | 0.75 | 4 | 100.00% | 100.00% | 82.37% | False | True |
| T7 | Struga | 0.80 | 3 | 100.00% | 100.00% | 91.47% | False | True |
| T8 | Tetovo | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T8 | Tetovo | 0.75 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T8 | Tetovo | 0.70 | 1 | 100.00% | 50.00% | 9.38% | False | True |
| T8 | Tetovo | 0.65 | 7 | 100.00% | 100.00% | 80.12% | False | True |
| T8 | Tetovo | 0.60 | 7 | 100.00% | 100.00% | 80.12% | False | True |
| T9 | Gostivar | 0.60 | 6 | 100.00% | 100.00% | 83.33% | False | True |
| T9 | Gostivar | 0.65 | 6 | 100.00% | 100.00% | 83.33% | False | True |
| T9 | Gostivar | 0.70 | 1 | 100.00% | 33.33% | 25.00% | False | True |
| T9 | Gostivar | 0.75 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T9 | Gostivar | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T10 | Ohrid | 0.80 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T10 | Ohrid | 0.75 | 0 | 0.00% | 0.00% | 0.00% | True | False |
| T10 | Ohrid | 0.70 | 1 | 100.00% | 50.00% | 7.50% | False | True |
| T10 | Ohrid | 0.65 | 8 | 100.00% | 100.00% | 68.13% | False | True |
| T10 | Ohrid | 0.60 | 9 | 88.89% | 100.00% | 79.93% | False | True |

## Failed runs

None.

## Evaluation methodology and limitations

- All configurations use the same dataset and scenarios.
- The hybrid scoring weights remain unchanged.
- The threshold is applied consistently in the recommendation pipeline and CSP planner.
- Threshold changes affect interest balancing, candidate filtering and interest coverage scoring.
- Empty itineraries receive zero relevance and coverage.
- Empty itineraries may satisfy scheduling constraints but do not provide useful travel plans.
- A usable itinerary is defined here as nonempty, feasible and free of detected exclusion violations.
- Category relevance is a proxy based on dataset labels.
- Higher category relevance does not necessarily mean better overall recommendation quality.
- Failed runs are excluded from averages.
- Routing API requests and caching affect execution time.
- The dataset is limited and may not represent all available attractions.
- The selected threshold should be validated on additional unseen scenarios.
- Thresholds should be reevaluated when the expanded dataset is integrated.
