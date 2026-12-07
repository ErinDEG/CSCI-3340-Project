from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import (
    GroupMessageForm,
    StudyGroupDetailsForm,
    StudyGroupFilterForm,
    StudyGroupForm,
    StudyGroupScheduleForm,
)
from .models import StudyGroup


@login_required
@require_safe
def group_list(request):
    filters = StudyGroupFilterForm(request.GET)
    membership = request.user.study_groups.filter(pk=OuterRef("pk"))
    removed = request.user.removed_from_study_groups.filter(pk=OuterRef("pk"))
    groups = StudyGroup.objects.annotate(
        member_count=Count("members"), is_member=Exists(membership), is_removed=Exists(removed),
    )
    if filters.is_valid():
        query = filters.cleaned_data["q"]
        if query:
            groups = groups.filter(Q(name__icontains=query) | Q(course__icontains=query))
        if filters.cleaned_data["scope"] == "mine":
            groups = groups.filter(is_member=True)
    return render(request, "study_groups/list.html", {"groups": groups, "filters": filters})


@login_required
@require_safe
@never_cache
def group_members(request, pk):
    group = get_object_or_404(request.user.study_groups, pk=pk)
    members = group.members.order_by("username", "pk").values("pk", "username")
    page = Paginator(members, 25).get_page(request.GET.get("page"))
    return render(request, "study_groups/members.html", {"group": group, "page_obj": page})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def group_form(request, pk=None):
    group = None
    if pk is not None:
        group = get_object_or_404(StudyGroup, pk=pk, created_by=request.user)
    data = request.POST if request.method == "POST" else None
    form = StudyGroupForm(data) if group is None else StudyGroupDetailsForm(data, instance=group)
    if request.method == "POST" and form.is_valid():
        if group is not None:
            group.save(update_fields=StudyGroupDetailsForm.Meta.fields)
            messages.success(request, "Group details updated.")
            return redirect("study_groups:room", pk=pk)
        with transaction.atomic():
            group = form.save(commit=False)
            group.created_by = request.user
            group.save()
            group.members.add(request.user)
        return redirect("study_groups:list")
    return render(request, "study_groups/form.html", {"form": form, "group": group})


@login_required
@require_http_methods(["GET", "POST"])
def edit_schedule(request, pk):
    group = get_object_or_404(StudyGroup, pk=pk, created_by=request.user)
    data = request.POST if request.method == "POST" else None
    form = StudyGroupScheduleForm(data, instance=group)
    if request.method == "POST" and form.is_valid():
        group.save(update_fields=StudyGroupScheduleForm.Meta.fields)
        return redirect("study_groups:list")
    return render(request, "study_groups/form.html", {"form": form, "group": group, "editing_schedule": True})


@login_required
@require_POST
@transaction.atomic
def join_group(request, pk):
    group = get_object_or_404(StudyGroup.objects.select_for_update(), pk=pk)
    if group.removed_members.filter(pk=request.user.pk).exists():
        return HttpResponseForbidden("The organizer has restricted your access to this group.")
    group.members.add(request.user)
    return redirect("study_groups:list")


@login_required
@require_POST
@transaction.atomic
def leave_group(request, pk):
    group = get_object_or_404(StudyGroup.objects.select_for_update(), pk=pk)
    group.members.remove(request.user)
    return redirect("study_groups:list")


@login_required
@require_http_methods(["GET", "POST"])
def delete_group(request, pk):
    group = get_object_or_404(StudyGroup, pk=pk, created_by=request.user)
    if request.method == "POST":
        group.delete()
        return redirect("study_groups:list")
    return render(request, "study_groups/confirm_delete.html", {"group": group})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def group_room(request, pk):
    posting = request.method == "POST"
    groups = (
        StudyGroup.objects.select_for_update()
        if posting
        else StudyGroup.objects.select_related("created_by")
    )
    group = get_object_or_404(groups, pk=pk)
    is_organizer = group.created_by_id == request.user.pk
    is_member = group.members.filter(pk=request.user.pk).exists()
    if not is_member and (posting or not is_organizer):
        return HttpResponseForbidden("Join this group to participate in its discussion.")

    form = GroupMessageForm(request.POST if posting else None)
    if posting and form.is_valid():
        message = form.save(commit=False)
        message.group = group
        message.author = request.user
        message.save()
        return redirect("study_groups:room", pk=pk)

    discussion = group.messages.select_related("author")
    return render(
        request,
        "study_groups/room.html",
        {
            "group": group,
            "form": form,
            "is_member": is_member,
            "is_organizer": is_organizer,
            "page_obj": Paginator(discussion, 25).get_page(request.GET.get("page")),
            "members": group.members.order_by("username", "pk"),
            "removed_members": group.removed_members.order_by("username", "pk") if is_organizer else (),
        },
    )


@login_required
@require_POST
@transaction.atomic
def remove_member(request, pk, member_id):
    group = get_object_or_404(
        StudyGroup.objects.select_for_update(), pk=pk, created_by=request.user
    )
    member = get_object_or_404(group.members.exclude(pk=request.user.pk), pk=member_id)
    group.removed_members.add(member)
    group.members.remove(member)
    messages.success(request, f"Removed {member.username} from the group.")
    return redirect("study_groups:room", pk=pk)


@login_required
@require_POST
@transaction.atomic
def allow_member(request, pk, member_id):
    group = get_object_or_404(
        StudyGroup.objects.select_for_update(), pk=pk, created_by=request.user
    )
    group.removed_members.remove(member_id)
    messages.success(request, "This student can join the group again.")
    return redirect("study_groups:room", pk=pk)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def delete_message(request, pk, message_id):
    deleting = request.method == "POST"
    groups = StudyGroup.objects.select_for_update() if deleting else StudyGroup.objects.all()
    group = get_object_or_404(groups, pk=pk)
    discussion = group.messages.all()
    if group.created_by_id != request.user.pk:
        if not group.members.filter(pk=request.user.pk).exists():
            return HttpResponseForbidden("Join this group to manage your messages.")
        discussion = discussion.filter(author=request.user)
    message = get_object_or_404(discussion, pk=message_id)

    if deleting:
        message.delete()
        messages.success(request, "Message deleted.")
        return redirect("study_groups:room", pk=pk)
    return render(request, "study_groups/delete_message.html", {"group": group, "message": message})
