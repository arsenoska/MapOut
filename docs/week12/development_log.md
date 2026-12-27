# Week 12 - Development Log

## 1. Shared Recommendation Ranking

### Problem

The balanced ranking function was located in `multi_interest_recommender.py`, which depends on the neural recommendation module. This prevented the non-AI baseline from reusing the ranking logic independently.

### Implementation

- Extracted `build_balanced_ranking()` into `balanced_ranking.py`.
- Updated the existing recommender to import the shared function.
- Preserved the original ranking implementation and existing interfaces.
- Added dedicated unit tests using synthetic attractions and predefined relevance scores.

### Verification

| Verification | Result |
|---|---|
| Balanced ranking unit tests | 15/15 passed |
| Multi-interest regression scenarios | 12/12 passed |
| Recommendation pipeline regression scenarios | 12/12 passed |
| Independent import without neural dependencies | Passed |
| AST comparison with original implementation | Identical |

The balanced ranking unit tests completed in 0.044 seconds. The multi-interest and recommendation pipeline regression scenarios recorded average execution times of 89.96 ms and 45.71 ms respectively.

The regression scenarios use the original dataset of 114 attractions. These timings are descriptive results, not a controlled performance comparison.

### Reusable Tests and Evidence

- `tests/recommendation/test_balanced_ranking.py`
- `tests/recommendation/test_multi_interest_recommender.py`
- `tests/recommendation/test_recommendation_pipeline.py`
- `docs/week12/evidence/balanced_ranking_tests.txt`
- `docs/week12/evidence/multi_interest_regression.txt`
- `docs/week12/evidence/recommendation_pipeline_regression.txt`

### Observed Limitations

| Observation | Further investigation |
|---|---|
| Village recommendations include bazaars and religious attractions. | Specific attraction type matching |
| Nature recommendations may include destinations requiring hiking despite negative preferences. | Activity requirements and exclusion rules |
| General historical and landscape queries return nearly unrestricted recommendation sets. | Relevance scoring and threshold effectiveness |
| Peaceful-place queries include urban attractions. | Interpretation of contextual preferences |
| Traditional food recommendations include streets and bazaars. | Distinction between food establishments and general cultural attractions |

The existing regression scripts verify functional conditions but do not directly measure semantic recommendation quality. They also execute outside the standard unittest structure.

Some execution logs contain incorrectly displayed Unicode characters due to terminal encoding.

These limitations will be investigated during the controlled experiment and subsequent system improvements.

### Outcome

The ranking function can now be reused by both recommendation methods without importing neural dependencies. All 39 unit tests and regression scenarios passed.

The existing AI scoring implementation remains unchanged to preserve a consistent starting point for the controlled experiment.