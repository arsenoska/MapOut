import math


# Categories supported by MapOut
valid_categories = [
    "History",
    "Culture",
    "Nature",
    "Adventure",
    "Relaxation",
    "Food",
    "Entertainment",
    "Beach",
    "Shopping",
    "Museum",
    "Art",
    "Family",
    "Archaeology",
    "Literature",
    "Music"
]


# Required fields for all dataset versions
required_fields = [
    "id",
    "name",
    "city",
    "region",
    "categories",
    "latitude",
    "longitude",
    "estimated_cost_eur",
    "visit_duration_min",
    "availability",
    "source"
]


# Additional fields in the enriched dataset
extended_fields = [
    "name_local",
    "primary_type",
    "locality",
    "municipality",
    "statistical_region",
    "geo_status",
    "description",
    "description_status",
    "text_quality",
    "description_source",
    "visitor_relevance_tier"
]


# Statistical regions of North Macedonia
valid_statistical_regions = {
    "Eastern",
    "Northeastern",
    "Pelagonia",
    "Polog",
    "Skopje",
    "Southeastern",
    "Southwestern",
    "Vardar"
}


# Supported geographical validation statuses
valid_geo_statuses = {
    "polygon_assigned",
    "polygon_assigned_flagged",
    "polygon_nearest_consistent (shoreline/border tolerance)",
    "reviewed_accepted_multi_municipality_feature",
    "unmatched_source_value_used (water feature outside polygons)",
    "reviewed_accepted_water_feature",
    "reviewed_accepted_shoreline_point"
}


# Supported description statuses and corresponding quality values
valid_description_statuses = {
    "source_verified_secondary": "source_verified",
    "written_draft_general_knowledge_review_recommended": "description",
    "auto_generated": "auto_generated",
    "metadata_stub": "metadata_stub"
}


# Supported visitor relevance tiers
valid_relevance_tiers = {
    "core",
    "standard",
    "niche"
}


def validate_extended_fields(attraction):
    """Validate additional metadata when present."""

    errors = []

    # Original and basic datasets do not contain extended metadata
    if not any(field in attraction for field in extended_fields):
        return errors

    # Check whether all extended columns are present
    missing_fields = [
        field
        for field in extended_fields
        if field not in attraction
    ]

    if missing_fields:
        errors.append(
            "Missing extended fields: " + ", ".join(missing_fields)
        )
        return errors

    # Check that extended fields contain text
    for field in extended_fields:
        if not isinstance(attraction[field], str):
            errors.append(f"Invalid text value for {field}")

    if errors:
        return errors

    # Local names and localities may be unknown
    # Other identifying metadata must be present
    for field in ["primary_type", "municipality"]:
        if not attraction[field].strip():
            errors.append(f"Missing {field}")

    # Validate statistical region
    if attraction["statistical_region"].strip() not in valid_statistical_regions:
        errors.append("Invalid statistical region")

    # Validate geographical status
    if attraction["geo_status"].strip() not in valid_geo_statuses:
        errors.append("Invalid geographical status")

    # Validate description status
    description_status = attraction["description_status"].strip()
    text_quality = attraction["text_quality"].strip()
    description = attraction["description"].strip()
    description_source = attraction["description_source"].strip()

    if description_status not in valid_description_statuses:
        errors.append("Invalid description status")

    else:
        # Check consistency between description status and text quality
        expected_quality = valid_description_statuses[description_status]

        if text_quality != expected_quality:
            errors.append(
                "Description status and text quality are inconsistent"
            )

    # Check whether description text is available
    if description_status != "metadata_stub" and not description:
        errors.append("Missing attraction description")

    # Metadata stubs should not be marked as full descriptions
    if description_status == "metadata_stub" and description:
        errors.append("Metadata stub contains description text")

    # Source-supported descriptions must have a source
    if description_status == "source_verified_secondary":
        if not description_source:
            errors.append("Source-verified description has no source")

    # Validate visitor relevance tier
    if attraction["visitor_relevance_tier"].strip() not in valid_relevance_tiers:
        errors.append("Invalid visitor relevance tier")

    return errors


