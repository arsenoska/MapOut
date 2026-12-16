# MapOut – AI-Powered Travel Itinerary Planner

MapOut is a Python-based travel planning system designed to help users explore **North Macedonia** and create personalized itineraries based on their destination, interests and available time.

Instead of simply listing attractions, MapOut combines neural recommendations with constraint-based planning to organize suitable places into practical daily schedules, considering estimated visit durations, travel times and user preferences.

The project is being developed as part of the **Introduction to Artificial Intelligence** course.

**Current status:** Week 11 local web prototype operational; FastAPI and React integration completed. Controlled AI evaluation and redistribution review remain pending.

## Project Goals

- Recommend attractions that match individual user interests.
- Understand preferences expressed in natural language.
- Support positive and negative travel preferences.
- Generate personalized multi-day itineraries.
- Consider travel distances, visit durations and daily time constraints.
- Combine neural recommendations with symbolic planning.
- Evaluate and improve recommendation quality and itinerary feasibility.

## Current Features

### Personalized Attraction Recommendations

Users select a destination, number of days, available sightseeing hours per day and personal interests.

MapOut supports three input modes:

- Predefined attraction categories.
- Natural language preferences.
- A combination of predefined categories and natural language preferences.

### Neural Recommendation System

MapOut uses the pretrained **all-MiniLM-L6-v2** sentence transformer model to represent attractions and user interests as 384-dimensional embeddings.

The recommendation system includes:

- Semantic similarity using cosine similarity.
- Hybrid scoring combining attraction similarity and category relevance.
- Exact category matching for predefined interests.
- Metadata-aware matching for specific attraction types.
- Multiple-interest ranking and balanced recommendations.
- Relevance thresholds to filter unsuitable results.
- Embedding caching to reduce repeated computation.

The current hybrid scoring configuration uses a neural weight of **0.40**, a category relevance weight of **0.60**, and a minimum relevance threshold of **0.65**. These settings were selected through experimental evaluation, balancing relevance, interest coverage and selectivity.

### Preference Understanding and Filtering

Users can express both desired and unwanted activities. For example:

> I enjoy history and nature, but I don't want to visit churches or monasteries.

MapOut extracts individual interests, separates positive and negative preferences, and filters attractions before generating recommendations.

The system supports specific attraction types, basic typo handling, religious-building exclusions, hiking-related exclusions and detection of unsupported or insufficiently represented interests.

Specific exclusions are distinguished from broader exclusions. For example, excluding churches does not automatically exclude all monasteries. Natural language processing remains partly rule-based and does not support every possible expression.

### Neuro-Symbolic Itinerary Planning

MapOut combines neural attraction recommendations with a **Constraint Satisfaction Problem (CSP)-based planner**.

The neural component identifies relevant attractions, while the symbolic component organizes them into feasible daily schedules.

The planner considers:

- Available sightseeing time per day.
- Estimated attraction visit durations.
- Walking time between locations.
- Attraction relevance and interest coverage.
- Distribution of activities across multiple days.
- Duplicate attraction prevention.
- Maximum supported transfer time and unavailable routes.

Week 10 improvements include adaptive candidate limits, improved interest coverage, revised itinerary scoring, route-metric caching and an increased search-node limit. The planner balances visit time, category coverage, walking effort and daily schedule distribution.

The search is bounded and heuristic; it does not guarantee a globally optimal itinerary.

### Walking and Driving Estimates

MapOut integrates **OpenRouteService** to obtain estimated walking and driving times and distances. Route matrices are cached to reduce repeated API requests.

Walking time is currently used for itinerary scheduling. Driving estimates are provided for comparison but are not yet used as an alternative scheduling mode.

### Hotel Starting Location

Users can optionally enter a hotel or starting location. Geocoding is used to find the location, which users can confirm, retry or skip.

When a starting location is confirmed, travel from that location to the first attraction of each day is included in planning. Return journeys are not currently included in daily scheduling.

### Input Validation and User Feedback

MapOut handles invalid destinations, invalid travel-day counts, sightseeing hours outside the supported range of 1–16 hours, invalid or duplicate categories, empty preferences, contradictory interests, rejected hotel locations, empty datasets and routing failures.

The application provides feedback when interests cannot be matched or when there are insufficient suitable attractions to fill the requested number of days. It reports planned days and warns users about incomplete itineraries and unverified visitor information.

## Attraction Dataset

During Week 10, the attraction dataset was expanded from **114 to 1,150 attractions**, increasing destination coverage from **8 to 35 destinations**.

