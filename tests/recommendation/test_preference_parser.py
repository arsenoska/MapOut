from src.recommendation.preference_parser import parse_preferences


TEST_CASES = [
    (
        "I enjoy nature but I don't like hiking",
        ["I enjoy nature"],
        ["hiking"]
    ),
    (
        "I want to explore historical places but not churches or monasteries",
        ["I want to explore historical places"],
        ["churches", "monasteries"]
    ),
    (
        "I prefer peaceful places away from busy cities",
        ["I prefer peaceful places"],
        ["busy cities"]
    ),
    (
        "I enjoy museums and traditional food",
        ["I enjoy museums and traditional food"],
        []
    ),
    (
        "I want to visit lakes without hiking",
        ["I want to visit lakes"],
        ["hiking"]
    ),
    (
        "I love history but I dislike churches",
        ["I love history"],
        ["churches"]
    ),
    (
        "I enjoy nature but I want to avoid crowded places",
        ["I enjoy nature"],
        ["crowded places"]
    ),
    (
        "I want beautiful landscapes but no hiking or climbing",
        ["I want beautiful landscapes"],
        ["hiking", "climbing"]
    ),
    (
        "I don't want museums",
        [],
        ["museums"]
    ),
    (
        "I enjoy swimming. I don't like crowded beaches.",
        ["I enjoy swimming"],
        ["crowded beaches"]
    ),
    (
        "I want to explore villages and experience local traditions",
        ["I want to explore villages and experience local traditions"],
        []
    ),
    (
        "I love nature but not hiking, climbing or skiing",
        ["I love nature"],
        ["hiking", "climbing", "skiing"]
    )
]


passed = 0

for index, test_case in enumerate(TEST_CASES, start=1):

    query, expected_positive, expected_negative = test_case

    result = parse_preferences(query)

    positive_correct = (
        result["positive_preferences"] == expected_positive
    )

    negative_correct = (
        result["negative_preferences"] == expected_negative
    )

    success = positive_correct and negative_correct

    if success:
        passed += 1

    print("\n" + "=" * 75)
    print(f"Test {index}: {'PASSED' if success else 'FAILED'}")
    print("=" * 75)

    print(f"Original: {query}")

    print(
        f"Positive preferences: "
        f"{result['positive_preferences']}"
    )

    print(
        f"Negative preferences: "
        f"{result['negative_preferences']}"
    )

    if not success:

        print(f"Expected positive: {expected_positive}")
        print(f"Expected negative: {expected_negative}")


print("\n" + "=" * 75)
print("FINAL TEST SUMMARY")
print("=" * 75)

print(f"Total tests: {len(TEST_CASES)}")
print(f"Passed: {passed}")
print(f"Failed: {len(TEST_CASES) - passed}")
print(f"Success rate: {passed / len(TEST_CASES):.2%}")

assert passed == len(TEST_CASES), "Preference parser tests failed."

import unittest


class TestPreferenceTypoRegression(unittest.TestCase):

    def test_missing_letter_in_negative_preference(self):
        result = parse_preferences(
            "I don't want t visit churches or monasteries."
        )

        self.assertEqual(
            result["negative_preferences"],
            ["churches", "monasteries"]
        )