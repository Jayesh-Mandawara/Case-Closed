from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from cases.models import CrimeCase
from .models import SoloInvestigation


class SoloInvestigationFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_cases")
        cls.case = CrimeCase.objects.get(slug="the-midnight-murder")

    def test_guest_can_preview_but_must_register_to_start(self):
        client = Client()
        preview = client.get(reverse("case_preview", args=[self.case.slug]))

        self.assertEqual(preview.status_code, 200)
        self.assertContains(preview, self.case.victim_name)
        self.assertNotContains(preview, self.case.solution)
        self.assertContains(client.get(reverse("case_catalog")), "The Last Stop at Bellweather")

        start_url = reverse("start_solo_case", args=[self.case.slug])
        response = client.get(start_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertIn(start_url, response.url)

    def test_registration_resumes_requested_case_and_saves_verdict(self):
        start_url = reverse("start_solo_case", args=[self.case.slug])
        client = Client()
        registration = client.post(
            reverse("register"),
            {
                "username": "solo_detective",
                "email": "solo@example.com",
                "role": "STUDENT",
                "password1": "Strong-case-password-908!",
                "password2": "Strong-case-password-908!",
                "next": start_url,
            },
        )
        self.assertRedirects(registration, start_url, fetch_redirect_response=False)
        start = client.get(registration.url)
        self.assertRedirects(
            start,
            reverse("solo_case_play", args=[self.case.slug]),
            fetch_redirect_response=False,
        )
        self.assertEqual(SoloInvestigation.objects.count(), 1)

        culprit = self.case.suspects.get(is_culprit=True)
        result = client.post(
            reverse("solo_case_play", args=[self.case.slug]),
            {
                "suspect": culprit.pk,
                "weapon": self.case.correct_weapon,
                "motive": self.case.motive,
                "explanation": "The badge log and the financial ledger establish the motive.",
            },
        )
        self.assertRedirects(
            result,
            reverse("solo_case_result", args=[self.case.slug]),
            fetch_redirect_response=False,
        )

        attempt = SoloInvestigation.objects.get(user__username="solo_detective", case=self.case)
        self.assertTrue(attempt.is_solved)
        self.assertEqual(attempt.score, 250)
        detective = User.objects.get(username="solo_detective")
        self.assertEqual(detective.total_xp, 250)
        self.assertContains(client.get(reverse("dashboard")), self.case.title)
        self.assertContains(client.get(reverse("home")), self.case.title)
        self.assertContains(client.get(result.url), "disabled the hallway CCTV")
