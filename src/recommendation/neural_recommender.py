import hashlib
import json
import re
from pathlib import Path

import numpy as np

from sentence_transformers import SentenceTransformer


# Pretrained neural embedding model
MODEL_NAME = "all-MiniLM-L6-v2"
CACHE_DIR = Path(__file__).resolve().parents[2] / "cache"


# Semantic descriptions of attraction categories
CATEGORY_DESCRIPTIONS = {
    "History": (
        "Historical landmarks, ancient ruins, "
        "fortresses, medieval architecture and monuments"
    ),
    "Culture": (
        "Cultural heritage, traditions, religious sites, "
        "churches, monasteries and traditional villages"
    ),
    "Nature": (
        "Natural landscapes, lakes, rivers, waterfalls, "
        "mountains, forests and natural scenery"
    ),
    "Adventure": (
        "Hiking, mountain climbing, outdoor activities, "
        "trekking, exploration and adventure sports"
    ),
    "Food": (
        "Restaurants, local cuisine, traditional food, "
        "gastronomy and dining experiences"
    ),
    "Relaxation": (
        "Peaceful places, quiet environments, "
        "rest, relaxation and scenic surroundings"
    ),
    "Art": (
        "Art galleries, paintings, exhibitions, "
        "artistic works and visual arts"
    ),
    "Entertainment": (
        "Entertainment, nightlife, recreational activities, "
        "festivals and leisure experiences"
    ),
    "Museum": (
        "Museums, exhibitions, historical collections, "
        "artefacts and educational displays"
    ),
    "Beach": (
        "Beaches, swimming, sunbathing, lakeshores "
        "and waterfront recreation"
    ),
    "Shopping": (
        "Shopping, markets, bazaars, souvenirs, "
        "local crafts and traditional shops"
    ),
    "Archaeology": (
        "Archaeological sites, excavations, ancient "
        "civilisations, ruins and archaeological discoveries"
    ),
    "Family": (
        "Family-friendly attractions, activities for children, "
        "family outings and recreation for all ages"
    ),
    "Literature": (
        "Literature, poetry, writers, books, "
        "literary heritage and memorial houses of authors"
    ),
    "Music": (
        "Music, musicians, musical heritage, "
        "concerts and musical performances"
    )
}


# Specific attraction requirements need explicit evidence.
# Broad semantic similarity alone is not sufficient.
SPECIFIC_INTEREST_RULES = {
    "aquarium": {
        "aquarium", "aquariums", "aquaria",
        "public aquarium", "marine aquarium"
    },
    "amusement park": {
        "amusement park", "amusement parks",
        "theme park", "theme parks",
        "funfair", "fun park", "fun parks",
        "lunapark", "luna park"
    },
    "water park": {
        "water park", "water parks",
        "waterpark", "waterparks",
        "aqua park", "aqua parks", "aquapark"
    },
    "zoo": {
        "zoo", "zoos",
        "zoological garden", "zoological park"
    },
    "traditional market": {
        "traditional market", "traditional markets",
        "historic market", "historic markets",
        "old bazaar", "old bazaars"
    },
    "handicrafts": {
        "handicraft", "handicrafts",
        "local crafts", "traditional crafts",
        "artisan crafts", "craft shops"
    },
    "library": {
        "library", "libraries",
        "biblioteka", "biblioteki"
    },
    "literary museum": {
        "literary museum", "literary museums",
        "literature museum", "literature museums",
        "writers museum", "writer museum"
    },
    "museum": {
        "museum", "museums"
    },
    "restaurant": {
        "restaurant", "restaurants",
        "tavern", "taverns",
        "eatery", "eateries"
    },
    "church": {
        "church", "churches",
        "cathedral", "cathedrals",
        "chapel", "chapels"
    },
    "monastery": {
        "monastery", "monasteries"
    },
    "mosque": {
        "mosque", "mosques"
    },
    "beach": {
        "beach", "beaches", "plaža"
    },
    "art gallery": {
        "art gallery", "art galleries",
        "gallery", "galleries"
    },
    "fortress": {
        "fortress", "fortresses",
        "castle", "castles",
        "citadel", "citadels"
    },
    "waterfall": {
        "waterfall", "waterfalls"
    },
    "cave": {
        "cave", "caves", "cavern", "caverns"
    },
    "archaeological site": {
        "archaeological site", "archaeological sites",
        "ancient ruins", "archaeology",
        "archaeological park"
    },
    "ski resort": {
        "ski resort", "ski resorts",
        "ski centre", "ski center",
        "ski area", "ski areas"
    }
}


