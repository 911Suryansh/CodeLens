from typing import Any

from .chroma_store import ChromaVectorStore
from .bm25_retriever import BM25Retriever
from .embeddings.factory import get_embedding_provider


class HybridRetriever:
    """Combine vector and BM25 retrieval using Reciprocal Rank Fusion."""

    def __init__(
        self,
        vector_store: ChromaVectorStore | None = None,
        bm25_retriever: BM25Retriever | None = None,
        embedding_provider: Any | None = None,
    ):
        self.vector_store = vector_store or ChromaVectorStore()

        self.bm25_retriever = (
            bm25_retriever
            or BM25Retriever(vector_store=self.vector_store)
        )

        self.embedding_provider = (
            embedding_provider or get_embedding_provider()
        )

    def search(
        self,
        query: str,
        repository_id: int | str,
        top_k: int = 5,
        rrf_k: int = 60,
    ) -> list[dict[str, Any]]:

        if not query or not query.strip():
            raise ValueError("Query must not be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if rrf_k < 1:
            raise ValueError("rrf_k must be at least 1.")

        # Retrieve more candidates than the final requested results.
        candidate_k = max(top_k * 3, 10)

        # 1. Semantic/vector retrieval.
        query_embedding = self.embedding_provider.embed_query(query)

        vector_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=candidate_k,
            where={"repository_id": str(repository_id)},
            max_distance=0.40,
        )

        # 2. Keyword/BM25 retrieval.
        bm25_results = self.bm25_retriever.search(
            query=query,
            repository_id=repository_id,
            top_k=candidate_k,
        )

        # 3. Combine rankings using Reciprocal Rank Fusion.
        fused_results = {}

        for rank, result in enumerate(vector_results, start=1):
            chunk_id = result["id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    "id": chunk_id,
                    "document": result["document"],
                    "metadata": result["metadata"],
                    "rrf_score": 0.0,
                    "retrieval_sources": [],
                }

            fused_results[chunk_id]["rrf_score"] += (
                1 / (rrf_k + rank)
            )

            fused_results[chunk_id]["retrieval_sources"].append("vector")
            fused_results[chunk_id]["vector_distance"] = result["distance"]

        for rank, result in enumerate(bm25_results, start=1):
            chunk_id = result["id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    "id": chunk_id,
                    "document": result["document"],
                    "metadata": result["metadata"],
                    "rrf_score": 0.0,
                    "retrieval_sources": [],
                }

            fused_results[chunk_id]["rrf_score"] += (
                1 / (rrf_k + rank)
            )

            fused_results[chunk_id]["retrieval_sources"].append("bm25")
            fused_results[chunk_id]["bm25_score"] = result["bm25_score"]

        # 4. Sort by combined RRF score.
        ranked_results = sorted(
            fused_results.values(),
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        return ranked_results[:top_k]