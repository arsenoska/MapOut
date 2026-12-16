
from datetime import date, datetime, timedelta


def parse_travel_date(value):
    """Convert a travel date into a date object."""

    try:
        return date.fromisoformat(str(value).strip())

    except (ValueError, TypeError) as error:
        raise ValueError(
            "Invalid travel date. Use YYYY-MM-DD."
        ) from error


def parse_start_time(value):
    """Convert a starting time into a time object."""

    try:
        return datetime.strptime(
            str(value).strip(), "%H:%M"
        ).time()

    except (ValueError, TypeError) as error:
        raise ValueError(
            "Invalid starting time. Use HH:MM."
        ) from error


def build_travel_days(
    start_date,
    days,
    daily_start_time,
    minutes_per_day
):
    """Create the calendar and time window for each day."""

    if type(days) is not int or days <= 0:
        raise ValueError("Number of days must be positive.")

    if (
        type(minutes_per_day) is not int
        or not 0 < minutes_per_day <= 960
    ):
        raise ValueError(
            "Sightseeing time must be between 1 and 960 minutes."
        )

    first_date = parse_travel_date(start_date)
    start_time = parse_start_time(daily_start_time)

    travel_days = []

    for index in range(days):

        current_date = first_date + timedelta(days=index)

        start = datetime.combine(
            current_date, start_time
        )

        end = start + timedelta(
            minutes=minutes_per_day
        )

        midnight = datetime.combine(
            current_date + timedelta(days=1),
            datetime.min.time()
        )

        if end > midnight:
            raise ValueError(
                "Daily sightseeing cannot extend past midnight. "
                "Choose an earlier start or fewer hours."
            )

        travel_days.append({
            "day_number": index + 1,
            "date": current_date.isoformat(),
            "weekday": current_date.strftime("%A"),
            "weekday_iso": current_date.isoweekday(),
            "month_day": current_date.strftime("%m-%d"),
            "start_time": start.strftime("%H:%M"),
            "end_time": (
                "24:00" if end == midnight
                else end.strftime("%H:%M")
            ),
            "start_minute": (
                start.hour * 60 + start.minute
            ),
            "end_minute": (
                start.hour * 60
                + start.minute
                + minutes_per_day
            ),
            "minutes_available": minutes_per_day
        })

    return travel_days
