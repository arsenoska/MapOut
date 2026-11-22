# MapOut – AI-Powered Travel Itinerary Planner

MapOut is a Python-based travel planning project designed to help users explore **North Macedonia** and create personalized itineraries based on their interests, destination, and available time.

The goal of MapOut is to make travel planning easier by recommending suitable attractions and organizing them into practical daily schedules. Instead of simply listing places to visit, MapOut considers travel time, distances, and scheduling constraints when building an itinerary.

The project is being developed as part of the **Introduction to Artificial Intelligence** course.

## Project Goals

MapOut aims to:

- Recommend attractions that match the user's interests.
- Create personalized itineraries for different destinations in North Macedonia.
- Organize attractions across multiple days based on available time.
- Consider travel time and distance between attractions.
- Support different transportation options.
- Develop more intelligent recommendations by combining machine learning with constraint-based planning.

## Current Features

### Personalized Attraction Selection

Users can choose a destination, interests, number of days, and available hours per day. MapOut uses this information to select relevant attractions from its dataset.

### Constraint-Based Itinerary Planning

MapOut uses a **Constraint Satisfaction Problem (CSP)-based approach** to generate itineraries while considering:

- Available time each day.
- Estimated attraction visit durations.
- Travel time between locations.
- Attraction relevance to user interests.
- Distribution of activities across multiple days.

The planner uses a bounded heuristic search to find suitable itineraries, rather than guaranteeing a globally optimal solution.

### Walking and Driving Estimates

MapOut integrates **OpenRouteService** to calculate estimated walking and driving routes between attractions.

Walking time is currently included in the daily scheduling calculations to help keep itineraries within the user's available hours.

### Hotel Starting Location

Users can provide a hotel or starting location. MapOut can estimate the journey from that location to the first attraction of each day.

### Attraction Dataset

The project currently includes **114 validated attractions** from destinations across North Macedonia, including Ohrid, Skopje, Bitola, Tetovo, Gostivar, Mavrovo, Struga, and Kruševo.

The dataset contains attraction categories, coordinates, estimated visit durations, and other available information.

## Technologies Used

- **Python** – main programming language
- **Constraint Satisfaction and heuristic search** – itinerary generation
- **OpenRouteService API** – travel routes, times, and distances
- **Geocoding** – searching for hotel and starting locations
- **CSV** – attraction dataset
- **Python unittest** – automated testing

## Running the Project

Clone the repository and open it in your Python development environment.

Configure the required OpenRouteService API key in your local `.env` file. API keys should never be committed to GitHub.

Run the current command-line application:

```bash
python main.py
```

Follow the prompts to enter your travel preferences and generate an itinerary.

## Testing and Evaluation

MapOut includes automated tests and fixed evaluation scenarios to check itinerary quality and planning constraints.

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

Run the CSP benchmarks:

```bash
python -m tests.benchmark_csp
```

Compare the original Week 5 planner with the current CSP planner:

```bash
python -m evaluation.compare_planners
```

The evaluation uses four fixed scenarios covering Ohrid, Skopje, and Bitola. It measures attraction selection, travel time, scheduling balance, and planner performance.

The evaluation plan and comparison results are documented in the `evaluation/` folder.

## Current Limitations

MapOut is still under development. Some current limitations include:

- Admission prices are not available for every attraction, so the current CSP planner does not enforce a trip budget.
- Hotel searches may return inaccurate locations.
- Opening hours and seasonal availability are not yet fully considered.
- Daily schedules are not always evenly balanced.
- Attraction matching currently relies mainly on predefined categories.
- The CSP search is bounded and does not guarantee the best possible itinerary.

## Future Development

The long-term goal is to develop MapOut into a more intelligent and user-friendly travel planning system.

Planned areas of development include:

- Exploring a **neuro-symbolic approach** that combines machine learning with constraint-based planning.
- Improving how the system understands user interests and recommends attractions.
- Developing an interactive interface for easier trip planning.
- Improving hotel and starting-location selection.
- Incorporating more accurate attraction information, including opening hours and availability.
- Continuing to evaluate and improve itinerary quality and performance.

## Project Status

**Under active development.**

MapOut currently provides a working Python command-line itinerary planner with CSP-based scheduling, travel estimates, automated tests, and evaluation tools. Future versions will focus on smarter recommendations and a more accessible user experience.