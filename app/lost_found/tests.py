from django.contrib.auth import get_user_model
from django.test import TestCase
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
