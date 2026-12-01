import json
from unittest.mock import patch
from django.core.management import call_command
from django.conf import settings
from django.test import Client, RequestFactory, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from asgiref.sync import sync_to_async
from channels.auth import AuthMiddlewareStack
from channels.layers import get_channel_layer
from channels.routing import URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from channels.testing import WebsocketCommunicator

from accounts.models import User
from cases.models import CrimeCase, Evidence, Suspect, TimelineEvent
from config.routing import websocket_urlpatterns
from games.models import GameParticipant, GameRoom, Team
from games.services import broadcast_room_event, build_room_join_url


class EndToEndGameFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_cases")
        cls.host = User.objects.create_user(
            username="host_test", email="host@example.com", password="Password123!", role="HOST"
        )
        cls.student = User.objects.create_user(
            username="student_test", email="student@example.com", password="Password123!", role="STUDENT"
        )
        cls.case = CrimeCase.objects.get(slug="the-midnight-murder")

    def test_logout_post_works_and_home_renders(self):
        c = Client()
        c.force_login(self.student)
        res = c.post(reverse("logout"))
        self.assertEqual(res.status_code, 302)
        home = c.get(reverse("home"))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "CASE CLOSED")

    def test_host_sees_published_cases_in_create_room(self):
        c = Client()
        c.force_login(self.host)
        res = c.get(reverse("create_room"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "The Midnight Murder")
        self.assertContains(res, "Shadows at Summit Tech")

    def test_full_multiplayer_investigation_loop(self):
        host_client = Client()
        student_client = Client()
        host_client.force_login(self.host)
        student_client.force_login(self.student)

        # 1. Host creates a TEAM room
        res = host_client.post(
            reverse("create_room"),
            {"case": self.case.id, "mode": "TEAM", "duration_minutes": 25},
        )
        self.assertEqual(res.status_code, 302)
        room = GameRoom.objects.latest("id")
        self.assertEqual(room.status, "WAITING")

        # Lobby shows QR data URI
        lobby_res = host_client.get(reverse("lobby", args=[room.room_code]))
        self.assertEqual(lobby_res.status_code, 200)
        self.assertContains(lobby_res, "data:image/png;base64,")

        # 2. Student joins via QR/room code and creates Team Alpha
        join_res = student_client.post(
            reverse("join_room_code", args=[room.room_code]),
            {
                "room_code": room.room_code,
                "nickname": "Detective Maya",
                "team_name": "Team Alpha",
            },
        )
        self.assertEqual(join_res.status_code, 302)
        participant = GameParticipant.objects.get(user=self.student, room=room)
        self.assertEqual(participant.team.name, "Team Alpha")

        # 3. Host starts game
        host_client.post(
            reverse("host_control", args=[room.room_code]),
            {"action": "start"},
        )
        room.refresh_from_db()
        self.assertEqual(room.status, "ACTIVE")

        # 4. Student opens investigation hub; solution MUST NOT be leaked
        game_res = student_client.get(reverse("game_view", args=[room.room_code]))
        self.assertEqual(game_res.status_code, 200)
        self.assertContains(game_res, "Question Suspects")
        self.assertContains(game_res, "Enter Interrogation Room")
        self.assertNotContains(game_res, "embezzling")
        self.assertNotContains(game_res, "45 lakh")

        # 5. Student collects evidence & flags contradiction
        ev = self.case.evidence.filter(unlock_order__lte=room.unlocked_clue_level, is_contradiction=True).first()
        student_client.post(reverse("collect_evidence", args=[room.room_code, ev.id]))
        student_client.post(reverse("flag_contradiction", args=[room.room_code, ev.id]))
        participant.refresh_from_db()
        self.assertEqual(participant.score, ev.points_value + 20)

        # 6. Host unlocks wave 2 clues
        host_client.post(reverse("host_control", args=[room.room_code]), {"action": "unlock_clue"})
        room.refresh_from_db()
        self.assertEqual(room.unlocked_clue_level, 2)

        # 7. Student solves timeline in exact order
        events = list(self.case.timeline.all().order_by("correct_order"))
        ordered_ids = ",".join(str(e.id) for e in events)
        student_client.post(
            reverse("timeline_puzzle", args=[room.room_code]),
            {"ordered_ids": ordered_ids},
        )
        participant.refresh_from_db()
        self.assertGreater(participant.score, ev.points_value + 20)

        # 8. Student interrogates a suspect (works even offline via fallback)
        suspect = self.case.suspects.get(name="Robert D'Souza")
        with patch("interrogations.services._call_gemini", return_value=None):
            ask_res = student_client.post(
                reverse("ask_suspect_api", args=[room.room_code, suspect.id]),
                data=json.dumps({"question": "Where were you at 9:30 PM?"}),
                content_type="application/json",
            )
        self.assertEqual(ask_res.status_code, 200)
        ask_data = ask_res.json()
        self.assertIn("suspect_message", ask_data)
        self.assertEqual(ask_data["points_awarded"], 15)

        # 9. Student submits final accusation
        accuse_res = student_client.post(
            reverse("final_accusation", args=[room.room_code]),
            {
                "suspect": suspect.id,
                "weapon": self.case.correct_weapon,
                "motive": self.case.motive,
                "explanation": "Master Keycard 02 CCTV override and 45 lakh fake invoices prove Robert is guilty.",
            },
        )
        self.assertEqual(accuse_res.status_code, 302)

        # Before host reveal, student sees waiting page (not solution!)
        wait_res = student_client.get(reverse("results_view", args=[room.room_code]))
        self.assertContains(wait_res, "Your Accusation Is Locked In")
        self.assertNotContains(wait_res, "Suspect Elimination Breakdown")

        # 10. Host reveals solution -> student now sees full reveal & leaderboard
        host_client.post(reverse("host_control", args=[room.room_code]), {"action": "reveal"})
        final_res = student_client.get(reverse("results_view", args=[room.room_code]))
        self.assertContains(final_res, "CORRECT CULPRIT!")
        self.assertContains(final_res, "Suspect Elimination Breakdown")

    def test_host_case_management_pause_resume_and_leaderboard(self):
        host_client = Client()
        student_client = Client()
        host_client.force_login(self.host)
        student_client.force_login(self.student)

        # Case management views work for host
        cl = host_client.get(reverse("case_list"))
        self.assertEqual(cl.status_code, 200)
        self.assertContains(cl, "The Midnight Murder")

        cd = host_client.get(reverse("case_detail", args=[self.case.id]))
        self.assertEqual(cd.status_code, 200)
        self.assertContains(cd, "Robert D&#x27;Souza")

        # Individual room creation + join + start + pause + resume + leaderboard
        host_client.post(
            reverse("create_room"),
            {"case": self.case.id, "mode": "INDIVIDUAL", "duration_minutes": 15},
        )
        room = GameRoom.objects.latest("id")
        student_client.post(
            reverse("join_room_code", args=[room.room_code]),
            {"room_code": room.room_code, "nickname": "Solo Sleuth"},
        )
        host_client.post(reverse("host_control", args=[room.room_code]), {"action": "start"})
        host_client.post(reverse("host_control", args=[room.room_code]), {"action": "pause"})
        room.refresh_from_db()
        self.assertEqual(room.status, "PAUSED")
        host_client.post(reverse("host_control", args=[room.room_code]), {"action": "resume"})
        room.refresh_from_db()
        self.assertEqual(room.status, "ACTIVE")

        lb = student_client.get(reverse("leaderboard_view", args=[room.room_code]))
        self.assertEqual(lb.status_code, 200)
        self.assertContains(lb, "Solo Sleuth")

    def test_host_can_close_a_room_without_joining_as_a_player(self):
        client = Client()
        client.force_login(self.host)
        room = GameRoom.objects.create(
            case=self.case,
            host=self.host,
            mode="INDIVIDUAL",
            status="ACTIVE",
        )

        portal = client.get(reverse("host_dashboard"))
        self.assertEqual(portal.status_code, 200)
        self.assertNotContains(portal, "Join Game")
        self.assertNotContains(portal, "Join Classroom")
        self.assertFalse(GameParticipant.objects.filter(user=self.host, room=room).exists())
        host_game = client.get(reverse("game_view", args=[room.room_code]))
        self.assertContains(host_game, "Joined Student Detectives can question each suspect")
        self.assertNotContains(host_game, "Enter Interrogation Room")

        response = client.post(
            reverse("host_control", args=[room.room_code]),
            {"action": "close"},
        )
        self.assertRedirects(response, reverse("host_dashboard"), fetch_redirect_response=False)
        room.refresh_from_db()
        self.assertEqual(room.status, "COMPLETED")
        self.assertIsNotNone(room.ended_at)
        self.assertFalse(room.is_revealed)

    def test_registration_only_offers_student_and_personal_accounts(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)
        role_choices = response.context["form"].fields["role"].choices
        self.assertEqual(
            list(role_choices),
            [
                ("STUDENT", "Student Detective"),
                ("PERSONAL", "Personal Detective"),
            ],
        )

    def test_registration_rejects_a_forged_managed_host_role(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "selfmadehost",
                "email": "selfmadehost@example.com",
                "role": "HOST",
                "password1": "StrongPassword!42",
                "password2": "StrongPassword!42",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="selfmadehost").exists())
        self.assertIn("role", response.context["form"].errors)

    @patch("games.views.generate_room_qr", return_value="data:image/png;base64,test")
    def test_personal_accounts_can_host_rooms_but_cannot_join_them(self, _mock_generate_qr):
        personal = User.objects.create_user(
            username="personal_test",
            email="personal@example.com",
            password="Password123!",
            role="PERSONAL",
        )
        client = Client()
        client.force_login(personal)

        portal = client.get(reverse("host_dashboard"))
        self.assertEqual(portal.status_code, 200)
        self.assertContains(portal, "Create a game room")
        self.assertNotContains(portal, "Case Workshop")
        self.assertNotContains(portal, "Join a Game")
        case_workshop = client.get(reverse("case_list"))
        self.assertRedirects(case_workshop, reverse("dashboard"), fetch_redirect_response=False)

        response = client.post(
            reverse("create_room"),
            {"case": self.case.id, "mode": "TEAM", "duration_minutes": 30},
        )
        self.assertEqual(response.status_code, 302)
        room = GameRoom.objects.get(host=personal)
        self.assertEqual(room.mode, "TEAM")
        self.assertEqual(client.get(reverse("lobby", args=[room.room_code])).status_code, 200)

        solo_start = client.get(reverse("start_solo_case", args=[self.case.slug]))
        self.assertRedirects(
            solo_start,
            reverse("solo_case_play", args=[self.case.slug]),
            fetch_redirect_response=False,
        )

        join_response = client.post(
            reverse("join_room_code", args=[room.room_code]),
            {"room_code": room.room_code, "nickname": "Personal Host"},
        )
        self.assertRedirects(join_response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertFalse(GameParticipant.objects.filter(user=personal, room=room).exists())

    def test_students_cannot_create_rooms_or_manage_cases(self):
        client = Client()
        client.force_login(self.student)
        create_response = client.get(reverse("create_room"))
        self.assertRedirects(create_response, reverse("dashboard"), fetch_redirect_response=False)
        case_response = client.get(reverse("case_list"))
        self.assertRedirects(case_response, reverse("dashboard"), fetch_redirect_response=False)

    @override_settings(PUBLIC_BASE_URL="http://192.168.1.25:8000")
    def test_room_join_url_uses_configured_reachable_origin(self):
        request = RequestFactory().get("/")
        self.assertEqual(
            build_room_join_url(request, "ABC123"),
            "http://192.168.1.25:8000/games/join/ABC123/",
        )


@override_settings(
    ALLOWED_HOSTS=["testserver"],
    CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}},
)
class GameWebSocketTests(TransactionTestCase):
    def setUp(self):
        call_command("seed_cases")
        self.case = CrimeCase.objects.get(slug="the-midnight-murder")
        self.host = User.objects.create_user(
            username="websocket_host",
            password="Password123!",
            role="PERSONAL",
        )
        self.student = User.objects.create_user(
            username="websocket_student",
            password="Password123!",
            role="STUDENT",
        )
        self.outsider = User.objects.create_user(
            username="websocket_outsider",
            password="Password123!",
            role="STUDENT",
        )
        self.room = GameRoom.objects.create(
            case=self.case,
            host=self.host,
            mode="TEAM",
            status="ACTIVE",
        )
        self.websocket_application = AllowedHostsOriginValidator(
            AuthMiddlewareStack(URLRouter(websocket_urlpatterns))
        )

    def communicator_for(self, user=None, origin="http://testserver"):
        headers = [(b"origin", origin.encode("ascii"))]
        if user is not None:
            client = Client()
            client.force_login(user)
            session_id = client.cookies[settings.SESSION_COOKIE_NAME].value
            headers.append(
                (b"cookie", f"{settings.SESSION_COOKIE_NAME}={session_id}".encode("ascii"))
            )
        return WebsocketCommunicator(
            self.websocket_application,
            f"/ws/game/{self.room.room_code}/",
            headers=headers,
        )

    async def test_host_can_connect_ping_and_receive_room_events(self):
        communicator = await sync_to_async(self.communicator_for)(self.host)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        try:
            await communicator.send_json_to({"type": "ping"})
            self.assertEqual(await communicator.receive_json_from(), {"type": "pong"})

            await sync_to_async(broadcast_room_event)(
                self.room.room_code,
                "game_started",
                {"status": "ACTIVE"},
            )
            self.assertEqual(
                await communicator.receive_json_from(),
                {"type": "game_started", "status": "ACTIVE"},
            )
        finally:
            await communicator.disconnect()

    async def test_joined_student_can_connect_but_unrelated_user_is_rejected(self):
        await sync_to_async(GameParticipant.objects.create)(
            user=self.student,
            room=self.room,
            nickname="Detective One",
        )
        member = await sync_to_async(self.communicator_for)(self.student)
        connected, _ = await member.connect()
        self.assertTrue(connected)
        await member.disconnect()

        outsider = await sync_to_async(self.communicator_for)(self.outsider)
        connected, close_code = await outsider.connect()
        self.assertFalse(connected)
        self.assertEqual(close_code, 4003)

    async def test_disallowed_origin_is_rejected(self):
        communicator = await sync_to_async(self.communicator_for)(
            self.host,
            origin="http://untrusted.example",
        )
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    def test_room_state_apis_require_room_membership(self):
        outsider = Client()
        outsider.force_login(self.outsider)
        for route_name in ("game_state_api", "lobby_state_api"):
            response = outsider.get(reverse(route_name, args=[self.room.room_code]))
            self.assertEqual(response.status_code, 403)

        host = Client()
        host.force_login(self.host)
        for route_name in ("game_state_api", "lobby_state_api"):
            response = host.get(reverse(route_name, args=[self.room.room_code]))
            self.assertEqual(response.status_code, 200)
