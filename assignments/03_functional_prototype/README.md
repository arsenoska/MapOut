# Week 3 – Functional Prototype

## Objective

The objective of Week 3 is to demonstrate a functional prototype of MapOut by integrating AI-based attraction recommendations with constraint-based itinerary planning into a complete workflow.

## Implemented Functionality

- Three preference input modes: predefined categories, natural language and combined mode.
- AI-based recommendations using the pretrained `all-MiniLM-L6-v2` model.
- Hybrid relevance scoring and preference filtering.
- Constraint-based itinerary planning using bounded beam search.
- Walking and driving estimates through OpenRouteService.
- Optional accommodation as a starting location.
- Input validation and error handling.
- Personalised multi-day itinerary generation.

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

Both affected scenarios were successfully retested. A complete regression test after the corrections has not yet been documented.

## Deliverables

| File or folder | Description |
|---|---|
| `diagrams/` | System architecture diagram in PNG and editable Draw.io formats. |
| `evidence/` | 21 screenshots documenting functionality and testing. |
| `Week3_Test_Log.csv` | Functional test results in CSV format. |
| `Week3_Test_Log.xlsx` | Functional test results in Excel format. |
| `MirjanaArsenoska_Week3_Report.pdf` | Weekly progress report. |
| `MirjanaArsenoska_Week3_Presentation.pdf` | Presentation summarising implementation, testing and results. |
| `MirjanaArsenoska_Week3_Demo.mp4` | Short video demonstrating the functional prototype. |

## Running the Prototype

Follow the installation and API configuration instructions in the [main project README](../../README.md).

Run the application from the project root using:

```bash
python main.py
```

## Current Limitations

- Limited coverage of 114 attractions in the active dataset.
- Difficulties interpreting complex or ambiguous preferences.
- Limited balance between multiple interests.
- Budget and opening hours are not enforced as planning constraints.
- Dependence on external routing and geocoding services.
- Command-line interface.

## Next Steps

Week 4 will focus on:

- Expanded dataset review and integration, subject to licensing requirements.
- Recommendation accuracy and interest coverage.
- Itinerary quality and constraint satisfaction.
- Performance evaluation and error analysis.
- Presentation of evaluation results through tables and graphs.