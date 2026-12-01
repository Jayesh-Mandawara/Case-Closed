from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from cases.models import CrimeCase
from interrogations.models import Interrogation
from investigations.models import Accusation, EvidenceDiscovery, TimelineSubmission
from .forms import CreateRoomForm, JoinRoomForm
from .models import GameParticipant, GameRoom, Team
from .permissions import can_access_room
from .services import (
    broadcast_room_event,
    build_room_join_url,
    generate_room_qr,
    get_leaderboard_data,
)


def _get_participant(user, room):
    return GameParticipant.objects.filter(user=user, room=room).select_related("team").first()


@login_required
def host_dashboard(request):
    if not request.user.can_host_rooms:
        messages.info(request, "Game hosting is available from a Personal Detective account.")
        return redirect("dashboard")

    my_rooms = (
        GameRoom.objects.filter(host=request.user)
        .select_related("case")
        .annotate(player_count=Count("participants"))
        .order_by("-created_at")
    )
    published_cases = CrimeCase.objects.filter(is_published=True).order_by("title")
    return render(
        request,
        "games/host_dashboard.html",
        {
            "my_rooms": my_rooms,
            "published_cases": published_cases,
        },
    )


@login_required
def create_room(request):
    if not request.user.can_host_rooms:
        messages.error(request, "Only Personal Detectives and managed hosts can create game rooms.")
        return redirect("dashboard")

    initial = {}
    if request.GET.get("case"):
        initial["case"] = request.GET.get("case")

    if request.method == "POST":
        form = CreateRoomForm(request.POST)
        if form.is_valid():
            case = form.cleaned_data["case"]
            mode = form.cleaned_data["mode"]
            duration_minutes = form.cleaned_data["duration_minutes"]
            room = GameRoom.objects.create(
                case=case,
                host=request.user,
                mode=mode,
                duration_minutes=duration_minutes,
                status="WAITING",
                unlocked_clue_level=1,
            )
            join_url = build_room_join_url(request, room.room_code)
            generate_room_qr(room.room_code, join_url)
            messages.success(request, f"Room {room.room_code} created! Share the code or QR with your class.")
            return redirect("lobby", room_code=room.room_code)
    else:
        form = CreateRoomForm(initial=initial)

    has_cases = CrimeCase.objects.filter(is_published=True).exists()
    return render(request, "games/create_room.html", {"form": form, "has_cases": has_cases})


@login_required
def join_room(request, room_code=None):
    if request.user.role != "STUDENT":
        messages.info(request, "Only Student Detective accounts can join hosted game rooms.")
        return redirect("dashboard")

    code_prefill = (room_code or request.GET.get("code") or "").strip().upper()
    preview_room = GameRoom.objects.filter(room_code=code_prefill).select_related("case").first() if code_prefill else None
    existing_teams = preview_room.teams.all().order_by("name") if preview_room and preview_room.mode == "TEAM" else []

    if request.method == "POST":
        form = JoinRoomForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["room_code"].strip().upper()
            nickname = form.cleaned_data["nickname"].strip()
            team_name = form.cleaned_data.get("team_name", "").strip()
            selected_team_id = request.POST.get("existing_team_id", "").strip()

            room = GameRoom.objects.filter(room_code=code).select_related("case").first()
            if not room:
                messages.error(request, f"No game room found with code '{code}'. Check the code and try again.")
                return render(
                    request,
                    "games/join_room.html",
                    {"form": form, "preview_room": preview_room, "existing_teams": existing_teams},
                )

            if room.host_id == request.user.id:
                return redirect("lobby", room_code=room.room_code)

            team = None
            if room.mode == "TEAM":
                if selected_team_id:
                    team = Team.objects.filter(id=selected_team_id, room=room).first()
                elif team_name:
                    team, _ = Team.objects.get_or_create(room=room, name=team_name)
                else:
                    messages.error(request, "This room is in Team Mode. Please select or create a team name.")
                    return render(
                        request,
                        "games/join_room.html",
                        {
                            "form": form,
                            "preview_room": room,
                            "existing_teams": room.teams.all().order_by("name"),
                        },
                    )

            participant, created = GameParticipant.objects.get_or_create(
                user=request.user,
                room=room,
                defaults={"nickname": nickname, "team": team},
            )
            if not created:
                participant.nickname = nickname
                if team is not None:
                    participant.team = team
                participant.save(update_fields=["nickname", "team"])

            broadcast_room_event(
                room.room_code,
                "player_joined",
                {
                    "nickname": participant.nickname,
                    "team": participant.team.name if participant.team else None,
                    "participant_count": room.participants.count(),
                },
            )
            messages.success(request, f"Joined room {room.room_code} as {participant.nickname}!")
            if room.status == "ACTIVE":
                return redirect("game_view", room_code=room.room_code)
            return redirect("lobby", room_code=room.room_code)
    else:
        form = JoinRoomForm(
            initial={
                "room_code": code_prefill,
                "nickname": request.user.username,
            }
        )

    return render(
        request,
        "games/join_room.html",
        {
            "form": form,
            "preview_room": preview_room,
            "existing_teams": existing_teams,
        },
    )