| Dataset version | Attractions | Attributes | Destinations | Availability |
|---|---:|---:|---:|---|
| V1 – Original | 114 | 11 | 8 | Public |
| V2 – Basic | 1,150 | 11 | 35 | Public |
| V2 – Enriched | 1,150 | 22 | 35 | Stored locally |

### Data Collection and Processing

The main attraction discovery sources are OpenTripMap and OpenStreetMap. Initially, 11,013 records were collected through OpenTripMap, of which 7,513 remained after geographical filtering. Additional OpenStreetMap records supported broader geographic and category coverage.

Dataset preparation included geographical filtering, duplicate removal, attraction classification, destination assignment, boundary validation, description enrichment and visitor relevance classification.

The final expanded dataset supports 15 categories: History, Culture, Nature, Adventure, Relaxation, Food, Entertainment, Beach, Shopping, Museum, Art, Family, Archaeology, Literature and Music.

### Dataset Validation and Integration

The dataset loader and validator support both the original and enriched formats. Validation checks required fields, unique IDs, coordinates, categories, costs, visit durations and supported metadata values.

The expanded dataset passed validation with **1,150 valid attractions and zero validation warnings**. Structural validation does not establish that every visitor detail is factually verified.

The loader selects the operational V3 dataset first, followed by V2 enriched, V2 basic and the original dataset. An invalid selected dataset is rejected rather than silently replaced.

### Dataset Availability and Licensing

- Original dataset: `data/attractions.csv`
- Expanded basic dataset: `data/versions/attractions_v2_basic.csv`
- Expanded enriched dataset: `data/versions/attractions_v2_enriched.csv` (local only)

The enriched dataset contains additional descriptions, attraction types, geographic metadata, description provenance and visitor relevance indicators. It was used for the expanded-dataset recommendation, planning and system experiments.

The enriched dataset is retained locally while redistribution conditions for certain third-party content remain under review. A fresh public clone therefore cannot reproduce all expanded-dataset results without the corresponding local dataset. Access to that file is subject to applicable source conditions.

Original data providers and contributors are acknowledged in:

- [Dataset Licensing](data/LICENSE.md)
- [Data Sources and Attribution](data/ATTRIBUTION.md)

MapOut is a non-commercial academic project. Generated descriptions and estimated or unverified visitor information should not be treated as official tourism information.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Sentence Transformers / all-MiniLM-L6-v2 | Semantic embeddings and recommendations |
| NumPy | Embedding and similarity calculations |
| CSP and heuristic search | Itinerary generation |
| OpenRouteService API | Routing and travel estimates |
| Geocoding | Hotel and starting-location search |
| OpenTripMap API and OpenStreetMap | Attraction data collection |
| geoBoundaries and Shapely | Geographic boundary processing |
| CSV and JSON | Dataset and experimental data storage |
| Python unittest | Automated testing |
| Git and GitHub | Version control |

## Project Structure

| Directory / File | Description |
|---|---|
| `main.py` | Command-line application entry point |
| `data/` | Datasets, raw data, boundaries and licensing documentation |
| `assignments/` | Course assignments and supporting evidence |
| `src/dataset/` | Dataset loading and validation |
| `src/recommendation/` | Neural recommendations and preference processing |
| `src/planning/` | Baseline and neuro-symbolic itinerary planners |
| `src/routing/` | Geocoding and route calculations |
| `scripts/` | Dataset collection and processing |
| `tests/` | Component tests and validation scenarios |
| `evaluation/` | Experiments, benchmarks and comparison results |
| `docs/` | Weekly reports and supporting evidence |
| `requirements.txt` | Python dependencies |

## Running the Project

Clone the repository and select the Week 11 development branch:

```bash
git clone https://github.com/arsenoska/MapOut.git
cd MapOut
git switch week-11-development
```

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local `.env` file in the project root and configure an OpenRouteService API key:

```env
ORS_API_KEY=your_api_key
```

Never commit API keys to GitHub.

Run the application:

```bash
python main.py
```

The sentence transformer model may need to be downloaded during the first execution. Internet access is required for uncached external routing and geocoding requests.

Follow the prompts to select a destination, travel days, daily sightseeing hours, interests and an optional starting location. MapOut will recommend suitable attractions and generate a personalized itinerary.

## Testing and Evaluation

MapOut uses fixed evaluation scenarios, automated tests and manual review to assess recommendation quality, itinerary feasibility and system behavior.

### Functional Prototype Testing

The original functional prototype was evaluated using 30 normal, invalid, boundary and exceptional scenarios.

| Result | Scenarios |
|---|---:|
| Passed on first execution | 28 |
| Passed after corrections | 2 |
| Remaining failed scenarios | 0 |
| Total | 30 |

