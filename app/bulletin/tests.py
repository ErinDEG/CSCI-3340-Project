from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Announcement


class BulletinBoardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = get_user_model().objects.create_user(username="student")
        cls.other_student = get_user_model().objects.create_user(username="another_student")

    def test_guests_are_sent_to_preview_for_browsing_and_posting(self):
        Announcement.objects.create(
            title="Library hours", body="Open until eight.", author=self.student
        )
        board = self.client.get(reverse("bulletin:board"), follow=True)
        self.assertRedirects(board, reverse("landing"))
        self.assertNotContains(board, "Library hours")
        post_url = reverse("bulletin:post")
        self.assertRedirects(
            self.client.get(post_url), reverse("landing")
        )
        self.assertEqual(self.client.post(post_url, {"title": "Guest post"}).status_code, 302)
        self.assertEqual(Announcement.objects.count(), 1)

    def test_signed_in_student_can_post_and_content_is_escaped(self):
        self.client.force_login(self.student)
        board_url = reverse("bulletin:board")
        response = self.client.post(
            reverse("bulletin:post"),
            {
                "title": "Lab opening",
                "body": "<script>alert(1)</script>",
                "author": self.other_student.pk,
            },
        )
        self.assertRedirects(response, board_url)
        self.assertEqual(Announcement.objects.get().author, self.student)
        board = self.client.get(board_url)
        self.assertContains(board, "Lab opening")
        self.assertContains(board, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(board, "<script>alert(1)</script>")

    def test_only_the_author_can_edit_an_announcement(self):
        announcement = Announcement.objects.create(
            title="Original title", body="Original message", author=self.student
        )
        edit_url = reverse("bulletin:edit", args=[announcement.pk])
        post_data = {"title": "Updated title", "body": "Updated message"}
        self.client.force_login(self.other_student)
        self.assertEqual(self.client.post(edit_url, post_data).status_code, 404)
        announcement.refresh_from_db()
        self.assertEqual(announcement.title, "Original title")

        self.client.force_login(self.student)
        self.assertRedirects(self.client.post(edit_url, post_data), reverse("bulletin:board"))
        announcement.refresh_from_db()
        self.assertEqual(announcement.title, "Updated title")

    def test_invalid_posts_keep_entered_values(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("bulletin:post"), {"title": "Study room", "body": " " * 10}
        )
        self.assertFormError(response.context["form"], "body", "This field is required.")
        self.assertContains(response, 'value="Study room"')
        self.assertFalse(Announcement.objects.exists())

    def test_board_paginates_newest_first(self):
        self.client.force_login(self.student)
        for index in range(11):
            Announcement.objects.create(title=f"Notice {index:02}", body="Details", author=self.student)
        board_url = reverse("bulletin:board")
        first_page = self.client.get(board_url)
        self.assertContains(first_page, "Notice 10")
        self.assertNotContains(first_page, "Notice 00")
        self.assertContains(first_page, 'href="?page=2"')
        second_page = self.client.get(board_url, {"page": 2})
        self.assertContains(second_page, "Notice 00")
        self.assertNotContains(second_page, "Notice 10")

    def test_posting_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        response = client.post(reverse("bulletin:post"), {"title": "New post", "body": "Details"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Announcement.objects.exists())

    def test_search_and_category_filters_carry_over_to_next_page(self):
        self.client.force_login(self.student)
        for index in range(11):
            Announcement.objects.create(
                title=f"Notice {index:02}", body="Volunteer at the library.",
                category=Announcement.Category.OPPORTUNITIES,
            )
        Announcement.objects.create(title="Library hours", body="Open late.")
        Announcement.objects.create(
            title="Paid internship", body="Apply today.", category=Announcement.Category.OPPORTUNITIES
        )
        board_url = reverse("bulletin:board")
        filters = {"q": "library", "category": "opportunities"}
        response = self.client.get(board_url, filters)
        self.assertContains(response, "Notice 10")
        self.assertNotContains(response, "Library hours")
        self.assertNotContains(response, "Paid internship")
        self.assertContains(response, 'href="?q=library&amp;category=opportunities&amp;page=2"')
        self.assertContains(self.client.get(board_url, {**filters, "page": 2}), "Notice 00")
        self.assertContains(
            self.client.get(board_url, {"category": "general"}), "Library hours"
        )

    def test_post_and_edit_can_assign_a_category(self):
        self.client.force_login(self.student)
        post = {"title": "Campus cleanup", "body": "Meet in the quad."}
        self.assertEqual(
            self.client.post(reverse("bulletin:post"), {**post, "category": "fake"}).status_code, 200
        )
        self.assertFalse(Announcement.objects.exists())
        self.assertEqual(
            self.client.post(reverse("bulletin:post"), {**post, "category": "clubs"}).status_code, 302
        )
        announcement = Announcement.objects.get()
        self.assertEqual(announcement.category, Announcement.Category.CLUBS)
        edit_url = reverse("bulletin:edit", args=[announcement.pk])
        self.assertContains(self.client.get(edit_url), '<option value="clubs" selected>')
        self.client.post(edit_url, {**post, "category": "opportunities"})
        announcement.refresh_from_db()
        self.assertEqual(announcement.category, Announcement.Category.OPPORTUNITIES)

    def test_only_the_author_can_confirm_and_delete_an_announcement(self):
        announcement = Announcement.objects.create(
            title="Library hours", body="Open late.", author=self.student
        )
        url = reverse("bulletin:delete", args=[announcement.pk])
        board_url = reverse("bulletin:board")
        self.assertRedirects(self.client.get(url), reverse("landing"))
        self.client.force_login(self.other_student)
        self.assertNotContains(self.client.get(board_url), url)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)

        self.client.force_login(self.student)
        self.assertContains(self.client.get(board_url), url)
        confirmation = self.client.get(url)
        self.assertContains(confirmation, announcement.title)
        self.assertContains(confirmation, '<button class="pill pill--danger" type="submit">Delete announcement</button>', html=True)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        self.assertEqual(client.post(url).status_code, 403)
        self.assertTrue(Announcement.objects.filter(pk=announcement.pk).exists())

        self.assertRedirects(self.client.post(url), board_url)
        self.assertFalse(Announcement.objects.filter(pk=announcement.pk).exists())
