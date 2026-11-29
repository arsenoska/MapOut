from src.recommendation.preference_parser import parse_preferences
from src.recommendation.interest_extractor import extract_interests


TEST_CASES = [
    (
        "I enjoy museums and traditional food",
        ["museums", "traditional food"]
    ),
    (
        "I enjoy historical landmarks and beautiful natural landscapes",
        ["historical landmarks", "beautiful natural landscapes"]
    ),
    (
        "I want to visit museums and try traditional local food",
        ["museums", "traditional local food"]
    ),
    (
        "I love hiking, swimming and outdoor adventures",
        ["hiking", "swimming", "outdoor adventures"]
    ),
    (
        "I am interested in art, museums and cultural heritage",
        ["art", "museums", "cultural heritage"]
    ),
    (
        "I want to explore villages and experience local traditions",
        ["villages", "local traditions"]
    ),
    (
        "I enjoy nature but I don't like hiking",
        ["nature"]
    ),
    (
        "I want to explore historical places but not churches or monasteries",
        ["historical places"]
    ),
    (
        "I prefer peaceful places away from busy cities",
        ["peaceful places"]
    ),
    (
        "I would love to spend a day surrounded by mountains and fresh air",
        ["spend a day surrounded by mountains", "fresh air"]
    ),
    (
        "I want to taste authentic local dishes",
        ["authentic local dishes"]
    ),
    (
        "I don't want museums",
        []
    ),
    (
        "I enjoy museums and museums",
        ["museums"]
    ),
    (
        "I love nature as well as historical landmarks",
        ["nature", "historical landmarks"]
    ),
    (
        "I enjoy swimming. I love hiking.",
        ["swimming", "hiking"]
    )
]


passed = 0


for index, test_case in enumerate(TEST_CASES, start=1):

    query, expected_interests = test_case

    preferences = parse_preferences(query)

    interests = extract_interests(
        preferences["positive_preferences"]
    )

    success = interests == expected_interests

    if success:
        passed += 1

    print("\n" + "=" * 75)
    print(f"Test {index}: {'PASSED' if success else 'FAILED'}")
    print("=" * 75)

    print(f"Original query: {query}")

    print(
        f"Positive preferences: "
        f"{preferences['positive_preferences']}"
    )

    print(
        f"Negative preferences: "
        f"{preferences['negative_preferences']}"
    )

    print(f"Extracted interests: {interests}")

    if not success:
        print(f"Expected interests: {expected_interests}")


print("\n" + "=" * 75)
print("FINAL TEST SUMMARY")
print("=" * 75)

print(f"Total tests: {len(TEST_CASES)}")
print(f"Passed: {passed}")
print(f"Failed: {len(TEST_CASES) - passed}")
print(f"Success rate: {passed / len(TEST_CASES):.2%}")

assert passed == len(TEST_CASES), "Interest extraction tests failed."