The two corrected issues were a missing upper limit for daily sightseeing hours and missing empty-dataset handling. Both affected scenarios passed individually after correction. The Week 3 test log and 21 supporting screenshots document these tests.

### Week 9 – Neuro-Symbolic Planner Evaluation

The original CSP planner and neuro-symbolic planner were compared using ten fixed scenarios and the original 114-attraction dataset.

| Metric | Original CSP | Neuro-symbolic |
|---|---:|---:|
| Feasible itineraries | 10/10 | 10/10 |
| Usable itineraries | 6/10 | 10/10 |
| Average interest coverage | 100% | 100% |
| Detected exclusion violations | 8 | 0 |
| Average time utilization | 80.93% | 83.67% |

The neuro-symbolic approach improved preference compliance and itinerary usability in these scenarios. Its average category relevance was lower than the original CSP planner (88.39% compared with 100%), demonstrating a trade-off between broader semantic recommendations and strict category matching.

### Week 10 – Recommendation Evaluation

Week 10 experiments evaluated dataset versions, metadata-aware matching, hybrid scoring weights, relevance thresholds and unseen user queries. A total of 912 query/configuration evaluations were completed across baseline, tuning and verification stages; these are not 912 independent user queries.

The initial dataset-version comparison produced the following results:

| Dataset | Precision@5 | Precision@10 | Interest coverage |
|---|---:|---:|---:|
| V1 – Original | 76.67% | 66.67% | 100% |
| V2 – Basic | 88.33% | 89.17% | 100% |
| V2 – Enriched | 88.33% | 87.50% | 100% |

These results use the evaluation's category-based relevance criteria, rather than independent human relevance judgments. Dataset size, content and coverage changed together, so the comparison does not isolate the effect of dataset size alone.

Parameter tuning evaluated six hybrid weights and five relevance thresholds. The selected configuration uses a neural weight of 0.40 and a threshold of 0.65.

In the final unseen-query verification on the enriched dataset, the previous and selected weights both achieved 84% Precision@5. Precision@10 changed from 81% to 79%, while the selected configuration achieved 90% interest coverage. The selected configuration was not superior on every metric.

### Week 10 – Itinerary Planner Optimization

Four planner configurations were evaluated on ten fixed scenarios using the expanded enriched dataset.

| Metric | Baseline | Improved V1 | Improved V2 | Improved V3 |
|---|---:|---:|---:|---:|
| Average interest coverage | 88.33% | 88.33% | 100% | 100% |
| Average time utilization | 75.61% | 80.43% | 72.33% | 78.73% |
| Average attractions selected | 7.0 | 6.5 | 7.2 | 7.7 |
| Feasible itineraries | 10/10 | 10/10 | 10/10 | 10/10 |
| Search-limit hits | 0 | 3 | 4 | 0 |

The final configuration improved average interest coverage by 11.67 percentage points and time utilization by 3.12 percentage points compared with the baseline. No daily time, duplicate-attraction or transfer-constraint violations were detected in these ten scenarios.

The final version prioritizes interest coverage and feasible scheduling. It does not outperform every previous version on walking distance, daily balance or time utilization. The planned 80% average time-utilization target was not reached by the final version. Improved V2 also changed recommendation scoring, so the comparison includes changes beyond the planner itself.

### Week 10 – System Evaluation

The integrated system was evaluated using 15 scenarios covering normal preferences, exclusions, insufficient attractions, unsupported interests and contradictory requests.

| Result | Value |
|---|---:|
| Automatic checks passed | 15/15 |
| Non-empty itineraries | 12 |
| Expected empty results | 3 |
| Detected daily time violations | 0 |
| Detected duplicate attractions | 0 |
| Detected destination violations | 0 |
| Detected transfer violations | 0 |
| Average interest coverage (non-empty cases) | 95.83% |
| Average time utilization (non-empty cases) | 72.19% |

Scenario-level manual review identified additional limitations involving religious-site exclusions, hiking requirements, missing food attractions, possible overlapping records and uncertain visitor access.

The exclusion rules were improved to distinguish broad religious-building exclusions from specific attraction types and to identify additional hiking-dependent attractions. A warning was added for itineraries with unfilled days.

Passing automatic checks indicates compliance with the tested criteria, not complete real-world itinerary correctness. The manual review was scenario-level rather than a completed independent relevance annotation of every recommendation.

### Automated Regression Tests

Week 10 testing included separate successful runs of:

| Test suite | Tests passed |
|---|---:|
| Dataset loading and validation | 32 |
| Recommendation and exclusion regression tests | 40 |
| CSP and neuro-symbolic planning tests | 15 |

Run the individual unittest suites from the project root:

