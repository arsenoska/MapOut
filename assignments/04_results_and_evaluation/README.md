
# Assignment 4 – Results, Metrics, and Evaluation

## Objective

The objective of this assignment is to evaluate the quality and performance of MapOut using measurable results, improve the attraction dataset, optimise the recommendation and planning approaches, and identify system errors and limitations.

## Completed Work

- Expanded the dataset from 114 to 1,150 attractions across 35 destinations in North Macedonia.
- Performed structural validation of the expanded dataset.
- Evaluated recommendation performance across different dataset versions.
- Optimised neural similarity and category relevance weights.
- Compared the original and neuro-symbolic CSP planners.
- Evaluated four itinerary planner versions.
- Conducted 15 system evaluation scenarios.
- Identified and corrected system errors.
- Completed 89 regression tests.
- Prepared evaluation results, comparison tables, graphs and supporting evidence.

## Dataset Expansion and Evaluation

| Metric | Original Dataset | Expanded Dataset |
|---|---:|---:|
| Attractions | 114 | 1,150 |
| Destinations | 8 | 35 |

All 1,150 attraction records passed structural validation. Two versions of the expanded dataset were prepared: a basic version and an enriched version.

### Recommendation Performance

| Metric | Original | Basic | Enriched |
|---|---:|---:|---:|
| Precision@5 | 76.67% | 88.33% | 88.33% |
| Precision@10 | 66.67% | 89.17% | 87.50% |
| Interest coverage | 100% | 100% | 100% |
| Average execution time | 61.89 ms | 370.75 ms | 378.81 ms |

The expanded dataset improved recommendation relevance but increased processing time. The basic dataset achieved slightly higher Precision@10 than the enriched dataset.

Individual attraction details still require further verification.

## Recommendation System Evaluation

Different recommendation configurations were evaluated to determine whether the previous settings were still suitable for the expanded dataset.

| Parameter / Metric | Previous Configuration | Selected Configuration |
|---|---:|---:|
| Neural similarity weight | 20% | 40% |
| Category relevance weight | 80% | 60% |
| Relevance threshold | 0.65 | 0.65 |
| Precision@5 | 84% | 84% |
| Precision@10 | 81% | 79% |
| Interest coverage | 90% | 90% |
| Exclusion violations | 0 | 0 |
| Average execution time | 448 ms | 437 ms |

The selected configuration gives more importance to natural language preferences while maintaining similar recommendation quality.

However, Precision@10 decreased slightly. Recommendation relevance was measured using attraction categories rather than real user ratings.

## Planning System Evaluation

### Original CSP vs. Neuro-Symbolic CSP

Both planning approaches were evaluated using the original dataset of 114 attractions and the same ten travel scenarios.

| Metric | Original CSP | Neuro-Symbolic CSP |
|---|---:|---:|
| Average attractions | 6.4 | 6.8 |
| Category relevance | 100% | 88.39% |
| Interest coverage | 100% | 100% |
| Exclusion violations | 8 | 0 |
| Feasible itineraries | 10/10 | 10/10 |
| Usable itineraries | 6/10 | 10/10 |
| Time utilisation | 80.93% | 83.67% |

The neuro-symbolic approach eliminated exclusion violations and improved itinerary usability and time utilisation, although category relevance decreased.

### Itinerary Planner Optimisation

Four planner versions were evaluated using the same ten travel scenarios.

| Planner Version | Interest Coverage | Time Utilisation |
|---|---:|---:|
| Original | 88.33% | 75.61% |
| V1 | 88.33% | 80.43% |
| V2 | 100% | 72.33% |
| V3 (Selected) | 100% | 78.73% |

### Final Planner Results

| Metric | Original Planner | Selected Planner |
|---|---:|---:|
| Interest coverage | 88.33% | 100% |
| Time utilisation | 75.61% | 78.73% |
| Average attractions | 7 | 7.7 |
| Average execution time | 361 ms | 119 ms |
| Feasible itineraries | 10/10 | 10/10 |
| Daily time constraint violations | 0 | 0 |

V3 was selected because it provided a better balance between interest coverage and time utilisation while improving execution time.

Although the target of 80% time utilisation was not reached, representing the user's interests was prioritised.

## Functional Demonstration

The improved system was demonstrated using the following travel scenario:

