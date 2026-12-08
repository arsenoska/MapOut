from sentence_transformers import SentenceTransformer

from src.dataset.data_loader import (
    load_attractions,
    get_active_dataset_path,
    ENRICHED_DATA_PATH
)
from src.dataset.validator import validate_attractions
from src.planning.csp_planner import generate_csp_itinerary
from src.routing.geocoding import find_starting_location

from src.recommendation.neural_recommender import (
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings
)

from src.recommendation.recommendation_pipeline import recommend_attractions


def ask_positive_int(prompt, max_value=None):
    """Ask for a positive whole number."""

    while True:
        try:
            value = int(input(prompt))

            if value > 0:
                if max_value is not None and value > max_value:
                    print(f"Please enter a number between 1 and {max_value}.")
                    continue
                return value

            print("Please enter a number greater than zero.")

        except ValueError:
            print("Invalid input. Please enter a whole number.")


def format_attraction_price(attraction):
    """Prices are informational and never affect itinerary planning."""

    raw_price = attraction.get("estimated_cost_eur")

    if raw_price is None or str(raw_price).strip() == "":
        return "Price unavailable"

    try:
        price = float(raw_price)

        if price < 0 or price != price or price == float("inf"):
            return "Price unavailable"

        if price == 0:
            return "Free"

        return f"Estimated {price:.2f} EUR"

    except (ValueError, TypeError):
        return "Price unavailable"


def get_available_categories(attractions, destination):
    """Return categories available in the selected destination."""

    categories = set()

    for attraction in attractions:

        if (
            str(attraction.get("city", "")).strip().lower()
            != destination.lower()
        ):
            continue

        values = attraction.get("categories", [])

        if isinstance(values, str):
            values = values.split("|")

        for category in values:

            category = str(category).strip()

            if category:
                categories.add(category)

    return sorted(categories)


def choose_categories(available_categories):
    """Allow the user to select predefined categories."""

    print("\nAvailable categories:")
    print(", ".join(available_categories))

    while True:

        entered = input(
            "\nChoose categories (separated by commas): "
        )

        requested = [
            part.strip()
            for part in entered.split(",")
            if part.strip()
        ]

        selected = []
        invalid = []

        for item in requested:

            match = next(
                (
                    category
                    for category in available_categories
                    if category.lower() == item.lower()
                ),
                None
            )

            if match:
                if match not in selected:
                    selected.append(match)
            else:
                invalid.append(item)

        if invalid:
            print(
                "Unknown categories:",
                ", ".join(invalid)
            )
            print("Please choose from the available categories.")
            continue

        if selected:
            return selected

        print("Please choose at least one valid category.")


def describe_interests():
    """Accept natural language travel preferences."""

    print("\nDescribe your travel interests in your own words.")

    print("\nExamples:")
    print("  - I enjoy museums and traditional food")
    print("  - I love nature but I don't like hiking")
    print("  - I want historical places but no churches")

    while True:

        description = input("\nYour interests: ").strip()

        if description:
            return description

        print("Please describe at least one preference.")


