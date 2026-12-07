from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from events.models import Event


class WelcomeTests(TestCase):
    def test_guest_welcome_shows_sample_previews_without_live_feature_links(self):
        Event.objects.create(name="Private schedule fixture", location="Hidden Room")
        response = self.client.get(reverse("landing"))

        self.assertContains(response, "Sample content")
        self.assertContains(response, "Study session")
        self.assertContains(response, f'href="{reverse("register")}"')
        self.assertNotContains(response, "Private schedule fixture")
        self.assertNotContains(response, "Hidden Room")
        self.assertContains(response, f'href="{reverse("login")}"')
        for name in ("event_list", "bulletin:board", "lost_found:list", "study_groups:list", "borrow_buddy:list"):
            with self.subTest(page=name):
                self.assertNotContains(response, f'href="{reverse(name)}"')
                self.assertRedirects(self.client.get(reverse(name)), reverse("landing"))
        self.assertContains(response, "Frequently asked questions")
        self.assertContains(response, "Join your campus community.")
        self.assertContains(response, "Create an account", count=2)
        for sample in ("My subscriptions", "Course notes swap", "Blue water bottle", "Algorithms practice"):
            with self.subTest(sample=sample):
                self.assertContains(response, sample)
        for description in (
            "Browse campus events by month and category.",
            "Catch up on campus announcements or post one of your own.",
            "Browse lost and found reports or share an item’s description and location.",
            "Browse groups by course and see how many students have joined.",
        ):
            with self.subTest(description=description):
                self.assertContains(response, description)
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
