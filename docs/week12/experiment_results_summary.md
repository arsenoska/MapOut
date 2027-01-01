# Experiment Results

I compared the AI recommendation system with a non-AI baseline using the same dataset and 60 test scenarios.

## Experiment setup

- 2,515 places across 35 destinations
- 60 test scenarios across 10 destinations
- 3 repetitions per method
- 360 measured executions

## Results

| Metric | Non-AI | AI |
| --- | --- | --- |
| Requests with recommendations | 38/60 | 48/60 |
| Indirect requests matched | 0/10 | 7/10 |
| Average execution time | 66.72 ms | 82.61 ms |

## Conclusion

The AI approach returned recommendations for more requests, especially when users described their interests indirectly. The non-AI approach was faster.

The complete experiment produced 3,071 ranking records.