# Aliases for structured attraction types in the enriched dataset.
TYPE_ALIASES = {
    "amusement_or_theme_park": "amusement park theme park",
    "castle_fortress": "castle fortress",
    "gallery": "art gallery",
    "archaeological_site": "archaeological site",
    "ruins": "ancient ruins",
    "water_park": "water park",
    "ski_resort": "ski resort",
}


def normalize_type(value):
    """Convert structured type identifiers into readable phrases."""

    value = str(value or "").strip().lower()

    if value == "unknown":
        return ""

    return TYPE_ALIASES.get(
        value,
        value.replace("_", " ")
    )


def contains_term(text, term):
    """Check for a complete word or phrase."""

    return re.search(
        r"(?<!\w)" + re.escape(term) + r"(?!\w)",
        text,
        flags=re.IGNORECASE
    ) is not None


def get_specific_interest_rules(interest):
    """Identify recognizable specific attraction requirements."""

    interest = interest.lower().strip()

    literary = any(
        contains_term(interest, term)
        for term in SPECIFIC_INTEREST_RULES["literary museum"]
    )

    return [
        terms
        for key, terms in SPECIFIC_INTEREST_RULES.items()
        if not (literary and key == "museum")
        if any(
            contains_term(interest, term)
            for term in terms
        )
    ]


def matches_specific_interest(attraction, interest):
    """
    Check whether an attraction contains evidence
    for a specific requested attraction type.

    General interests continue using semantic matching.
    """

    rules = get_specific_interest_rules(interest)

    if not rules:
        return True

    categories = attraction.get("categories", "")

    if isinstance(categories, (list, tuple, set)):
        categories = " ".join(categories)

    # Use identifying fields rather than broad semantic
    # similarity or incidental mentions in descriptions.
    evidence = " ".join([
        str(attraction.get("name", "")),
        str(categories),
        str(attraction.get("type", "")),
        str(attraction.get("subcategory", "")),
        str(attraction.get("name_local", "")),
        normalize_type(attraction.get("primary_type", ""))
    ]).lower()

    def matches_rule(terms):

        if terms == SPECIFIC_INTEREST_RULES["traditional market"]:

            return any(
                contains_term(evidence, term)
                for term in (
                    "bazaar",
                    "bazaars",
                    "traditional market",
                    "historic market",
                    "čaršija",
                    "carsija",
                    "bezisten"
                )
            )

        if terms == SPECIFIC_INTEREST_RULES["handicrafts"]:

            # Require identifying evidence or explicit craft activity.
            if any(
                contains_term(evidence, term)
                for term in (
                    "handicraft",
                    "handicrafts",
                    "handmade",
                    "craft shop",
                    "craft shops",
                    "artisan",
                    "craft workshop"
                )
            ):
                return True

            description = str(
                attraction.get("description", "") or ""
            ).lower()

            return any(
                contains_term(description, term)
                for term in (
                    "craft shops",
                    "local crafts",
                    "traditional crafts",
                    "handicrafts",
                    "handmade paper",
                    "woodwork"
                )
            )

        if terms == SPECIFIC_INTEREST_RULES["literary museum"]:

            if any(
                contains_term(evidence, term)
                for term in terms
            ):
                return True

            return (
                contains_term(evidence, "museum")
                and contains_term(evidence, "literature")
            )

        return any(
            contains_term(evidence, term)
            for term in terms
        )

    return all(
        matches_rule(terms)
        for terms in rules
    )


def build_attraction_text(attraction):
    """Create a text representation of an attraction."""

    name = attraction.get("name", "")
    city = attraction.get("city", "")
    region = attraction.get("region", "")

    categories = attraction.get(
        "categories", ""
    ).replace("|", ", ")

    description = attraction.get("description", "")

    primary_type = normalize_type(
        attraction.get("primary_type", "")
    )

    type_text = (
        f"Attraction type: {primary_type}. "
        if primary_type else ""
    )

    return (
        f"{name}. "
        f"Located in {city}, {region}. "
        f"Categories: {categories}. "
        f"{type_text}"
        f"{description}"
    ).strip()


def generate_attraction_embeddings(attractions, model):
    """Generate semantic embeddings for all attractions."""

    texts = [
        build_attraction_text(attraction)
        for attraction in attractions
    ]

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return embeddings


