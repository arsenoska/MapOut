import time

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    generate_category_embeddings,
    detect_interest_categories
)

# Load the model locally
start = time.perf_counter()

model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True
)

print(f"Model loading: {time.perf_counter() - start:.4f}s")

# Generate category embeddings only once
start = time.perf_counter()

category_embeddings = generate_category_embeddings(model)

print(f"Category embeddings: {time.perf_counter() - start:.4f}s")

test_queries = [
    "I enjoy historical buildings and medieval architecture",
    "I love peaceful lakes, waterfalls and beautiful landscapes",
    "I enjoy hiking, mountain trails and outdoor adventures",
    "I want to explore traditional Macedonian food and local restaurants",
    "I am interested in art, museums and cultural heritage",
    "I want a relaxing holiday away from crowded cities",
    "I want to buy souvenirs and explore traditional markets",
    "I enjoy swimming and sunbathing",
    "I want to discover ancient civilisations and archaeological ruins",
    "I am travelling with children",
    "I enjoy poetry and literature",
    "I am interested in music and famous musicians"
]

for query in test_queries:

    start = time.perf_counter()

    category_scores = detect_interest_categories(
        query,
        model,
        category_embeddings
    )

    elapsed = time.perf_counter() - start

    print("\n" + "=" * 70)
    print(f"User interests: {query}")
    print(f"Execution time: {elapsed:.4f}s")
    print("=" * 70)

    for category, score in category_scores.items():
        print(f"{category}: {score:.4f}")