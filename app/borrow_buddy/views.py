from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import InquiryForm, ListingForm, ReplyForm
from .models import Inquiry, Listing


def render_listings(request, listings, *, show_mine=False):
    page = Paginator(listings.select_related("owner"), 10).get_page(request.GET.get("page"))
    return render(request, "borrow_buddy/list.html", {"page_obj": page, "show_mine": show_mine})


@require_safe
def available_listings(request):
    return render_listings(request, Listing.objects.filter(is_available=True))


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
    form = ListingForm(request.POST if request.method == "POST" else None)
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
    form = InquiryForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        inquiry = form.save(commit=False)
        inquiry.listing = listing
        inquiry.sender = request.user
        inquiry.save()
        return redirect("borrow_buddy:inquiries")
    return render(request, "borrow_buddy/inquiry_form.html", {"listing": listing, "form": form})


@login_required
@require_safe
def inquiries(request):
    messages = Inquiry.objects.filter(Q(sender=request.user) | Q(listing__owner=request.user))
    messages = messages.select_related("sender", "listing", "listing__owner")
    page = Paginator(messages, 10).get_page(request.GET.get("page"))
    return render(request, "borrow_buddy/inquiries.html", {"page_obj": page})


@login_required
@require_http_methods(["GET", "POST"])
def reply_to_inquiry(request, pk):
    pending = Inquiry.objects.filter(listing__owner=request.user, reply="")
    inquiry = get_object_or_404(pending.select_related("listing", "sender"), pk=pk)
    form = ReplyForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        if not pending.filter(pk=pk).update(reply=form.cleaned_data["reply"]):
            raise Http404
        return redirect("borrow_buddy:inquiries")
    return render(request, "borrow_buddy/reply_form.html", {"inquiry": inquiry, "form": form})
