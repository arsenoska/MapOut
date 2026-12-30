
import logging
from threading import Lock
from typing import Literal

import numpy as np

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field, StrictInt, StrictStr

from src.services.trip_service import (
    load_validated_dataset,
    get_destinations,
    get_destination_categories,
    generate_trip
)


app = FastAPI(
    title="MapOut API",
    description="AI-powered travel itinerary planner",
    version="1.0.0"
)

logger = logging.getLogger(__name__)
planning_lock = Lock()


# Allow the local frontend to communicate with the backend.

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


# Request format for itinerary generation.

class TripRequest(BaseModel):

    destination: str = Field(
        min_length=1,
        max_length=100
    )

    interests: str = Field(
        min_length=1,
        max_length=1000
    )

    days: int = Field(
        ge=1,
        le=14
    )

    minutes_per_day: int = Field(
        ge=1,
        le=960
    )

    start_date: str

    daily_start_time: str = "09:00"
    transport_mode: Literal["walking", "driving"] = "walking"
    must_visit_ids: list[StrictInt | StrictStr] = Field(default_factory=list)
    excluded_ids: list[StrictInt | StrictStr] = Field(default_factory=list)
    include_lunch: bool = False
    include_coffee: bool = False
    start_from: Literal["first_stop", "city_centre", "address"] = "first_stop"
    start_address: str = Field(default="", max_length=200)


# Convert NumPy values into JSON-compatible values.

def prepare_response(data):

    return jsonable_encoder(
        data,
        custom_encoder={
            np.integer: int,
            np.floating: float,
            np.bool_: bool,
            np.ndarray: lambda value: value.tolist()
        }
    )


# API information.

@app.get("/")
def home():

    return {
        "name": "MapOut API",
        "status": "running",
        "version": "1.0.0",
        "documentation": "/docs"
    }


# Check whether the server is running.

@app.get("/api/health")
def health():

    return {
        "status": "healthy"
    }


# Return dataset information.

@app.get("/api/dataset")
def dataset_information():

    path, attractions = load_validated_dataset()

    return {
        "dataset": path.name,
        "total_attractions": len(attractions),
        "total_destinations": len(
            get_destinations(attractions)
        )
    }


# Return all available destinations.

@app.get("/api/destinations")
def destinations():

    _, attractions = load_validated_dataset()

    return {
        "destinations": get_destinations(attractions)
    }


# Return categories for a selected destination.

@app.get("/api/destinations/{destination}/categories")
def destination_categories(destination: str):

    _, attractions = load_validated_dataset()

    available = get_destinations(attractions)

    selected = next(
        (
            city for city in available
            if city.lower() == destination.strip().lower()
        ),
        None
    )

    if selected is None:

        raise HTTPException(
            status_code=404,
            detail="Destination not found."
        )

    return {
        "destination": selected,
        "categories": get_destination_categories(
            attractions,
            selected
        )
    }


# Generate a personalised itinerary.

@app.post("/api/itinerary")
def create_itinerary(request: TripRequest):

    try:

        preferences = request.model_dump()

        with planning_lock:

            response = generate_trip(preferences)

        return prepare_response(response)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception("Itinerary generation failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate itinerary."
        )


# ======================================================
# ATTRACTION CATALOG API
# ======================================================

@app.get("/api/attractions")
def list_attractions():
    dataset_path, attractions = load_validated_dataset()

    return prepare_response({
        "dataset": dataset_path.name,
        "total_attractions": len(attractions),
        "attractions": attractions
    })


@app.get("/api/attractions/{attraction_id}")
def attraction_details(attraction_id: str):
    dataset_path, attractions = load_validated_dataset()

    selected = next(
        (
            attraction
            for attraction in attractions
            if str(attraction["id"]) == attraction_id
        ),
        None
    )

    if selected is None:
        raise HTTPException(
            status_code=404,
            detail="Attraction not found."
        )

    return prepare_response({
        "dataset": dataset_path.name,
        "attraction": selected
    })


class DayEditRequest(TripRequest):
    action: Literal["remove", "replace", "regenerate"]
    day_number: StrictInt = Field(ge=1, le=14)
    day_place_ids: list[list[StrictInt | StrictStr]] = Field(max_length=14)
    place_id: StrictInt | StrictStr | None = None
    replacement_id: StrictInt | StrictStr | None = None


@app.post("/api/itinerary/edit")
def edit_itinerary(request: DayEditRequest):
    """Return only the edited day and its costs. Recalculate totals after merging."""
    from src.services.day_edit import edit_day

    try:
        preferences = request.model_dump(include=set(TripRequest.model_fields))
        with planning_lock:
            result = edit_day(preferences, request.day_place_ids, request.day_number,
                              request.action, request.place_id, request.replacement_id)
        return prepare_response(result)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Itinerary edit failed")
        raise HTTPException(status_code=500, detail="Unable to edit this day.") from error
