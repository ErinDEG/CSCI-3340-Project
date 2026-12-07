from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Claim, Report


class ReportTests(TestCase):
    def test_guests_are_sent_to_preview_for_browsing_and_posting(self):
        create_url = reverse("lost_found:create")
        self.assertRedirects(self.client.get(reverse("lost_found:list")), reverse("landing"))
        self.assertRedirects(self.client.post(create_url), reverse("landing"))
        self.assertFalse(Report.objects.exists())

    def test_valid_report_is_saved_under_signed_in_user_and_shown_on_list(self):
        author = get_user_model().objects.create_user(username="reporter")
        other = get_user_model().objects.create_user(username="other")
        self.client.force_login(author)
        response = self.client.post(
            reverse("lost_found:create"),
            {
                "item_name": "Water bottle",
                "kind": Report.Kind.LOST,
                "description": "Blue with a sticker",
                "location": "Library",
                "author": other.pk,
                "resolved": True,
            },
            follow=True,
        )
        report = Report.objects.get()
        self.assertRedirects(response, reverse("lost_found:matches", args=[report.pk]))
        listing = self.client.get(reverse("lost_found:list"))
        self.assertContains(listing, "Water bottle")
        self.assertContains(listing, "Library")
        self.assertEqual(report.author, author)
        self.assertFalse(report.resolved)

    def test_invalid_report_shows_errors_without_saving(self):
        self.client.force_login(get_user_model().objects.create_user(username="reporter"))
        response = self.client.post(
            reverse("lost_found:create"),
            {"item_name": "Water bottle", "kind": Report.Kind.FOUND, "description": "Blue"},
        )
        form = response.context["form"]
        self.assertIn("location", form.errors)
        self.assertEqual(form["item_name"].value(), "Water bottle")
        self.assertFalse(Report.objects.exists())

    def test_only_author_can_resolve_report(self):
        author = get_user_model().objects.create_user(username="reporter")
        other = get_user_model().objects.create_user(username="other")
        report = Report.objects.create(
            item_name="Water bottle", kind=Report.Kind.LOST, description="Blue",
            location="Library", author=author,
        )
        list_url = reverse("lost_found:list")
        resolve_url = reverse("lost_found:resolve", args=[report.pk])
        self.assertRedirects(
            self.client.post(resolve_url), reverse("landing")
        )
        self.client.force_login(other)
        self.assertNotContains(self.client.get(list_url), "Mark resolved")
        self.assertEqual(self.client.post(resolve_url).status_code, 404)

        client = Client(enforce_csrf_checks=True)
        client.force_login(author)
        self.assertEqual(client.get(resolve_url).status_code, 405)
        self.assertEqual(client.post(resolve_url).status_code, 403)
        response = client.get(list_url)
        self.assertContains(response, "Mark resolved")
        report.refresh_from_db()
        self.assertFalse(report.resolved)

        token = response.cookies["csrftoken"].value
        response = client.post(resolve_url, {"csrfmiddlewaretoken": token}, follow=True)
        self.assertRedirects(response, list_url + "?status=resolved")
        self.assertContains(response, "Water bottle")
        self.assertContains(response, "Resolved")
        self.assertNotContains(client.get(list_url), "Water bottle")
        self.assertNotContains(response, "Mark resolved")
        report.refresh_from_db()
        self.assertTrue(report.resolved)

    def test_only_author_can_confirm_and_delete_report(self):
        author = get_user_model().objects.create_user(username="reporter")
        other = get_user_model().objects.create_user(username="other")
        report = Report.objects.create(
            item_name="Water bottle", kind=Report.Kind.LOST, description="Blue",
            location="Library", author=author, resolved=True,
        )
        list_url = reverse("lost_found:list", query={"status": "resolved"})
        delete_url = reverse("lost_found:delete", args=[report.pk])
        self.assertRedirects(
            self.client.post(delete_url), reverse("landing")
        )
        self.client.force_login(other)
        self.assertNotContains(self.client.get(list_url), delete_url)
        self.assertEqual(self.client.get(delete_url).status_code, 404)
        self.assertEqual(self.client.post(delete_url).status_code, 404)

        client = Client(enforce_csrf_checks=True)
        client.force_login(author)
        self.assertContains(client.get(list_url), delete_url)
        confirmation = client.get(delete_url)
        self.assertTemplateUsed(confirmation, "lost_found/confirm_delete.html")
        self.assertContains(confirmation, "Water bottle")
        self.assertEqual(client.post(delete_url).status_code, 403)
        self.assertTrue(Report.objects.filter(pk=report.pk).exists())

        token = confirmation.cookies["csrftoken"].value
        response = client.post(delete_url, {"csrfmiddlewaretoken": token}, follow=True)
        self.assertRedirects(response, reverse("lost_found:list"))
        self.assertNotContains(response, "Water bottle")
        self.assertFalse(Report.objects.filter(pk=report.pk).exists())


class ReportWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.finder = users.create_user(username="finder")
        cls.claimant = users.create_user(username="claimant")
        cls.other = users.create_user(username="other")
        cls.found = Report.objects.create(
            author=cls.finder, kind=Report.Kind.FOUND, item_name="Graphing calculator",
            description="Black case", location="Library",
        )
        cls.lost = Report.objects.create(
            author=cls.claimant, kind=Report.Kind.LOST, item_name="Calculator",
            description="Missing after class", location="Student Union",
        )
        cls.closed = Report.objects.create(
            author=cls.other, kind=Report.Kind.FOUND, item_name="Calculator",
            description="Black case", location="Library", resolved=True,
        )

    def test_search_filters_combine_and_status_defaults_to_open(self):
        self.client.force_login(self.claimant)
        url = reverse("lost_found:list")
        response = self.client.get(url, {"q": "black", "kind": "found", "location": "library"})
        self.assertEqual(list(response.context["page_obj"]), [self.found])
        response = self.client.get(url, {"status": "resolved"})
        self.assertEqual(list(response.context["page_obj"]), [self.closed])
        response = self.client.get(url, {"status": "all", "q": "calculator"})
        self.assertCountEqual(response.context["page_obj"], [self.found, self.lost, self.closed])

    def test_matches_show_open_found_reports_by_name_or_location(self):
        nearby = Report.objects.create(
            author=self.finder, kind=Report.Kind.FOUND, item_name="Pencil",
            description="Yellow", location="Student Union",
        )
        url = reverse("lost_found:matches", args=[self.lost.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.claimant)
        self.assertEqual(list(self.client.get(url).context["matches"]), [self.found, nearby])

    def test_only_author_can_edit_add_or_clear_photo_and_reopen(self):
        edit = reverse("lost_found:edit", args=[self.closed.pk])
        reopen = reverse("lost_found:reopen", args=[self.closed.pk])
        self.client.force_login(self.claimant)
        self.assertEqual(self.client.get(edit).status_code, 404)
        self.assertEqual(self.client.post(reopen).status_code, 404)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reopen).status_code, 405)
        self.assertRedirects(self.client.post(reopen), reverse("lost_found:list"))

        image = BytesIO()
        Image.new("RGB", (16, 16)).save(image, "PNG")
        data = {"item_name": "Updated calculator", "description": "With case", "location": "Library"}
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            upload = SimpleUploadedFile("item.png", image.getvalue(), "image/png")
            self.assertRedirects(self.client.post(edit, {**data, "photo": upload}), reverse("lost_found:list"))
            self.closed.refresh_from_db()
            photo_name = self.closed.photo.name
            self.assertTrue(photo_name.endswith(".jpg"))
            self.assertContains(self.client.get(reverse("lost_found:list")), self.closed.photo.url)
            self.client.post(edit, {**data, "location": "Bookstore"})
            self.closed.refresh_from_db()
            self.assertEqual(self.closed.photo.name, photo_name)
            storage = self.closed.photo.storage
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(edit, {**data, "photo-clear": "on"})
            self.closed.refresh_from_db()
            self.assertFalse(self.closed.photo)
            self.assertFalse(storage.exists(photo_name))

    def test_only_claim_participants_can_read_or_reply(self):
        start = reverse("lost_found:start_claim", args=[self.found.pk])
        self.client.force_login(self.finder)
        self.assertEqual(self.client.post(start, {"body": "My own report"}).status_code, 404)
        self.client.force_login(self.claimant)
        closed = reverse("lost_found:start_claim", args=[self.closed.pk])
        self.assertEqual(self.client.post(closed, {"body": "Too late"}).status_code, 409)
        response = self.client.post(start, {"body": "Initials inside the case"})
        claim = Claim.objects.get()
        thread = reverse("lost_found:claim", args=[claim.pk])
        self.assertRedirects(response, thread)
        self.assertRedirects(self.client.post(start, {"body": "Duplicate"}), thread)
        self.assertEqual(claim.messages.count(), 1)
        self.assertNotContains(self.client.get(reverse("lost_found:list")), "Initials inside the case")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(thread).status_code, 404)
        self.assertEqual(self.client.post(thread, {"body": "Unauthorized"}).status_code, 404)
        self.assertNotContains(self.client.get(reverse("lost_found:claims")), self.found.item_name)
        self.client.force_login(self.finder)
        self.assertContains(self.client.get(thread), "Initials inside the case")
        self.assertRedirects(self.client.post(thread, {"body": "Meet at the library desk"}), thread)
        self.client.post(reverse("lost_found:resolve", args=[self.found.pk]))
        self.client.force_login(self.claimant)
        self.assertContains(self.client.get(thread), "Meet at the library desk")
        self.assertEqual(self.client.post(thread, {"body": "Closed"}).status_code, 409)
        self.assertEqual(claim.messages.count(), 2)
