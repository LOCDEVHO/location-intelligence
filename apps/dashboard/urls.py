from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import path

app_name = "dashboard"


@login_required
def resume_view(request):
    return render(request, "dashboard/index.html", {"section_title": "Dashboard — Resume"})


@login_required
def overview_view(request):
    return render(request, "dashboard/index.html", {"section_title": "Dashboard — Overview"})


@login_required
def breakdown_view(request):
    return render(request, "dashboard/index.html", {"section_title": "Dashboard — Breakdown"})


@login_required
def trend_view(request):
    return render(request, "dashboard/index.html", {"section_title": "Dashboard — Trend"})


urlpatterns = [
    path("", lambda request: redirect("dashboard:resume"), name="index"),
    path("resume/", resume_view, name="resume"),
    path("overview/", overview_view, name="overview"),
    path("breakdown/", breakdown_view, name="breakdown"),
    path("trend/", trend_view, name="trend"),
]