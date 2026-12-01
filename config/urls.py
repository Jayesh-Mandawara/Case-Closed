"""CASE CLOSED URL configuration."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("cases/", include("cases.urls")),
    path("games/", include("games.urls")),
    path("investigations/", include("investigations.urls")),
    path("interrogations/", include("interrogations.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
