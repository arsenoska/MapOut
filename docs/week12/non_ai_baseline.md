# Non-AI Recommendation Baseline

## Motivation

MapOut already had a traditional itinerary planner that selected
attractions based on categories, available time and budget.

However, this implementation was designed for itinerary planning
and did not provide ranked recommendations from natural language
preferences.

For the controlled experiment, I extended the original category
matching approach with keyword and phrase matching.

## Implementation

The baseline uses the existing 15 attraction categories and a
predefined vocabulary of related words.

For example, words such as "gastronomy", "cuisine" and "dining"
can be associated with the Food category without using a neural model.

The implementation supports:

- Exact category matching.
- Keyword and phrase matching.
- Basic plural normalization.
- Multiple interests.
- Negative preferences.
- Specific attraction requirements.
- Unsupported interest detection.

Both recommendation methods share the same preference parser,
interest extractor, exclusion rules, attraction requirements
and balanced ranking logic.

The main difference is how relevance is calculated.

## Relevance Scoring

| Matching evidence | Score |
| --- | ---: |
| Exact category match | 1.00 |
| Keyword in identifying metadata | 1.00 |
| Complete phrase in description | At least 0.95 |
| Keyword in description | 0.85 |
| Keyword in category vocabulary | 0.75 |
| Valid specific attraction type | At least 0.65 |
| No matching evidence | 0.00 |

For requests containing multiple keywords, the strongest match
for each keyword is used to calculate an average score.

The minimum relevance threshold is initially set to 0.65.
Equal scores preserve the original dataset order.

These weights were selected as initial deterministic rules.
They have not been experimentally optimized.

## Testing

The baseline passed all 16 unit tests.

The tests covered matching accuracy, exclusions, unsupported
requests, multiple interests, ranking consistency, input
preservation and boundary cases.

An additional check within the test suite confirmed that the
baseline can generate recommendations without loading NumPy,
PyTorch or SentenceTransformers.

Test evidence: [Baseline test results](evidence/baseline_recommender_tests.txt)

## Preliminary Observations

During development testing with V3, the baseline returned
72 attractions for History in Ohrid and 79 for History and Culture.

Many attractions received identical scores because they belonged
to the same requested category. This limits the ability to
prioritize individual attractions.

The Food request in Gostivar returned no matches, highlighting
a potential gap in dataset coverage.

## Limitations

The baseline depends on predefined vocabulary and available
attraction information. It may struggle with indirect preferences,
unfamiliar expressions and requests that require understanding
the meaning of a sentence.

These limitations will be investigated during the controlled
AI versus non-AI experiment.

The development results are separate from the final experiment.