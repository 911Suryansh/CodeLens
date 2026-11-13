from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(_request):
    """Django has no web UI. This index exists so GET / is not a 404."""
    return JsonResponse(
        {
            "service": "CodeLens API",
            "note": "This process is the API only. Open the endpoints below.",
            "endpoints": {
                "create_repository": "POST /api/repositories/",
                "search_repository": "POST /api/repositories/<id>/search/",
                "admin": "/admin/",
            },
        }
    )


urlpatterns = [
    path("", api_root, name="api-root"),
    path("admin/", admin.site.urls),
    path("api/repositories/", include("repositories.urls")),
]