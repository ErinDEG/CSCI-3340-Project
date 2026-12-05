from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import ReportForm
from .models import Report

# displays existing lost and found reports
def report_list(request):
    reports = Report.objects.order_by("-pk") #orders all reports by their primary key in descending order
    page = Paginator(reports, 10).get_page(request.GET.get("page")) #divides reports into at most 10 items. the second function reads the query parameter from the URL (/lost-found/?page=2, 2 is read).
    return render(request, "lost_found/list.html", {"page_obj": page})


@login_required #ensured a user is authenticated/not anonymously.
@require_http_methods(["GET", "POST"]) #only 2 methods can be used by this request(GET, POST). GET requests display the blank form, and POST submits the completed form.
def create_report(request):
    form = ReportForm(request.POST if request.method == "POST" else None) #if the request POST, then the parameter is request.POST. Otherwise, the parameter is empty.
    if request.method == "POST" and form.is_valid(): #if the user submits a POST request and the data being passed in passes DJango's form validation, run.
        report = form.save(commit=False) #creates the Report object but doesn't save it to the DB yet. author is still needed.
        report.author = request.user #assigns the current user requesting to that report.
        report.save() #saves into DB
        return redirect("lost_found:list") #redirects student to the main lost and found page.
    return render(request, "lost_found/form.html", {"form": form})


@login_required
@require_POST
def resolve_report(request, pk):
    report = get_object_or_404(Report, pk=pk, author=request.user) #this function requires that a report is found with that primary key(pk) and that the report belongs to the current user.
    report.resolved = True
    report.save(update_fields=["resolved"])
    return redirect("lost_found:list")


@login_required
@require_http_methods(["GET", "POST"]) #the reason why only GET and POST are used is because HTML forms only support those 2. However, DELETE is not needed as it is handled by the ORM.
def delete_report(request, pk):
    report = get_object_or_404(Report, pk=pk, author=request.user)
    if request.method == "POST":
        report.delete()
        return redirect("lost_found:list")
    return render(request, "lost_found/confirm_delete.html", {"report": report})
