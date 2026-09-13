from django.urls import path

from .views import RepositoryCreateView


urlpatterns = [
    path("", RepositoryCreateView.as_view(), name="repository-create"),
]