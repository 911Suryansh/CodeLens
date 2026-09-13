from django.db import models


class Repository(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        INDEXING = "indexing", "Indexing"
        INDEXED = "indexed", "Indexed"
        FAILED = "failed", "Failed"

    name = models.CharField(max_length=255)
    owner = models.CharField(max_length=255)
    github_url = models.URLField(max_length=500, unique=True)

    default_branch = models.CharField(
        max_length=255,
        blank=True,
    )

    commit_sha = models.CharField(
        max_length=64,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.owner}/{self.name}"