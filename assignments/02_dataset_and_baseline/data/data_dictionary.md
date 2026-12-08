# MapOut – Data Dictionary and Data Model

## 1. Data Model

MapOut uses a structured CSV dataset to store tourist
attractions. Each row represents an attraction, while
each column represents a specific attribute.

The synthetic dataset contains 20 records across three
fictional destinations and follows the same structure
as the main MapOut dataset.

## 2. Data Dictionary

| Field | Data Type | Description | Validation Rule | Example |
|---|---|---|---|---|
| id | Integer | Unique attraction identifier | Positive and unique | 1 |
| name | String | Name of the attraction | Non-empty | Test History Museum |
| city | String | Destination of the attraction | Non-empty | Test City |
| region | String | Region where the attraction is located | Non-empty | Test Region |
| categories | List of strings | Categories describing the attraction | Recognized categories only | History, Museum |
| latitude | Float | Geographical latitude | Between -90 and 90 | 41.10 |
| longitude | Float | Geographical longitude | Between -180 and 180 | 21.10 |
| estimated_cost_eur | Float or None | Estimated visit cost in euros | Non-negative or unknown | 5.0 |
| visit_duration_min | Integer | Estimated visit duration in minutes | Greater than zero | 60 |
| availability | String | General availability of the attraction | Non-empty | Year-round |
| source | String | Origin of the attraction data | Non-empty | Synthetic test data |

## 3. Data Preprocessing

The dataset is processed using the existing MapOut
validation module.

The preprocessing steps include:

- Checking for missing required values.
- Converting identifiers and durations into integers.
- Converting coordinates and known costs into floats.
- Converting category values into lists.
- Checking whether categories are recognized.
- Validating geographical coordinate ranges.
- Detecting and rejecting duplicate identifiers.
- Rejecting negative costs and invalid visit durations.
- Representing unknown costs as None.

## 4. Validation Results

| Metric | Result |
|---|---:|
| Total records | 20 |
| Valid records | 18 |
| Rejected records | 2 |
| Validation warnings | 2 |
| Records with unknown cost | 1 |

The two rejected records contain a duplicate identifier
and an invalid zero visit duration.

The record with an unknown cost remains in the validated
dataset but is excluded by the baseline itinerary planner.

## 5. Data Storage

The dataset is stored in CSV format. Categories are
stored as pipe-separated values and converted into
lists during preprocessing.

A relational database is not required for the current
baseline implementation.