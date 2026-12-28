# V3 Pilot Evaluation

## Purpose

Before conducting the final experiment, I ran a smaller
comparison to check whether the recommendation and
evaluation process worked correctly.

The pilot also helped identify weaknesses in both
recommendation methods and potential problems with
the assessment criteria.

## Experimental setup

| Parameter | Value |
|---|---|
| Dataset | attractions_v3_enriched.csv |
| Attractions | 1,150 |
| Test scenarios | 6 |
| Recommendation methods | 2 |
| Repetitions per method | 3 |
| Total measured executions | 36 |
| Recommendations assessed | 33 |
| Neural model | all-MiniLM-L6-v2 |
| Neural weight | 0.4 |
| Category weight | 0.6 |
| Minimum relevance | 0.65 |
| Evaluation depth | Top 5 |

Both methods received the same destination-specific
candidate attractions and user queries.

## Assessment

The first five recommendations from each method were
combined, duplicates were removed, and the remaining
33 recommendations were assessed.

The assessment used three relevance grades.

- 0 - Irrelevant
- 1 - Partially relevant
- 2 - Highly relevant

Of the 33 recommendations, 19 were highly relevant,
9 were partially relevant and 5 were irrelevant.

## Results

| Metric | Non-AI baseline | AI |
|---|---:|---:|
| Precision@5 | 60.00% | 80.00% |
| nDCG@5 | 0.4526 | 0.8268 |
| Interest coverage | 60.00% | 100.00% |
| Failure rate | 33.33% | 0.00% |
| Exclusion violations | 0 | 0 |
| Average execution time | 48.74 ms | 58.85 ms |

Ranking and coverage metrics were calculated across
five supported scenarios. The unsupported aquarium
request was evaluated separately through its expected
outcome and included in the failure rate.

Model loading and embedding preparation were excluded
from recommendation execution time.

## Observations

The AI approach achieved 20 percentage points higher
precision and better ranking quality. However, it
required approximately 10 milliseconds more per query.

For explicit interests such as History, both methods
performed well. The baseline achieved better ranking
quality in this particular scenario.

The largest differences appeared when users expressed
their preferences indirectly or through natural language.

## Error analysis

### P02 - Historical buildings in Skopje

The baseline returned an archaeological museum without
sufficient evidence that the building itself was historical.

The AI approach identified additional relevant attractions,
including the Museum of the City of Skopje, located in the
former railway station.

However, some AI recommendations also confused historical
exhibitions with historical architecture.

### P03 - Peaceful places with beautiful views

The baseline returned no recommendations.

The AI approach identified several possible locations,
including beaches and natural springs.

Some descriptions did not provide enough evidence that
these locations were peaceful or offered scenic views.

This showed that semantic similarity alone cannot
guarantee that every requested characteristic is satisfied.

### P05 - Nature without hiking

Both methods returned nature-related attractions.

No explicit exclusion violations were recorded. However,
some locations lacked sufficient information about
accessibility and hiking requirements.

## Limitations

The pilot used only six scenarios and an earlier dataset
version. Expected outcomes were provisional and established
after the initial recommendation run.

AI assistance was used to suggest relevance grades and
review notes. The assessment therefore cannot be considered
an independent human evaluation.

The small sample size, incomplete attraction descriptions
and subjective relevance judgments limit the conclusions
that can be drawn from these results.

## Next steps

The final experiment will use the validated V4 dataset
and 60 predefined scenarios.

Expected outcomes will be established before the final
run, and relevance judgments will be assessed independently
to reduce bias.

## Reproduction

Run the following command from the project root.

```bash
py -X utf8 -m evaluation.recommendation.evaluate_comparison evaluation/recommendation/week12/results/pilot_v3_assisted

```

## Evidence

- [Comparison results](../../evaluation/recommendation/week12/results/pilot_v3_assisted/comparison.csv)
- [Failure analysis](../../evaluation/recommendation/week12/results/pilot_v3_assisted/failures.csv)
- [Reviewed assessments](../../evaluation/recommendation/week12/results/pilot_v3_assisted/reviewed_assessment.csv)
- [Individual metrics](../../evaluation/recommendation/week12/results/pilot_v3_assisted/query_metrics.csv)
