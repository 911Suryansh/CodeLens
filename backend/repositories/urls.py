from django.urls import path

from .views import RepositoryCreateView, RepositorySearchView


urlpatterns = [
    path("", RepositoryCreateView.as_view(), name="repository-create"),
    path(
        "<int:repository_id>/search/",
        RepositorySearchView.as_view(),
        name="repository-search",
    ),
]