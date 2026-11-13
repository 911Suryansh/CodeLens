
import os
from pathlib import Path
from typing import Any

import chromadb

from .vector_store import VectorStore


class ChromaVectorStore(VectorStore):
    """Persistent ChromaDB implementation of VectorStore."""

    def __init__(
        self,
        collection_name: str = "codelens_chunks",
        persist_directory: str | None = None,
    ):
        project_root = Path(__file__).resolve().parents[2]
        configured_path = os.getenv("CHROMA_PERSIST_DIR",str(project_root / "backend" / "data" / "chroma"))
        storage_path = Path(configured_path).expanduser().resolve()
        storage_path.mkdir(parents=True, exist_ok=True)

        if not storage_path.is_absolute():
            storage_path = Path.cwd() / storage_path

        storage_path.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(storage_path)
        )

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        if not (len(ids) == len(documents) == len(embeddings) == len(metadatas)):
            raise ValueError(
                "IDs, documents, embeddings, and metadatas "
                "must have equal lengths."
            )

        if not ids:
            return

        dimensions = {len(vector) for vector in embeddings}

        if len(dimensions) != 1:
            raise ValueError(
                "All embeddings must have the same dimensions."
            )

        if any(not document.strip() for document in documents):
            raise ValueError("Documents must not be empty.")

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    
    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
        max_distance: float | None = None,
    ) -> list[dict[str, Any]]:
        if not query_embedding:
            raise ValueError("Query embedding must not be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if max_distance is not None and not 0 <= max_distance <= 2:
            raise ValueError("max_distance must be between 0 and 2.")

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        matches = []

        ids = (results.get("ids") or [[]])[0] or []
        documents = (results.get("documents") or [[]])[0] or []
        metadatas = (results.get("metadatas") or [[]])[0] or []
        distances = (results.get("distances") or [[]])[0] or []

        for chunk_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances
        ):
            if max_distance is not None and distance > max_distance:
                continue

            matches.append({
                "id": chunk_id,
                "document": document,
                "metadata": metadata,
                "distance": distance,
            })

        # Important: return AFTER processing every candidate.
        return matches


    def delete_by_ids(self, ids: list[str]) -> None:
        if ids:
            self.collection.delete(ids=ids)
