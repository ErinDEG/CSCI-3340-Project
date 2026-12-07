from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import StudyGroupFilterForm, StudyGroupForm, StudyGroupScheduleForm
from .models import StudyGroup


@login_required
@require_safe
def group_list(request):
    filters = StudyGroupFilterForm(request.GET)
    membership = request.user.study_groups.filter(pk=OuterRef("pk"))
    groups = StudyGroup.objects.annotate(member_count=Count("members"), is_member=Exists(membership))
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
@require_http_methods(["GET", "POST"])
def create_group(request):
    data = request.POST if request.method == "POST" else None
    form = StudyGroupForm(data)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            group = form.save(commit=False)
            group.created_by = request.user
            group.save()
            group.members.add(request.user)
        return redirect("study_groups:list")
    return render(request, "study_groups/form.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def edit_schedule(request, pk):
    group = get_object_or_404(StudyGroup, pk=pk, created_by=request.user)
    data = request.POST if request.method == "POST" else None
    form = StudyGroupScheduleForm(data, instance=group)
    if request.method == "POST" and form.is_valid():
        group.save(update_fields=StudyGroupScheduleForm.Meta.fields)
        return redirect("study_groups:list")
    return render(request, "study_groups/form.html", {"form": form, "group": group})


@login_required
@require_POST
def join_group(request, pk):
    group = get_object_or_404(StudyGroup, pk=pk)
    group.members.add(request.user)
    return redirect("study_groups:list")


@login_required
@require_POST
def leave_group(request, pk):
    group = get_object_or_404(StudyGroup, pk=pk)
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
