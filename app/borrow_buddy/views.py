from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import OuterRef, Q, Subquery
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import InquiryMessageForm, ListingBrowseForm, ListingForm
from .models import Inquiry, InquiryMessage, Listing


def render_listings(request, listings, *, show_mine=False, browse_form=None, marketplace=False):
    page = Paginator(listings.select_related("owner"), 10).get_page(request.GET.get("page"))
    return render(request, "borrow_buddy/list.html", {
        "page_obj": page, "show_mine": show_mine, "browse_form": browse_form, "marketplace": marketplace,
    })


@require_safe
def available_listings(request):
    form = ListingBrowseForm(request.GET)
    form.is_valid()
    listing_type = form.cleaned_data.get("type")
    sort = form.cleaned_data.get("sort") or "newest"
    listings = Listing.objects.filter(is_available=True)
    if listing_type:
        listings = listings.filter(listing_type=listing_type)
    return render_listings(
        request, listings.order_by(*form.SORT_OPTIONS[sort]),
        browse_form=form, marketplace=listing_type == Listing.Type.SELL,
    )


@login_required
@require_safe
def my_listings(request):
    return render_listings(request, Listing.objects.filter(owner=request.user), show_mine=True)


@require_safe
def listing_detail(request, pk):
    visible = Q(is_available=True)
    if request.user.is_authenticated:
        visible |= Q(owner=request.user)
    listing = get_object_or_404(Listing.objects.select_related("owner").filter(visible), pk=pk)
    return render(request, "borrow_buddy/detail.html", {"listing": listing})


@login_required
@require_http_methods(["GET", "POST"])
def create_listing(request):
    form = ListingForm(request.POST, request.FILES) if request.method == "POST" else ListingForm()
    if request.method == "POST" and form.is_valid():
        listing = form.save(commit=False)
        listing.owner = request.user
        listing.save()
        return redirect("borrow_buddy:mine")
    return render(request, "borrow_buddy/form.html", {"form": form})


@login_required
@require_POST
def set_availability(request, pk, available):
    updated = Listing.objects.filter(pk=pk, owner=request.user).update(is_available=available)
    if not updated:
        raise Http404
    if request.POST.get("return_to") == "detail":
        return redirect("borrow_buddy:detail", pk=pk)
    return redirect("borrow_buddy:mine")


@login_required
@require_http_methods(["GET", "POST"])
def delete_listing(request, pk):
    listing = get_object_or_404(Listing, pk=pk, owner=request.user)
    if request.method == "POST":
        listing.delete()
        return redirect("borrow_buddy:mine")
    return render(request, "borrow_buddy/confirm_delete.html", {"listing": listing})


@login_required
@require_http_methods(["GET", "POST"])
def inquire(request, pk):
    listings = Listing.objects.filter(is_available=True).exclude(owner=request.user)
    listing = get_object_or_404(listings, pk=pk)
    form = InquiryMessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            inquiry = Inquiry.objects.create(listing=listing, sender=request.user)
            inquiry.messages.create(author=request.user, message=form.cleaned_data["message"])
        return redirect("borrow_buddy:conversation", pk=inquiry.pk)
    return render(request, "borrow_buddy/inquiry_form.html", {"listing": listing, "form": form})


def participant_inquiries(user):
    return Inquiry.objects.filter(
        Q(sender=user) | Q(listing__owner=user)
    ).select_related("sender", "listing", "listing__owner")


@login_required
@require_safe
@never_cache
def inquiries(request):
    latest_message = InquiryMessage.objects.filter(inquiry=OuterRef("pk")).order_by("-pk")
    conversations = participant_inquiries(request.user).annotate(
        latest_message=Subquery(latest_message.values("message")[:1]),
        latest_message_id=Subquery(latest_message.values("pk")[:1]),
    ).order_by("-latest_message_id", "-pk")
    page = Paginator(conversations, 10).get_page(request.GET.get("page"))
    return render(request, "borrow_buddy/inquiries.html", {"page_obj": page})


@login_required
@require_http_methods(["GET", "POST"])
@never_cache
def conversation(request, pk):
    inquiry = get_object_or_404(participant_inquiries(request.user), pk=pk)
    messages = inquiry.messages.select_related("author")
    as_json = request.headers.get("Accept") == "application/json"
    if as_json:
        try:
            after = int(request.GET.get("after", 0))
        except ValueError:
            return JsonResponse({"error": "Invalid message position."}, status=400)
    form = InquiryMessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            inquiry.messages.create(author=request.user, message=form.cleaned_data["message"])
            if not as_json:
                return redirect("borrow_buddy:conversation", pk=pk)
        elif as_json:
            return JsonResponse({"error": form.errors["message"][0]}, status=400)

    if as_json:
        html = render_to_string(
            "borrow_buddy/inquiry_messages.html",
            {"thread_messages": messages.filter(pk__gt=after)},
            request=request,
        )
        return JsonResponse({"html": html})

    return render(request, "borrow_buddy/conversation.html", {
        "inquiry": inquiry, "thread_messages": messages, "form": form,
    })