def get_user_preferences(attractions):

    destinations = sorted({
        str(attraction.get("city", "")).strip()
        for attraction in attractions
        if str(attraction.get("city", "")).strip()
    })

    print("\n===== Welcome to MapOut =====")

    print("\nAvailable destinations:")
    print(", ".join(destinations))

    # Destination selection
    while True:

        entered = input("\nChoose a destination: ").strip()

        destination = next(
            (
                city for city in destinations
                if city.lower() == entered.lower()
            ),
            None
        )

        if destination is not None:
            break

        print("Destination not found. Please choose from the list.")

    # Travel duration
    days = ask_positive_int("Number of days: ")

    hours = ask_positive_int(
        "Available sightseeing hours per day: ",
        max_value=16
    )

    available_categories = get_available_categories(
        attractions,
        destination
    )

    # Interest input mode
    print("\nHow would you like to specify your interests?")
    print("1. Choose predefined categories")
    print("2. Describe interests in your own words")
    print("3. Combine categories and personal preferences")

    while True:

        mode = input("\nChoose an option (1/2/3): ").strip()

        if mode in ("1", "2", "3"):
            break

        print("Please choose option 1, 2 or 3.")

    selected_categories = []
    free_text = ""

    # Mode 1: Predefined categories
    if mode == "1":

        selected_categories = choose_categories(
            available_categories
        )

    # Mode 2: Natural language
    elif mode == "2":

        free_text = describe_interests()

    # Mode 3: Combined preferences
    else:

        selected_categories = choose_categories(
            available_categories
        )

        print("\nAdd any personal preferences or exclusions.")

        print(
            "Example: I prefer peaceful places "
            "and don't like hiking."
        )

        free_text = input(
            "Additional preferences "
            "(press Enter to skip): "
        ).strip()

    # Convert all input modes into a unified query
    query_parts = []

    if selected_categories:

        query_parts.append(
            "I enjoy " + ", ".join(selected_categories)
        )

    if free_text:
        query_parts.append(free_text)

    interests = ". ".join(query_parts)

    # Optional starting location
    starting_point = None

    while True:

        address = input(
            "\nStarting hotel or address "
            "(press Enter to skip): "
        ).strip()

        if not address:
            break

        try:

            match = find_starting_location(
                address,
                destination
            )

            print(f"Found location: {match['name']}")

            confirmed = input(
                "Is this correct? (yes/no): "
            ).strip().lower()

            if confirmed in ("yes", "y"):
                starting_point = match
                break

            print(
                "Please enter a more specific "
                "hotel name or address."
            )

        except (ValueError, RuntimeError) as error:

            print(f"Could not find location: {error}")
            print("Try another address or press Enter to skip.")

    return {
        "destination": destination,
        "interests": interests,
        "selected_categories": selected_categories,
        "free_text": free_text,
        "input_mode": mode,
        "days": days,
        "minutes_per_day": hours * 60,
        "starting_point": starting_point,
    }


def format_travel(minutes):

    if minutes is None:
        return "unavailable"

    return f"{minutes:.1f} min"


def display_recommendations(result):
    """Display the results of preference analysis."""

    print("\n===== Preference Analysis =====")

    print(
        "Detected interests:",
        ", ".join(result["interests"]) or "None"
    )

    print(
        "Negative preferences:",
        ", ".join(result["negative_preferences"]) or "None"
    )

    print(
        "Supported interests:",
        ", ".join(result["eligible_interests"]) or "None"
    )

    unsupported = result["unsupported_interests"]

    if unsupported:

        print(
            "Interests without sufficient matches:",
            ", ".join(unsupported)
        )

    print(
        "Available attractions:",
        result["total_attractions"]
    )

    print(
        "Allowed attractions:",
        result["allowed_count"]
    )

    print(
        "Excluded attractions:",
        result["excluded_count"]
    )

    if result["excluded_attractions"]:

        print("\nExcluded attractions:")

        for attraction in result["excluded_attractions"]:

            print(
                f"  - {attraction['name']} "
                f"({attraction['_exclusion_reason']})"
            )

    if result["recommendations"]:

        print("\nTop recommended attractions:")

        for position, attraction in enumerate(
            result["recommendations"][:5],
            start=1
        ):

            interest = attraction.get("_matched_interest")

            if interest:

                print(
                    f"{position}. {attraction['name']} "
                    f"| Interest: {interest} "
                    f"| Relevance: "
                    f"{attraction['_hybrid_score']:.4f}"
                )

            else:

                print(
                    f"{position}. {attraction['name']}"
                )


