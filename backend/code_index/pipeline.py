
import hashlib
from pathlib import Path

from .scanner import scan_repository
from .indexer import index_file
from .embeddings.factory import get_embedding_provider
from .chroma_store import ChromaVectorStore


def index_repository(
    repository_path,
    repository_id,
    batch_size=32,
):
    """
    Scan a local repository, create Python code chunks,
    embed them, and store them in Chroma.
    """
    repository_root = Path(repository_path).resolve()

    if not repository_root.is_dir():
        raise ValueError(
            f"Repository directory does not exist: {repository_root}"
        )

    if batch_size < 1:
        raise ValueError("batch_size must be at least 1.")

    embedding_provider = get_embedding_provider()
    vector_store = ChromaVectorStore()

    files = scan_repository(repository_root)

    python_files = [
        path
        for path in files
        if path.suffix.lower() == ".py"
    ]

    total_chunks = 0
    stored_chunks = 0
    skipped_files = 0

    for file_path in python_files:
        try:
            chunks = index_file(file_path, repository_root)
        except (OSError, UnicodeError, ValueError):
            skipped_files += 1
            continue

        # Ignore chunks with empty or whitespace-only content.
        chunks = [
            chunk
            for chunk in chunks
            if isinstance(chunk.get("content"), str)
            and chunk["content"].strip()
        ]

        if not chunks:
            skipped_files += 1
            continue

        for start in range(0, len(chunks), batch_size):
            batch = chunks[start:start + batch_size]

            ids = []
            documents = []
            metadatas = []

            for chunk in batch:
                identity = (
                    f"{repository_id}:"
                    f"{chunk['file_path']}:"
                    f"{chunk['start_line']}:"
                    f"{chunk['end_line']}:"
                    f"{chunk['symbol'] or ''}"
                )

                chunk_id = hashlib.sha256(
                    identity.encode("utf-8")
                ).hexdigest()

                ids.append(chunk_id)
                documents.append(chunk["content"])

                metadatas.append({
                    "repository_id": str(repository_id),
                    "file_path": chunk["file_path"],
                    "language": chunk["language"],
                    "symbol": chunk["symbol"] or "",
                    "chunk_type": chunk["chunk_type"],
                    "start_line": chunk["start_line"],
                    "end_line": chunk["end_line"],
                })

            if hasattr(embedding_provider, "embed_documents"):
                embeddings = embedding_provider.embed_documents(documents)
            else:
                embeddings = [
                    embedding_provider.embed(document)
                    for document in documents
                ]

            vector_store.add_chunks(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )

            stored_chunks += len(batch)

        total_chunks += len(chunks)

    return {
        "repository_id": str(repository_id),
        "files_discovered": len(files),
        "python_files": len(python_files),
        "chunks_created": total_chunks,
        "chunks_stored": stored_chunks,
        "files_skipped": skipped_files,
    }
