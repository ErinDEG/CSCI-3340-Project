from django import forms

from .models import Inquiry, Listing


class ListingForm(forms.ModelForm):
    class Meta:
        model = Listing
        fields = ["item_name", "description", "meeting_location", "pricing", "price", "period"]
        labels = {"meeting_location": "Campus meetup location", "pricing": "Pricing", "price": "Price (USD)"}
        help_texts = {
            "meeting_location": "Enter a public campus location where you can meet.",
            "price": "Leave blank for a free listing. Enter an amount for either paid option.",
            "period": "Choose a period only for a price per period.",
        }

    def clean(self):
        data = super().clean()
        pricing = data.get("pricing")
        price = data.get("price")
        if pricing == Listing.Pricing.FREE and "price" in data:
            if price:
                self.add_error("price", "Leave the price blank for a free listing.")
            else:
                data["price"] = 0
        elif pricing in (Listing.Pricing.FIXED, Listing.Pricing.PERIODIC) and "price" in data and not price:
            self.add_error("price", "Enter a price greater than zero.")

        if pricing == Listing.Pricing.PERIODIC and "period" in data and not data["period"]:
            self.add_error("period", "Choose a day, week, month, or semester.")
        elif pricing and pricing != Listing.Pricing.PERIODIC and data.get("period"):
            self.add_error("period", "Leave the period blank for this pricing option.")
        return data


class InquiryForm(forms.ModelForm):
    class Meta:
        model = Inquiry
        fields = ["message"]


class ReplyForm(forms.Form):
    reply = forms.CharField(max_length=1000, widget=forms.Textarea(attrs={"rows": 3}))