def display_itinerary(result, destination, days):

    print(
        f"\n===== MapOut - "
        f"{days}-Day Trip to {destination} ====="
    )

    print(
        "Route order: nearby attractions, "
        "with walking and driving estimates"
    )

    print(
        "Daily time limits use walking estimates "
        "(no return trip included)."
    )

    if result.get("candidate_limit_applied"):

        print(
            "\nAttraction selection: "
            f"{result['csp_candidates_considered']} of "
            f"{result['total_matching_attractions']} "
            "eligible attractions were considered "
            "for detailed planning."
        )

    if result.get("starting_point"):

        print(
            "Starting location:",
            result["starting_point"]["name"]
        )

        print(
            "Travel from this location is included "
            "in each day's totals."
        )

    for day_number, day in enumerate(
        result["days"],
        start=1
    ):

        print(f"\nDay {day_number}:")

        if not day["attractions"]:
            print("  No attractions planned for this day.")

        for position, attraction in enumerate(
            day["attractions"]
        ):

            print(f"  - {attraction['name']}")

            description = str(attraction.get("description") or "").strip()
            if description:
                print(f"    Description: {description}")
            else:
                print("    Description: Unavailable")

            legs = day.get("stop_legs", [])

            leg = (
                legs[position]
                if position < len(legs)
                else None
            )

            if leg and leg.get("from") is not None:

                walking = format_travel(
                    leg.get("walking_minutes")
                )

                driving = format_travel(
                    leg.get("driving_minutes")
                )

                print(
                    f"    From {leg['from']}: "
                    f"Walking {walking} | "
                    f"Driving {driving}"
                )

            elif position == 0:

                print(
                    "    First stop (no hotel provided)"
                )

            print(
                f"    Visit duration: "
                f"{attraction['visit_duration_min']} minutes"
            )

            print(
                f"    Admission: "
                f"{format_attraction_price(attraction)}"
            )

            if attraction.get("_best_interest"):

                print(
                    f"    Matched interest: "
                    f"{attraction['_best_interest']}"
                )

                print(
                    f"    Relevance score: "
                    f"{attraction['_best_interest_score']:.4f}"
                )

        print(
            f"\n  Visit time: "
            f"{day['visit_minutes']} minutes"
        )

        if result.get("starting_point") and day["attractions"]:

            print(
                f"  Travel from starting point: "
                f"{day['start_travel_minutes']:.1f} minutes "
                f"({day['start_distance_km']:.2f} km)"
            )

        print(
            f"  Estimated walking travel time: "
            f"{day['travel_minutes']:.1f} minutes"
        )

        print(
            f"  Total time: {day['minutes']:.1f} minutes"
        )

        print(
            f"  Route distance: {day['distance_km']:.2f} km"
        )

    print("\n===== Trip Summary =====")

    planned_days = sum(
        bool(day["attractions"])
        for day in result["days"]
    )

    empty_days = days - planned_days

    print(f"Planned days: {planned_days}/{days}")

    if empty_days > 0:
        print(
            f"\nWarning: {empty_days} day(s) could not "
            "be filled with suitable attractions."
        )

        print(
            "Consider reducing your trip duration, "
            "changing your interests or choosing "
            "another destination."
        )

    print(
        "Total attractions:",
        result["total_attractions"]
    )

    print(
        f"Total visit time: "
        f"{result['total_visit_minutes']} minutes"
    )

    print(
        f"Total travel time: "
        f"{result['total_travel_minutes']:.1f} minutes"
    )

    print(
        f"Total route distance: "
        f"{result['total_distance_km']:.2f} km"
    )

    if result.get("search_limit_reached"):

        print(
            "\nNote: The search limit was reached. "
            "A better itinerary may exist."
        )

    if result.get("candidate_limit_applied"):

        print(
            "\nNote: The itinerary was generated "
            "from a subset of eligible attractions."
        )

    print("\nAdmission prices are informational estimates.")
    print("Confirm prices before visiting.")
    print(
        "\nOpening hours and accessibility "
        "requirements are not fully verified."
    )

    print(
        "Check opening hours, access conditions "
        "and transport requirements before visiting."
    )
    print("========================")


