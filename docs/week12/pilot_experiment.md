# Recommendation Comparison – Pilot Experiment

## Purpose

Before running the final experiment, I tested the comparison
framework using six development scenarios and the V3 dataset.

The purpose was to check whether both recommendation methods
could process the same requests, use identical destination
candidates and produce results suitable for evaluation.

## Experimental setup

| Parameter | Value |
|---|---|
| Dataset | V3 Enriched |
| Attractions | 1,150 |
| Test scenarios | 6 |
| Recommendation methods | 2 |
| Repetitions per method | 3 |
| Total measured executions | 36 |
| Model | all-MiniLM-L6-v2 |
| Neural weight | 0.4 |
| Category weight | 0.6 |
| Minimum relevance | 0.65 |
| Evaluation depth | Top 5 |
| Execution device | CPU |

The AI model and attraction embeddings were prepared before
measuring recommendation execution time.

Both methods received the same destination-specific attractions
and user queries. Execution order was alternated to reduce
timing bias.

## Preliminary results

| Scenario | Baseline | AI | Baseline (ms) | AI (ms) |
|---|---:|---:|---:|---:|
| History | 72 | 72 | 27.89 | 35.48 |
| Historical buildings | 1 | 135 | 68.51 | 77.57 |
| Peaceful places with views | 0 | 35 | 41.56 | 38.12 |
| Museums and traditional markets | 18 | 17 | 96.39 | 134.52 |
| Nature without hiking | 12 | 12 | 42.28 | 45.48 |
| Aquarium | 0 | 0 | 15.81 | 21.93 |

The average recommendation execution time was 48.74 ms
for the baseline and 58.85 ms for the AI method.

Model loading required approximately 0.545 seconds.
Initial embedding preparation required 12.166 seconds.

## Observations

Both methods returned the same number of recommendations
for the explicit History request.

The largest differences appeared in natural language and
indirect requests. For historical buildings, the baseline
returned only one attraction, while AI returned 135.

However, several AI recommendations were museums. This raises
the question of whether the system distinguishes historical
buildings from places containing historical exhibitions.

For peaceful places with beautiful views, the baseline returned
no results. AI recommended beaches and natural locations.
Although these places may offer beautiful scenery, their
peacefulness cannot be guaranteed.

Both methods returned no recommendations for the aquarium
request in Tetovo.

## Evaluation preparation

The experiment generated 374 ranking records.

The first five recommendations from both methods were combined,
duplicates were removed and their order was randomized.

This produced 33 unique attraction-query pairs for manual
relevance assessment.

## Limitations

The pilot used only six development scenarios and three
destinations. Its results cannot establish which method
provides better recommendations overall.

Recommendation counts alone do not measure relevance.

The pilot runner was executed before its implementation was
committed, so the recorded Git commit does not fully identify
the executed source code.

The final experiment will use the validated V4 dataset,
60 predefined scenarios and independent relevance judgments.

## Evidence

- [Configuration](../../evaluation/recommendation/week12/results/pilot_v3/configuration.json)
- [Queries](../../evaluation/recommendation/week12/results/pilot_v3/queries.json)
- [Scenario results](../../evaluation/recommendation/week12/results/pilot_v3/scenario_results.csv)
- [Raw rankings](../../evaluation/recommendation/week12/results/pilot_v3/raw_rankings.csv)
- [Execution times](../../evaluation/recommendation/week12/results/pilot_v3/execution_times.csv)
- [Assessment template](../../evaluation/recommendation/week12/results/pilot_v3/relevance_assessment.csv)