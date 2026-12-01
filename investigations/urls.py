from django.urls import path
from . import views

urlpatterns = [
    path("solo/start/<slug:slug>/", views.start_solo_case, name="start_solo_case"),
    path("solo/<slug:slug>/", views.solo_case_play, name="solo_case_play"),
    path("solo/<slug:slug>/result/", views.solo_case_result, name="solo_case_result"),
    path("<str:room_code>/evidence/", views.evidence_locker, name="evidence_locker"),
    path("<str:room_code>/evidence/<int:evidence_id>/collect/", views.collect_evidence, name="collect_evidence"),
    path("<str:room_code>/evidence/<int:evidence_id>/flag/", views.flag_contradiction, name="flag_contradiction"),
    path("<str:room_code>/timeline/", views.timeline_puzzle, name="timeline_puzzle"),
    path("<str:room_code>/accuse/", views.final_accusation, name="final_accusation"),
]