def main():

    # Select and validate the active dataset before accepting user input
    try:
        dataset_path = get_active_dataset_path()
        attractions = load_attractions(dataset_path)

        if not attractions:
            print("\nNo attractions are available in the dataset.")
            print("Please check the dataset and try again.")
            return

        _, total, valid, warnings = validate_attractions(
            attractions, verbose=False
        )

        if valid != total or warnings:
            print(f"\nDataset validation failed: {valid}/{total} valid rows.")
            print("Please correct the dataset and try again.")
            return

    except (OSError, ValueError) as error:
        print(f"\nUnable to load dataset: {error}")
        return

    # Keep the original CSV records for recommendation and planning
    destinations = {
        attraction["city"].strip() for attraction in attractions
    }

    print("\n===== Dataset Information =====")
    print(f"Active dataset: {dataset_path.name}")
    if dataset_path.name == "attractions_v2_basic.csv":
        print("Using the public expanded dataset.")
    elif dataset_path.name == "attractions.csv":
        print("Expanded datasets unavailable. Using the original dataset.")
    print(f"Total attractions: {total}")
    print(f"Total destinations: {len(destinations)}")
    print(f"Valid attractions: {valid}/{total}")
    print(f"Validation warnings: {warnings}")

    preferences = get_user_preferences(attractions)

    try:

        # Load the pretrained neural model
        print("\nLoading neural recommendation model...")

        model = SentenceTransformer(MODEL_NAME)

        # Select attractions from the requested destination
        destination_attractions = [
            attraction
            for attraction in attractions
            if str(attraction.get("city", "")).strip().lower()
            == preferences["destination"].lower()
        ]

        # Load or generate attraction embeddings
        attraction_embeddings = load_or_generate_embeddings(
            destination_attractions,
            model
        )

        # Generate semantic category embeddings
        category_embeddings = generate_category_embeddings(
            model
        )

        # Process preferences and generate recommendations
        print("\nAnalysing your travel preferences...")

        recommendation_result = recommend_attractions(
            attractions=destination_attractions,
            attraction_embeddings=attraction_embeddings,
            category_embeddings=category_embeddings,
            user_interests=preferences["interests"],
            model=model,
            alpha=0.4,
            min_relevance=0.65
        )

        display_recommendations(recommendation_result)

        recommendations = recommendation_result[
            "recommendations"
        ]

        # No suitable attractions found
        if not recommendations:

            if (
                recommendation_result["total_attractions"] > 0
                and recommendation_result["allowed_count"] == 0
            ):
                print(
                    f"\nAll available attractions in "
                    f"{preferences['destination']} were excluded "
                    f"based on your preferences."
                )

            else:
                print(
                    f"\nNo matching attractions were found in "
                    f"{preferences['destination']} in our current dataset."
                )

            print("You can:")
            print("  1. Change your interests")
            print("  2. Choose another destination")
            print("  3. Explore alternative attractions in this destination")
            print("Run MapOut again to choose new preferences.")

            return

        # Only some interests can be satisfied
        if recommendation_result["unsupported_interests"]:

            print(
                "\nSome interests could not be matched. "
                "Continuing with supported interests only."
            )

        # Generate a feasible neuro-symbolic itinerary
        print("\nGenerating your personalised itinerary...")

        result = generate_csp_itinerary(
            attractions=recommendations,
            destination=preferences["destination"],
            interests=recommendation_result["eligible_interests"],
            days=preferences["days"],
            minutes_per_day=preferences["minutes_per_day"],
            starting_point=preferences["starting_point"],
            use_neural=True
        )

        # Matching attractions exist but cannot be scheduled
        if not result["total_attractions"]:

            print(
                "\nMatching attractions were found, but none fit "
                "your current itinerary constraints."
            )

            print(
                "Try increasing your available sightseeing time."
            )

            return

        display_itinerary(
            result,
            preferences["destination"],
            preferences["days"]
        )

    except (ValueError, RuntimeError) as error:

        print(f"\nUnable to generate itinerary: {error}")


if __name__ == "__main__":
    main()
