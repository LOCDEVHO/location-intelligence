from django.urls import path
from apps.dashboard.api_views import DashboardResumeAPIView

urlpatterns = [
    path("dashboard/resume/", DashboardResumeAPIView.as_view(), name="api_dashboard_resume"),
]
