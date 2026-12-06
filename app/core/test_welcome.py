from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from events.models import Event


class WelcomeTests(TestCase):
    def test_guest_calendar_only_shows_public_sample_entries(self):
        Event.objects.create(name="Private schedule fixture", location="Hidden Room")
        response = self.client.get(reverse("landing"))

        self.assertContains(response, "Sample content")
        self.assertContains(response, "Study session")
        self.assertContains(response, f'href="{reverse("register")}"')
        self.assertNotContains(response, "Private schedule fixture")
        self.assertNotContains(response, "Hidden Room")
        event_list = reverse("event_list")
        self.assertRedirects(self.client.get(event_list), f'{reverse("login")}?next={event_list}')
        self.assertEqual(self.client.post(reverse("landing")).status_code, 405)

    def test_filter_and_month_controls_switch_sample_entries(self):
        landing = reverse("landing")
        filtered = self.client.get(landing, {"month": "2026-06", "category": "clubs"})
        self.assertContains(filtered, "Club meetup")
        self.assertEqual([event["title"] for event in filtered.context["agenda"]], ["Club meetup"])
        self.assertContains(filtered, "month=2026-07&amp;category=clubs")

        july = self.client.get(landing, {"month": "2026-07"})
        self.assertContains(july, "Pickup volleyball")
        self.assertEqual([event["title"] for event in july.context["agenda"]], ["Pickup volleyball"])

        invalid = self.client.get(landing, {"month": "9999-12", "category": "other"})
        self.assertContains(invalid, "Study session")

    def test_signed_in_actions_use_existing_account_and_event_routes(self):
        self.client.force_login(get_user_model().objects.create_user(username="student"))
        response = self.client.get(reverse("landing"))

        self.assertContains(response, "Browse campus events")
        self.assertContains(response, f'href="{reverse("profile")}"')
        self.assertContains(response, f'action="{reverse("logout")}" method="post"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertNotContains(response, "Create an account")
