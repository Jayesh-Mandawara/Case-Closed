from django.urls import path
from . import views

urlpatterns = [
    path("host/", views.host_dashboard, name="host_dashboard"),
    path("create-room/", views.create_room, name="create_room"),
    path("join/", views.join_room, name="join_room"),
    path("join/<str:room_code>/", views.join_room, name="join_room_code"),
    path("lobby/<str:room_code>/", views.lobby, name="lobby"),
    path("start/<str:room_code>/", views.start_game, name="start_game"),
    path("host-control/<str:room_code>/", views.host_control, name="host_control"),
    path("play/<str:room_code>/", views.game_view, name="game_view"),
    path("leaderboard/<str:room_code>/", views.leaderboard_view, name="leaderboard_view"),
    path("results/<str:room_code>/", views.results_view, name="results_view"),
    path("api/lobby/<str:room_code>/", views.lobby_state_api, name="lobby_state_api"),
    path("api/state/<str:room_code>/", views.game_state_api, name="game_state_api"),
]
