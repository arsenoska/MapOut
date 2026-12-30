
from functools import lru_cache
from sentence_transformers import SentenceTransformer

from src.dataset.duplicate_audit import unique_places
from src.dataset.data_loader import (
    load_attractions,
    get_active_dataset_path
)
from src.dataset.validator import validate_attractions
from src.dataset import v4_preview, v4_bundle
from src.dataset.audit_centres import AUDIT_CENTRES
from src.routing.geocoding import find_starting_location
from src.planning.meal_breaks import break_query, missing_breaks
from src.recommendation.stop_reasons import cuisine_embedding_rows, explain_day
from src.recommendation.food_matches import supports_food_request, unscheduled_cuisine_places
from src.dataset.operations_loader import load_operational_data

from src.recommendation.neural_recommender import (
    MODEL_NAME,
    load_or_generate_embeddings,
    generate_category_embeddings
)
from src.recommendation.recommendation_pipeline import (
    recommend_attractions
)

from src.planning.csp_planner import generate_csp_itinerary
from src.planning.place_choices import (
    check_availability, planning_rows, select_places, verify_required
)
from src.planning.travel_schedule import build_travel_days
from src.planning.admission_costs import calculate_trip_admission


def load_validated_dataset():

    dataset_path = get_active_dataset_path()
    attractions = load_attractions(dataset_path)

    if not attractions:
        raise ValueError("No attractions available.")

    _, total, valid, warnings = validate_attractions(
        attractions,
        verbose=False
    )

    if valid != total or warnings:
        raise ValueError(
            f"Dataset validation failed: {valid}/{total} valid."
        )

    return dataset_path, attractions


@lru_cache(maxsize=1)
def get_model():

    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=1)
def get_category_embeddings():

    return generate_category_embeddings(
        get_model()
    )


def get_destinations(attractions):

    return sorted({
        str(attraction["city"]).strip()
        for attraction in attractions
        if str(attraction["city"]).strip()
    })


# Manually reviewed destination conflicts. Keep the underlying rows for audit.
# ID 256 is 163.6 km from Strumica and lists Bogovinje municipality.
# OSM node 4723968542 also places the peak in the west. Recheck before release.
_LOCATION_HOLDS = {
    ("256", "strumica", "borislavec peak"),

    # Different villages share one unverified pin in V4.
    ("7475", "negotino", "church of saint nicholas, negotino area"),
    ("7476", "negotino", "dolni disan mosque"),
}


def destination_candidates(attractions, destination):
    """Preserve order for embeddings. Distance alone never excludes a place."""
    city = destination.strip().casefold()
    return list(unique_places(
        row for row in attractions
        if row["city"].strip().casefold() == city
        and (str(row.get("id", "")).strip(), city,
             row.get("name", "").strip().casefold()) not in _LOCATION_HOLDS
    ))


def get_destination_categories(attractions, destination):

    categories = set()

    for attraction in destination_candidates(attractions, destination):

        values = attraction.get("categories", [])

        if isinstance(values, str):
            values = values.split("|")

        for category in values:

            category = str(category).strip()

            if category:
                categories.add(category)

    return sorted(categories)


def resolve_trip_start(preferences, destination):
    """Resolve once per trip. The same origin is used each day."""
    mode = preferences.get("start_from", "first_stop")
    address = (preferences.get("start_address") or "").strip()
    point = preferences.get("starting_point")
    if mode != "address" and address:
        raise ValueError("Select address mode to use a hotel or address.")
    if mode == "first_stop":
        # Preserve an existing resolved point supplied by CLI callers.
        return point
    if point is not None:
        raise ValueError("Choose just one starting location.")
    if mode not in ("city_centre", "address"):
        raise ValueError("Unknown starting location mode.")
    centre = AUDIT_CENTRES.get(destination)
    if centre is None:
        raise ValueError("No reference point for this destination.")
    if mode == "city_centre":
        return dict(name=f"{destination} centre (approximate)",
                    latitude=centre[0], longitude=centre[1])
    if not address:
        raise ValueError("Enter a hotel name or address.")
    try:
        return find_starting_location(address, destination, reference=centre)
    except RuntimeError:
        raise ValueError("Address lookup unavailable. Try the city centre.") from None


