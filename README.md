# MapOut – AI-Powered Travel Itinerary Planner

MapOut is a Python-based travel planning project designed to help users explore **North Macedonia** and create personalized itineraries based on their interests, destination, and available time.

The goal of MapOut is to make travel planning easier by recommending suitable attractions and organizing them into practical daily schedules. Instead of simply listing places to visit, MapOut considers user preferences, travel time, distances, and scheduling constraints when building an itinerary.

The project is being developed as part of the **Introduction to Artificial Intelligence** course.

## Project Goals

MapOut aims to:

- Recommend attractions that match the user's interests.
- Understand user preferences expressed in natural language.
- Create personalized itineraries for different destinations in North Macedonia.
- Organize attractions across multiple days based on available time.
- Consider travel time and distance between attractions.
- Support different transportation options.
- Combine neural recommendations with constraint-based itinerary planning.

## Current Features

### Personalized Attraction Recommendations

Users can choose a destination, number of days, available hours per day, and personal interests.

MapOut supports three ways of entering interests:

- Selecting predefined attraction categories.
- Describing interests in natural language.
- Combining predefined categories with natural language preferences.

### Neural Recommendation System

MapOut uses the pretrained **all-MiniLM-L6-v2** sentence transformer model to understand user interests and recommend relevant attractions.

The recommendation system uses:

- Sentence embeddings to represent attractions and user preferences.
- Cosine similarity to measure semantic relevance.
- Hybrid scoring that combines attraction similarity with category relevance.
- Embedding caching to avoid unnecessary calculations.
- Relevance thresholds to filter unsuitable recommendations.

### Preference Understanding and Filtering

Users can describe what they would like to visit and what they would prefer to avoid.

For example:

> I enjoy history and nature, but I don't want to visit churches or monasteries.

MapOut separates positive and negative preferences, identifies individual interests, and excludes attractions that match unwanted preferences.

The system also supports multiple-interest recommendations, basic typo handling for exclusions, and detection of interests for which the current dataset has insufficient matches.

### Neuro-Symbolic Itinerary Planning

MapOut combines neural attraction recommendations with a **Constraint Satisfaction Problem (CSP)-based planner**.

The neural component identifies relevant attractions, while the symbolic planning component organizes them into feasible daily itineraries.

The planner considers:

- Available time each day.
- Estimated attraction visit durations.
- Travel time between locations.
- Attraction relevance to user interests.
- Coverage of multiple interests.
- Distribution of activities across multiple days.

The planner uses a bounded heuristic search rather than guaranteeing a globally optimal solution.

### Walking and Driving Estimates

MapOut integrates **OpenRouteService** to calculate estimated walking and driving times and distances between attractions.

Walking time is currently included in the daily scheduling calculations to help keep itineraries within the user's available hours. Driving estimates are also provided for comparison.

### Hotel Starting Location

Users can provide a hotel or starting location. MapOut uses geocoding to search for the location and allows users to confirm it before generating the itinerary.

The journey from the starting location to the first attraction of each day is included in the planning calculations.

### Input Validation and Error Handling

MapOut validates user input before generating recommendations and itineraries.

The system handles:

- Invalid or unsupported destinations.
- Invalid numbers of travel days.
- Daily sightseeing hours outside the supported range of 1–16 hours.
- Invalid, empty, or duplicate attraction categories.
- Empty natural language preferences.
- Unsupported or contradictory user preferences.
- Invalid or rejected hotel locations.
- Insufficient time for itinerary generation.
- Empty attraction datasets.
- Routing service connection failures.

The system provides informative messages and allows users to correct invalid input where appropriate.

### Attraction Dataset

The project currently includes **114 validated attractions** from destinations across North Macedonia, including Ohrid, Skopje, Bitola, Tetovo, Gostivar, Mavrovo, Struga, and Kruševo.

The dataset contains attraction categories, coordinates, estimated visit durations, and other available information.

