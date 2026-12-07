from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from bulletin.models import Announcement
from events.models import Event, EventRSVP
from study_groups.models import StudyGroup


class AccountPrototypeTests(TestCase):
    def test_guest_can_register_save_a_profile_and_return_after_logging_out(self):
        home = reverse("home")
        profile = reverse("profile")
        login = reverse("login")
        welcome = reverse("landing")
        password = "Campus-Account-Demo-498!"

        self.assertRedirects(self.client.get(home), welcome)
        self.assertRedirects(self.client.get(profile), welcome)
        self.assertContains(self.client.get(welcome), "Create an account")

        registration = self.client.post(
            reverse("register"),
            {
                "username": "new_student",
                "password1": password,
                "password2": password,
            },
        )
        self.assertRedirects(registration, home)
        self.assertContains(self.client.get(home), "Welcome, new_student.")

        saved_profile = self.client.post(
            profile, {"first_name": "Taylor", "last_name": "Lee"}, follow=True
        )
        self.assertRedirects(saved_profile, profile)
        self.assertContains(saved_profile, "Your profile was saved.")
        self.assertContains(self.client.get(home), "Welcome, Taylor.")

        self.assertRedirects(self.client.post(reverse("logout")), welcome)
        self.assertRedirects(self.client.get(profile), welcome)

        sign_in = self.client.post(
            login,
            {"username": "new_student", "password": password, "next": profile},
            follow=True,
        )
        self.assertRedirects(sign_in, profile)
        self.assertContains(sign_in, 'value="Taylor"')
        self.assertContains(sign_in, 'value="Lee"')


@override_settings(TIME_ZONE="America/Chicago")
class HomepageDashboardTests(TestCase):
    now = datetime(2026, 12, 8, 1, tzinfo=timezone.utc)  # Monday evening on campus.

    @classmethod
    def setUpTestData(cls):
        cls.student = get_user_model().objects.create_user(username="student")
        cls.classmate = get_user_model().objects.create_user(username="classmate")

    def test_weekly_events_and_recent_announcements_are_limited_and_ordered(self):
        soon = [
            Event.objects.create(name=f"Event {n}", location="Library", starts_at=self.now + delay)
            for n, delay in (
                (1, timedelta(hours=1)),
                (2, timedelta(days=1)),
                (3, timedelta(days=4)),
                (4, timedelta(days=5)),
            )
        ]
        past = Event.objects.create(
            name="Ended event", location="Hall", starts_at=self.now - timedelta(hours=1)
        )
        end_of_week = Event.objects.create(
            name="Event outside this week", location="Hall",
            starts_at=datetime(2026, 12, 14, 6, tzinfo=timezone.utc),
        )
        announcements = [
            Announcement.objects.create(
                title=f"Campus announcement {n}", body="Meet in the quad.",
                category=Announcement.Category.OPPORTUNITIES,
            )
            for n in range(4)
        ]

        home = reverse("home")
        guest = self.client.get(home, follow=True)
        self.assertRedirects(guest, reverse("landing"))
        self.assertNotContains(guest, "This week on campus")
        self.assertNotContains(guest, "Campus announcement 3")

        self.client.force_login(self.student)
        with patch("core.views.timezone.now", return_value=self.now):
            response = self.client.get(home)
        self.assertEqual(list(response.context["weekly_events"]), soon[:3])
        self.assertEqual(list(response.context["announcements"]), list(reversed(announcements[1:])))
        self.assertContains(response, "This week on campus")
        self.assertContains(response, "Latest announcements")
        self.assertContains(response, "Library")
        self.assertContains(response, "RSVP for Event 1")
        self.assertContains(response, "Opportunities")
        self.assertContains(response, f'href="{reverse("bulletin:board")}">View bulletin board')
        self.assertNotContains(response, past.name)

        Event.objects.filter(pk__in=[event.pk for event in soon[:3]]).delete()
        with patch("core.views.timezone.now", return_value=self.now):
            response = self.client.get(home)
        self.assertEqual(list(response.context["weekly_events"]), soon[3:])
        self.assertNotContains(response, end_of_week.name)

    def test_rsvp_from_home_returns_to_home_and_updates_personal_plans(self):
        event = Event.objects.create(
            name="Campus tour", location="Quad", starts_at=self.now + timedelta(days=1)
        )
        past = Event.objects.create(
            name="Past fair", location="Hall", starts_at=self.now - timedelta(days=1)
        )
        ongoing = Event.objects.create(
            name="Ongoing workshop", location="Hall",
            starts_at=self.now - timedelta(hours=1), ends_at=self.now + timedelta(hours=1),
        )
        other_event = Event.objects.create(
            name="Classmate plans", location="Hall", starts_at=self.now + timedelta(days=8)
        )
        EventRSVP.objects.create(event=past, user=self.student)
        EventRSVP.objects.create(event=ongoing, user=self.student)
        EventRSVP.objects.create(event=other_event, user=self.classmate)
        group = StudyGroup.objects.create(name="Calculus review", course="MATH 2413")
        other_group = StudyGroup.objects.create(name="Physics lab", course="PHYS 1401")
        other_group.members.add(self.classmate)

        self.client.force_login(self.student)
        home = reverse("home")
        self.client.post(reverse("study_groups:join", args=[group.pk]))
        rsvp_url = reverse("update_event_rsvp", args=[event.pk])
        with patch("core.views.timezone.now", return_value=self.now):
            before = self.client.get(home)
            self.assertContains(before, f'<form method="post" action="{rsvp_url}">')
            self.assertContains(before, f'<input type="hidden" name="next" value="{home}">')

            joined = self.client.post(rsvp_url, {"action": "join", "next": home}, follow=True)
            self.assertRedirects(joined, home)
            self.assertEqual(list(joined.context["upcoming_rsvps"]), [ongoing, event])
            self.assertEqual(list(joined.context["joined_groups"]), [group])
            self.assertContains(joined, "Cancel RSVP for Campus tour")
            self.assertContains(joined, reverse("study_groups:room", args=[group.pk]))
            self.assertNotContains(joined, other_group.name)

            self.client.post(reverse("study_groups:leave", args=[group.pk]))
            left = self.client.post(rsvp_url, {"action": "leave", "next": home}, follow=True)
            self.assertEqual(list(left.context["upcoming_rsvps"]), [ongoing])
            self.assertContains(left, "You haven’t joined a study group yet.")
