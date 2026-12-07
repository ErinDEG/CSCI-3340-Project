from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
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
                "category": Listing.Category.TEXTBOOKS,
                "meeting_location": "Student Union", "listing_type": "rent", "pricing": "fixed",
                "price": "5.00",
                "owner": self.owner.pk, "is_available": False,
            },
        )
        self.assertRedirects(response, reverse("borrow_buddy:mine"))
        listing = Listing.objects.get(item_name="Physics textbook")
        self.assertEqual(listing.owner, self.student)
        self.assertTrue(listing.is_available)
        self.assertEqual(listing.category, Listing.Category.TEXTBOOKS)
        response = self.client.get(reverse("borrow_buddy:list"))
        self.assertContains(response, "Physics textbook")
        self.assertContains(response, "$5.00")
        self.assertContains(response, "Textbooks")
        detail = self.client.get(reverse("borrow_buddy:detail", args=[listing.pk]))
        self.assertContains(detail, "Textbooks")

    def test_listing_form_shows_all_categories_and_rejects_unknown_category(self):
        self.client.force_login(self.student)
        url = reverse("borrow_buddy:create")
        form = self.client.get(url).context["form"]
        self.assertEqual(list(form.fields["category"].choices), Listing.Category.choices)
        self.assertEqual(self.listing.category, Listing.Category.OTHER)
        response = self.client.post(url, {
            "item_name": "Projector", "description": "With remote", "meeting_location": "Library",
            "listing_type": Listing.Type.BORROW, "category": "unknown",
        })
        self.assertIn("category", response.context["form"].errors)
        self.assertFalse(Listing.objects.filter(item_name="Projector").exists())

    def test_photo_upload_appears_on_listing_and_detail(self):
        self.client.force_login(self.student)
        buffer = BytesIO()
        Image.new("RGB", (32, 32)).save(buffer, "PNG")
        data = {
            "item_name": "Camera", "description": "Includes case", "meeting_location": "Library",
            "listing_type": "borrow", "category": Listing.Category.ELECTRONICS,
        }
        url = reverse("borrow_buddy:create")
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            data["photo"] = SimpleUploadedFile("invalid.png", b"not a photo")
            self.assertIn("photo", self.client.post(url, data).context["form"].errors)
            data["photo"] = SimpleUploadedFile("camera.png", buffer.getvalue(), "image/png")
            self.assertRedirects(self.client.post(url, data), reverse("borrow_buddy:mine"))
            listing = Listing.objects.get(item_name="Camera")
            with listing.photo.open() as saved, Image.open(saved) as image:
                self.assertEqual(image.format, "JPEG")
            for page in (reverse("borrow_buddy:list"), reverse("borrow_buddy:detail", args=[listing.pk])):
                self.assertContains(self.client.get(page), listing.photo.url)

    def test_negative_price_is_rejected(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("borrow_buddy:create"),
            {
                "item_name": "Chemistry textbook", "description": "Third edition",
                "category": Listing.Category.TEXTBOOKS,
                "meeting_location": "Student Union", "listing_type": "rent", "pricing": "fixed",
                "price": "-1.00",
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
            "category": Listing.Category.ELECTRONICS,
            "listing_type": "rent", "pricing": "periodic", "price": "10.00",
        }
        response = self.client.post(url, fields)
        self.assertIn("period", response.context["form"].errors)
        self.client.post(url, {**fields, "period": "week"})
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "$10.00 per week")
        form_page = self.client.get(url)
        self.assertContains(form_page, 'value="semester"')
        self.client.post(url, {**fields, "item_name": "Calculus textbook", "period": "semester"})
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "$10.00 per semester")
        self.client.post(url, {
            **fields, "item_name": "Tripod", "listing_type": "borrow", "pricing": "", "price": "",
        })
        self.assertEqual(Listing.objects.get(item_name="Tripod").price, 0)

    def test_rental_duration_is_optional_but_requires_both_amount_and_unit(self):
        self.client.force_login(self.student)
        create_url = reverse("borrow_buddy:create")
        details = {
            "item_name": "Projector", "description": "With remote", "meeting_location": "Library",
            "category": "electronics", "listing_type": "rent", "pricing": "periodic",
            "price": "6.00", "period": "day",
        }
        missing_unit = self.client.post(create_url, {**details, "duration": "2"})
        self.assertIn("duration_unit", missing_unit.context["form"].errors)
        missing_amount = self.client.post(create_url, {**details, "duration_unit": "week"})
        self.assertIn("duration", missing_amount.context["form"].errors)
        self.assertFalse(Listing.objects.filter(item_name="Projector").exists())
        self.client.post(create_url, {**details, "duration": "2", "duration_unit": "week"})
        listing = Listing.objects.get(item_name="Projector")
        self.assertEqual(listing.duration, 2)
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "2 weeks")

        self.client.post(create_url, {**details, "item_name": "Camera"})
        self.assertIsNone(Listing.objects.get(item_name="Camera").duration)

    def test_borrowing_can_include_an_optional_duration(self):
        self.client.force_login(self.student)
        create_url = reverse("borrow_buddy:create")
        details = {
            "item_name": "Tripod", "description": "With case", "meeting_location": "Library",
            "category": "electronics", "listing_type": "borrow",
        }
        response = self.client.post(create_url, {**details, "duration": "2"})
        self.assertIn("duration_unit", response.context["form"].errors)
        self.assertRedirects(
            self.client.post(create_url, {**details, "duration": "2", "duration_unit": "week"}),
            reverse("borrow_buddy:mine"),
        )
        listing = Listing.objects.get(item_name="Tripod")
        self.assertEqual(listing.price, 0)
        self.assertEqual((listing.duration, listing.duration_unit), (2, Listing.Period.WEEK))
        self.assertContains(self.client.get(reverse("borrow_buddy:detail", args=[listing.pk])), "2 weeks")

    def test_sale_has_fixed_price_and_owner_can_mark_it_sold(self):
        self.client.force_login(self.owner)
        create_url = reverse("borrow_buddy:create")
        details = {
            "item_name": "Desk lamp", "description": "Like new", "meeting_location": "Library",
            "category": "dorm_household", "listing_type": "sell", "price": "12.00",
        }
        invalid = self.client.post(create_url, {**details, "price": "0"})
        self.assertIn("price", invalid.context["form"].errors)
        invalid = self.client.post(create_url, {**details, "duration": "1", "duration_unit": "week"})
        self.assertIn("duration", invalid.context["form"].errors)
        self.assertRedirects(self.client.post(create_url, details), reverse("borrow_buddy:mine"))
        sale = Listing.objects.get(item_name="Desk lamp")
        self.assertEqual(sale.pricing, Listing.Pricing.FIXED)
        browse_url = reverse("borrow_buddy:list")
        marketplace = self.client.get(browse_url, {"type": "sell"})
        self.assertContains(marketplace, "Marketplace")
        self.assertContains(marketplace, "Mark sold")
        self.assertContains(marketplace, "$12.00")
        self.assertNotContains(marketplace, self.listing.item_name)
        sold_url = reverse("borrow_buddy:borrowed", args=[sale.pk])
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(sold_url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.post(sold_url), reverse("borrow_buddy:mine"))
        self.assertNotContains(self.client.get(browse_url, {"type": "sell"}), sale.item_name)

    def test_filtering_and_sorting_use_only_available_listings(self):
        for item_name, listing_type, price, available in [
            ("zebra costume", Listing.Type.SELL, 25, True),
            ("Microphone", Listing.Type.RENT, 8, True),
            ("apple lamp", Listing.Type.SELL, 12, True),
            ("Hidden sale", Listing.Type.SELL, 2, False),
        ]:
            Listing.objects.create(
                owner=self.owner, item_name=item_name, listing_type=listing_type,
                pricing=Listing.Pricing.FIXED, price=price, is_available=available,
            )
        self.client.force_login(self.student)
        browse_url = reverse("borrow_buddy:list")
        for params, expected in [
            ({"type": "sell", "sort": "price_asc"}, ["apple lamp", "zebra costume"]),
            ({"type": "sell", "sort": "price_desc"}, ["zebra costume", "apple lamp"]),
            ({"type": "sell", "sort": "name"}, ["apple lamp", "zebra costume"]),
            ({"type": "rent"}, ["Microphone"]),
            ({"type": "borrow"}, [self.listing.item_name]),
            ({"sort": "oldest"}, [self.listing.item_name, "zebra costume", "Microphone", "apple lamp"]),
            ({"sort": "newest"}, ["apple lamp", "Microphone", "zebra costume", self.listing.item_name]),
        ]:
            with self.subTest(params=params):
                page = self.client.get(browse_url, params).context["page_obj"]
                self.assertEqual([listing.item_name for listing in page], expected)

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
        detail = reverse("borrow_buddy:detail", args=[pk])
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(detail), "data-delete-dialog")
        self.assertEqual(self.client.post(url).status_code, 404)
        owner_client = Client(enforce_csrf_checks=True)
        owner_client.force_login(self.owner)
        for page in (reverse("borrow_buddy:list"), reverse("borrow_buddy:mine"), detail):
            with self.subTest(page=page):
                listing_page = owner_client.get(page)
                self.assertContains(listing_page, f'data-delete-dialog="delete-listing-{pk}"')
                self.assertContains(listing_page, '<dialog class="listing-delete-dialog"')
                self.assertContains(listing_page, 'method="dialog"')
                self.assertContains(listing_page, f'method="post" action="{url}"')
        confirmation = owner_client.get(url)
        self.assertContains(confirmation, self.listing.item_name)
        self.assertEqual(owner_client.post(url).status_code, 403)
        self.assertTrue(Listing.objects.filter(pk=pk).exists())
        token = owner_client.cookies["csrftoken"].value
        self.assertRedirects(
            owner_client.post(url, {"csrfmiddlewaretoken": token}), reverse("borrow_buddy:mine")
        )
        self.assertFalse(Listing.objects.filter(pk=pk).exists())

    def test_conversation_only_allows_the_two_participants(self):
        inbox = reverse("borrow_buddy:inquiries")
        inquire = reverse("borrow_buddy:inquire", args=[self.listing.pk])
        self.assertRedirects(self.client.get(inquire), reverse("landing"))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(inquire, {"message": "My own item"}).status_code, 404)
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse("borrow_buddy:list")), "Inquire about item")
        response = self.client.post(inquire, {"message": "Could we meet on Tuesday?"})
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.sender, self.student)
        chat = reverse("borrow_buddy:conversation", args=[inquiry.pk])
        self.assertRedirects(response, chat)
        inbox_page = self.client.get(inbox)
        self.assertContains(inbox_page, f'href="{chat}"')
        self.assertNotContains(inbox_page, "inquiry-message--outgoing")
        self.assertContains(self.client.get(chat), "Could we meet on Tuesday?")
        self.client.force_login(get_user_model().objects.create_user(username="outsider"))
        self.assertNotContains(self.client.get(inbox), "Could we meet on Tuesday?")
        self.assertEqual(self.client.get(chat).status_code, 404)
        self.assertEqual(self.client.get(chat, HTTP_ACCEPT="application/json").status_code, 404)
        self.assertEqual(self.client.post(chat, {"message": "Pretend answer"}).status_code, 404)

        self.client.force_login(self.owner)
        self.assertContains(self.client.get(chat), "inquiry-message--incoming")
        self.assertRedirects(self.client.post(chat, {"message": "Tuesday at noon works."}), chat)
        owner_view = self.client.get(chat).content.decode()
        self.assertRegex(
            owner_view,
            r'(?s)inquiry-message--incoming.*?>student</span>.*?Could we meet on Tuesday\?.*?'
            r'inquiry-message--outgoing.*?>You</span>.*?Tuesday at noon works\.',
        )
        self.client.force_login(self.student)
        sender_view = self.client.get(chat).content.decode()
        self.assertRegex(
            sender_view,
            r'(?s)inquiry-message--outgoing.*?>You</span>.*?Could we meet on Tuesday\?.*?'
            r'inquiry-message--incoming.*?>lender</span>.*?Tuesday at noon works\.',
        )

    def test_chat_sends_without_redirect_and_fetches_only_new_messages(self):
        inquiry = Inquiry.objects.create(listing=self.listing, sender=self.student)
        first = inquiry.messages.create(author=self.student, message="Can I borrow it?")
        chat = reverse("borrow_buddy:conversation", args=[inquiry.pk])
        updates = f"{chat}?after={first.pk}"
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        token = client.get(chat).cookies["csrftoken"].value
        response = client.post(updates, {"message": "Yes"}, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 403)
        response = client.post(
            updates, {"message": "Yes, meet me at the library."},
            HTTP_ACCEPT="application/json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("inquiry-message--outgoing", response.json()["html"])
        self.assertNotIn(first.message, response.json()["html"])

        self.client.force_login(self.student)
        response = self.client.get(updates, HTTP_ACCEPT="application/json")
        self.assertIn("inquiry-message--incoming", response.json()["html"])
        self.assertIn("Yes, meet me at the library.", response.json()["html"])
        response = self.client.post(updates, {"message": " "}, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(inquiry.messages.count(), 2)
        self.assertRedirects(self.client.post(chat, {"message": "See you there!"}), chat)
        self.assertEqual(list(inquiry.messages.values_list("author", flat=True)), [
            self.student.pk, self.owner.pk, self.student.pk,
        ])

    def test_borrowed_listing_does_not_accept_new_inquiries(self):
        Listing.objects.filter(pk=self.listing.pk).update(is_available=False)
        self.client.force_login(self.student)
        url = reverse("borrow_buddy:inquire", args=[self.listing.pk])
        self.assertEqual(self.client.post(url, {"message": "Is this available?"}).status_code, 404)
        self.assertFalse(Inquiry.objects.exists())
