from django.urls import path
from . import views

urlpatterns = [
    path("<str:room_code>/", views.interrogation_hub, name="interrogation_hub"),
    path("<str:room_code>/suspect/<int:suspect_id>/", views.interrogate_suspect_view, name="interrogate_suspect"),
    path("<str:room_code>/suspect/<int:suspect_id>/ask/", views.ask_suspect_api, name="ask_suspect_api"),
]
