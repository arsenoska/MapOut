# MapOut – Week 5 Baseline vs. Current AI Planner

**Course:** Introduction to Artificial Intelligence  
**Project:** MapOut – AI-Powered Travel Planner  
**Evaluation:** Project Evolution and Planner Comparison

## 1. Objective

The objective of this comparison is to evaluate how MapOut has developed since Week 5.

In Week 5, MapOut used a simple greedy algorithm to select attractions based on destination, interests, available time, and admission budget.

The current version uses a Constraint Satisfaction Problem (CSP) approach with heuristic beam search to generate multi-day itineraries that account for attraction relevance, visit durations, walking travel times, and daily time limits.

The comparison focuses on the improvements in functionality, itinerary generation, and execution performance.

## 2. Evaluation Scenarios

Both planners were tested using the same four destinations and interest configurations.

| Test | Destination | Days | Hours per Day | Interests |
|---|---|---|---|---|
| T1 | Ohrid | 2 | 6 | History, Culture |
| T2 | Skopje | 2 | 7 | History, Culture |
| T3 | Bitola | 2 | 6 | History, Culture |
| T4 | Ohrid | 3 | 7 | History, Culture, Nature |

The original Week 5 planner received the combined sightseeing time for the entire trip and a generous admission budget of €10,000.

The current CSP planner received separate daily time limits and used walking-based scheduling without a hotel starting point.

Both planners used the same attraction dataset containing 114 records.

## 3. Functional Comparison

| Feature | Week 5 Baseline | Current CSP Planner |
|---|---|---|
| Destination filtering | Yes | Yes |
| Interest filtering | Yes | Yes |
| Admission budget filtering | Yes | No |
| Visit duration limits | Yes | Yes |
| Multi-day scheduling | No | Yes |
| Walking travel estimates | No | Yes |
| Driving travel estimates | No | Yes |
| Starting hotel support | No | Yes |
| Route optimization | No | Yes |
| Search method | Dataset-order greedy | Heuristic beam search |

The planners represent different stages of MapOut's development and do not enforce identical constraints.

## 4. Experimental Results

| Test | Week 5 Attractions | CSP Attractions | Week 5 Execution Time | CSP Execution Time |
|---|---:|---:|---:|---:|
| T1 – Ohrid | 5 | 10 | 0.000068 s | 0.056573 s |
| T2 – Skopje | 7 | 11 | 0.000068 s | 0.064037 s |
| T3 – Bitola | 5 | 8 | 0.000052 s | 0.027777 s |
| T4 – Ohrid | 8 | 11 | 0.000052 s | 0.079902 s |

Across the four scenarios, the Week 5 planner selected 25 attractions, while the CSP planner selected 40.

The CSP planner selected 15 more attractions across the tested scenarios, representing a 60% increase in total selected attractions.

However, this difference cannot be attributed solely to the search algorithm because the planners use different admission-price and scheduling constraints.

## 5. Itinerary Quality

The current CSP planner also generated the following results:

| Test | Walking Time | Route Distance | Daily Time Imbalance |
|---|---:|---:|---:|
| T1 | 31.9 min | 2.67 km | 15.3 min |
| T2 | 80.4 min | 6.68 km | 52.8 min |
| T3 | 46.1 min | 3.83 km | 146.1 min |
| T4 | 55.2 min | 4.60 km | 56.6 min |

All four CSP itineraries respected their daily sightseeing time limits and completed without reaching the configured search-node limit.

The Week 5 planner did not calculate walking time or generate separate daily schedules, so equivalent route-quality metrics are unavailable for that version.

## 6. Performance Analysis

The Week 5 planner executed faster in every scenario because it performs a simple sequential selection process.

The CSP planner takes longer because it evaluates possible attraction combinations, checks scheduling constraints, and calculates route information.

In the latest comparison run, all four CSP executions completed in under 0.1 seconds. In the separate performance benchmark, execution times ranged from 0.039 to 0.103 seconds. These measurements can vary depending on routing-cache conditions and system performance.

These measurements represent individual runs and may be affected by routing-cache conditions.

## 7. Limitations

- The planners have different functionality and constraints.
- The Week 5 planner excludes attractions with unknown admission prices.
- The CSP planner does not currently enforce an admission budget.
- The baseline receives one combined trip-time allowance rather than separate daily limits.
- Walking time and daily balance cannot be compared directly because the baseline does not calculate them.
- The benchmark covers four scenarios rather than every supported destination.
- Execution times were measured in individual runs, not a repeated statistical experiment.
- The CSP planner uses heuristic search and does not guarantee a globally optimal solution.

## 8. Conclusion

The comparison demonstrates how MapOut has evolved from a simple attraction-selection program into a more capable AI-based itinerary planner.

The current CSP version supports multi-day scheduling, real-world travel estimates, hotel starting locations, and route-aware itinerary generation.

It selected more attractions in all four tested scenarios while respecting daily time limits.

The Week 5 baseline remains faster and supports admission-budget filtering, which the current CSP planner does not yet implement.

Overall, the results provide evidence of improved functionality and more realistic travel planning, while recognizing that the experiment does not isolate the effect of the search algorithm alone.
