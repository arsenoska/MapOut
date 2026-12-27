# AI vs. Non-AI Recommendation Experiment

## Motivation

Previous evaluations focused on improving recommendation quality by comparing dataset versions, hybrid scoring weights and relevance thresholds.

However, even when `alpha = 0`, the recommendation system still uses neural embeddings to calculate category relevance. This means that none of the previous scoring configurations represents a completely non-AI approach.

To understand whether the neural model actually improves MapOut's recommendations, we need to compare it against a traditional recommendation method.

## Research Question

Does semantic AI matching produce more relevant recommendations than traditional keyword and category matching?

## Hypothesis

The AI approach is expected to perform better when users describe their interests in natural language without explicitly naming attraction categories.

For straightforward requests, such as "History" or "Nature", traditional category matching may perform equally well while requiring less processing time.

## Methods

### Non-AI baseline

Implement a deterministic recommendation method using:

- Category matching
- Keyword and phrase matching
- Predefined category vocabulary
- Specific attraction requirements

The baseline must work without loading a neural model or generating embeddings.

### AI recommendation

Use the existing hybrid recommendation system with the following initial configuration:

| Parameter | Value |
|---|---|
| Model | all-MiniLM-L6-v2 |
| Neural weight | 0.4 |
| Category weight | 0.6 |
| Minimum relevance | 0.65 |

Both methods will reuse the existing preference parser, interest extractor, exclusion rules and balanced ranking logic where applicable.

## Experimental Setup

The comparison will use the same dataset, destinations, user queries and evaluation criteria. The main difference between the two methods will be how attraction relevance is calculated.

V4 will be used for the final experiment once its research and validation are complete. Until then, implementation and development testing can continue using V3 and synthetic test data.

Before running the final experiment, record the dataset checksum, model configuration, software versions and Git commit.

## Test Scenarios

Prepare approximately 60 queries covering different types of user requests:

| Scenario type | Example |
|---|---|
| Explicit categories | History |
| Natural language | I enjoy visiting old buildings |
| Indirect interests | Somewhere peaceful with beautiful views |
| Multiple interests | Nature and traditional food |
| Negative preferences | Museums but no religious buildings |
| Unsupported requests | I want to visit an aquarium |

The final queries should be defined before evaluating either method.

## Evaluation

| Metric | Purpose |
|---|---|
| Precision@5 | Measure relevance among the first five recommendations |
| nDCG@5 | Evaluate the order and quality of recommendations |
| Interest coverage | Check whether requested interests are represented |
| Exclusion violations | Identify recommendations that contradict user preferences |
| Execution time | Compare computational performance |
| Failure rate | Identify unsuccessful recommendation scenarios |

Model loading and embedding preparation will be measured separately from recommendation execution.

Unsupported requests will be evaluated based on whether the system correctly identifies the lack of suitable attractions.

## Relevance Assessment

Category membership alone is not enough to determine whether a recommendation is useful. For example, a museum may belong to the History category without being relevant to someone specifically looking for medieval castles.

Recommendations will therefore be reviewed using three relevance levels:

- **0:** Irrelevant
- **1:** Partially relevant
- **2:** Highly relevant

Results from both methods will be combined and reviewed without revealing which method produced each recommendation, where practical.

The exact metric calculations, relevance cutoff and scenario success criteria will be finalized before the experiment.

## Results and Analysis

The experiment will preserve the original queries, configuration, ranked recommendations, relevance judgments and execution times.

The analysis will focus on:

- Where AI improves recommendation quality.
- Where traditional matching performs equally well or better.
- Incorrect recommendations and their causes.
- Unsupported interests and exclusion failures.
- Whether the improvement justifies the additional computational cost.

## Current Status

The experimental design is preliminary. V4 research is in progress, and the non-AI baseline still needs to be implemented and tested.

Final results, limitations and conclusions will be documented after the experiment.