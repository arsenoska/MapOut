# Assignment 3 – Functional Prototype Development

## Objective

The objective of this assignment is to demonstrate a functional prototype of MapOut by integrating AI-based attraction recommendations with constraint-based itinerary planning into a complete workflow, from user input to personalised itinerary generation.

## Implemented Functionality

- Command-line prototype using a dataset of 114 tourist attractions across North Macedonia.
- Three preference input modes: predefined categories, natural language and combined mode.
- AI-based recommendations using the pretrained `all-MiniLM-L6-v2` model.
- Hybrid relevance scoring and preference filtering.
- Constraint-based itinerary planning using bounded beam search.
- Walking and driving estimates through OpenRouteService.
- Optional accommodation or address as a starting location.
- Input validation and error handling.
- Personalised multi-day itinerary generation.

## Functional Demonstration

The prototype was demonstrated using the following travel scenario:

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
| Total attractions | 9 |
| Available sightseeing time | 600 minutes |
| Total visit time | 420 minutes |
| Estimated walking time | 50 minutes |
| Total required time | 470 minutes |
| Time utilisation | 78.33% |
| Daily time constraint violations | 0 |
| Exclusion violations | 0 |

The system successfully generated a two-day itinerary while respecting the available sightseeing time and recognised exclusions.

However, historical and cultural attractions dominated the itinerary, indicating that the balance between multiple interests could be improved.

## Functional Testing

A total of 30 functional test scenarios were conducted, covering valid, invalid, incomplete and unexpected conditions.

| Metric | Result |
|---|---:|
| Total test scenarios | 30 |
| Passed on first attempt | 28 |
| Passed after correction | 2 |
| Remaining recorded failures | 0 |
| Initial pass rate | 93.33% |
| Final recorded pass rate | 100% |

Two technical problems were identified and corrected:

- Acceptance of unrealistic daily sightseeing hours.
- Incorrect handling of an empty attraction dataset.

Daily sightseeing hours were restricted to a range of 1–16 hours. Empty datasets are now handled by displaying an informative message and terminating the application.

Both affected scenarios were successfully retested. A complete regression test after the corrections has not yet been documented.

## Related Weekly Development

The functional prototype presented in this assignment was developed progressively throughout several chronological weeks of the project.

| Development week | Contribution |
|---|---|
| [Week 3](../../reports/week3/) | Initial system architecture and workflow design. |
| [Week 4](../../reports/week4/) | Search problem representation and preparation of the initial dataset. |
| [Week 6](../../reports/week6/) | Implementation of constraint satisfaction, backtracking, multi-day itinerary planning and routing integration. |
| [Week 7](../../reports/week7/) | Search optimisation and completion of the functional MVP. |
| [Week 8](../../reports/week8/) | Improved daily scheduling, starting location integration, walking and driving estimates, and automated testing. |
| [Week 9](../../reports/week9/) | Neural recommendations, natural language preference processing and integration of the neuro-symbolic approach. |

Further implementation details, technical decisions, identified problems, testing results and supporting evidence are available in the corresponding weekly development reports.

Selected screenshots from these development stages are also included in the [additional development evidence](evidence/development/) folder.

## Supporting Evidence

The assignment includes 27 screenshots:

- 21 screenshots documenting functional testing, preference analysis, itinerary generation, input validation and error handling.
- 6 additional screenshots documenting the development and testing of individual system components.

### Additional Development Evidence

| Evidence | Description |
|---|---|
| [Week 6 – Routing tests](evidence/development/week6_routing_tests.png) | Walking and driving routing tests. |
| [Week 7 – Functional MVP](evidence/development/week7_functional_mvp.png) | Earlier functional itinerary planning prototype. |
| [Week 8 – Automated tests](evidence/development/week8_automated_tests.png) | Automated testing of system functionality. |
| [Week 9 – Neural recommendations](evidence/development/week9_neural_recommendations.png) | Neural recommendation results and relevance scores. |
| [Week 9 – User preferences](evidence/development/week9_user_preferences.png) | Natural language preference analysis and exclusions. |
| [Week 9 – Personalised recommendations](evidence/development/week9_personalized_recommendations.png) | Personalised recommendations using combined preference input. |

## Deliverables

| File or folder | Description |
|---|---|
| [Report.pdf](Report.pdf) | Detailed assignment report covering implementation, architecture, testing, results and limitations. |
| [Presentation.pdf](Presentation.pdf) | Presentation summarising the functional prototype and testing results. |
| [Progress_Report.pdf](Progress_Report.pdf) | Short progress report documenting completed work, decisions, problems and next objectives. |
| [Demo.mp4](Demo.mp4) | Short video demonstrating the functional prototype. |
| [diagrams/](diagrams/) | System architecture diagram in PNG and editable Draw.io formats. |
| [evidence/](evidence/) | Functional testing screenshots and additional development evidence. |
| [Test_Log.csv](tests/Test_Log.csv) | Functional test results in CSV format. |
| [Test_Log.xlsx](tests/Test_Log.xlsx) | Functional test results in Excel format. |

## Source Code and Reproducibility

The implementation described in this assignment corresponds to the functional prototype developed before the expanded dataset integration and further optimisation.

**Prototype version:** [Assignment 3 – Source Code](https://github.com/arsenoska/MapOut/tree/4c51168)

**Commit:** `4c51168`

This version preserves the implementation corresponding to the assignment, including the corrections identified during functional testing.

The main branch contains subsequent project improvements and may produce different results from those documented in this assignment.

## Running the Prototype

Use the source code version linked above to reproduce the Assignment 3 prototype.

Follow the installation and API configuration instructions in the [prototype README](https://github.com/arsenoska/MapOut/blob/4c51168/README.md).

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

## Current Limitations

- Limited coverage of 114 attractions in the active dataset.
- Difficulties interpreting complex or ambiguous natural language preferences.
- Limited balance between multiple user interests.
- Incomplete attraction information.
- Budget and opening hours are not enforced as planning constraints.
- Dependence on external routing and geocoding services.
- Command-line interface.

## Responsible Use

- Users can review detected interests, exclusions and generated itineraries.
- Starting location information is optional and requires user confirmation.
- Admission prices and travel times are estimates and should be verified before travelling.
- External API keys must not be published in the repository.
- Generated itineraries are recommendations rather than guaranteed travel schedules.

## Next Steps

Assignment 4 will focus on:

- Expanded dataset review and integration, subject to licensing requirements.
- Recommendation accuracy and interest coverage.
- Comparison of recommendation and planning approaches.
- Itinerary quality, time utilisation and constraint satisfaction.
- Execution time and performance evaluation.
- Error analysis and investigation of identified limitations.
- Presentation of evaluation results through tables and graphs.

## Project Repository

[MapOut – AI-Powered Travel Planner](https://github.com/arsenoska/MapOut)
