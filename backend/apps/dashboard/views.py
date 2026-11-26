import json
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views import View

from apps.master_toko.services.analytics import (
    get_resume_new_store_performance,
    get_resume_trend_pivot,
)


class DashboardResumeView(LoginRequiredMixin, View):
    template_name = "dashboard/resume.html"

    def get(self, request):
        trend_data = get_resume_trend_pivot()
        new_store_data = get_resume_new_store_performance()

        context = {
            "trend_data": trend_data,
            "trend_chart_json": json.dumps(trend_data),
            "new_store": new_store_data,
        }
        return render(request, self.template_name, context)


class DashboardPlaceholderView(LoginRequiredMixin, View):
    """Placeholder sementara sebelum Sub-Phase 4C Overview/Breakdown/Trend dibangun."""
    section_title = "Dashboard"

    def get(self, request):
        return render(request, "dashboard/index.html", {"section_title": self.section_title})