# MapOut – Dataset, Data Model and Baseline

## Overview

This assignment focuses on the structured data model,
data preprocessing, validation and non-AI baseline of
MapOut using a synthetic dataset.

The baseline provides a reference for evaluating the
improvements introduced by AI in later stages of the project.

## Requirements

- Python 3
- MapOut project repository

The baseline tests use Python's standard library and
do not require external AI models or API keys.

## Running the Baseline

Open a terminal in the MapOut project root directory
and run:

```bash
python assignments/02_dataset_and_baseline/tests/test_baseline.py
```

## Data Model

The synthetic dataset contains 20 attraction records
across three fictional destinations.

The data schema defines the required fields, data types
and validation constraints. The data dictionary explains
the purpose and meaning of each field.

Data preprocessing handles missing values, invalid
records and duplicate identifiers.

## Baseline Functionality

The baseline generates itineraries using predefined rules
based on:

- Selected destination
- User interests
- Available budget
- Available sightseeing time

Attractions are processed sequentially and included
when they satisfy the specified constraints.

## Assignment Files

### Documentation

- [Assignment Report](Report.pdf)
- [Presentation](Presentation.pdf)
- [Weekly Progress Report](Progress_Report.pdf)

### Dataset and Data Model

- [Synthetic Dataset](data/synthetic_attractions.csv)
- [Data Schema](data/schema.json)
- [Data Dictionary](data/data_dictionary.md)

### Testing

- [Baseline Testing Script](tests/test_baseline.py)
- [Test Log – CSV](tests/Test_Log.csv)
- [Test Log – Excel](tests/Test_Log.xlsx)

### Evidence

- [Screenshots](evidence/)

## Verified Results

| Metric | Result |
|---|---:|
| Total dataset records | 20 |
| Valid records | 18 |
| Rejected records | 2 |
| Total tests | 12 |
| Passed tests | 12 |
| Failed tests | 0 |
| Test success rate | 100% |

## Related Weekly Development

The following weekly development activities provide additional documentation related to dataset preparation, data validation, baseline implementation and testing.

| Week | Related Development | Documentation |
|---|---|---|
| Week 4 | Problem representation, initial attraction dataset, structured data representation, data loading and validation. | [Week 4 Documentation](../../reports/week4/) |
| Week 5 | Dataset expansion, initial baseline implementation and functional testing. | [Week 5 Documentation](../../reports/week5/) |
| Week 8 | Further dataset development, automated testing and verification of system functionality. | [Week 8 Documentation](../../reports/week8/) |

These activities document the continued development of the dataset and testing methods beyond the initial synthetic dataset and non-AI baseline presented in this assignment.


## Baseline Limitations

The baseline does not use artificial intelligence.
It relies on predefined rules and processes attractions
in dataset order without optimising their selection.

It does not consider travel time between attractions
or detailed opening hours.

These limitations provide a starting point for further
development and evaluation of the AI-powered system.
