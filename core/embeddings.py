from functools import lru_cache
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def model():
    return SentenceTransformer(MODEL_NAME)


def embed(texts):
    if isinstance(texts, str):
        texts = [texts]
    return model().encode(texts, normalize_embeddings=True).tolist()