```bash
python -m unittest discover -s tests/dataset -v
python -m unittest discover -s tests/recommendation -v
python -m unittest discover -s tests/planning -v
```

Some dataset-specific tests may be skipped when the local expanded files are unavailable. Historical component scripts can also be executed separately.

### Evaluation Commands

```bash
python -m evaluation.planning.benchmark_csp
python -m evaluation.recommendation.evaluate_hybrid_weights
python -m evaluation.neuro_symbolic.compare_planners
python -m evaluation.neuro_symbolic.compare_planners --thresholds
python -m evaluation.recommendation.verify_recommendations
python -m evaluation.planning.evaluate_planner
python -m evaluation.system.evaluate_system
```

Evaluation scripts may require specific dataset versions, model files, routing credentials and cached data. Public summary results and historical comparisons are available in `evaluation/`. Detailed local outputs containing third-party attraction data are not all publicly distributed.

## Security, Privacy and Responsible Use

- API keys are stored locally in `.env` and excluded from version control.
- User input is validated before planning.
- The current application does not require user accounts or maintain a user profile database.
- External geocoding and routing services receive the location information required for their calculations.
- Attraction coverage differs between destinations and categories, which may affect recommendation quality.
- Generated itineraries require human review before use. Opening hours, admission prices, accessibility, seasonal conditions and travel requirements should be checked independently.

MapOut is intended to support travel decisions, not replace official visitor information or guarantee safe access to every recommended location.

## Current Limitations

- The expanded dataset has uneven geographic and category coverage; some destinations lack suitable attractions for particular interests.
- Some attraction records may overlap or contain incomplete or unverified descriptions.
- Natural language extraction is partly rule-based. Broad requests, daily dining requirements and complex constraints are not consistently supported.
- Exclusion filtering may miss indirect references, ambiguous religious sites or difficult hiking access.
- Semantic recommendations may occasionally include less relevant attractions.
- Opening hours and seasonal availability are incorporated using local operational records, many of which are estimated. Reservations and accessibility are not fully modeled.
- Admission prices and visit durations are incomplete or estimated. The planner does not enforce a trip budget.
- Walking is the current scheduling mode; driving estimates are informational.
- Hotel searches and routing estimates depend on external services and may be inaccurate or unavailable.
- Daily schedules may be uneven or incomplete when suitable attractions are limited.
- Bounded heuristic search does not guarantee global optimality.
- The local enriched dataset is required to reproduce the expanded-dataset experiments; public redistribution remains under review.
- Evaluation uses limited fixed scenarios and category-based metrics rather than a large independent user study.
- The CLI and local web interface are available; public deployment and comprehensive frontend error handling remain pending.

## Week 11 — Web prototype and operational planning

- Removed repeated interest scoring and introduced shared atomic JSON storage and checkpoint recovery.
- Integrated local `data/versions/attractions_v3_enriched.csv` and `data/operations/` for 1,150 attractions across 35 destinations.
- Added travel dates, daily start times, seasonal opening windows, waiting time and estimated admission totals. Optional spending is excluded; no budget constraint is enforced.
- Shared trip service supports CLI and FastAPI. The web API does not yet support hotel starting locations.
- React/TypeScript frontend supports live planning, destination exploration, attraction guides and itinerary maps. Map lines indicate stop order, not actual road geometry.

### Run the web prototype

From the backend root, after installing requirements and configuring ORS:

```bash
python -m uvicorn api:app --reload
```

API documentation: http://127.0.0.1:8000/docs

Frontend: https://github.com/arsenoska/MapOut-Frontend (private; authorized access required). In the frontend root run `npm ci`, configure `.env` with `VITE_MAPOUT_MODE=live` and `VITE_MAPOUT_API_URL=http://127.0.0.1:8000`, then run `npm run dev`. Open http://localhost:3000.

The V3 dataset and operational tables remain local pending redistribution review. A fresh clone cannot reproduce the complete operational prototype without authorized access to these files. The frontend contains provisional imagery and preview data; do not publish before review.

### Week 11 verification

70 targeted backend regression checks passed, three attraction API checks passed, and frontend TypeScript validation and production build passed. Recommendation regression scenarios used the original dataset; operational validation covered all 1,150 records. See [test summary](docs/week11/test_summary.md).

## Future Development

Week 12 priorities: controlled AI versus non-AI experiment (Assignment 5), licensing and attribution, verified photographs, route geometry, error handling, broader testing, deployment and final prototype (Assignment 6). Week 13: defence.

## Project Status

Functional local web prototype completed for the revised Week 11 scope. The project remains an academic prototype, not a deployed or fully verified tourism service.