| Input | Value |
|---|---|
| Destination | Ohrid |
| Number of days | 2 |
| Sightseeing hours per day | 5 |
| Preference input mode | Combined mode |
| Selected interests | History, Nature |
| Exclusions | Churches and monasteries |
| Starting location | Not provided |

### Generated Results

| Metric | Result |
|---|---:|
| Total attractions | 8 |
| Available sightseeing time | 600 minutes |
| Total visit time | 420 minutes |
| Estimated walking time | 65.1 minutes |
| Total required time | 485.1 minutes |
| Time utilisation | 80.85% |
| Interest coverage | 100% |
| Daily time constraint violations | 0 |
| Exclusion violations | 0 |

The system generated a two-day itinerary representing both requested interests while respecting the available sightseeing time and negative preferences.

## System Testing

A total of 15 system evaluation scenarios were conducted, covering normal, boundary and exceptional situations.

All 15 automatic scenario checks passed without execution errors. Three scenarios correctly returned no itinerary because the user requests could not be satisfied.

### Regression Testing

| Component | Total Tests | Passed | Failed |
|---|---:|---:|---:|
| Dataset | 33 | 33 | 0 |
| Recommendation | 41 | 41 | 0 |
| Planning | 15 | 15 | 0 |
| **Total** | **89** | **89** | **0** |

All 89 regression tests passed, achieving a 100% pass rate.

The updated Excel test log contains:

- 89 regression test results.
- 15 system evaluation scenarios.
- 8 manual test records.
- 88 attraction review records for further assessment.

## Error Analysis and Corrections

| Identified Problem | Correction / Status |
|---|---|
| Religious attraction filtering | Improved exclusion rules for religious attractions. |
| Negative preference recognition | Corrected preference parsing and added a regression test. |
| Hiking restrictions | Improved hiking-related filtering. |
| Insufficient attractions | Added warnings and suggestions for incomplete itineraries. |
| Dataset selection | Improved dataset fallback behaviour. |
| Attraction information display | Corrected admission price display and added attraction descriptions. |
| Missing attractions and potential duplicates | Further dataset improvements required. |

Manual inspection revealed problems that were not detected by the automatic scenario checks.

Regression testing was performed after the final corrections to verify that the existing functionality continued to work correctly.

## Related Weekly Development

The evaluation and improvements presented in this assignment were developed progressively throughout several chronological weeks of the project.

| Development week | Contribution |
|---|---|
| [Week 8](../../docs/week8/) | Automated testing, planner comparison, improved daily scheduling and evaluation of the existing planning approach. |
| [Week 9](../../docs/week9/) | Dataset collection and enrichment, hybrid recommendation weight evaluation and comparison of the original and neuro-symbolic planning approaches. |
| [Week 10](../../docs/week10/) | Dataset expansion and validation, recommendation parameter optimisation, planner evaluation, system testing and error analysis. |

Further implementation details, technical decisions, experimental results and supporting evidence are available in the corresponding weekly development reports.

Selected screenshots from these development stages are also included in the [additional development evidence](evidence/development/) folder.

## Supporting Evidence

The assignment includes 17 screenshots:

- 9 screenshots documenting dataset validation, recommendation evaluation, itinerary generation, system corrections and regression testing.
- 8 additional screenshots documenting the evaluation and development of individual system components.

### Additional Development Evidence

| Evidence | Description |
|---|---|
| [Week 8 – Automated tests](evidence/development/week8_automated_tests.png) | Automated testing of system functionality. |
| [Week 8 – Planner comparison](evidence/development/week8_planner_comparison.png) | Comparison of earlier planning approaches. |
| [Week 9 – Hybrid weight evaluation](evidence/development/week9_hybrid_weight_evaluation.png) | Evaluation of neural similarity and category relevance weights. |
| [Week 9 – Neuro-symbolic evaluation](evidence/development/week9_neuro_symbolic_evaluation.png) | Comparison of original and neuro-symbolic planning approaches. |
| [Week 10 – Validator tests](evidence/development/week10_validator_test_results.png) | Automated testing of dataset validation. |
| [Week 10 – Parameter optimisation](evidence/development/week10_parameter_optimization.png) | Evaluation of recommendation parameters. |
| [Week 10 – Planner baseline evaluation](evidence/development/week10_planner_baseline_evaluation.png) | Initial planner performance before optimisation. |
| [Week 10 – Final planner evaluation](evidence/development/week10_final_planner_evaluation.png) | Evaluation of the selected planner version. |

