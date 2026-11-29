from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master_toko.services.analytics import (
    get_dashboard_overview_data,
    get_dashboard_trend_data,
    get_resume_new_store_performance,
    get_resume_trend_pivot,
)


class DashboardResumeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        trend_data = get_resume_trend_pivot()
        supabase_error = None

        try:
            new_store_data = get_resume_new_store_performance()
        except Exception as exc:
            supabase_error = str(exc)
            new_store_data = {
                "spd_periode": None,
                "pnl_periode": None,
                "rows": [],
                "total": None,
            }

        if new_store_data.get("spd_periode"):
            new_store_data["spd_periode"] = new_store_data["spd_periode"].strftime("%Y-%m-%d")
        if new_store_data.get("pnl_periode"):
            new_store_data["pnl_periode"] = new_store_data["pnl_periode"].strftime("%Y-%m-%d")

        return Response(
            {
                "trend_data": trend_data,
                "new_store": new_store_data,
                "supabase_error": supabase_error,
            }
        )


class DashboardOverviewAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_dashboard_overview_data(
            user=request.user,
            periode_spd=request.query_params.get("periode_spd"),
            bulan_go_list=request.query_params.getlist("bulan_go"),
        )
        return Response(data)


class DashboardTrendAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_dashboard_trend_data(
            user=request.user,
            sm_list=request.query_params.getlist("sm"),
            rlm_list=request.query_params.getlist("rlm"),
            locam_list=request.query_params.getlist("locam"),
            cabang_list=request.query_params.getlist("cabang"),
            bulan_go_list=request.query_params.getlist("bulan_go"),
            n_periode=6,
        )
        return Response(data)


from apps.master_toko.services.analytics import get_dashboard_breakdown_data


class DashboardBreakdownAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_dashboard_breakdown_data(
            user=request.user,
            periode_spd=request.query_params.get("periode_spd"),
            bulan_go_list=request.query_params.getlist("bulan_go"),
        )
        return Response(data)
