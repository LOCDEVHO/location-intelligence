from django.urls import path

from apps.dashboard.views import DashboardPlaceholderView, DashboardResumeView

app_name = "dashboard"

urlpatterns = [
    path("resume/", DashboardResumeView.as_view(), name="resume"),
    path("overview/", DashboardPlaceholderView.as_view(section_title="Dashboard — Overview"), name="overview"),
    path("breakdown/", DashboardPlaceholderView.as_view(section_title="Dashboard — Breakdown"), name="breakdown"),
    path("trend/", DashboardPlaceholderView.as_view(section_title="Dashboard — Trend"), name="trend"),
]