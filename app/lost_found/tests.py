from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Report


class ReportTests(TestCase):
    def test_guests_can_browse_but_cannot_submit_reports(self):
        create_url = reverse("lost_found:create")
        self.assertContains(self.client.get(reverse("lost_found:list")), "There are no reports yet.")
        self.assertRedirects(self.client.post(create_url), f"{reverse('login')}?next={create_url}")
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
        self.assertRedirects(response, reverse("lost_found:list"))
        self.assertContains(response, "Water bottle")
        self.assertContains(response, "Library")
        report = Report.objects.get()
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
            self.client.post(resolve_url), f"{reverse('login')}?next={resolve_url}"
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
        self.assertRedirects(response, list_url)
        self.assertContains(response, "Resolved")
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
        list_url = reverse("lost_found:list")
        delete_url = reverse("lost_found:delete", args=[report.pk])
        self.assertRedirects(
            self.client.post(delete_url), f"{reverse('login')}?next={delete_url}"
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
        self.assertRedirects(response, list_url)
        self.assertNotContains(response, "Water bottle")
        self.assertFalse(Report.objects.filter(pk=report.pk).exists())
