from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from cases.models import CrimeCase
from investigations.models import SoloInvestigation
from games.models import GameParticipant, GameRoom
from .forms import RegisterForm
from .models import User


def home(request):
    cases = CrimeCase.objects.filter(is_published=True).order_by("id")[:3]
    leaders = User.objects.filter(total_xp__gt=0).order_by("-total_xp", "username")[:5]
    solved_cases = (
        SoloInvestigation.objects.filter(user=request.user, completed_at__isnull=False)
        .select_related("case")
        .order_by("-completed_at")
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "accounts/home.html",
        {
            "featured_cases": cases,
            "leaders": leaders,
            "case_count": CrimeCase.objects.filter(is_published=True).count(),
            "solved_cases": solved_cases,
        },
    )


def leaderboard(request):
    leaders = User.objects.filter(total_xp__gt=0).order_by("-total_xp", "username")[:100]
    return render(request, "accounts/leaderboard.html", {"leaders": leaders})


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("dashboard")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form, "next": next_url})


@login_required
def dashboard(request):
    participations = (
        GameParticipant.objects.filter(user=request.user)
        .select_related("room", "room__case", "team")
        .order_by("-joined_at")
    )
    hosted_rooms = (
        GameRoom.objects.filter(host=request.user)
        .select_related("case")
        .order_by("-created_at")[:5]
        if request.user.can_host_rooms
        else []
    )
    solo_investigations = (
        SoloInvestigation.objects.filter(user=request.user)
        .select_related("case")
        .order_by("-completed_at", "-started_at")
    )
    return render(
        request,
        "accounts/dashboard.html",
        {
            "participations": participations,
            "hosted_rooms": hosted_rooms,
            "solo_investigations": solo_investigations,
            "completed_solo_count": solo_investigations.filter(
                completed_at__isnull=False
            ).count(),
        },
    )
