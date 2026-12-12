
from unittest import TestCase
from unittest.mock import Mock

from code_index.hybrid_retriever import HybridRetriever


class HybridRetrieverTests(TestCase):

    def setUp(self):
        self.vector_store = Mock()
        self.bm25_retriever = Mock()
        self.embedding_provider = Mock()

        self.embedding_provider.embed_query.return_value = [0.1, 0.2, 0.3]

        self.retriever = HybridRetriever(
            vector_store=self.vector_store,
            bm25_retriever=self.bm25_retriever,
            embedding_provider=self.embedding_provider,
        )

    def make_result(self, chunk_id, file_path, symbol):
        return {
            "id": chunk_id,
            "document": f"Code for {symbol}",
            "metadata": {
                "file_path": file_path,
                "symbol": symbol,
                "repository_id": "12",
            },
        }

    def test_rrf_combines_results_from_both_retrievers(self):
        vector_result = self.make_result(
            "chunk-1", "src/sample/simple.py", "add_one"
        )
        bm25_result = self.make_result(
            "chunk-1", "src/sample/simple.py", "add_one"
        )

        self.vector_store.search.return_value = [
            {**vector_result, "distance": 0.2}
        ]
        self.bm25_retriever.search.return_value = [
            {**bm25_result, "bm25_score": 2.0}
        ]

        results = self.retriever.search(
            query="How is add_one implemented?",
            repository_id=12,
            top_k=5,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "chunk-1")
        self.assertEqual(
            results[0]["retrieval_sources"],
            ["vector", "bm25"],
        )
        self.assertAlmostEqual(
            results[0]["rrf_score"],
            2 / 61,
        )

    def test_vector_and_bm25_results_are_merged(self):
        vector_result = self.make_result(
            "chunk-1", "src/sample/simple.py", "add_one"
        )
        bm25_result = self.make_result(
            "chunk-2", "tests/test_simple.py", "test_add_one"
        )

        self.vector_store.search.return_value = [
            {**vector_result, "distance": 0.2}
        ]
        self.bm25_retriever.search.return_value = [
            {**bm25_result, "bm25_score": 2.0}
        ]

        results = self.retriever.search(
            query="add_one",
            repository_id=12,
            top_k=5,
        )

        self.assertEqual(len(results), 2)
        self.assertEqual(
            {result["id"] for result in results},
            {"chunk-1", "chunk-2"},
        )

    def test_equal_rrf_scores_use_vector_distance_as_tiebreaker(self):
        first = self.make_result(
            "chunk-1", "src/sample/simple.py", "add_one"
        )
        second = self.make_result(
            "chunk-2", "tests/test_simple.py", "test_add_one"
        )

        # Vector ranks: chunk-1 first, chunk-2 second.
        self.vector_store.search.return_value = [
            {**first, "distance": 0.20},
            {**second, "distance": 0.30},
        ]

        # BM25 ranks: chunk-2 first, chunk-1 second.
        self.bm25_retriever.search.return_value = [
            {**second, "bm25_score": 2.0},
            {**first, "bm25_score": 1.0},
        ]

        results = self.retriever.search(
            query="How is add_one implemented?",
            repository_id=12,
            top_k=5,
        )

        # Both chunks have identical RRF scores.
        self.assertAlmostEqual(
            results[0]["rrf_score"],
            results[1]["rrf_score"],
        )

        # Smaller vector distance wins the tie.
        self.assertEqual(results[0]["id"], "chunk-1")

    def test_repository_filter_is_passed_to_vector_search(self):
        self.vector_store.search.return_value = []
        self.bm25_retriever.search.return_value = []

        self.retriever.search(
            query="add_one",
            repository_id=12,
        )

        self.vector_store.search.assert_called_once()

        call_kwargs = self.vector_store.search.call_args.kwargs

        self.assertEqual(
            call_kwargs["where"],
            {"repository_id": "12"},
        )

    def test_invalid_query_is_rejected(self):
        with self.assertRaises(ValueError):
            self.retriever.search(
                query="   ",
                repository_id=12,
            )

    def test_invalid_top_k_is_rejected(self):
        with self.assertRaises(ValueError):
            self.retriever.search(
                query="add_one",
                repository_id=12,
                top_k=0,
            )
