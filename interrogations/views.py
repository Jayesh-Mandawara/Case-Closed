import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cases.models import Suspect
from games.models import GameParticipant, GameRoom
from .models import Interrogation
from .services import MAX_QUESTIONS_PER_SUSPECT, ask_suspect


@login_required
def interrogation_hub(request, room_code):
    room = get_object_or_404(GameRoom.objects.select_related("case"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = GameParticipant.objects.filter(user=request.user, room=room).first()

    if not participant and not is_host:
        return redirect("join_room_code", room_code=room.room_code)
    if not is_host and room.status == "WAITING":
        return redirect("lobby", room_code=room.room_code)

    suspects = room.case.suspects.all().order_by("id")
    interrogated_counts = {}
    if participant:
        for session in Interrogation.objects.filter(participant=participant, room=room).prefetch_related("messages"):
            interrogated_counts[session.suspect_id] = session.messages.filter(sender="PLAYER").count()

    suspect_rows = [
        {"suspect": s, "question_count": interrogated_counts.get(s.id, 0)}
        for s in suspects
    ]
    return render(
        request,
        "interrogation/hub.html",
        {
            "room": room,
            "participant": participant,
            "is_host": is_host,
            "suspect_rows": suspect_rows,
        },
    )


@login_required
def interrogate_suspect_view(request, room_code, suspect_id):
    room = get_object_or_404(GameRoom.objects.select_related("case"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = GameParticipant.objects.filter(user=request.user, room=room).first()

    if not participant and not is_host:
        return redirect("join_room_code", room_code=room.room_code)
    if not is_host and room.status == "WAITING":
        return redirect("lobby", room_code=room.room_code)

    suspect = get_object_or_404(Suspect, id=suspect_id, case=room.case)
    all_suspects = room.case.suspects.all().order_by("id")

    chat_messages = []
    remaining_questions = MAX_QUESTIONS_PER_SUSPECT
    if participant:
        session = Interrogation.objects.filter(participant=participant, suspect=suspect, room=room).first()
        if session:
            chat_messages = list(session.messages.all())
            asked = sum(1 for m in chat_messages if m.sender == "PLAYER")
            remaining_questions = max(0, MAX_QUESTIONS_PER_SUSPECT - asked)

    suggested_questions = [
        "Where exactly were you at 9:35 PM?",
        "Can anyone verify your alibi?",
        "What was your true relationship with the victim?",
        "Did you notice anyone acting suspiciously that night?",
    ]

    return render(
        request,
        "interrogation/room.html",
        {
            "room": room,
            "participant": participant,
            "is_host": is_host,
            "suspect": suspect,
            "all_suspects": all_suspects,
            "chat_messages": chat_messages,
            "remaining_questions": remaining_questions,
            "suggested_questions": suggested_questions,
        },
    )


@login_required
@require_POST
def ask_suspect_api(request, room_code, suspect_id):
    room = get_object_or_404(GameRoom.objects.select_related("case"), room_code=room_code.upper())
    participant = GameParticipant.objects.filter(user=request.user, room=room).first()
    if not participant:
        return JsonResponse({"error": "Only joined detectives can interrogate suspects."}, status=403)
    if room.status != "ACTIVE":
        return JsonResponse({"error": "Investigation is currently paused or completed."}, status=400)

    suspect = get_object_or_404(Suspect, id=suspect_id, case=room.case)
    try:
        body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
        question = body.get("question", "")
    except (json.JSONDecodeError, UnicodeDecodeError):
        question = request.POST.get("question", "")

    try:
        player_msg, suspect_msg, meta = ask_suspect(participant, suspect, room, question)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    return JsonResponse(
        {
            "player_message": player_msg.message,
            "suspect_message": suspect_msg.message,
            "created_at": suspect_msg.created_at.strftime("%H:%M:%S"),
            **meta,
        }
    )
