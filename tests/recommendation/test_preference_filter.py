from src.dataset.data_loader import load_attractions, DATA_PATH
from src.recommendation.preference_parser import parse_preferences
from src.recommendation.preference_filter import filter_attractions


attractions = load_attractions(DATA_PATH)


TEST_CASES = [
    (
        "I enjoy nature but I don't like hiking",
        ["Titov Vrv Hiking Route",
         "Korab Mountain Trail Area",
         "Bistra Mountain Hiking Area"],
        ["Mavrovo Lake"]
    ),
    (
        "I want to explore historical places but not churches or monasteries",
        ["Church of Saint Sophia",
         "Monastery of Saint Naum",
         "Lešok Monastery"],
        ["Samuel's Fortress"]
    ),
    (
        "I love history but I don't want museums",
        ["Tetovo Regional Museum",
         "Museum of the Macedonian Struggle"],
        ["Samuel's Fortress"]
    ),
    (
        "I love nature but not hiking, climbing or skiing",
        ["Titov Vrv Hiking Route",
         "Popova Šapka Ski Centre"],
        ["Mavrovo Lake"]
    ),
    (
        "I enjoy museums and traditional food",
        [],
        ["Tetovo Regional Museum",
         "Restaurant Pelister"]
    ),
    (
        "I want beautiful landscapes but no beaches",
        ["Galeb Beach",
         "Ljubaništa Beach"],
        ["Mavrovo Lake"]
    )
]


passed = 0

for index, test_case in enumerate(TEST_CASES, start=1):

    query, expected_excluded, expected_allowed = test_case

    preferences = parse_preferences(query)

    allowed, excluded = filter_attractions(
        attractions,
        preferences["negative_preferences"]
    )

    allowed_names = {
        attraction["name"] for attraction in allowed
    }

    excluded_names = {
        attraction["name"] for attraction in excluded
    }

    exclusions_correct = all(
        name in excluded_names
        for name in expected_excluded
    )

    allowed_correct = all(
        name in allowed_names
        for name in expected_allowed
    )

    partition_correct = (
        len(allowed) + len(excluded) == len(attractions)
    )

    no_unexpected_exclusions = (
        bool(preferences["negative_preferences"])
        or not excluded
    )

    success = (
        exclusions_correct
        and allowed_correct
        and partition_correct
        and no_unexpected_exclusions
    )

    if success:
        passed += 1

    print("\n" + "=" * 75)
    print(f"Test {index}: {'PASSED' if success else 'FAILED'}")
    print("=" * 75)

    print(f"Query: {query}")

    print(
        f"Positive preferences: "
        f"{preferences['positive_preferences']}"
    )

    print(
        f"Negative preferences: "
        f"{preferences['negative_preferences']}"
    )

    print(f"Total attractions: {len(attractions)}")
    print(f"Allowed attractions: {len(allowed)}")
    print(f"Excluded attractions: {len(excluded)}")

    print("\nExcluded attractions:")

    for attraction in excluded:

        print(
            f" - {attraction['name']} | "
            f"Reason: {attraction['_exclusion_reason']}"
        )

    if not success:

        print("\nMissing expected exclusions:")

        for name in expected_excluded:
            if name not in excluded_names:
                print(f" - {name}")

        print("\nMissing expected allowed attractions:")

        for name in expected_allowed:
            if name not in allowed_names:
                print(f" - {name}")


print("\n" + "=" * 75)
print("FINAL TEST SUMMARY")
print("=" * 75)

print(f"Total tests: {len(TEST_CASES)}")
print(f"Passed: {passed}")
print(f"Failed: {len(TEST_CASES) - passed}")
print(f"Success rate: {passed / len(TEST_CASES):.2%}")

assert passed == len(TEST_CASES), "Preference filter tests failed."