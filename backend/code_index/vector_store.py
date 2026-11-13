
from abc import ABC, abstractmethod
from typing import Any


class VectorStore(ABC):
    """Interface for storing and retrieving embedded code chunks."""

    @abstractmethod
    def add_chunks(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        """Store code chunks, their vectors, and metadata."""
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
        max_distance: float | None = None,
    ) -> list[dict[str, Any]]:
        """Return relevant chunks within an optional distance limit."""
        raise NotImplementedError

    @abstractmethod
    def delete_by_ids(self, ids: list[str]) -> None:
        """Delete chunks by their unique IDs."""
        raise NotImplementedError
