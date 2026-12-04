from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import StudyGroupForm
from .models import StudyGroup


def group_list(request):
    groups = StudyGroup.objects.annotate(member_count=Count("members"))
    if request.user.is_authenticated:
        membership = request.user.study_groups.filter(pk=OuterRef("pk"))
        groups = groups.annotate(is_member=Exists(membership))
    return render(request, "study_groups/list.html", {"groups": groups})


@login_required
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
