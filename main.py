from src.services.trip_service import (
    load_validated_dataset,
    generate_trip,
    get_destination_categories
)

from src.routing.geocoding import find_starting_location

from src.planning.travel_schedule import (
    parse_travel_date,
    parse_start_time,
    build_travel_days
)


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

    return get_destination_categories(
        attractions,
        destination
    )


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

    while True:
        try:
            start_date = parse_travel_date(
                input("Travel start date (YYYY-MM-DD): ")
            ).isoformat()
            break

        except ValueError as error:
            print(error)

    while True:
        try:
            daily_start_time = parse_start_time(
                input("Daily starting time (HH:MM): ")
            ).strftime("%H:%M")

            travel_days = build_travel_days(
                start_date,
                days,
                daily_start_time,
                hours * 60
            )
            break

        except ValueError as error:
            print(error)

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
        "start_date": start_date,
        "daily_start_time": daily_start_time,
        "travel_days": travel_days,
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


def format_schedule_time(minutes):

    seconds = round(minutes * 60)

    hours, remainder = divmod(seconds, 3600)
    mins, secs = divmod(remainder, 60)

    return f"{hours:02d}:{mins:02d}:{secs:02d}"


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

        schedule = day.get("schedule")

        if schedule:
            print(
                f"\nDay {day_number} - "
                f"{schedule['weekday']}, "
                f"{schedule['date']}"
            )

            print(
                f"  Sightseeing window: "
                f"{schedule['start_time']} - "
                f"{schedule['end_time']}"
            )

        else:
            print(f"\nDay {day_number}:")

        if not day["attractions"]:
            print("  No attractions planned for this day.")

        admission = result.get("admission_costs")

        daily_admission = (
            admission["daily_costs"][day_number - 1]
            if admission is not None
            else None
        )

        for position, attraction in enumerate(
            day["attractions"]
        ):

            print(f"  - {attraction['name']}")

            slots = day.get("visit_slots", [])

            if position < len(slots):

                slot = slots[position]

                arrival = format_schedule_time(
                    slot["arrival_minute"]
                )

                visit_start = format_schedule_time(
                    slot["visit_start_minute"]
                )

                visit_end = format_schedule_time(
                    slot["visit_end_minute"]
                )

                print(f"    Arrival: {arrival}")
                print(f"    Visit: {visit_start} - {visit_end}")

                if slot["waiting_minutes"] > 0:
                    print(
                        f"    Waiting: "
                        f"{slot['waiting_minutes']:.1f} minutes"
                    )

                print(
                    f"    Opening hours: "
                    f"{slot['schedule_status']} "
                    f"({slot['season']})"
                )

                if (
                    slot["data_basis"] != "published"
                    or slot["schedule_status"] != "verified"
                ):
                    print(
                        "    Warning: Opening hours are uncertain. "
                        "Confirm before visiting."
                    )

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

            if daily_admission is not None:

                price = daily_admission["details"][position]
                amount = price["admission_eur"]

                if amount is None:

                    print("    Admission: Unknown")

                else:

                    print(
                        f"    Admission: {amount:.2f} EUR"
                    )

                    print(
                        f"    Price status: "
                        f"{price['admission_label']}"
                    )

                for optional in price["optional_prices"]:

                    activity = optional["ticket_type"].replace(
                        "_", " "
                    )

                    print(
                        f"    Optional activity: {activity} "
                        f"({optional['amount_eur']:.2f} EUR, "
                        f"{optional['data_basis']}, "
                        f"not included)"
                    )

            else:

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
            f"  Waiting time: "
            f"{day.get('waiting_minutes', 0):.1f} minutes"
        )

        print(
            f"  Total time: {day['minutes']:.1f} minutes"
        )

        print(
            f"  Route distance: {day['distance_km']:.2f} km"
        )

        if daily_admission is not None:

            amount = daily_admission["admission_total_eur"]
            unknown = daily_admission["unknown_price_count"]

            print(
                f"  Estimated admission subtotal: "
                f"{amount:.2f} EUR"
            )

            if unknown:
                print(
                    f"  Warning: {unknown} unknown price(s). "
                    f"Admission total is incomplete."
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
        f"Total waiting time: "
        f"{result.get('total_waiting_minutes', 0):.1f} minutes"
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

    admission = result.get("admission_costs")

    if admission is not None:

        print("\n===== Admission Cost Summary =====")
        print("Visitor: One adult foreign visitor")

        for daily in admission["daily_costs"]:

            print(
                f"Day {daily['day_number']}: "
                f"{daily['admission_total_eur']:.2f} EUR"
            )

        print(
            f"Total estimated admission subtotal: "
            f"{admission['total_admission_eur']:.2f} EUR"
        )

        print(
            f"Uncertain prices: "
            f"{admission['uncertain_price_count']}"
        )

        print(
            f"Unknown prices: "
            f"{admission['unknown_price_count']}"
        )

        if admission["unknown_price_count"]:
            print(
                "Warning: Admission total is incomplete."
            )

        print("Optional spending: Not included")
        print("Transport, food and accommodation: Not included")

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

    try:

        dataset_path, attractions = load_validated_dataset()

        destinations = {
            attraction["city"].strip()
            for attraction in attractions
        }

        print("\n===== Dataset Information =====")
        print(f"Active dataset: {dataset_path.name}")
        print(f"Total attractions: {len(attractions)}")
        print(f"Total destinations: {len(destinations)}")
        print(
            f"Valid attractions: "
            f"{len(attractions)}/{len(attractions)}"
        )
        print("Validation warnings: 0")

        preferences = get_user_preferences(attractions)

        print("\nGenerating your personalised itinerary...")

        response = generate_trip(
            preferences,
            dataset_path=dataset_path,
            attractions=attractions
        )

        display_recommendations(
            response["recommendation"]
        )

        if response["status"] == "no_matches":

            print("\nNo matching attractions were found.")
            print("Try changing your interests or destination.")
            return

        if response["status"] == "no_feasible_itinerary":

            print(
                "\nMatching attractions exist, "
                "but none fit your itinerary constraints."
            )

            print(
                "Try changing your dates or "
                "available sightseeing time."
            )

            return

        for warning in response["warnings"]:
            print(f"Note: {warning}")

        display_itinerary(
            response["itinerary"],
            response["destination"],
            preferences["days"]
        )

    except (OSError, ValueError, RuntimeError) as error:

        print(f"\nUnable to generate itinerary: {error}")


if __name__ == "__main__":
    main()