An expanded dataset is currently being developed using two main data sources:

- **OpenTripMap API** – attraction data collection.
- **OpenStreetMap (OSM)** – additional attraction discovery and improved geographical and category coverage.

Initially, 11,013 place records were collected through OpenTripMap, of which 7,513 remained after geographical filtering.

The expanded dataset is currently undergoing filtering, duplicate removal, geographical verification, destination assignment, and information enrichment.

Until this process is completed, the recommendation and planning systems continue to use the original validated dataset.

## Technologies Used

- **Python** – main programming language
- **Sentence Transformers** – semantic understanding and attraction recommendations
- **all-MiniLM-L6-v2** – pretrained sentence embedding model
- **NumPy** – embedding calculations and similarity scoring
- **Constraint Satisfaction and heuristic search** – itinerary generation
- **OpenRouteService API** – travel times and distances
- **OpenTripMap API** – attraction data collection
- **OpenStreetMap (OSM)** – additional attraction data collection
- **Geocoding** – searching for hotel and starting locations
- **CSV and JSON** – attraction datasets and collected data
- **Python unittest** – automated testing
- **Git and GitHub** – version control and project development

## Project Structure

The project is organized into separate modules based on their responsibilities.

| Directory | Description |
|---|---|
| `data/` | Attraction datasets, raw API data, and geographical boundaries |
| `assignments/` | Course assignments, test logs, and supporting evidence |
| `src/dataset/` | Dataset loading and validation |
| `src/recommendation/` | Neural recommendations and preference processing |
| `src/planning/` | Baseline and CSP itinerary planners |
| `src/routing/` | Geocoding and route calculations |
| `scripts/` | Dataset collection and processing scripts |
| `tests/` | Component tests and validation scenarios |
| `evaluation/` | Benchmarks, experiments, and comparison results |
| `reports/` | Weekly project reports |
| `evidence/` | Screenshots documenting project development |

## Running the Project

Clone the repository and open it in your Python development environment.

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local `.env` file in the project root and configure the required OpenRouteService API key:

```env
ORS_API_KEY=your_api_key
```

API keys should never be committed to GitHub.

Run the command-line application:

```bash
python main.py
```

The sentence transformer model may need to be downloaded during the first execution.

Follow the prompts to select your destination, available days, sightseeing hours, interests, and optional starting location.

MapOut will generate recommendations and organize suitable attractions into a personalized itinerary.

## Testing and Evaluation

MapOut includes automated tests, component validation scripts, and fixed evaluation scenarios to check recommendation quality and planning constraints.

### Functional Prototype Testing

The functional prototype was evaluated using 30 test scenarios covering normal, invalid, boundary, and exceptional conditions.

The tests included:

- Complete itinerary generation.
- Destination and numerical input validation.
- Attraction category validation.
- Natural language preference processing.
- Unsupported and contradictory interests.
- Attraction exclusion filtering.
- Hotel and starting-location selection.
- Multi-day itinerary generation.
- Insufficient sightseeing time.
- Routing service failures.
- Empty dataset handling.

| Result | Number of Tests |
|---|---:|
| Passed on first execution | 28 |
| Passed after corrections | 2 |
| Remaining failed scenarios | 0 |
| Total test scenarios | 30 |

Two issues identified during testing were corrected:

- Missing upper limit for daily sightseeing hours.
- Missing handling of an empty attraction dataset.

Both affected scenarios passed after the corrections.

The test log and 21 supporting screenshots are available in the Week 3 functional prototype assignment folder.

### Automated Tests

Run the unittest-based tests:

```bash
python -m unittest discover -s tests -v
```

Additional recommendation tests can be executed individually:

