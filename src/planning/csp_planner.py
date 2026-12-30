import math
from functools import lru_cache
from src.planning.opening_hours import find_visit_slot
from src.routing.route_matrix import get_route_matrix
from src.planning.route_refinement import refine_day
from src.planning.meal_breaks import family, label, valid_order


MAX_CSP_CANDIDATES = 20
BEAM_WIDTH = 80
MAX_SEARCH_NODES = 60000
DEFAULT_TRANSFER_MINUTES = 40.0
EPSILON = 1e-7

NEURAL_RELEVANCE_WEIGHT = 40.0
INTEREST_COVERAGE_WEIGHT = 100.0
CATEGORY_BALANCE_WEIGHT = 80.0
VISIT_UTILIZATION_WEIGHT = 400.0
MAX_ADAPTIVE_CANDIDATES = 40
MIN_RELEVANCE = 0.65


def generate_csp_itinerary(
    attractions,
    destination,
    interests,
    days,
    minutes_per_day,
    starting_point=None,
    transport_mode="walking",
    max_transfer_minutes=None,
    use_neural=False,
    min_relevance=MIN_RELEVANCE,
    travel_days=None,
    operational_data=None,
    requested_breaks=(),
    space_food_stops=False,
):
    """Generate a multi-day itinerary without budget constraints."""

    if transport_mode not in ("walking", "driving"):
        raise ValueError("Use walking or driving.")

    if not 0 <= min_relevance <= 1:
        raise ValueError("Relevance threshold must be between 0 and 1.")

    if days <= 0 or minutes_per_day <= 0:
        raise ValueError("Days and sightseeing time must be positive.")

    if max_transfer_minutes is not None:
        if not math.isfinite(float(max_transfer_minutes)) or max_transfer_minutes <= 0:
            raise ValueError("Invalid maximum transfer time.")

    calendar_enabled = travel_days is not None
    if requested_breaks and not calendar_enabled:
        raise ValueError("Breaks require a calendar and operational data.")

    if calendar_enabled != (operational_data is not None):
        raise ValueError(
            "Travel days and operational data must be supplied together."
        )

    if calendar_enabled:
        if len(travel_days) != days:
            raise ValueError("Travel calendar length does not match trip days.")

        for day in travel_days:
            if not (
                0 <= day["start_minute"]
                < day["end_minute"] <= 1440
            ):
                raise ValueError("Invalid daily sightseeing window.")

            if day["end_minute"] - day["start_minute"] != minutes_per_day:
                raise ValueError("Daily sightseeing duration does not match.")

    # Apply the existing inter-stop limit to the selected mode.
    transfer_limit = (
        float(max_transfer_minutes)
        if max_transfer_minutes is not None
        else DEFAULT_TRANSFER_MINUTES
    )

    interests = {
        str(value).strip().lower()
        for value in interests
        if str(value).strip()
    }

    if not interests and not use_neural:
        raise ValueError("Choose at least one interest.")

    if starting_point is not None:
        try:
            start_lat = float(starting_point["latitude"])
            start_lon = float(starting_point["longitude"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Invalid starting location.") from error

        if not (
            math.isfinite(start_lat)
            and math.isfinite(start_lon)
            and -90 <= start_lat <= 90
            and -180 <= start_lon <= 180
        ):
            raise ValueError("Invalid starting location.")

    # STEP 1: Filter by destination, interests, relevance,
    # duration, and coordinates.

    suitable = []

    for attraction in attractions:

        if str(attraction.get("city", "")).strip().lower() != destination.lower():
            continue

        categories = attraction.get("categories", [])

        if isinstance(categories, str):
            categories = categories.split("|")

        matches = interests.intersection(
            str(category).strip().lower()
            for category in categories
        )

        if use_neural:

            if "_best_interest_score" not in attraction:
                raise ValueError(
                    "Neural mode requires ranked recommendations."
                )

            # Apply relevance filtering only when positive
            # interests exist.
            if (
                interests
                and not attraction.get("must_visit")
                and attraction["_best_interest_score"] < min_relevance
            ):
                continue

        else:

            if not matches:
                continue

        try:
            duration = int(attraction["visit_duration_min"])
            latitude = float(attraction["latitude"])
            longitude = float(attraction["longitude"])
        except (ValueError, TypeError, KeyError):
            continue

        if not (
            0 < duration <= minutes_per_day
            and math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            continue

        item = attraction.copy()
        role = label(item, requested_breaks)
        if role:
            item["break_type"] = role
        item["_duration"] = duration
        item["_interest_matches"] = len(matches)

        if calendar_enabled:

            available = any(
                find_visit_slot(
                    operational_data,
                    item["id"],
                    day["date"],
                    day["start_minute"],
                    duration,
                    day["end_minute"]
                ) is not None
                for day in travel_days
            )

            if not available:
                continue

        suitable.append(item)

    mixed = space_food_stops and any(family(row) is None for row in suitable)
    matching_count = len(suitable)

    if use_neural:

        suitable.sort(
            key=lambda item: (
                item["_balanced_rank"],
                item["_duration"],
                str(item.get("name", "")).lower(),
            )
        )

    else:

        suitable.sort(
            key=lambda item: (
                -item["_interest_matches"],
                item["_duration"],
                str(item.get("name", "")).lower(),
            )
        )

    candidate_limit = MAX_CSP_CANDIDATES
    if use_neural:
        candidate_limit = min(MAX_ADAPTIVE_CANDIDATES, max(
            MAX_CSP_CANDIDATES, 10 * days
        ))
    if sum(bool(row.get("must_visit")) for row in suitable) > candidate_limit:
        raise ValueError(f"Choose at most {candidate_limit} must-visit places for this trip.")
    suitable = suitable[:candidate_limit]
    n = len(suitable)

    def empty_day():

        return {
            "attractions": [],
            "stop_legs": [],
            "visit_slots": [],
            "waiting_minutes": 0.0,
            "visit_minutes": 0,
            "travel_minutes": 0.0,
            "minutes": 0.0,
            "distance_km": 0.0,
            "start_travel_minutes": 0.0,
            "start_distance_km": 0.0,
        }

    def empty_result():

        return {
            "days": [empty_day() for _ in range(days)],
            "starting_point": starting_point,
            "transport_mode": transport_mode,
            "total_attractions": 0,
            "total_visit_minutes": 0,
            "total_travel_minutes": 0.0,
            "total_waiting_minutes": 0.0,
            "total_distance_km": 0.0,
            "total_matching_attractions": matching_count,
            "csp_candidates_considered": n,
            "candidate_limit_applied": matching_count > n,
            "search_limit_reached": False,
            "search_nodes_explored": 0,
        }

    if n == 0:
        return empty_result()

    # STEP 2: Retrieve walking and driving matrices.

    walking = get_route_matrix(
        suitable,
        "walking",
        starting_point=starting_point
    )

    driving = get_route_matrix(
        suitable,
        "driving",
        starting_point=starting_point
    )

    offset = 1 if starting_point is not None else 0

    def matrix_value(matrix, field, row, column):

        try:
            value = matrix[field][row][column]

            if value is None:
                return None

            value = float(value)

            if math.isfinite(value) and value >= 0:
                return value

        except (KeyError, IndexError, TypeError, ValueError):
            pass

        return None

    def travel(matrix, first, second):

        minutes = matrix_value(
            matrix, "durations", first, second
        )

        distance = matrix_value(
            matrix, "distances", first, second
        )

        if minutes is None or distance is None:
            return None

        return minutes, distance

    schedule_matrix = driving if transport_mode == "driving" else walking

    def scheduled_leg(a, b):

        return travel(
            schedule_matrix,
            a + offset,
            b + offset
        )

    def hotel_leg(index):

        if starting_point is None:
            return (0.0, 0.0)

        return travel(
            schedule_matrix,
            0,
            index + offset
        )

    # STEP 3: Identify nearby attractions.

    neighbors = [[] for _ in range(n)]

    for i in range(n):

        for j in range(n):

            if i == j:
                continue

            leg = scheduled_leg(i, j)

            if leg is not None and leg[0] <= transfer_limit:
                neighbors[i].append(j)

    connected = [
        i for i in range(n)
        if neighbors[i]
    ]

    # Preserve the earlier proximity-grouping behavior.
    candidates = (
        connected if len(connected) >= 2
        else list(range(n))
    )

    def priority(index):

        nearby_times = sorted(
            scheduled_leg(index, j)[0]
            for j in neighbors[index]
        )

        nearby_score = (
            sum(nearby_times[:3])
            if nearby_times else 10000
        )

        first_leg = hotel_leg(index)

        start_time = (
            first_leg[0]
            if first_leg is not None else 10000
        )

        if use_neural:

            return (
                suitable[index]["_balanced_rank"],
                -len(neighbors[index]),
                nearby_score,
                start_time if starting_point is not None else 0,
                suitable[index]["_duration"],
            )

        return (
            -len(neighbors[index]),
            nearby_score,
            start_time if starting_point is not None else 0,
            -suitable[index]["_interest_matches"],
            suitable[index]["_duration"],
        )

    if use_neural:
        candidates = list(range(n))

    candidates.sort(key=priority)
    if mixed:
        # Seed the beam with sightseeing so it can separate two food visits.
        first = next((i for i in candidates if family(suitable[i]) is None), None)
        if first is not None:
            candidates.remove(first)
            candidates.insert(0, first)

    # STEP 4: Validate daily routes.

    @lru_cache(maxsize=65536)
    def route_metrics(route, day_index=0):

        if not route:
            return (0, 0.0, 0.0, 0.0, ())

        if (mixed or requested_breaks) and not valid_order(
            (suitable[index] for index in route), mixed
        ):
            return None

        visiting = 0
        traveling = 0.0
        distance = 0.0
        waiting = 0.0
        visit_slots = []

        schedule = (
            travel_days[day_index]
            if calendar_enabled
            else None
        )

        current_minute = (
            schedule["start_minute"]
            if schedule else 0
        )

        for position, index in enumerate(route):

            if position == 0:
                leg = hotel_leg(index)

            else:
                leg = scheduled_leg(
                    route[position - 1],
                    index
                )

            if leg is None:
                return None

            if position > 0 and leg[0] > transfer_limit:
                return None

            traveling += leg[0]
            distance += leg[1]

            current_minute += leg[0]

            attraction = suitable[index]
            duration = attraction["_duration"]

            if calendar_enabled:

                lunch = attraction.get("break_type") == "lunch"
                earliest = max(current_minute, 720) if lunch else current_minute
                latest = min(schedule["end_minute"], 900) if lunch else schedule["end_minute"]
                slot = find_visit_slot(
                    operational_data, attraction["id"], schedule["date"],
                    earliest, duration, latest
                )
                if slot is not None and earliest > current_minute:
                    slot = dict(slot, arrival_minute=current_minute,
                                waiting_minutes=slot["waiting_minutes"] + earliest - current_minute)

                if slot is None:
                    return None

                waiting += slot["waiting_minutes"]
                current_minute = slot["visit_end_minute"]

                visit_slots.append(slot)

            else:
                current_minute += duration

            visiting += duration

            if (
                visiting + traveling + waiting
                > minutes_per_day + EPSILON
            ):
                return None

        return (
            visiting,
            traveling,
            distance,
            waiting,
            tuple(visit_slots)
        )

    # STEP 5: Score feasible itineraries.

    def state_score(routes):

        selected = [
            index
            for route in routes
            for index in route
        ]

        metrics = [
            route_metrics(route, day_index)
            for day_index, route in enumerate(routes)
        ]

        if any(metric is None for metric in metrics):
            return float("-inf")

        travel_minutes = sum(
            metric[1]
            for metric in metrics
        )

        daily_loads = [
            metric[0] + metric[1] + metric[3]
            for metric in metrics
        ]

        imbalance = max(daily_loads) - min(daily_loads)
        # Reward a requested visit, while discouraging idle time before lunch.
        break_value = sum(
            120 - 2 * slot["waiting_minutes"]
            for route, metric in zip(routes, metrics)
            for i, slot in zip(route, metric[4])
            if suitable[i].get("break_type")
        ) if requested_breaks else 0

        if use_neural:

            relevance = sum(
                suitable[index]["_best_interest_score"]
                for index in selected
            )

            covered_interests = set()

            for index in selected:

                scores = suitable[index].get(
                    "_interest_scores", {}
                )

                for interest, score in scores.items():

                    if score >= min_relevance:
                        covered_interests.add(interest)

            category_counts = {interest: 0 for interest in interests}
            for index in selected:
                categories = suitable[index].get("categories", [])
                if isinstance(categories, str):
                    categories = categories.split("|")
                labels = {str(category).strip().lower() for category in categories}
                for interest in interests & labels:
                    category_counts[interest] += 1

            counts = list(category_counts.values())
            category_coverage = sum(count > 0 for count in counts)
            balance = min(counts) / max(counts) if counts and max(counts) else 0.0
            visit_utilization = sum(metric[0] for metric in metrics) / (
                days * minutes_per_day
            )

            return (
                break_value + 35 * len(selected)
                + NEURAL_RELEVANCE_WEIGHT * relevance
                + INTEREST_COVERAGE_WEIGHT * len(covered_interests)
                + 100 * category_coverage
                + CATEGORY_BALANCE_WEIGHT * balance
                + VISIT_UTILIZATION_WEIGHT * visit_utilization
                - 0.6 * travel_minutes
                - 0.65 * imbalance
            )

        relevance = sum(
            suitable[index]["_interest_matches"]
            for index in selected
        )

        return (
            break_value + 100 * len(selected)
            + 5 * relevance
            - 0.6 * travel_minutes
            - 0.08 * imbalance
        )

    # Prefer feasible routes covering the most explicit choices before scoring quality.
    required = {i for i, item in enumerate(suitable) if item.get("must_visit")}

    def selection_score(routes):
        count = sum(i in required for route in routes for i in route)
        return count, state_score(routes)

    score = selection_score if required else state_score

    # STEP 6: Bounded beam search.

    initial_routes = tuple(
        () for _ in range(days)
    )

    beam = [initial_routes]

    nodes = 0
    search_limit_reached = False

    for candidate in candidates:

        next_states = list(beam)

        for routes in beam:

            if nodes >= MAX_SEARCH_NODES:
                search_limit_reached = True
                break

            for day_index in range(days):

                old_route = routes[day_index]

                for position in range(len(old_route) + 1):

                    if nodes >= MAX_SEARCH_NODES:
                        search_limit_reached = True
                        break

                    nodes += 1

                    new_route = (
                        old_route[:position]
                        + (candidate,)
                        + old_route[position:]
                    )

                    if route_metrics(new_route, day_index) is None:
                        continue

                    new_routes = list(routes)
                    new_routes[day_index] = new_route

                    next_states.append(
                        tuple(new_routes)
                    )

                if search_limit_reached:
                    break

            if search_limit_reached:
                break

        # Remove duplicate routes and retain the best states.

        unique_states = list(
            dict.fromkeys(next_states)
        )

        beam = sorted(
            unique_states,
            key=score,
            reverse=True,
        )[:BEAM_WIDTH]

        if search_limit_reached:
            break

    best_routes = max(
        beam,
        key=score
    )

    # STEP 7: Format daily results.

    def format_day(route, day_index):

        if not route:

            result = empty_day()

            if calendar_enabled:
                result["schedule"] = travel_days[day_index]

            return result

        visiting, traveling, distance, waiting, visit_slots = (
            route_metrics(route, day_index)
        )

        stop_legs = []

        for position, index in enumerate(route):

            if position == 0:

                if starting_point is not None:

                    from_index = 0

                    from_name = starting_point.get(
                        "name", "Starting point"
                    )

                else:

                    from_index = None
                    from_name = None

            else:

                previous = route[position - 1]

                from_index = previous + offset

                from_name = suitable[previous]["name"]

            to_index = index + offset

            walking_info = (
                travel(walking, from_index, to_index)
                if from_index is not None else None
            )

            driving_info = (
                travel(driving, from_index, to_index)
                if from_index is not None
                else None
            )

            stop_legs.append({

                "from": from_name,

                "walking_minutes": (
                    round(walking_info[0], 1)
                    if walking_info is not None else None
                ),

                "driving_minutes": (
                    round(driving_info[0], 1)
                    if driving_info is not None else None
                ),

                "walking_distance_km": (
                    round(walking_info[1], 2)
                    if walking_info is not None else None
                ),

                "driving_distance_km": (
                    round(driving_info[1], 2)
                    if driving_info is not None else None
                ),
            })

        first_leg = hotel_leg(route[0])

        return {

            "attractions": [
                suitable[i] for i in route
            ],

            "stop_legs": stop_legs,

            "visit_slots": [
                dict(slot) for slot in visit_slots
            ],

            "waiting_minutes": round(waiting, 1),

            "schedule": (
                travel_days[day_index]
                if calendar_enabled else None
            ),

            "visit_minutes": visiting,

            "travel_minutes": round(traveling, 1),

            "minutes": round(
                visiting + traveling + waiting, 1
            ),

            "distance_km": round(distance, 2),

            "start_travel_minutes": round(
                first_leg[0], 1
            ),

            "start_distance_km": round(
                first_leg[1], 2
            ),
        }

    daily = []
    for day_index, route in enumerate(best_routes):
        previous = format_day(route, day_index)
        improved = refine_day(route, day_index, route_metrics)
        day = format_day(improved, day_index) if improved != route else previous.copy()
        day["route_before"] = {
            key: previous[key] for key in (
                "travel_minutes", "distance_km", "waiting_minutes", "minutes"
            )
        }
        day["route_reordered"] = improved != route
        daily.append(day)

    return {

        "days": daily,

        "total_waiting_minutes": round(
            sum(day["waiting_minutes"] for day in daily),
            1
        ),

        "starting_point": starting_point,

        "transport_mode": transport_mode,

        "total_attractions": sum(
            len(day["attractions"])
            for day in daily
        ),

        "total_visit_minutes": sum(
            day["visit_minutes"]
            for day in daily
        ),

        "total_travel_minutes": round(
            sum(
                day["travel_minutes"]
                for day in daily
            ), 1
        ),

        "total_distance_km": round(
            sum(
                day["distance_km"]
                for day in daily
            ), 2
        ),

        "total_matching_attractions": matching_count,

        "csp_candidates_considered": n,

        "candidate_limit_applied": matching_count > n,

        "search_limit_reached": search_limit_reached,

        "search_nodes_explored": nodes,
    }
