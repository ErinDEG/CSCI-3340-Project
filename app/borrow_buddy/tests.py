from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Inquiry, Listing


class EasyBorrowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user(username="lender")
        cls.student = get_user_model().objects.create_user(username="student")
        cls.listing = Listing.objects.create(
            owner=cls.owner, item_name="Graphing calculator", description="With case",
            meeting_location="Library entrance",
        )

    def test_guests_are_sent_to_preview_for_browsing_and_management(self):
        for name in ("list", "create", "mine"):
            with self.subTest(page=name):
                url = reverse(f"borrow_buddy:{name}")
                self.assertRedirects(self.client.get(url), reverse("landing"))

    def test_easyborrow_is_the_main_link_and_the_old_url_still_works(self):
        self.assertEqual(reverse("borrow_buddy:list"), "/easy-borrow/")
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse("home")), 'href="/easy-borrow/"')
        legacy = reverse("borrow_buddy_legacy:detail", args=[self.listing.pk])
        response = self.client.get(legacy)
        self.assertContains(response, "EasyBorrow")
        self.assertContains(response, self.listing.item_name)
        self.assertContains(response, "Free")
        self.assertContains(response, "lender")

    def test_creation_assigns_owner_and_displays_asking_price(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("borrow_buddy:create"),
            {
                "item_name": "Physics textbook", "description": "Second edition",
                "meeting_location": "Student Union", "pricing": "fixed", "price": "5.00",
                "owner": self.owner.pk, "is_available": False,
            },
        )
        self.assertRedirects(response, reverse("borrow_buddy:mine"))
        listing = Listing.objects.get(item_name="Physics textbook")
        self.assertEqual(listing.owner, self.student)
        self.assertTrue(listing.is_available)
        response = self.client.get(reverse("borrow_buddy:list"))
        self.assertContains(response, "Physics textbook")
        self.assertContains(response, "$5.00")

    def test_negative_price_is_rejected(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("borrow_buddy:create"),
            {
                "item_name": "Chemistry textbook", "description": "Third edition",
                "meeting_location": "Student Union", "pricing": "fixed", "price": "-1.00",
            },
        )
        self.assertIn("price", response.context["form"].errors)
        self.assertFalse(Listing.objects.filter(item_name="Chemistry textbook").exists())

    def test_owner_can_hide_a_borrowed_listing_and_make_it_available_again(self):
        browse_url = reverse("borrow_buddy:list")
        mine_url = reverse("borrow_buddy:mine")
        borrowed_url = reverse("borrow_buddy:borrowed", args=[self.listing.pk])
        available_url = reverse("borrow_buddy:available", args=[self.listing.pk])
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(mine_url), self.listing.item_name)
        self.assertEqual(self.client.post(borrowed_url).status_code, 404)
        self.assertEqual(self.client.post(available_url).status_code, 404)
        self.assertContains(self.client.get(browse_url), self.listing.item_name)

        owner_client = Client(enforce_csrf_checks=True)
        owner_client.force_login(self.owner)
        self.assertEqual(owner_client.get(borrowed_url).status_code, 405)
        self.assertEqual(owner_client.post(borrowed_url).status_code, 403)
        token = owner_client.get(mine_url).cookies["csrftoken"].value
        self.assertRedirects(owner_client.post(borrowed_url, {"csrfmiddlewaretoken": token}), mine_url)
        self.assertNotContains(self.client.get(browse_url), self.listing.item_name)
        self.assertContains(owner_client.get(mine_url), "Mark available")
        self.assertRedirects(owner_client.post(available_url, {"csrfmiddlewaretoken": token}), mine_url)
        self.assertContains(self.client.get(browse_url), self.listing.item_name)

    def test_paid_period_requires_unit_and_shows_rate(self):
        self.client.force_login(self.student)
        url = reverse("borrow_buddy:create")
        fields = {
            "item_name": "Camera", "description": "With charger", "meeting_location": "Student Union",
            "pricing": "periodic", "price": "10.00",
        }
        response = self.client.post(url, fields)
        self.assertIn("period", response.context["form"].errors)
        self.client.post(url, {**fields, "period": "week"})
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "$10.00 per week")
        form_page = self.client.get(url)
        self.assertContains(form_page, 'value="semester"')
        self.client.post(url, {**fields, "item_name": "Calculus textbook", "period": "semester"})
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "$10.00 per semester")
        self.client.post(url, {**fields, "item_name": "Tripod", "pricing": "free", "price": ""})
        self.assertEqual(Listing.objects.get(item_name="Tripod").price, 0)

    def test_owner_can_change_status_from_browse_and_detail(self):
        browse = reverse("borrow_buddy:list")
        detail = reverse("borrow_buddy:detail", args=[self.listing.pk])
        borrowed = reverse("borrow_buddy:borrowed", args=[self.listing.pk])
        available = reverse("borrow_buddy:available", args=[self.listing.pk])
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(browse), "Mark borrowed")
        self.assertRedirects(self.client.post(borrowed, {"return_to": "detail"}), detail)
        self.assertContains(self.client.get(detail), "Mark available")
        other_client = Client()
        other_client.force_login(self.student)
        self.assertEqual(other_client.get(detail).status_code, 404)
        self.assertRedirects(self.client.post(available, {"return_to": "detail"}), detail)
        self.assertContains(other_client.get(browse), self.listing.item_name)

    def test_only_owner_can_confirm_delete(self):
        pk = self.listing.pk
        url = reverse("borrow_buddy:delete", args=[pk])
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(url).status_code, 404)
        owner_client = Client(enforce_csrf_checks=True)
        owner_client.force_login(self.owner)
        confirmation = owner_client.get(url)
        self.assertContains(confirmation, self.listing.item_name)
        self.assertEqual(owner_client.post(url).status_code, 403)
        self.assertTrue(Listing.objects.filter(pk=pk).exists())
        token = confirmation.cookies["csrftoken"].value
        self.assertRedirects(
            owner_client.post(url, {"csrfmiddlewaretoken": token}), reverse("borrow_buddy:mine")
        )
        self.assertFalse(Listing.objects.filter(pk=pk).exists())

    def test_inquiry_and_reply_are_private_to_the_participants(self):
        inbox = reverse("borrow_buddy:inquiries")
        inquire = reverse("borrow_buddy:inquire", args=[self.listing.pk])
        self.assertRedirects(self.client.get(inquire), reverse("landing"))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(inquire, {"message": "My own item"}).status_code, 404)
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "Inquire about item")
        response = self.client.post(inquire, {"message": "Could we meet on Tuesday?"})
        self.assertRedirects(response, inbox)
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.sender, self.student)
        reply = reverse("borrow_buddy:reply", args=[inquiry.pk])
        self.assertEqual(self.client.post(reply, {"reply": "Pretend answer"}).status_code, 404)
        self.client.force_login(get_user_model().objects.create_user(username="outsider"))
        self.assertNotContains(self.client.get(inbox), inquiry.message)
        self.assertEqual(self.client.get(reply).status_code, 404)

        self.client.force_login(self.owner)
        self.assertContains(self.client.get(inbox), inquiry.message)
        self.assertRedirects(self.client.post(reply, {"reply": "Tuesday at noon works."}), inbox)
        self.assertEqual(self.client.post(reply, {"reply": "Overwrite"}).status_code, 404)
        self.client.force_login(self.student)
        self.assertContains(self.client.get(inbox), "Tuesday at noon works.")

    def test_borrowed_listing_does_not_accept_new_inquiries(self):
        Listing.objects.filter(pk=self.listing.pk).update(is_available=False)
        self.client.force_login(self.student)
        url = reverse("borrow_buddy:inquire", args=[self.listing.pk])
        self.assertEqual(self.client.post(url, {"message": "Is this available?"}).status_code, 404)
        self.assertFalse(Inquiry.objects.exists())
