from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import GroupMessage, StudyGroup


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


class GroupRoomTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.organizer = users.create_user(username="organizer")
        cls.student = users.create_user(username="student")
        cls.other_member = users.create_user(username="classmate")
        cls.outsider = users.create_user(username="outsider")
        cls.group = StudyGroup.objects.create(
            name="Final review", course="CSCI 3340", description="Meet in the library.",
            created_by=cls.organizer,
        )
        cls.group.members.add(cls.organizer, cls.student, cls.other_member)
        cls.room_url = reverse("study_groups:room", args=[cls.group.pk])

    def test_only_members_can_read_and_send_messages(self):
        payload = {"body": "<script>Private study notes</script>", "author": self.outsider.pk}
        self.assertRedirects(
            self.client.get(self.room_url), f"{reverse('login')}?next={self.room_url}"
        )
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.room_url).status_code, 403)
        self.assertEqual(self.client.post(self.room_url, payload).status_code, 403)
        self.assertFalse(GroupMessage.objects.exists())

        self.client.force_login(self.student)
        response = self.client.post(self.room_url, payload)
        self.assertRedirects(response, self.room_url)
        self.assertEqual(GroupMessage.objects.get().author, self.student)
        self.assertEqual(GroupMessage.objects.get().group, self.group)

        self.client.force_login(self.other_member)
        room = self.client.get(self.room_url)
        self.assertContains(room, "&lt;script&gt;Private study notes&lt;/script&gt;")
        self.assertNotContains(room, payload["body"])
        self.assertContains(room, "Members")

        self.client.post(reverse("study_groups:leave", args=[self.group.pk]))
        self.assertEqual(self.client.get(self.room_url).status_code, 403)
        self.client.logout()
        directory = self.client.get(reverse("study_groups:list"))
        self.assertContains(directory, "Meet in the library.")
        self.assertNotContains(directory, "Private study notes")

    def test_empty_or_oversized_messages_are_rejected_and_posting_requires_csrf(self):
        self.client.force_login(self.student)
        for body in ("   ", "x" * 2001):
            with self.subTest(length=len(body)):
                response = self.client.post(self.room_url, {"body": body})
                self.assertEqual(response.status_code, 200)
                self.assertIn("body", response.context["form"].errors)

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        self.assertEqual(client.post(self.room_url, {"body": "Hello"}).status_code, 403)
        self.assertFalse(GroupMessage.objects.exists())

    def test_only_the_organizer_can_edit_group_details(self):
        edit_url = reverse("study_groups:edit", args=[self.group.pk])
        data = {
            "name": "Exam prep", "course": "CSCI 3340", "description": "Bring lecture notes.",
            "created_by": self.student.pk,
        }
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(self.room_url), "Edit group details")
        self.assertEqual(self.client.post(edit_url, data).status_code, 404)

        self.client.force_login(self.organizer)
        self.assertRedirects(self.client.post(edit_url, data), self.room_url)
        self.group.refresh_from_db()
        self.assertEqual(self.group.created_by, self.organizer)
        room = self.client.get(self.room_url)
        self.assertContains(room, "Exam prep")
        self.assertContains(room, "Bring lecture notes.")

    def test_organizer_can_remove_members_and_allow_them_to_join_again(self):
        remove_url = reverse("study_groups:remove_member", args=[self.group.pk, self.student.pk])
        allow_url = reverse("study_groups:allow_member", args=[self.group.pk, self.student.pk])
        join_url = reverse("study_groups:join", args=[self.group.pk])

        self.client.force_login(self.other_member)
        self.assertEqual(self.client.post(remove_url).status_code, 404)
        self.assertEqual(self.client.post(allow_url).status_code, 404)
        self.client.force_login(self.organizer)
        self.assertEqual(self.client.get(remove_url).status_code, 405)
        self.assertRedirects(self.client.post(remove_url), self.room_url)
        self.assertContains(self.client.get(self.room_url), "Removed members")
        self.assertFalse(self.group.members.filter(pk=self.student.pk).exists())

        self.client.force_login(self.student)
        self.assertEqual(self.client.post(join_url).status_code, 403)
        self.assertEqual(self.client.get(self.room_url).status_code, 403)
        self.assertEqual(self.client.post(self.room_url, {"body": "Blocked"}).status_code, 403)

        self.client.force_login(self.organizer)
        self.assertRedirects(self.client.post(allow_url), self.room_url)
        self.client.force_login(self.student)
        self.assertRedirects(self.client.post(join_url), reverse("study_groups:list"))
        self.assertContains(self.client.get(self.room_url), "Send message")

    def test_message_deletion_is_scoped_to_the_group_author_and_organizer(self):
        student_post = GroupMessage.objects.create(
            group=self.group, author=self.student, body="First message"
        )
        other_post = GroupMessage.objects.create(
            group=self.group, author=self.other_member, body="Second message"
        )
        unrelated_group = StudyGroup.objects.create(
            name="Other group", course="MATH", created_by=self.outsider
        )
        unrelated_post = GroupMessage.objects.create(
            group=unrelated_group, author=self.outsider, body="Other room"
        )
        student_url = reverse("study_groups:delete_message", args=[self.group.pk, student_post.pk])
        other_url = reverse("study_groups:delete_message", args=[self.group.pk, other_post.pk])
        unrelated_url = reverse(
            "study_groups:delete_message", args=[self.group.pk, unrelated_post.pk]
        )
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(other_url).status_code, 404)
        self.assertContains(self.client.get(student_url), "Permanently delete")
        self.assertTrue(GroupMessage.objects.filter(pk=student_post.pk).exists())
        self.assertRedirects(self.client.post(student_url), self.room_url)

        self.client.force_login(self.organizer)
        self.assertEqual(self.client.post(unrelated_url).status_code, 404)
        self.assertRedirects(self.client.post(other_url), self.room_url)
        self.assertEqual(list(GroupMessage.objects.all()), [unrelated_post])

    def test_organizer_can_moderate_after_leaving_but_must_rejoin_to_post(self):
        self.client.force_login(self.organizer)
        self.client.post(reverse("study_groups:leave", args=[self.group.pk]))
        response = self.client.get(self.room_url)
        self.assertContains(response, "Edit group details")
        self.assertNotContains(response, "Send message")
        self.assertEqual(self.client.post(self.room_url, {"body": "Hello"}).status_code, 403)
