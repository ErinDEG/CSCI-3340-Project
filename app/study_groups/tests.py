from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import GroupMessage, StudyGroup


@override_settings(TIME_ZONE="America/Chicago")
class StudyGroupTests(TestCase):
    schedule = {
        "location": "Library room 204",
        "starts_at": "2026-12-08T14:00",
        "ends_at": "2026-12-08T15:30",
    }

    @classmethod
    def setUpTestData(cls):
        cls.organizer = get_user_model().objects.create_user(username="organizer")
        cls.student = get_user_model().objects.create_user(username="student")

    def test_student_creates_group_and_automatically_joins(self):
        self.client.force_login(self.organizer)
        response = self.client.post(
            reverse("study_groups:create"), {"name": "Final review", "course": "CSCI 3340", **self.schedule},
            follow=True,
        )
        group = StudyGroup.objects.get()
        self.assertEqual(group.created_by, self.organizer)
        self.assertEqual(group.description, "")
        self.assertEqual(list(group.members.all()), [self.organizer])
        self.assertContains(response, "Final review")
        self.assertContains(response, "CSCI 3340")
        self.assertContains(response, "1 member")
        self.assertContains(response, "Leave group")
        self.assertContains(response, self.schedule["location"])
        self.assertContains(response, "2:00 PM")
        self.assertContains(response, "3:30 PM")
        self.assertContains(response, "1 hr 30 min")
        self.assertEqual(group.starts_at, datetime(2026, 12, 8, 20, tzinfo=timezone.utc))

    def test_search_combines_with_my_groups_without_changing_member_counts(self):
        review = StudyGroup.objects.create(name="Final review", course="CSCI 3340")
        lab = StudyGroup.objects.create(name="Lab practice", course="CSCI 3340")
        calculus = StudyGroup.objects.create(name="Calculus review", course="MATH 2413")
        review.members.add(self.organizer, self.student)
        lab.members.add(self.organizer)
        calculus.members.add(self.student)
        self.client.force_login(self.student)
        url = reverse("study_groups:list")

        for filters, expected in (
            ({"q": " csci 3340 "}, [review, lab]),
            ({"q": "REVIEW"}, [review, calculus]),
            ({"scope": "mine"}, [review, calculus]),
            ({"q": "csci", "scope": "mine"}, [review]),
        ):
            with self.subTest(filters=filters):
                response = self.client.get(url, filters)
                self.assertEqual(list(response.context["groups"]), expected)
                self.assertContains(response, "2 members")
        response = self.client.get(url, {"q": "calculus", "scope": "mine"})
        self.assertContains(response, "Calculus review")
        self.assertNotContains(response, "Final review")
        self.assertContains(self.client.get(url, {"q": "chemistry"}), "No groups match these filters.")

    def test_optional_description_is_saved_and_displayed(self):
        self.client.force_login(self.organizer)
        response = self.client.post(
            reverse("study_groups:create"), {
                "name": "Final review", "course": "CSCI 3340",
                "description": "Bring notes on chapters 3 & 4.", **self.schedule,
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("study_groups:list"))
        self.assertEqual(StudyGroup.objects.get().description, "Bring notes on chapters 3 & 4.")
        self.assertContains(response, "Bring notes on chapters 3 &amp; 4.")

    def test_create_requires_location_and_end_after_start(self):
        self.client.force_login(self.organizer)
        url = reverse("study_groups:create")
        group_fields = {"name": "Final review", "course": "CSCI 3340"}
        response = self.client.post(url, group_fields)
        for field in self.schedule:
            self.assertIn(field, response.context["form"].errors)
        response = self.client.post(url, {**group_fields, **self.schedule, "ends_at": self.schedule["starts_at"]})
        self.assertFormError(
            response.context["form"], "ends_at", "The end time must be after the start time."
        )
        self.assertFalse(StudyGroup.objects.exists())

    def test_only_creator_can_schedule_an_existing_group(self):
        group = StudyGroup.objects.create(
            name="Final review", course="CSCI 3340", created_by=self.organizer,
        )
        group.members.add(self.student)
        url = reverse("study_groups:schedule", args=[group.pk])
        list_url = reverse("study_groups:list")
        self.client.force_login(self.student)
        self.assertContains(self.client.get(list_url), "Meetup schedule pending")
        self.assertEqual(self.client.post(url, self.schedule).status_code, 404)
        self.client.force_login(self.organizer)
        self.assertContains(self.client.get(list_url), "Set meetup")
        response = self.client.post(url, {
            **self.schedule, "starts_at": "2027-03-13T23:45", "ends_at": "2027-03-14T03:15",
        }, follow=True)
        self.assertRedirects(response, list_url)
        self.assertContains(response, "Mar 14, 2027")
        self.assertContains(response, "2 hr 30 min")
        self.assertContains(response, "Edit meetup")
        self.assertContains(self.client.get(url), 'value="2027-03-13T23:45"')
        self.assertEqual(list(group.members.all()), [self.student])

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

    def test_guests_are_sent_to_preview_for_browsing_and_writes(self):
        group = StudyGroup.objects.create(name="Final review", course="CSCI 3340")
        response = self.client.get(reverse("study_groups:list"), follow=True)
        self.assertRedirects(response, reverse("landing"))
        self.assertNotContains(response, "Final review")
        for name, args in [("create", []), ("join", [group.pk]), ("leave", [group.pk])]:
            with self.subTest(action=name):
                url = reverse(f"study_groups:{name}", args=args)
                self.assertRedirects(self.client.post(url), reverse("landing"))
        self.assertFalse(group.members.exists())

    def test_members_can_see_usernames_and_lose_access_after_leaving(self):
        group = StudyGroup.objects.create(name="Final review", course="CSCI 3340", created_by=self.organizer)
        group.members.add(self.organizer)
        self.organizer.email = "private-organizer@example.com"
        self.organizer.save(update_fields=["email"])
        members_url = reverse("study_groups:members", args=[group.pk])
        list_url = reverse("study_groups:list")
        self.assertRedirects(self.client.get(members_url), reverse("landing"))
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(list_url), members_url)
        self.assertEqual(self.client.get(members_url).status_code, 404)

        self.client.post(reverse("study_groups:join", args=[group.pk]))
        self.assertContains(self.client.get(list_url), members_url)
        roster = self.client.get(members_url)
        self.assertContains(roster, "<li>organizer · <strong>Organizer</strong></li>", html=True)
        self.assertContains(roster, "<li>student</li>", html=True)
        self.assertContains(roster, "2 members")
        self.assertNotContains(roster, self.organizer.email)

        self.client.post(reverse("study_groups:leave", args=[group.pk]))
        self.assertEqual(self.client.get(members_url).status_code, 404)

    def test_membership_changes_require_csrf(self):
        group = StudyGroup.objects.create(name="Final review", course="CSCI 3340")
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        response = client.post(reverse("study_groups:join", args=[group.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertFalse(group.members.exists())

    def test_only_creator_can_confirm_and_delete_group(self):
        group = StudyGroup.objects.create(
            name="Final review", course="CSCI 3340", created_by=self.organizer,
        )
        group.members.add(self.student)
        other_group = StudyGroup.objects.create(
            name="Other review", course="CSCI 3340", created_by=self.student,
        )
        other_group.members.add(self.student)
        list_url = reverse("study_groups:list")
        delete_url = reverse("study_groups:delete", args=[group.pk])
        self.assertRedirects(self.client.post(delete_url), reverse("landing"))
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(list_url), f'data-delete-dialog="delete-group-{group.pk}"')
        self.assertEqual(self.client.get(delete_url).status_code, 404)
        self.assertEqual(self.client.post(delete_url).status_code, 404)

        owner_client = Client(enforce_csrf_checks=True)
        owner_client.force_login(self.organizer)
        page = owner_client.get(list_url)
        self.assertContains(page, f'data-delete-dialog="delete-group-{group.pk}"')
        self.assertContains(page, 'method="dialog"')
        self.assertContains(owner_client.get(delete_url), group.name)
        self.assertEqual(owner_client.post(delete_url).status_code, 403)
        self.assertTrue(StudyGroup.objects.filter(pk=group.pk).exists())

        token = page.cookies["csrftoken"].value
        response = owner_client.post(delete_url, {"csrfmiddlewaretoken": token}, follow=True)
        self.assertRedirects(response, list_url)
        self.assertNotContains(response, group.name)
        self.assertEqual(list(self.student.study_groups.all()), [other_group])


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
            self.client.get(self.room_url), reverse("landing")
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
