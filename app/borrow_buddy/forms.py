from io import BytesIO
from uuid import uuid4

from PIL import Image, ImageOps
from django.core.files.base import ContentFile
from django import forms
from django.db.models.functions import Lower

from .models import InquiryMessage, Listing


class ListingForm(forms.ModelForm):
    pricing = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Choose rental pricing"),
            (Listing.Pricing.FIXED.value, Listing.Pricing.FIXED.label),
            (Listing.Pricing.PERIODIC.value, Listing.Pricing.PERIODIC.label),
        ],
        label="Rental pricing",
    )

    class Meta:
        model = Listing
        fields = [
            "item_name", "photo", "category", "description", "meeting_location", "listing_type",
            "pricing", "price", "period", "duration", "duration_unit",
        ]
        labels = {
            "meeting_location": "Campus meetup location", "price": "Price (USD)",
            "duration": "Duration (optional)", "duration_unit": "Duration unit",
            "period": "Price period",
        }
        help_texts = {
            "photo": "Optional item photo, up to 8 MB.",
            "meeting_location": "Enter a public campus location where you can meet.",
            "listing_type": "Borrowing is free. Renting and selling require a price.",
            "duration": "Leave the duration and unit blank if you’re flexible.",
        }

    def clean_photo(self):
        upload = self.cleaned_data.get("photo")
        if not upload:
            return upload
        if upload.size > 8 * 1024 * 1024:
            raise forms.ValidationError("Choose a photo under 8 MB.")
        try:
            with Image.open(upload) as image:
                if image.width * image.height > 25000000:
                    raise forms.ValidationError("Choose a photo under 25 megapixels.")
                image.thumbnail((1400, 1400))
                photo = ImageOps.exif_transpose(image).convert("RGB")
                buffer = BytesIO()
                photo.save(buffer, "JPEG", quality=85)
        except (OSError, ValueError) as exc:
            raise forms.ValidationError("This photo could not be read.") from exc
        return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.jpg")

    def clean(self):
        data = super().clean()
        listing_type = data.get("listing_type")
        if not listing_type:
            return data
        if listing_type == Listing.Type.BORROW:
            data["pricing"] = Listing.Pricing.FREE
            if "price" in data:
                if data["price"]:
                    self.add_error("price", "Leave the price blank for borrowing.")
                else:
                    data["price"] = 0
        elif listing_type == Listing.Type.SELL:
            data["pricing"] = Listing.Pricing.FIXED
        elif not data.get("pricing"):
            self.add_error("pricing", "Choose a set price or a price per period.")

        pricing = data.get("pricing")
        price = data.get("price")
        if listing_type != Listing.Type.BORROW and "price" in data and not price:
            self.add_error("price", "Enter a price greater than zero.")

        if pricing == Listing.Pricing.PERIODIC and "period" in data and not data["period"]:
            self.add_error("period", "Choose a day, week, month, or semester.")
        elif pricing and pricing != Listing.Pricing.PERIODIC and data.get("period"):
            self.add_error("period", "Leave the period blank for this pricing option.")

        if "duration" in data and "duration_unit" in data:
            duration = data["duration"]
            unit = data["duration_unit"]
            if listing_type == Listing.Type.SELL and (duration is not None or unit):
                self.add_error("duration", "Only borrowing and renting can have a duration.")
            elif duration is not None and not unit:
                self.add_error("duration_unit", "Choose a unit for the duration.")
            elif unit and duration is None:
                self.add_error("duration", "Enter the duration.")
        return data


class ListingBrowseForm(forms.Form):
    SORT_OPTIONS = {
        "newest": ("-pk",),
        "oldest": ("pk",),
        "price_asc": ("price", "-pk"),
        "price_desc": ("-price", "-pk"),
        "name": (Lower("item_name"), "-pk"),
    }
    type = forms.ChoiceField(
        label="Listing type", required=False, choices=[("", "All types"), *Listing.Type.choices],
    )
    sort = forms.ChoiceField(
        label="Sort by", required=False,
        choices=[
            ("newest", "Newest first"), ("oldest", "Oldest first"),
            ("price_asc", "Listed price: low to high"), ("price_desc", "Listed price: high to low"),
            ("name", "Item name: A to Z"),
        ],
    )


class InquiryMessageForm(forms.ModelForm):
    class Meta:
        model = InquiryMessage
        fields = ["message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 2})}