def generate_trip(
    preferences,
    dataset_path=None,
    attractions=None,
    *, exact_stops=False
):

    if dataset_path is None or attractions is None:

        dataset_path, attractions = load_validated_dataset()

    destination = preferences["destination"].strip()
    interests = preferences["interests"].strip()
    transport_mode = preferences.get("transport_mode", "walking")
    if transport_mode not in ("walking", "driving"):
        raise ValueError("Use walking or driving.")

    if not interests:
        raise ValueError("Travel interests are required.")

    destinations = get_destinations(attractions)

    destination = next(
        (
            city for city in destinations
            if city.lower() == destination.lower()
        ),
        None
    )

    if destination is None:
        raise ValueError("Destination not found.")

    days = preferences["days"]
    minutes_per_day = preferences["minutes_per_day"]

    travel_days = build_travel_days(
        preferences["start_date"],
        days,
        preferences["daily_start_time"],
        minutes_per_day
    )

    allowed_places, chosen = select_places(
        destination_candidates(attractions, destination), preferences
    )
    destination_attractions = allowed_places
    starting_point = resolve_trip_start(preferences, destination)
    installed_v4 = dataset_path.resolve() == (v4_bundle.BUNDLE / v4_bundle.NAME).resolve()
    preview = installed_v4 or dataset_path.resolve() == v4_bundle.PREPARED.resolve()
    operational_data = None
    if preview:
        directory = (v4_bundle.BUNDLE / "operations" if installed_v4
                     else v4_bundle.RESEARCH_OPS)
        operational_data = v4_preview.checked_operations(attractions, directory)
        destination_attractions = v4_preview.available_candidates(
            destination_attractions, operational_data, travel_days
        )
        if chosen:
            check_availability(chosen, destination_attractions)
        if not destination_attractions:
            raise ValueError("No place has usable hours for these dates and times.")
    elif dataset_path.name == "attractions_v3_enriched.csv":
        operational_data = load_operational_data()
    if not destination_attractions:
        raise ValueError("No eligible attractions for this destination.")

    requested = tuple(key for key in ("lunch", "coffee")
                      if preferences.get("include_" + key, False))
    if requested and not preview:
        raise ValueError("Lunch and coffee scheduling requires V4.")
    query = interests
    food_filter = supports_food_request if preview else None
    if requested:
        query, food_filter = break_query(interests, requested)

    model = get_model()

    attraction_embeddings = load_or_generate_embeddings(
        cuisine_embedding_rows(destination_attractions) if preview else destination_attractions,
        model
    )

    category_embeddings = get_category_embeddings()

    recommendation_result = recommend_attractions(
        attractions=destination_attractions,
        attraction_embeddings=attraction_embeddings,
        category_embeddings=category_embeddings,
        user_interests=query,
        model=model,
        alpha=0.4,
        min_relevance=0.65,
        match_filter=food_filter
    )

    if requested:
        recommendation_result["original_query"] = interests
        recommendation_result["requested_breaks"] = list(requested)

    recommendations = recommendation_result[
        "recommendations"
    ]

    response = {
        "status": "success",
        "destination": destination,
        "dataset": dataset_path.name,
        "recommendation": recommendation_result,
        "itinerary": None,
        "warnings": []
    }

    if preview:
        response["warnings"].append(
            "V4 uses reported or estimated hours. Check before visiting. "
            "Places without usable hours are omitted. Unknown prices are excluded from totals."
        )

    if preview and recommendation_result.get("unsupported_interests"):
        missing = ", ".join(recommendation_result["unsupported_interests"])
        response["warnings"].append(
            f"No suitable match for these dates and preferences: {missing}."
        )

    if preview and recommendation_result.get("unsupported_interests"):
        leads = unscheduled_cuisine_places(
            allowed_places,
            operational_data, recommendation_result
        )
        if leads:
            response["warnings"].append(
                "Macedonian cuisine options outside your itinerary: "
                + ", ".join(leads) + ". Opening hours unknown. Check before visiting."
            )

    recommendations = planning_rows(recommendations, chosen)
    if exact_stops:
        recommendations = [row for row in recommendations if str(row["id"]) in chosen]
    if not recommendations:

        response["status"] = "no_matches"

        response["warnings"].append(
            "No matching attractions were found."
        )

        return response

    if recommendation_result["unsupported_interests"]:

        response["warnings"].append(
            "Some interests could not be matched."
        )

    result = generate_csp_itinerary(
        attractions=recommendations,
        destination=destination,
        interests=recommendation_result["eligible_interests"],
        days=days,
        minutes_per_day=minutes_per_day,
        starting_point=starting_point,
        transport_mode=transport_mode,
        use_neural=True,
        travel_days=(
            travel_days
            if operational_data is not None
            else None
        ),
        operational_data=operational_data,
        requested_breaks=requested,
        space_food_stops=preview
    )

    if chosen:
        verify_required(result["days"], chosen)
    for day, schedule in zip(
        result["days"],
        travel_days
    ):
        day["schedule"] = schedule
        explain_day(day)
        for missing in missing_breaks(day, requested):
            response["warnings"].append(
                f"Day {schedule['day_number']}: no suitable {missing} stop was scheduled."
            )

    if operational_data is not None:

        result["admission_costs"] = calculate_trip_admission(
            operational_data,
            result
        )

    else:

        response["warnings"].append(
            "Operational schedules and prices are unavailable."
        )

    if preferences.get("start_from") == "address":
        response["warnings"].append("Check the matched starting address before travelling.")
    response["itinerary"] = result

    if not result["total_attractions"]:

        response["status"] = "no_feasible_itinerary"

        response["warnings"].append(
            "Matching attractions exist, but none fit "
            "the current itinerary constraints."
        )

        return response

    if result.get("candidate_limit_applied"):

        response["warnings"].append(
            "Planning used a subset of eligible attractions."
        )

    if result.get("search_limit_reached"):

        response["warnings"].append(
            "Search limit reached. A better itinerary may exist."
        )

    empty_days = sum(
        not day["attractions"]
        for day in result["days"]
    )

    if empty_days:

        response["warnings"].append(
            f"{empty_days} day(s) could not be filled."
        )

    response["warnings"].extend([
        "Opening hours and accessibility are not fully verified.",
        "Admission prices are informational estimates.",
        f"Daily scheduling uses {transport_mode} estimates.",
        "Return travel is not included."
    ])

    return response
