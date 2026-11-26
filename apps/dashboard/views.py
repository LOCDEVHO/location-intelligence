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
        new_store_data = get_resume_new_store_performance()  # Bebas hierarki (Nasional)

        context = {
            "trend_data": trend_data,
            "trend_chart_json": json.dumps(trend_data),
            "new_store": new_store_data,
        }
        return render(request, self.template_name, context)