from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import StudyGroup


class StudyGroupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.organizer = get_user_model().objects.create_user(username="organizer")
        cls.student = get_user_model().objects.create_user(username="student")

    def test_student_creates_group_and_automatically_joins(self):
        self.client.force_login(self.organizer)
        response = self.client.post(
            reverse("study_groups:create"), {"name": "Final review", "course": "CSCI 3340"},
            follow=True,
        )
        group = StudyGroup.objects.get()
        self.assertEqual(group.created_by, self.organizer)
        self.assertEqual(list(group.members.all()), [self.organizer])
        self.assertContains(response, "Final review")
        self.assertContains(response, "CSCI 3340")
        self.assertContains(response, "1 member")
        self.assertContains(response, "Leave group")

    def test_student_can_join_and_leave_without_affecting_other_members(self):
        group = StudyGroup.objects.create(name="Final review", course="CSCI 3340")
        group.members.add(self.organizer)
        self.client.force_login(self.student)
        join_url = reverse("study_groups:join", args=[group.pk])
        leave_url = reverse("study_groups:leave", args=[group.pk])

        self.assertEqual(self.client.get(join_url).status_code, 405)
        self.client.post(join_url)
        response = self.client.post(join_url, follow=True)
        self.assertContains(response, "2 members")
        self.assertEqual(group.members.count(), 2)
        self.assertEqual(self.client.get(leave_url).status_code, 405)
        self.client.post(leave_url)
        response = self.client.post(leave_url, follow=True)
        self.assertContains(response, "Join group")
        self.assertEqual(list(group.members.all()), [self.organizer])

    def test_guests_can_browse_but_writes_require_login(self):
        group = StudyGroup.objects.create(name="Final review", course="CSCI 3340")
        response = self.client.get(reverse("study_groups:list"))
        self.assertContains(response, "Final review")
        self.assertContains(response, "Log in to join or create a group")
        for name, args in [("create", []), ("join", [group.pk]), ("leave", [group.pk])]:
            with self.subTest(action=name):
                url = reverse(f"study_groups:{name}", args=args)
                self.assertRedirects(self.client.post(url), f"{reverse('login')}?next={url}")
        self.assertFalse(group.members.exists())

    def test_membership_changes_require_csrf(self):
        group = StudyGroup.objects.create(name="Final review", course="CSCI 3340")
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        response = client.post(reverse("study_groups:join", args=[group.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertFalse(group.members.exists())
