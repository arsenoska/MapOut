
from decimal import Decimal, InvalidOperation


STANDARD_TICKET_TYPES = {
    "adult_single",
    "adult_foreign",
    "adult_domestic",
    "free_admission",
}

OPTIONAL_TICKET_TYPES = {
    "tandem_flight",
    "lift_pass",
    "tasting",
    "meal",
    "boat_trip",
    "event_ticket",
    "rides",
}


def parse_price(value):

    try:
        price = Decimal(str(value).strip())

        if not price.is_finite() or price < 0:
            return None

        return price

    except (InvalidOperation, ValueError, TypeError):
        return None


def get_price_label(row, amount):

    status = row.get("price_status", "")
    basis = row.get("data_basis", "")

    if amount == 0:

        if basis == "assumed":
            return "Assumed free admission"

        if basis == "osm_tag":
            return "Free according to OpenStreetMap (unverified)"

        if status == "verified" and basis == "published":
            return "Free admission (published)"

        return "Estimated free admission"

    if status == "verified" and basis == "published":
        return "Published admission price"

    if basis == "published":
        return "Published price (secondary source)"

    return "Estimated admission price"


def get_admission_cost(data, attraction_id):

    attraction_id = int(attraction_id)

    rows = data["prices"].get(attraction_id, [])

    standard_prices = []
    optional_prices = []
    alternative_prices = []

    for row in rows:

        amount = parse_price(
            row.get("eur_equivalent")
        )

        if amount is None:
            continue

        ticket_type = row.get("ticket_type", "")
        mandatory = row.get("is_mandatory") == "1"

        price = {
            "ticket_type": ticket_type,
            "amount_eur": float(amount),
            "price_status": row.get("price_status"),
            "data_basis": row.get("data_basis"),
            "source_id": row.get("source_id"),
            "condition": row.get("condition"),
            "is_mandatory": mandatory,
            "label": get_price_label(row, amount),
        }

        if ticket_type in STANDARD_TICKET_TYPES:

            if mandatory or amount == 0:
                standard_prices.append(price)
            else:
                alternative_prices.append(price)

        elif ticket_type in OPTIONAL_TICKET_TYPES:

            if not mandatory:
                optional_prices.append(price)
            else:
                alternative_prices.append(price)

        else:
            alternative_prices.append(price)

    # Default: one adult foreign visitor.
    # Do not combine different ticket alternatives.

    priority = {
        "adult_foreign": 0,
        "adult_single": 1,
        "free_admission": 2,
    }

    eligible_prices = [
        price
        for price in standard_prices
        if price["ticket_type"] in priority
    ]

    eligible_prices.sort(
        key=lambda price: (
            priority[price["ticket_type"]],
            price["data_basis"] != "published",
        )
    )

    selected = (
        eligible_prices[0]
        if eligible_prices else None
    )

    return {
        "attraction_id": attraction_id,
        "admission_eur": (
            selected["amount_eur"]
            if selected else None
        ),
        "admission_label": (
            selected["label"]
            if selected else "Admission price unknown"
        ),
        "selected_ticket": selected,
        "optional_prices": optional_prices,
        "alternative_prices": alternative_prices,
    }


def calculate_daily_admission(data, attractions):

    total = Decimal("0.00")
    unknown_count = 0
    uncertain_count = 0
    details = []

    for attraction in attractions:

        price = get_admission_cost(
            data,
            attraction["id"]
        )

        price["name"] = attraction["name"]

        details.append(price)

        amount = price["admission_eur"]

        if amount is None:
            unknown_count += 1
            continue

        total += Decimal(str(amount))

        selected = price["selected_ticket"]

        if (
            selected["data_basis"] != "published"
            or selected["price_status"] != "verified"
        ):
            uncertain_count += 1

    return {
        "admission_total_eur": float(
            total.quantize(Decimal("0.01"))
        ),
        "unknown_price_count": unknown_count,
        "uncertain_price_count": uncertain_count,
        "optional_spending_included": False,
        "details": details,
    }


def calculate_trip_admission(data, itinerary):

    daily_costs = []

    total = Decimal("0.00")
    unknown_count = 0
    uncertain_count = 0

    for day_number, day in enumerate(
        itinerary["days"],
        start=1
    ):

        daily = calculate_daily_admission(
            data,
            day["attractions"]
        )

        daily["day_number"] = day_number

        daily_costs.append(daily)

        total += Decimal(
            str(daily["admission_total_eur"])
        )

        unknown_count += daily["unknown_price_count"]
        uncertain_count += daily["uncertain_price_count"]

    return {
        "daily_costs": daily_costs,
        "total_admission_eur": float(
            total.quantize(Decimal("0.01"))
        ),
        "unknown_price_count": unknown_count,
        "uncertain_price_count": uncertain_count,
        "optional_spending_included": False,
        "visitor_type": "adult_foreign",
        "visitor_count": 1,
    }
