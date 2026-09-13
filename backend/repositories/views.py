from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RepositorySerializer
from .services.github import (
    get_repository_metadata,
    parse_github_url,
)


class RepositoryCreateView(APIView):
    def post(self, request):
        serializer = RepositorySerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            github_data = parse_github_url(
                serializer.validated_data["github_url"]
            )

            metadata = get_repository_metadata(
                github_data["owner"],
                github_data["name"],
            )

        except ValueError as error:
            return Response(
                {"github_url": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        repository = serializer.save(
        owner=github_data["owner"],
        name=github_data["name"],
        default_branch=metadata["default_branch"],
        commit_sha=metadata["commit_sha"],
        )

        return Response(
            RepositorySerializer(repository).data,
            status=status.HTTP_201_CREATED,
        )