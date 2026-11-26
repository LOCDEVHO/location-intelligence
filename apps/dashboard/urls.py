from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import path

from apps.dashboard.views import DashboardResumeView

app_name = "dashboard"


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
    path("", DashboardResumeView.as_view(), name="index"),
    path("resume/", DashboardResumeView.as_view(), name="resume"),
    path("overview/", overview_view, name="overview"),
    path("breakdown/", breakdown_view, name="breakdown"),
    path("trend/", trend_view, name="trend"),
]