def rank_attractions(
    attractions,
    embeddings,
    user_interests,
    model
):
    """Rank attractions based on semantic similarity."""

    user_embedding = model.encode(
        user_interests,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    similarity_scores = embeddings @ user_embedding

    ranked_attractions = []

    for attraction, score in zip(
        attractions,
        similarity_scores
    ):

        item = attraction.copy()

        item["_semantic_score"] = float(score)

        ranked_attractions.append(item)

    ranked_attractions.sort(
        key=lambda item: item["_semantic_score"],
        reverse=True
    )

    return ranked_attractions


def generate_category_embeddings(model):
    """Generate embeddings for all interest categories."""

    category_texts = list(
        CATEGORY_DESCRIPTIONS.values()
    )

    return model.encode(
        category_texts,
        convert_to_numpy=True,
        normalize_embeddings=True
    )


def detect_interest_categories(
    user_interests,
    model,
    category_embeddings
):
    """Calculate semantic relevance for each interest category."""

    category_names = list(
        CATEGORY_DESCRIPTIONS.keys()
    )

    user_embedding = model.encode(
        user_interests,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    scores = category_embeddings @ user_embedding

    category_scores = {
        category: float(score)
        for category, score in zip(
            category_names,
            scores
        )
    }

    return dict(
        sorted(
            category_scores.items(),
            key=lambda item: item[1],
            reverse=True
        )
    )


def load_or_generate_embeddings(attractions, model):
    """Load cached attraction embeddings or generate new ones."""

    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    texts = [
        build_attraction_text(attraction)
        for attraction in attractions
    ]

    cache_data = json.dumps(
        {
            "model": MODEL_NAME,
            "texts": texts
        },
        ensure_ascii=False
    )

    fingerprint = hashlib.sha256(
        cache_data.encode("utf-8")
    ).hexdigest()

    cache_file = (
        CACHE_DIR / f"attractions_{fingerprint}.npy"
    )

    if cache_file.exists():

        print("Loading cached attraction embeddings...")

        return np.load(
            cache_file,
            allow_pickle=False
        )

    print("Generating new attraction embeddings...")

    embeddings = generate_attraction_embeddings(
        attractions,
        model
    )

    np.save(
        cache_file,
        embeddings
    )

    print("Attraction embeddings saved.")

    return embeddings


def rank_attractions_hybrid(
    attractions,
    attraction_embeddings,
    category_embeddings,
    user_interests,
    model,
    alpha=0.4
):
    """Rank attractions using neural and category-based relevance."""

    if not 0 <= alpha <= 1:
        raise ValueError(
            "Alpha must be between 0 and 1."
        )

    # Generate the user embedding only once
    user_embedding = model.encode(
        user_interests,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    # Calculate neural similarity
    neural_scores = attraction_embeddings @ user_embedding

    # Calculate category similarity
    category_scores = category_embeddings @ user_embedding

    category_relevance = {
        category: float(score)
        for category, score in zip(
            CATEGORY_DESCRIPTIONS.keys(),
            category_scores
        )
    }

    # Identify explicit category requests.
    # For example: History, Nature, Museum or Culture.
    explicit_category = next(
        (
            category
            for category in CATEGORY_DESCRIPTIONS
            if category.casefold()
            == user_interests.strip().casefold()
        ),
        None
    )

    ranked_attractions = []

    for attraction, neural_score in zip(
        attractions,
        neural_scores
    ):

        categories = [
            category.strip()
            for category in attraction["categories"].split("|")
        ]

        # Find the most relevant attraction category
        symbolic_score = max(
            (
                category_relevance.get(category, -1.0)
                for category in categories
            ),
            default=-1.0
        )

        # Normalize cosine similarity to [0, 1]
        neural_score = (
            float(neural_score) + 1
        ) / 2

        symbolic_score = (
            symbolic_score + 1
        ) / 2

        # Exact category requests use structured membership.
        category_match = (
            explicit_category is None
            or any(
                category.casefold()
                == explicit_category.casefold()
                for category in categories
            )
        )

        if explicit_category is not None:

            symbolic_score = float(category_match)

        # Combine neural and symbolic relevance
        hybrid_score = (
            alpha * neural_score
            + (1 - alpha) * symbolic_score
        )

        # Validate specific attraction requirements
        specific_match = matches_specific_interest(
            attraction,
            user_interests
        )

        # Prevent unsupported specific matches and incorrect
        # explicit category matches from entering the itinerary.
        if not specific_match or not category_match:

            hybrid_score = 0.0

        item = attraction.copy()

        item["_neural_score"] = neural_score
        item["_symbolic_score"] = symbolic_score
        item["_hybrid_score"] = hybrid_score
        item["_specific_interest_match"] = specific_match

        ranked_attractions.append(item)

    ranked_attractions.sort(
        key=lambda item: item["_hybrid_score"],
        reverse=True
    )

    return ranked_attractions