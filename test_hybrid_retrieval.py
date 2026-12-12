from backend.code_index.hybrid_retriever import HybridRetriever

retriever = HybridRetriever()

repository_id = 12

queries = [
    "How is add_one implemented?",
    "Where is the application entry point defined?",
    "What function increments a number by one?",
    "How does this project connect to PostgreSQL?",
    "How does the React frontend render components?",
]

for number, query in enumerate(queries, start=1):
    print(f"\nQ{number}: {query}")

    results = retriever.search(
        query=query,
        repository_id=repository_id,
        top_k=5,
    )

    print(f"Results: {len(results)}")

    for rank, result in enumerate(results, start=1):
        metadata = result["metadata"]

        print(
            rank,
            metadata.get("file_path"),
            metadata.get("symbol"),
            round(result["rrf_score"], 5),
            result["retrieval_sources"],
        )