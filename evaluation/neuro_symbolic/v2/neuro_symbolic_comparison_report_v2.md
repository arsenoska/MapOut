# MapOut — Neuro-symbolic Evaluation

## Experimental configuration

- Dataset: 114 attractions
- Planned scenarios: 10
- Completed scenarios: 10
- Failed scenarios: 0
- Neural model: all-MiniLM-L6-v2
- Neural weight: 0.2
- Category weight: 0.8
- Relevance threshold: 0.65
- Transport mode: Walking
- Starting location: None
- Model loading time: 0.4242 seconds

## Aggregate results

| Metric | Original CSP | Neuro-symbolic CSP |
|---|---:|---:|
| Completed scenarios | 10 | 10 |
| Average attractions | 6.40 | 6.80 |
| Average relevance (%) | 100.00 | 88.39 |
| Average coverage (%) | 100.00 | 100.00 |
| Exclusion violations | 8 | 0 |
| Feasible itineraries | 10 | 10 |
| Duplicate attractions | 0 | 0 |
| Daily violations | 0 | 0 |
| Average walking (min) | 31.76 | 33.26 |
| Average distance (km) | 2.64 | 2.77 |
| Average utilization (%) | 80.93 | 83.67 |
| Average recommendation time (s) | 0.000000 | 0.016979 |
| Average execution time (s) | 0.037331 | 0.606001 |

## Individual scenario results

| Test | Destination | Planner | Attractions | Relevance | Coverage | Exclusion violations | Feasible |
|---|---|---|---:|---:|---:|---:|---|
| T1 | Ohrid | Original CSP | 10 | 100.00% | 100.00% | 0 | True |
| T1 | Ohrid | Neuro-symbolic CSP | 10 | 100.00% | 100.00% | 0 | True |
| T2 | Ohrid | Original CSP | 10 | 100.00% | 100.00% | 2 | True |
| T2 | Ohrid | Neuro-symbolic CSP | 9 | 88.89% | 100.00% | 0 | True |
| T3 | Skopje | Original CSP | 4 | 100.00% | 100.00% | 0 | True |
| T3 | Skopje | Neuro-symbolic CSP | 10 | 40.00% | 100.00% | 0 | True |
| T4 | Mavrovo | Original CSP | 3 | 100.00% | 100.00% | 1 | True |
| T4 | Mavrovo | Neuro-symbolic CSP | 4 | 75.00% | 100.00% | 0 | True |
| T5 | Bitola | Original CSP | 5 | 100.00% | 100.00% | 0 | True |
| T5 | Bitola | Neuro-symbolic CSP | 5 | 100.00% | 100.00% | 0 | True |
| T6 | Kruševo | Original CSP | 5 | 100.00% | 100.00% | 3 | True |
| T6 | Kruševo | Neuro-symbolic CSP | 4 | 100.00% | 100.00% | 0 | True |
| T7 | Struga | Original CSP | 4 | 100.00% | 100.00% | 0 | True |
| T7 | Struga | Neuro-symbolic CSP | 5 | 80.00% | 100.00% | 0 | True |
| T8 | Tetovo | Original CSP | 7 | 100.00% | 100.00% | 0 | True |
| T8 | Tetovo | Neuro-symbolic CSP | 7 | 100.00% | 100.00% | 0 | True |
| T9 | Gostivar | Original CSP | 6 | 100.00% | 100.00% | 0 | True |
| T9 | Gostivar | Neuro-symbolic CSP | 6 | 100.00% | 100.00% | 0 | True |
| T10 | Ohrid | Original CSP | 10 | 100.00% | 100.00% | 2 | True |
| T10 | Ohrid | Neuro-symbolic CSP | 8 | 100.00% | 100.00% | 0 | True |

## Failed scenarios

None.

## Evaluation methodology and limitations

- Both planners use the same dataset, destinations, daily time limits and walking constraints.
- The original CSP receives manually mapped categories.
- The neuro-symbolic CSP receives natural language queries.
- The original CSP does not support negative preferences.
- Category relevance is based on dataset labels, not neural similarity scores.
- Category relevance is a proxy for relevance, not a human judgment of recommendation quality.
- Interest coverage measures expected categories represented in the final itinerary.
- Exclusions are evaluated using manually defined terms against attraction names and categories.
- Exclusion checks cannot detect activities or properties that are missing from the dataset.
- Feasibility measures implemented routing and scheduling constraints separately from preference satisfaction.
- Execution times exclude model initialization and embedding preparation.
- Routing API and cache overhead may affect execution times.
- Execution order alternates between scenarios, but this does not eliminate all timing bias.
- The dataset contains a limited number of attractions.
- Results describe these scenarios and do not establish general superiority of either planner.
- Opening hours and real-world accessibility are not independently validated in this experiment.