def validate_attractions(attractions, verbose=True):

    # Count attractions and validation results
    total_attractions = 0
    valid_attractions = 0
    warning_count = 0

    # Store IDs to detect duplicates
    used_ids = set()

    # Store validated attractions
    attractions_list = []

    for attraction in attractions:

        total_attractions += 1

        # Check for missing fields or malformed CSV rows
        if (
            not isinstance(attraction, dict)
            or None in attraction
            or any(value is None for value in attraction.values())
        ):
            print(
                "Warning: Incomplete or malformed CSV row:",
                total_attractions
            )
            warning_count += 1
            continue

        # Check that all required fields are present
        missing_fields = [
            field
            for field in required_fields
            if field not in attraction
        ]

        if missing_fields:
            print(
                "Warning: Missing required fields in row",
                total_attractions,
                "-",
                ", ".join(missing_fields)
            )
            warning_count += 1
            continue

        # Check if attraction ID is missing or invalid
        try:
            attraction_id = int(attraction["id"])

            if attraction_id <= 0:
                print("Warning: Invalid ID for", attraction["name"])
                warning_count += 1
                continue

        except (ValueError, TypeError):
            print("Warning: Invalid ID for", attraction["name"])
            warning_count += 1
            continue

        # Check for duplicate IDs
        if attraction_id in used_ids:
            print("Warning: Duplicate ID for", attraction["name"])
            warning_count += 1
            continue

        # Check if attraction name is missing
        if not attraction["name"].strip():
            print("Warning: Attraction name is missing!")
            warning_count += 1
            continue

        # Check if attraction source is missing
        if not attraction["source"].strip():
            print("Warning: Missing source for", attraction["name"])
            warning_count += 1
            continue

        # Check if availability information is missing
        if not attraction["availability"].strip():
            print("Warning: Missing availability for", attraction["name"])
            warning_count += 1
            continue

        # Check if city or region is missing
        if not attraction["city"].strip():
            print("Warning: Missing city for", attraction["name"])
            warning_count += 1
            continue

        if not attraction["region"].strip():
            print("Warning: Missing region for", attraction["name"])
            warning_count += 1
            continue

        # Split attraction categories into a list
        categories = [
            category.strip()
            for category in attraction["categories"].split("|")
        ]

        # Check if categories are missing or invalid
        if not categories or any(
            category not in valid_categories
            for category in categories
        ):
            print("Warning: Invalid categories for", attraction["name"])
            warning_count += 1
            continue

        # Check if geographical coordinates are missing
        if not attraction["latitude"] or not attraction["longitude"]:
            print("Warning: Missing coordinates for", attraction["name"])
            warning_count += 1
            continue

        # Check whether coordinates contain valid numbers
        try:
            latitude = float(attraction["latitude"])
            longitude = float(attraction["longitude"])

            # Reject NaN and infinite coordinates
            if not math.isfinite(latitude) or not math.isfinite(longitude):
                print("Warning: Invalid coordinates for", attraction["name"])
                warning_count += 1
                continue

            # Check geographical ranges
            if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
                print(
                    "Warning: Coordinates out of range for",
                    attraction["name"]
                )
                warning_count += 1
                continue

        except (ValueError, TypeError):
            print("Warning: Invalid coordinates for", attraction["name"])
            warning_count += 1
            continue

        # Check if attraction cost is unknown
        if str(attraction["estimated_cost_eur"]).strip() == "":
            cost = None

            if verbose:
                print("Info: Unknown cost for", attraction["name"])

        else:
            # Convert cost into a number
            try:
                cost = float(attraction["estimated_cost_eur"])

            except (ValueError, TypeError):
                print("Warning: Invalid cost for", attraction["name"])
                warning_count += 1
                continue

        # Reject negative, NaN and infinite costs
        if cost is not None and (
            not math.isfinite(cost) or cost < 0
        ):
            print("Warning: Invalid cost for", attraction["name"])
            warning_count += 1
            continue

        # Convert visit duration into an integer
        try:
            duration = int(attraction["visit_duration_min"])

        except (ValueError, TypeError):
            print("Warning: Invalid duration for", attraction["name"])
            warning_count += 1
            continue

        # Check if duration is zero or negative
        if duration <= 0:
            print("Warning: Invalid duration for", attraction["name"])
            warning_count += 1
            continue

        # Validate additional metadata when present
        extended_errors = validate_extended_fields(attraction)

        if extended_errors:
            print(
                "Warning: Invalid extended metadata for",
                attraction["name"]
            )

            for error in extended_errors:
                print("  -", error)

            warning_count += 1
            continue

        # Display attraction information only in verbose mode
        if verbose:
            print("Name:", attraction["name"])
            print("City:", attraction["city"])
            print("Region:", attraction["region"])
            print("Categories:", ", ".join(categories))

            if cost is None:
                print("Estimated Cost: Unknown")
            else:
                print("Estimated Cost:", cost, "EUR")

            print("Visit Duration:", duration, "minutes")
            print("------------------------------")

        # Register the validated attraction ID
        used_ids.add(attraction_id)

        # Preserve all original and extended fields
        validated_attraction = attraction.copy()

        # Update fields requiring numerical or structural conversion
        validated_attraction.update({
            "id": attraction_id,
            "categories": categories,
            "latitude": latitude,
            "longitude": longitude,
            "estimated_cost_eur": cost,
            "visit_duration_min": duration
        })

        # Store the validated attraction
        attractions_list.append(validated_attraction)

        valid_attractions += 1

    # Return validated attractions and validation statistics
    return (
        attractions_list,
        total_attractions,
        valid_attractions,
        warning_count
    )
