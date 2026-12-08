from django.urls import path
from apps.dashboard.api_views import (
    DashboardBreakdownAPIView,
    DashboardDrilldownStoresAPIView,
    DashboardOverviewAPIView,
    DashboardResumeAPIView,
    DashboardTrendAPIView,
)

urlpatterns = [
    path("dashboard/resume/", DashboardResumeAPIView.as_view(), name="api_dashboard_resume"),
    path("dashboard/overview/", DashboardOverviewAPIView.as_view(), name="api_dashboard_overview"),
    path("dashboard/trend/", DashboardTrendAPIView.as_view(), name="api_dashboard_trend"),
    path("dashboard/breakdown/", DashboardBreakdownAPIView.as_view(), name="api_dashboard_breakdown"),
    path(
        "dashboard/drilldown-stores/",
        DashboardDrilldownStoresAPIView.as_view(),
        name="api_dashboard_drilldown_stores",
    ),
]
