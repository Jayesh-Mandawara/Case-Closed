from django.urls import path
from . import views

urlpatterns = [
    path("", views.case_list, name="case_list"),
    path("catalog/", views.case_catalog, name="case_catalog"),
    path("file/<slug:slug>/", views.case_preview, name="case_preview"),
    path("create/", views.case_create, name="case_create"),
    path("seed/", views.seed_builtin_cases, name="seed_builtin_cases"),
    path("<int:case_id>/", views.case_detail, name="case_detail"),
]