@login_required
def lobby(request, room_code):
    room = get_object_or_404(GameRoom.objects.select_related("case", "host"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = _get_participant(request.user, room)

    if not is_host and not participant:
        return redirect("join_room_code", room_code=room.room_code)

    if not is_host and room.status == "ACTIVE":
        return redirect("game_view", room_code=room.room_code)

    join_url = build_room_join_url(request, room.room_code)
    qr_data_uri = generate_room_qr(room.room_code, join_url)
    participants = room.participants.select_related("team").order_by("joined_at")
    teams = room.teams.prefetch_related("members").order_by("name") if room.mode == "TEAM" else []

    return render(
        request,
        "games/lobby.html",
        {
            "room": room,
            "is_host": is_host,
            "participant": participant,
            "participants": participants,
            "teams": teams,
            "join_url": join_url,
            "qr_data_uri": qr_data_uri,
        },
    )


@login_required
def start_game(request, room_code):
    room = get_object_or_404(GameRoom, room_code=room_code.upper(), host=request.user)
    if room.status == "WAITING":
        room.status = "ACTIVE"
        room.started_at = timezone.now()
        room.save(update_fields=["status", "started_at"])
        broadcast_room_event(
            room.room_code,
            "game_started",
            {"status": room.status, "seconds_remaining": room.seconds_remaining},
        )
    return redirect("game_view", room_code=room.room_code)


@login_required
@require_POST
def host_control(request, room_code):
    room = get_object_or_404(GameRoom, room_code=room_code.upper())
    if room.host_id != request.user.id and not request.user.is_staff:
        messages.error(request, "Only the room host can perform this action.")
        return redirect("game_view", room_code=room.room_code)

    action = request.POST.get("action")
    if action == "start":
        room.status = "ACTIVE"
        if not room.started_at:
            room.started_at = timezone.now()
        room.ended_at = None
        room.save(update_fields=["status", "started_at", "ended_at"])
        broadcast_room_event(room.room_code, "game_started", {"status": "ACTIVE", "seconds_remaining": room.seconds_remaining})
        messages.success(request, "Investigation started! All detectives are entering the crime scene.")
    elif action == "pause":
        room.status = "PAUSED"
        room.save(update_fields=["status"])
        broadcast_room_event(room.room_code, "game_paused", {"status": "PAUSED"})
        messages.info(request, "Game paused.")
    elif action == "resume":
        room.status = "ACTIVE"
        room.save(update_fields=["status"])
        broadcast_room_event(room.room_code, "game_resumed", {"status": "ACTIVE", "seconds_remaining": room.seconds_remaining})
        messages.success(request, "Game resumed.")
    elif action == "unlock_clue":
        max_order = room.case.evidence.aggregate(m=Max("unlock_order"))["m"] or 0
        if room.unlocked_clue_level < max_order:
            room.unlocked_clue_level += 1
            room.save(update_fields=["unlocked_clue_level"])
            broadcast_room_event(
                room.room_code,
                "clue_unlocked",
                {"unlocked_clue_level": room.unlocked_clue_level},
            )
            messages.success(request, f"Wave {room.unlocked_clue_level} clues unlocked for all detectives!")
        else:
            messages.info(request, "All evidence waves are already unlocked.")
    elif action == "reveal":
        room.status = "COMPLETED"
        room.is_revealed = True
        if not room.ended_at:
            room.ended_at = timezone.now()
        room.save(update_fields=["status", "is_revealed", "ended_at"])
        broadcast_room_event(room.room_code, "case_revealed", {"status": "COMPLETED", "is_revealed": True})
        messages.success(request, "Case solution revealed to the entire classroom!")
        return redirect("results_view", room_code=room.room_code)
    elif action == "close":
        if room.status != "COMPLETED":
            room.status = "COMPLETED"
            room.ended_at = timezone.now()
            room.save(update_fields=["status", "ended_at"])
            broadcast_room_event(room.room_code, "game_closed", {"status": "COMPLETED"})
            messages.success(request, f"Room {room.room_code} is closed. Its results remain in your archive.")
        else:
            messages.info(request, "This room is already closed.")
        return redirect("host_dashboard")

    next_url = request.POST.get("next") or reverse("game_view", args=[room.room_code])
    return redirect(next_url)


@login_required
def game_view(request, room_code):
    room = get_object_or_404(GameRoom.objects.select_related("case", "host"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = _get_participant(request.user, room)

    if not is_host and not participant:
        return redirect("join_room_code", room_code=room.room_code)

    if not is_host and room.status == "WAITING":
        return redirect("lobby", room_code=room.room_code)

    suspects = room.case.suspects.all().order_by("id")
    unlocked_evidence = room.case.evidence.filter(unlock_order__lte=room.unlocked_clue_level)
    total_evidence_count = room.case.evidence.count()
    max_clue_level = room.case.evidence.aggregate(m=Max("unlock_order"))["m"] or 0

    discovered_ids = set()
    has_timeline = False
    has_accused = False
    interrogated_ids = set()

    if participant:
        discovered_ids = set(
            EvidenceDiscovery.objects.filter(participant=participant).values_list("evidence_id", flat=True)
        )
        has_timeline = TimelineSubmission.objects.filter(participant=participant, room=room).exists()
        has_accused = Accusation.objects.filter(participant=participant, room=room).exists()
        interrogated_ids = set(
            Interrogation.objects.filter(participant=participant, room=room).values_list("suspect_id", flat=True)
        )

    leaderboard = get_leaderboard_data(room)
    accusations_count = Accusation.objects.filter(room=room).count()
    participants_count = room.participants.count()

    return render(
        request,
        "games/game.html",
        {
            "room": room,
            "is_host": is_host,
            "participant": participant,
            "suspects": suspects,
            "unlocked_evidence": unlocked_evidence,
            "total_evidence_count": total_evidence_count,
            "max_clue_level": max_clue_level,
            "discovered_ids": discovered_ids,
            "has_timeline": has_timeline,
            "has_accused": has_accused,
            "interrogated_ids": interrogated_ids,
            "leaderboard": leaderboard,
            "accusations_count": accusations_count,
            "participants_count": participants_count,
        },
    )


@login_required
def leaderboard_view(request, room_code):
    room = get_object_or_404(GameRoom.objects.select_related("case"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = _get_participant(request.user, room)
    if not is_host and not participant:
        return redirect("join_room_code", room_code=room.room_code)

    leaderboard = get_leaderboard_data(room)
    return render(
        request,
        "games/leaderboard.html",
        {
            "room": room,
            "is_host": is_host,
            "participant": participant,
            "leaderboard": leaderboard,
        },
    )


@login_required
def results_view(request, room_code):
    room = get_object_or_404(GameRoom.objects.select_related("case", "host"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = _get_participant(request.user, room)
    if not is_host and not participant:
        return redirect("join_room_code", room_code=room.room_code)

    leaderboard = get_leaderboard_data(room)
    my_accusation = Accusation.objects.filter(participant=participant, room=room).select_related("suspect").first() if participant else None

    if not room.is_revealed and not is_host:
        return render(
            request,
            "games/results_waiting.html",
            {
                "room": room,
                "participant": participant,
                "my_accusation": my_accusation,
            },
        )

    culprit = room.case.suspects.filter(is_culprit=True).first()
    all_suspects = room.case.suspects.all().order_by("-is_culprit", "name")
    accusations = Accusation.objects.filter(room=room).select_related("participant", "suspect").order_by("-points_earned")

    return render(
        request,
        "games/results.html",
        {
            "room": room,
            "is_host": is_host,
            "participant": participant,
            "culprit": culprit,
            "all_suspects": all_suspects,
            "leaderboard": leaderboard,
            "my_accusation": my_accusation,
            "accusations": accusations,
        },
    )


@login_required
def lobby_state_api(request, room_code):
    room = get_object_or_404(GameRoom, room_code=room_code.upper())
    if not can_access_room(request.user, room):
        return JsonResponse({"error": "You do not have access to this room."}, status=403)

    participants = [
        {
            "nickname": p.nickname,
            "team": p.team.name if p.team else None,
        }
        for p in room.participants.select_related("team").order_by("joined_at")
    ]
    teams = [
        {"name": t.name, "count": t.members.count()}
        for t in room.teams.prefetch_related("members").order_by("name")
    ] if room.mode == "TEAM" else []
    return JsonResponse(
        {
            "status": room.status,
            "participants": participants,
            "teams": teams,
            "participant_count": len(participants),
        }
    )


@login_required
def game_state_api(request, room_code):
    room = get_object_or_404(GameRoom, room_code=room_code.upper())
    if not can_access_room(request.user, room):
        return JsonResponse({"error": "You do not have access to this room."}, status=403)

    participant = _get_participant(request.user, room)
    leaderboard = get_leaderboard_data(room)
    return JsonResponse(
        {
            "status": room.status,
            "seconds_remaining": room.seconds_remaining,
            "unlocked_clue_level": room.unlocked_clue_level,
            "is_revealed": room.is_revealed,
            "my_score": participant.score if participant else 0,
            "leaderboard": leaderboard,
            "accusations_count": Accusation.objects.filter(room=room).count(),
            "participants_count": room.participants.count(),
        }
    )