## Deliverables

| File or folder | Description |
|---|---|
| [Report.pdf](Report.pdf) | Detailed assignment report covering evaluation methods, experimental results, testing, error analysis and limitations. |
| [Presentation.pdf](Presentation.pdf) | Presentation summarising the evaluation process and main findings. |
| [Progress_Report.pdf](Progress_Report.pdf) | Short progress report documenting completed work, decisions, problems and next objectives. |
| [evidence/](evidence/) | Evaluation screenshots, regression testing results and additional development evidence. |
| [Test_Log.csv](tests/Test_Log.csv) | Automated regression test results in CSV format. |
| [Test_Log.xlsx](tests/Test_Log.xlsx) | Regression results, system evaluation scenarios, attraction review records and manual tests in Excel format. |
| [Manual_Test_Log.csv](tests/Manual_Test_Log.csv) | Additional manual test results. |

## Evaluation Resources

Detailed evaluation scripts, experimental results and comparison reports are available in the following directories:

| Directory | Description |
|---|---|
| [evaluation/neuro_symbolic/](../../evaluation/neuro_symbolic/) | Original and neuro-symbolic planner comparisons. |
| [evaluation/recommendation/week10/](../../evaluation/recommendation/week10/) | Dataset comparisons, parameter optimisation and recommendation verification. |
| [evaluation/planning/week10/](../../evaluation/planning/week10/) | Planner baseline, optimisation experiments and final comparisons. |
| [evaluation/system/week10/](../../evaluation/system/week10/) | System evaluation results and attraction review records. |

## Source Code and Reproducibility

The implementation described in this assignment corresponds to the evaluated system after dataset expansion, recommendation optimisation, planner improvements and final regression testing.

**Evaluation version:** [Assignment 4 – Source Code](https://github.com/arsenoska/MapOut/tree/6d0222e)

**Commit:** `6d0222e`

This version preserves the implementation corresponding to the assignment, including the final corrections and regression testing scripts.

The main branch may contain subsequent project improvements and produce different results from those documented in this assignment.

The basic expanded dataset is publicly available. The enriched dataset used during the final evaluation remains stored locally because its redistribution conditions require clarification.

Access to the enriched dataset is required to reproduce the exact evaluation results obtained using that version.

## Running the System

Use the source code version linked above to reproduce the Assignment 4 implementation.

Follow the installation and API configuration instructions in the [project README](https://github.com/arsenoska/MapOut/blob/6d0222e/README.md).

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Configure the OpenRouteService API key in the `.env` file.

Run the application from the project root:

```bash
python main.py
```

The pretrained neural recommendation model may need to be downloaded during the first execution.

### Reproducing the Test Logs

Generate the automated regression test log:

```bash
python tests/generate_test_log.py
```

Install the library required for Excel export:

```bash
python -m pip install openpyxl
```

Generate the Excel test workbook:

```bash
python tests/export_test_log.py
```

On Windows, `py` can be used instead of `python` if required.

## Current Limitations

- Incomplete attraction information and potential duplicate records.
- Limited support for complex natural language preferences.
- Opening hours, seasonal availability and accessibility are not enforced as planning constraints.
- Itinerary scheduling uses walking times, while driving times are informational.
- Admission prices, visit durations and travel estimates require further verification.
- Dependence on external routing and geocoding services.
- Command-line interface.
- Recommendation relevance is evaluated using attraction categories rather than formal user studies.

## Responsible Use

- Users can review detected interests, exclusions and generated itineraries.
- Unsuitable itineraries can be regenerated by adjusting user preferences.
- Starting location information is optional and may be processed by external routing services.
- Admission prices, opening hours, accessibility and travel estimates should be verified before travelling.
- External API keys must not be published in the repository.
- Dataset collection and distribution must respect relevant licensing conditions.
- Generated itineraries are recommendations rather than guaranteed travel schedules.

## Next Steps

Assignment 5 will focus on:

- Controlled comparison of the AI-based system and the non-AI baseline using the same dataset, scenarios and evaluation metrics.
- Further dataset verification and improvement.
- Improved natural language preference recognition.
- Integration of opening hours and seasonal availability into itinerary planning.
- Improved accessibility and transportation handling.
- Repeated evaluation experiments and regression testing.

## Project Repository

[MapOut – AI-Powered Travel Planner](https://github.com/arsenoska/MapOut)
