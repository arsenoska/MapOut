from src.data_loader import load_attractions
from src.csp_planner import generate_csp_itinerary
from src.geocoding import find_starting_location


def ask_positive_int(prompt):
    """Ask for a positive whole number."""
    while True:
        try:
            value = int(input(prompt))
            if value > 0:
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
        return f"Estimated €{price:.2f}"
    except (ValueError, TypeError):
        return "Price unavailable"


def get_user_preferences(attractions):
    destinations = sorted({
        str(attraction.get("city", "")).strip()
        for attraction in attractions
        if str(attraction.get("city", "")).strip()
    })

    print("\n===== Welcome to MapOut =====")
    print("\nAvailable destinations:")
    print(", ".join(destinations))

    while True:
        entered = input("\nChoose a destination: ").strip()
        destination = next(
            (city for city in destinations
             if city.lower() == entered.lower()),
            None
        )
        if destination is not None:
            break
        print("Destination not found. Please choose from the list.")

    days = ask_positive_int("Number of days: ")
    hours = ask_positive_int("Available sightseeing hours per day: ")

    categories = set()
    for attraction in attractions:
        if str(attraction.get("city", "")).strip().lower() != destination.lower():
            continue

        values = attraction.get("categories", [])
        if isinstance(values, str):
            values = values.split("|")

        for category in values:
            category = str(category).strip()
            if category:
                categories.add(category)

    available_interests = sorted(categories)

    print("\nAvailable interests:")
    print(", ".join(available_interests))

    while True:
        entered = input("Choose interests (separated by commas): ")
        requested = [part.strip() for part in entered.split(",") if part.strip()]

        interests = []
        for item in requested:
            match = next(
                (category for category in available_interests
                 if category.lower() == item.lower()),
                None
            )
            if match and match not in interests:
                interests.append(match)

        if interests:
            break
        print("Please choose at least one valid interest.")

    starting_point = None

    while True:
        address = input(
            "Starting hotel or address (press Enter to skip): "
        ).strip()

        if not address:
            break

        try:
            match = find_starting_location(address, destination)
            print(f"Found location: {match['name']}")

            confirmed = input(
                "Is this correct? (yes/no): "
            ).strip().lower()

            if confirmed in ("yes", "y"):
                starting_point = match
                break

            print("Please enter a more specific hotel name or address.")

        except (ValueError, RuntimeError) as error:
            print(f"Could not find location: {error}")
            print("Try another address or press Enter to skip.")

    return {
        "destination": destination,
        "interests": interests,
        "days": days,
        "minutes_per_day": hours * 60,
        "starting_point": starting_point,
    }


def format_travel(minutes):
    if minutes is None:
        return "unavailable"
    return f"{minutes:.1f} min"


def display_itinerary(result, destination, days):
    print(f"\n===== MapOut - {days}-Day Trip to {destination} =====")
    print("Route order: nearby attractions, with walking and driving estimates")
    print("Daily time limits use walking estimates (no return trip included).")

    if result.get("candidate_limit_applied"):
        print(
            "\nAttraction selection: "
            f"{result['csp_candidates_considered']} of "
            f"{result['total_matching_attractions']} matching attractions "
            "were considered for detailed planning."
        )

    if result.get("starting_point"):
        print("Starting location:", result["starting_point"]["name"])
        print("Travel from this location is included in each day's totals.")

    for day_number, day in enumerate(result["days"], start=1):
        print(f"\nDay {day_number}:")

        if not day["attractions"]:
            print("  No attractions planned for this day.")

        for position, attraction in enumerate(day["attractions"]):
            print(f"  - {attraction['name']}")

            legs = day.get("stop_legs", [])
            leg = legs[position] if position < len(legs) else None

            if leg and leg.get("from") is not None:
                walking = format_travel(leg.get("walking_minutes"))
                driving = format_travel(leg.get("driving_minutes"))
                print(
                    f"    From {leg['from']}: "
                    f"Walking {walking} | Driving {driving}"
                )
            elif position == 0:
                print("    First stop (no hotel provided)")

            print(
                f"    Visit duration: "
                f"{attraction['visit_duration_min']} minutes"
            )
            print(
                f"    Admission: {format_attraction_price(attraction)}"
            )

        print(f"\n  Visit time: {day['visit_minutes']} minutes")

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
        print(f"  Total time: {day['minutes']:.1f} minutes")
        print(f"  Route distance: {day['distance_km']:.2f} km")

    print("\n===== Trip Summary =====")
    print("Total attractions:", result["total_attractions"])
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
            "\nNote: The itinerary was generated from a subset "
            "of matching attractions."
        )

    print("\nAdmission prices are informational estimates.")
    print("Confirm prices before visiting.")
    print("========================")


def main():
    attractions = load_attractions()
    preferences = get_user_preferences(attractions)

    print("\nGenerating your personalized itinerary...")

    try:
        result = generate_csp_itinerary(
            attractions=attractions,
            **preferences
        )
        display_itinerary(
            result,
            preferences["destination"],
            preferences["days"]
        )
    except (ValueError, RuntimeError) as error:
        print(f"\nUnable to generate itinerary: {error}")


if __name__ == "__main__":
    main()
