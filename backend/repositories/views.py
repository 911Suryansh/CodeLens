
import logging
import shutil
import time

from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from code_index.chroma_store import ChromaVectorStore
from code_index.embeddings.factory import get_embedding_provider
from code_index.pipeline import index_repository

from .models import Repository
from .serializers import RepositorySerializer
from .services.clone import clone_repository
from .services.github import (
    get_repository_metadata,
    parse_github_url,
)


logger = logging.getLogger(__name__)


class RepositoryCreateView(APIView):

    def post(self, request):
        request_start = time.perf_counter()

        repository = None
        repository_path = None

        logger.info("POST_RECEIVED: Repository creation request received")

        # --------------------------------------------------
        # STEP 1: Validate incoming request
        # --------------------------------------------------

        serializer = RepositorySerializer(data=request.data)

        if not serializer.is_valid():
            logger.warning(
                "REQUEST_VALIDATION_FAILED: %s",
                serializer.errors,
            )

            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        github_url = serializer.validated_data["github_url"]

        # --------------------------------------------------
        # STEP 2: Parse GitHub URL
        # --------------------------------------------------

        try:
            logger.info("GITHUB_URL_VALIDATION_STARTED")

            github_data = parse_github_url(github_url)

            logger.info(
                "GITHUB_URL_VALIDATED: %s/%s",
                github_data["owner"],
                github_data["name"],
            )

        except ValueError as error:
            logger.warning(
                "GITHUB_URL_VALIDATION_FAILED: %s",
                error,
            )

            return Response(
                {"github_url": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # --------------------------------------------------
        # STEP 3: Fetch GitHub metadata
        # --------------------------------------------------

        try:
            metadata_start = time.perf_counter()

            logger.info("GITHUB_METADATA_FETCH_STARTED")

            metadata = get_repository_metadata(
                github_data["owner"],
                github_data["name"],
            )

            logger.info(
                "GITHUB_METADATA_FETCHED: branch=%s, commit=%s, "
                "duration=%.2f seconds",
                metadata["default_branch"],
                metadata["commit_sha"],
                time.perf_counter() - metadata_start,
            )

        except ValueError as error:
            logger.warning(
                "GITHUB_METADATA_FETCH_FAILED: %s",
                error,
            )

            return Response(
                {"github_url": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as error:
            logger.exception("GITHUB_METADATA_UNEXPECTED_ERROR")

            return Response(
                {
                    "detail": "Failed to communicate with GitHub.",
                    "error": str(error),
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # --------------------------------------------------
        # STEP 4: Save repository in PostgreSQL
        # --------------------------------------------------

        try:
            logger.info("DATABASE_SAVE_STARTED")

            repository = Repository.objects.create(
                name=github_data["name"],
                owner=github_data["owner"],
                github_url=github_url,
                default_branch=metadata["default_branch"],
                commit_sha=metadata["commit_sha"],
                status=Repository.Status.INDEXING,
            )

            logger.info(
                "DATABASE_SAVE_COMPLETED: repository_id=%s",
                repository.id,
            )

        except IntegrityError:
            logger.warning(
                "DATABASE_SAVE_CONFLICT: github_url=%s",
                github_url,
            )

            return Response(
                {
                    "github_url": "This repository has already been added.",
                },
                status=status.HTTP_409_CONFLICT,
            )

        except Exception as error:
            logger.exception("DATABASE_SAVE_FAILED")

            return Response(
                {
                    "detail": "Failed to save repository in database.",
                    "error": str(error),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # --------------------------------------------------
        # STEP 5: Clone repository
        # --------------------------------------------------

        try:
            clone_start = time.perf_counter()

            logger.info(
                "REPOSITORY_CLONE_STARTED: repository_id=%s",
                repository.id,
            )

            repository_path = clone_repository(
                repository.github_url,
                repository.commit_sha,
            )

            logger.info(
                "REPOSITORY_CLONE_COMPLETED: path=%s, duration=%.2f seconds",
                repository_path,
                time.perf_counter() - clone_start,
            )

            # --------------------------------------------------
            # STEP 6: Index repository
            # --------------------------------------------------

            indexing_start = time.perf_counter()

            logger.info(
                "REPOSITORY_INDEXING_STARTED: repository_id=%s",
                repository.id,
            )

            indexing_summary = index_repository(
                repository_path=repository_path,
                repository_id=repository.id,
            )

            logger.info(
                "REPOSITORY_INDEXING_COMPLETED: summary=%s, duration=%.2f seconds",
                indexing_summary,
                time.perf_counter() - indexing_start,
            )

            # --------------------------------------------------
            # STEP 7: Mark repository as indexed
            # --------------------------------------------------

            repository.status = Repository.Status.INDEXED

            repository.save(
                update_fields=["status", "updated_at"]
            )

            logger.info(
                "REPOSITORY_INDEXED_SUCCESSFULLY: repository_id=%s",
                repository.id,
            )

            return Response(
                {
                    "repository": RepositorySerializer(repository).data,
                    "indexing_summary": indexing_summary,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as error:
            # --------------------------------------------------
            # STEP 8: Handle cloning/indexing failure
            # --------------------------------------------------

            logger.exception(
                "REPOSITORY_PROCESSING_FAILED: repository_id=%s",
                repository.id,
            )

            repository.status = Repository.Status.FAILED

            repository.save(
                update_fields=["status", "updated_at"]
            )

            return Response(
                {
                    "repository": RepositorySerializer(repository).data,
                    "detail": "Repository cloning or indexing failed.",
                    "error": str(error),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        finally:
            # --------------------------------------------------
            # STEP 9: Clean up cloned repository
            # --------------------------------------------------

            if repository_path is not None:
                logger.info("REPOSITORY_CLEANUP_STARTED")

                shutil.rmtree(
                    repository_path.parent,
                    ignore_errors=True,
                )

                logger.info("REPOSITORY_CLEANUP_COMPLETED")

            elapsed = time.perf_counter() - request_start

            logger.info(
                "POST_REQUEST_COMPLETED: repository_id=%s, "
                "total_duration=%.2f seconds",
                repository.id if repository else None,
                elapsed,
            )


class RepositorySearchView(APIView):
    """Search chunks already stored for one repository."""

    def post(self, request, repository_id):
        repository = get_object_or_404(Repository, pk=repository_id)
        query = (request.data.get("query") or request.data.get("message") or "").strip()

        if not query:
            return Response(
                {"query": "This field is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            top_k = int(request.data.get("top_k") or 5)
        except (TypeError, ValueError):
            return Response(
                {"top_k": "Must be an integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if top_k < 1 or top_k > 50:
            return Response(
                {"top_k": "Must be between 1 and 50."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        provider = get_embedding_provider()
        store = ChromaVectorStore()
        matches = store.search(
            query_embedding=provider.embed_query(query),
            top_k=top_k,
            where={"repository_id": str(repository.id)},
            max_distance=0.40,
            )

        return Response(
            {
                "repository_id": repository.id,
                "query": query,
                "results": matches or [],
            }
        )