```bash
python -m tests.recommendation.test_interest_detection
python -m tests.recommendation.test_embedding_cache
python -m tests.recommendation.test_preference_parser
python -m tests.recommendation.test_preference_filter
python -m tests.recommendation.test_interest_extractor
python -m tests.recommendation.test_hybrid_recommender
python -m tests.recommendation.test_multi_interest_recommender
python -m tests.recommendation.test_recommendation_pipeline
```

### CSP Benchmarks

Run the CSP planner benchmarks:

```bash
python -m evaluation.planning.benchmark_csp
```

### Hybrid Recommendation Evaluation

Compare different combinations of neural similarity and category relevance:

```bash
python -m evaluation.recommendation.evaluate_hybrid_weights
```

### Neuro-Symbolic Planner Evaluation

Compare the original CSP planner with the neuro-symbolic planner:

```bash
python -m evaluation.neuro_symbolic.compare_planners
```

Evaluate different recommendation relevance thresholds:

```bash
python -m evaluation.neuro_symbolic.compare_planners --thresholds
```

### Evaluation Results

The neuro-symbolic planner was evaluated using ten fixed scenarios across different destinations, interests, and exclusion preferences.

The evaluation considers:

- Attraction relevance.
- Interest coverage.
- Exclusion preference compliance.
- Daily time constraints.
- Travel time and distance.
- Time utilization.
- Duplicate attractions.
- Execution time.

The current neuro-symbolic planner generated feasible itineraries in all ten evaluation scenarios, with no detected exclusion violations, duplicate attractions, or daily time violations.

Detailed experimental results, comparisons, and previous evaluation versions are available in the `evaluation/` folder.

## Security and Privacy

MapOut currently operates as a local command-line application.

- API keys are stored locally in a `.env` file and excluded from version control.
- User input is validated before itinerary generation.
- User accounts and authentication are not currently required.
- The application does not currently maintain a user profile database.
- External routing and geocoding services receive the location information required for their calculations.

Generated itineraries should be treated as recommendations. Users should verify attraction availability, admission prices, opening hours, and travel conditions before travelling.

## Current Limitations

MapOut is still under development. Some current limitations include:

- The current validated dataset contains a limited number of attractions.
- Some user interests may not have enough suitable attractions in the selected destination.
- Semantic recommendations may occasionally include less relevant attractions.
- Preference extraction and exclusion filtering are rule-based and may not understand every natural language expression.
- Admission prices are not available for every attraction, so the current CSP planner does not enforce a trip budget.
- Hotel searches may return inaccurate locations.
- Opening hours and seasonal availability are not yet fully considered.
- Walking time is currently used for itinerary scheduling.
- Daily schedules are not always evenly balanced.
- The CSP search is bounded and does not guarantee the best possible itinerary.
- The expanded attraction dataset has not yet been integrated into the functional prototype.
- Travel time and location searches depend on external services and their availability.
- Complex or contradictory natural language preferences may not always be interpreted correctly.
- Generated itineraries require user review before being used for actual travel.

## Future Development

The long-term goal is to develop MapOut into a more intelligent and user-friendly travel planning system.

Planned areas of development include:

- Expanding and improving the validated attraction dataset.
- Improving natural language understanding and recommendation accuracy.
- Supporting additional transportation options in itinerary planning.
- Developing an interactive user interface.
- Visualizing attractions and suggested routes on interactive maps.
- Improving hotel and starting-location selection.
- Incorporating more accurate attraction information, including opening hours and availability.
- Continuing to evaluate and improve recommendation quality and planning performance.

## Project Status

**Functional prototype completed – under active development.**

MapOut currently provides a working Python command-line travel planner that combines neural attraction recommendations with constraint-based itinerary planning.

The system supports predefined categories, natural language preferences, attraction exclusions, multiple-day itineraries, hotel starting locations, walking and driving estimates, input validation, and error handling.

The functional prototype has been evaluated using 30 test scenarios, all of which passed individually after the identified issues were corrected.

Current development focuses on expanding and improving the attraction dataset, evaluating recommendation quality, and developing an interactive user interface.