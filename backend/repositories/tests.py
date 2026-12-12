from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Repository


class RepositorySearchAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.repository = Repository.objects.create(
            name="test-repo",
            owner="test-owner",
            github_url="https://github.com/test-owner/test-repo",
        )

        self.url = reverse(
            "repository-search",
            kwargs={"repository_id": self.repository.id},
        )

    @patch("repositories.views.HybridRetriever")
    def test_valid_search_returns_200(self, mock_retriever):
        mock_retriever.return_value.search.return_value = [
            {
                "id": "chunk-1",
                "document": "def add_one(x): return x + 1",
                "metadata": {
                    "file_path": "src/simple.py",
                    "symbol": "add_one",
                },
                "rrf_score": 0.03,
            }
        ]

        response = self.client.post(
            self.url,
            {"query": "How does add_one work?", "top_k": 5},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["query"], "How does add_one work?")
        self.assertEqual(len(response.data["results"]), 1)

        mock_retriever.return_value.search.assert_called_once_with(
            query="How does add_one work?",
            repository_id=self.repository.id,
            top_k=5,
        )

    @patch("repositories.views.HybridRetriever")
    def test_empty_query_returns_400(self, mock_retriever):
        response = self.client.post(
            self.url,
            {"query": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("query", response.data)
        mock_retriever.assert_not_called()

    @patch("repositories.views.HybridRetriever")
    def test_invalid_top_k_returns_400(self, mock_retriever):
        response = self.client.post(
            self.url,
            {"query": "Find the main function", "top_k": "invalid"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("top_k", response.data)
        mock_retriever.assert_not_called()

    @patch("repositories.views.HybridRetriever")
    def test_nonexistent_repository_returns_404(self, mock_retriever):
        url = reverse(
            "repository-search",
            kwargs={"repository_id": 999999},
        )

        response = self.client.post(
            url,
            {"query": "Find the main function"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        mock_retriever.assert_not_called()

    @patch("repositories.views.HybridRetriever")
    def test_repository_id_is_passed_to_retriever(self, mock_retriever):
        mock_retriever.return_value.search.return_value = []

        response = self.client.post(
            self.url,
            {"query": "Find authentication logic"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        mock_retriever.return_value.search.assert_called_once_with(
            query="Find authentication logic",
            repository_id=self.repository.id,
            top_k=5,
        )