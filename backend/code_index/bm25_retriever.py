
import re
from typing import Any

from rank_bm25 import BM25Okapi

from .chroma_store import ChromaVectorStore

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "be", "been", "being", "do", "does", "did",
    "how", "what", "where", "when", "why",
    "which", "who", "this", "that", "these",
    "those", "i", "we", "you", "they", "it",
    "to", "of", "in", "on", "at", "for",
    "from", "with", "by", "and", "or",
    "as", "about", "into", "through",
    "project",
}

def tokenize_code(text: str) -> list[str]:
    """
    Tokenize natural language and source code.

    Preserve complete identifiers and split snake_case names.
    Remove common English and generic repository terms.
    """

    raw_tokens = re.findall(
        r"[A-Za-z_][A-Za-z0-9_]*|\d+",
        text,
    )

    tokens = []

    for token in raw_tokens:
        normalized = token.lower()

        if normalized in STOP_WORDS:
            continue

        tokens.append(normalized)

        parts = [
            part
            for part in normalized.split("_")
            if part and part not in STOP_WORDS
        ]

        if len(parts) > 1:
            tokens.extend(parts)

    return tokens



class BM25Retriever:
    """Keyword-based code retrieval using BM25."""

    def __init__(self, vector_store: ChromaVectorStore | None = None):
        self.vector_store = vector_store or ChromaVectorStore()

    def search(
        self,
        query: str,
        repository_id: int | str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        if not query or not query.strip():
            raise ValueError("Query must not be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        # Fetch only the requested repository's chunks.
        data = self.vector_store.collection.get(
            where={"repository_id": str(repository_id)},
            include=["documents", "metadatas"],
        )

        ids = data.get("ids") or []
        documents = data.get("documents") or []
        metadatas = data.get("metadatas") or []

        if not ids or not documents:
            return []

        # Tokenize every stored code chunk.
        tokenized_documents = [
            tokenize_code(document)
            for document in documents
        ]

        # Ignore empty documents.
        valid_indices = [
            index
            for index, tokens in enumerate(tokenized_documents)
            if tokens
        ]

        if not valid_indices:
            return []

        tokenized_documents = [
            tokenized_documents[index]
            for index in valid_indices
        ]

        bm25 = BM25Okapi(tokenized_documents)

        # Tokenize the user's query using the same rules.
        tokenized_query = tokenize_code(query)

        if not tokenized_query:
            return []

        scores = bm25.get_scores(tokenized_query)

        # Sort candidates by descending BM25 score.
        ranked_indices = sorted(
            range(len(scores)),
            key=lambda index: scores[index],
            reverse=True,
        )

        matches = []

        for index in ranked_indices:
            score = float(scores[index])

            # Do not return chunks with no keyword overlap.
            if score <= 0:
                continue

            original_index = valid_indices[index]

            matches.append(
                {
                    "id": ids[original_index],
                    "document": documents[original_index],
                    "metadata": metadatas[original_index],
                    "bm25_score": score,
                }
            )

            if len(matches) >= top_k:
                break

        return matches
