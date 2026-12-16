
from datetime import date, timedelta


def time_to_minutes(value):
    """Convert HH:MM into minutes after midnight."""

    hours, minutes = map(int, value.split(":"))

    if hours == 24 and minutes == 0:
        return 1440

    if not 0 <= hours < 24 or not 0 <= minutes < 60:
        raise ValueError(f"Invalid time: {value}")

    return hours * 60 + minutes


def is_in_season(month_day, season_start, season_end):
    """Check whether a date belongs to a season."""

    if not season_start or not season_end:
        return True

    if season_start <= season_end:
        return season_start <= month_day <= season_end

    # Winter seasons can cross into the next year.
    return (
        month_day >= season_start
        or month_day <= season_end
    )


def get_date_closure(data, attraction_id, visit_date):
    """Check explicit date-specific closures."""

    exceptions = data["exceptions"].get(
        int(attraction_id), []
    )

    for row in exceptions:

        if row["exception_type"] != "date_closure":
            continue

        start = row["date_start"]
        end = row["date_end"] or start

        if start and start <= visit_date <= end:
            return row

    return None


def get_opening_windows(data, attraction_id, visit_date):
    """Return available opening intervals for a date."""

    attraction_id = int(attraction_id)
    current_date = date.fromisoformat(visit_date)

    if get_date_closure(
        data, attraction_id, visit_date
    ):
        return []

    rows = data["schedules"].get(
        attraction_id, []
    )

    windows = []

    # Check today and overnight intervals from yesterday.
    for offset in (-1, 0):

        schedule_date = current_date + timedelta(
            days=offset
        )

        month_day = schedule_date.strftime("%m-%d")
        weekday = schedule_date.isoweekday()

        for row in rows:

            if row["is_closed_day"] == "1":
                continue

            if not is_in_season(
                month_day,
                row["season_start_mmdd"],
                row["season_end_mmdd"]
            ):
                continue

            raw_weekday = row["weekday_iso"].strip()

            if raw_weekday and int(raw_weekday) != weekday:
                continue

            if not row["open_time"] or not row["close_time"]:
                continue

            overnight = row["crosses_midnight"] == "1"

            if offset == -1 and not overnight:
                continue

            opening = time_to_minutes(
                row["open_time"]
            )

            closing = time_to_minutes(
                row["close_time"]
            )

            if overnight:
                closing += 1440

            last_admission = (
                time_to_minutes(row["last_admission_time"])
                if row["last_admission_time"]
                else None
            )

            if (
                overnight
                and last_admission is not None
                and last_admission < opening
            ):
                last_admission += 1440

            opening += offset * 1440
            closing += offset * 1440

            if last_admission is not None:
                last_admission += offset * 1440

            opening = max(0, opening)
            closing = min(1440, closing)

            if closing <= opening:
                continue

            windows.append({
                "open_minute": opening,
                "close_minute": closing,
                "last_admission_minute": last_admission,
                "schedule_status": row["schedule_status"],
                "data_basis": row["data_basis"],
                "season": row["season_label"],
                "source_id": row["source_id"]
            })

    return sorted(
        windows,
        key=lambda item: item["open_minute"]
    )


def find_visit_slot(
    data,
    attraction_id,
    visit_date,
    arrival_minute,
    duration,
    day_end_minute
):
    """Find the earliest feasible visit."""

    if duration <= 0:
        raise ValueError("Visit duration must be positive.")

    windows = get_opening_windows(
        data,
        attraction_id,
        visit_date
    )

    for window in windows:

        visit_start = max(
            arrival_minute,
            window["open_minute"]
        )

        visit_end = visit_start + duration

        last_admission = window[
            "last_admission_minute"
        ]

        if (
            last_admission is not None
            and visit_start > last_admission
        ):
            continue

        if visit_end > window["close_minute"]:
            continue

        if visit_end > day_end_minute:
            continue

        return {
            "arrival_minute": arrival_minute,
            "visit_start_minute": visit_start,
            "visit_end_minute": visit_end,
            "waiting_minutes": (
                visit_start - arrival_minute
            ),
            "schedule_status": window["schedule_status"],
            "data_basis": window["data_basis"],
            "season": window["season"],
            "source_id": window["source_id"]
        }

    return None
