# MapOut – Week 8: Evaluation Plan and Frozen Test Cases

**Course:** Introduction to Artificial Intelligence  
**Project:** MapOut – AI-Powered Travel Planner  
**Week:** 8 – Machine-Learning Workflow

## 1. Objective

The objective of Week 8 is to establish a reproducible evaluation process for MapOut.

MapOut currently uses a Constraint Satisfaction Problem (CSP) approach with heuristic beam search to generate personalized multi-day travel itineraries.

The evaluation focuses on execution efficiency, constraint satisfaction, route efficiency, attraction selection, and daily schedule balance.

## 2. Frozen Test Cases

Four test scenarios have been selected and will remain unchanged during future comparisons.

| Test | Destination | Days | Hours per Day | Interests |
|---|---|---|---|---|
| T1 | Ohrid | 2 | 6 | History, Culture |
| T2 | Skopje | 2 | 7 | History, Culture |
| T3 | Bitola | 2 | 6 | History, Culture |
| T4 | Ohrid | 3 | 7 | History, Culture, Nature |

All scenarios use walking time for scheduling and do not specify a starting hotel.

The test scenarios are defined in `tests/benchmark_csp.py`.

To keep future comparisons fair, the test inputs, attraction dataset version, planner configuration, and routing data should be recorded. Any changes must be documented.

## 3. Evaluation Metrics

The following metrics are used:

1. **Execution time:** Time required to generate an itinerary, including route-matrix retrieval.
2. **Search nodes explored:** Number of attempted attraction insertions during beam search.
3. **Search-limit status:** Whether the planner reaches its maximum search-node limit.
4. **Attractions selected:** Number of attractions included in the generated itinerary.
5. **Constraint satisfaction:** Whether daily time limits and walking-transfer constraints are respected.
6. **Walking time and distance:** Estimated travel required between attractions.
7. **Daily balance:** Difference between the longest and shortest scheduled days.
8. **Candidate coverage:** Whether the candidate limit excludes matching attractions.

A successful itinerary should respect all hard constraints, select relevant attractions, avoid unnecessary walking, and distribute sightseeing activities reasonably across the available days.

## 4. Initial Benchmark Results

The current CSP planner was evaluated using the four frozen scenarios.

| Test | Execution Time | Search Nodes | Attractions Selected | Daily Imbalance | Walking Time |
|---|---|---|---|---|---|
| T1 – Ohrid | 0.053 s | 4,340 | 10 | 15.3 min | 31.9 min |
| T2 – Skopje | 0.076 s | 5,300 | 11 | 52.8 min | 80.4 min |
| T3 – Bitola | 0.797 s | 2,660 | 8 | 146.1 min | 46.1 min |
| T4 – Ohrid | 0.937 s | 6,165 | 11 | 56.6 min | 55.2 min |

None of the four scenarios reached the search-node limit or candidate limit.

These results indicate that the planner performs efficiently on the tested scenarios, although they do not establish global optimality or guarantee the same performance for larger datasets.

## 5. Constraint Evaluation

The current planner checks:

- Positive sightseeing time and trip duration.
- Attraction relevance to the user's interests.
- Attraction visit durations.
- Walking travel times between consecutive attractions.
- Maximum walking-transfer duration.
- Daily sightseeing time limits.
- Optional hotel-to-first-attraction walking time.

The generated benchmark itineraries remained within their daily time limits.

Additional automated checks can be used to verify all constraints consistently in future versions.

## 6. Machine-Learning Workflow Concepts

The Week 8 lecture introduces features, labels, train/test splits, overfitting, and evaluation metrics.

For MapOut:

**Features:** Attraction categories, visit durations, coordinates, travel times, destination, and user interests are information used by the planning system.

**Labels:** The current search-based planner does not use supervised training labels. If a recommendation model is added later, labeled preference or relevance data may be required.

**Train/test split:** The current planner is not trained on a labeled dataset. The frozen scenarios are evaluation cases, not a conventional supervised-learning test split.

**Overfitting:** Future adjustments should not be optimized only for these four scenarios. Additional destinations and unseen test cases will be necessary to assess generalization.

**Metrics:** Execution time, constraint satisfaction, attraction selection, walking efficiency, and daily balance are used to evaluate itinerary-planning performance.

## 7. Limitations

- The attraction dataset contains a limited number of attractions in some destinations.
- The planner uses heuristic beam search and does not guarantee a globally optimal itinerary.
- Attraction selection is limited to a maximum of 20 candidates.
- Route quality depends on OpenRouteService routing data.
- Geocoding may return ambiguous hotel or address matches.
- Return travel to the accommodation is not currently included.
- Attraction opening hours are not yet scheduling constraints.
- Admission prices are informational estimates and are not used as planning constraints.
- The initial benchmark measures overall planner execution time, not search computation separately.
