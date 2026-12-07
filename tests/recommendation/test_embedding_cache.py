import time

from src.dataset.data_loader import load_attractions, DATA_PATH

from src.recommendation.neural_recommender import (
    SentenceTransformer,
    MODEL_NAME,
    load_or_generate_embeddings
)

attractions = load_attractions(DATA_PATH)

model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True
)

start = time.perf_counter()

embeddings = load_or_generate_embeddings(
    attractions,
    model
)

elapsed = time.perf_counter() - start

print(f"Total attractions: {len(attractions)}")
print(f"Embedding shape: {embeddings.shape}")
print(f"Execution time: {elapsed:.4f}s")