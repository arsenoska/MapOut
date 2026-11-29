# MapOut – Dataset, Data Model and Baseline

## Overview

This assignment demonstrates the structured data model,
data validation and non-AI baseline of MapOut using
a synthetic dataset.

## Requirements

- Python 3
- MapOut project repository

The baseline tests use Python's standard library and
do not require external AI models or API keys.

## Running the Baseline

Open a terminal in the MapOut project root directory.

Run the following command:

    python assignments/02_dataset_and_baseline/test_baseline.py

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

- synthetic_attractions.csv — Synthetic dataset.
- data_dictionary.md — Data model and field descriptions.
- test_baseline.py — Baseline and validation tests.
- Test_Log.csv — Expected and actual test results.

## Verified Results

- Total dataset records: 20
- Valid records: 18
- Rejected records: 2
- Total tests: 12
- Passed tests: 12
- Failed tests: 0
- Test success rate: 100%

## Baseline Limitations

The baseline does not use artificial intelligence.
It relies on predefined rules and processes attractions
in dataset order without optimizing their selection.

It does not consider travel time between attractions
or detailed opening hours.