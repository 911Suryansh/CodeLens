from rest_framework import serializers

from .models import Repository


class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Repository
        fields = [
            "id",
            "name",
            "owner",
            "github_url",
            "default_branch",
            "commit_sha",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "name",
            "owner",
            "default_branch",
            "commit_sha",
            "status",
            "created_at",
            "updated_at",
        ]