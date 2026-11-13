
import numpy as np
from sentence_transformers import SentenceTransformer

from .base import EmbeddingProvider


class LocalBGEProvider(EmbeddingProvider):
    """Generate local text embeddings using BAAI BGE."""

    MODEL_NAME = "BAAI/bge-small-en-v1.5"
    DIMENSIONS = 384

    QUERY_INSTRUCTION = (
        "Represent this sentence for searching relevant passages: "
    )

    def __init__(self, model_name=MODEL_NAME):
        self.model = SentenceTransformer(
            model_name,
            device="cpu",
        )

    def _encode(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Text must be a non-empty string.")

        vector = self.model.encode(
            text,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        if vector.shape != (self.DIMENSIONS,):
            raise ValueError(
                f"Expected {self.DIMENSIONS} dimensions, "
                f"got {vector.shape}."
            )

        if not np.isfinite(vector).all():
            raise ValueError("Embedding contains invalid values.")

        return vector.astype(float).tolist()

    def embed(self, text):
        """Embed a code chunk or document."""
        return self._encode(text)

    def embed_documents(self, texts):
        """Embed many chunks in one model forward pass."""
        if not texts:
            return []

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Every document must be a non-empty string.")

        vectors = self.model.encode(
            list(texts),
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        if vectors.ndim != 2 or vectors.shape[1] != self.DIMENSIONS:
            raise ValueError(
                f"Expected embeddings of shape (n, {self.DIMENSIONS}), "
                f"got {getattr(vectors, 'shape', None)}."
            )

        if not np.isfinite(vectors).all():
            raise ValueError("Embedding contains invalid values.")

        return vectors.astype(float).tolist()

    def embed_query(self, query):
        """Embed a search query using BGE's retrieval instruction."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query must be a non-empty string.")

        return self._encode(self.QUERY_INSTRUCTION + query)
