from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master_toko.services.analytics import (
    get_dashboard_breakdown_data,
    get_dashboard_drilldown_stores_data,
    get_dashboard_overview_data,
    get_dashboard_trend_data,
    get_resume_new_store_controller_state,
    get_resume_new_store_performance,
    get_resume_trend_pivot,
    set_resume_new_store_controller_state,
)


def _is_superadmin_user(user) -> bool:
    role_val = str(getattr(user, "role", "") or "").upper()
    return bool(getattr(user, "is_superadmin", False) or role_val == "SUPERADMIN")


class DashboardResumeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        trend_data = get_resume_trend_pivot()
        supabase_error = None
        is_superadmin = _is_superadmin_user(request.user)

        # Hanya superadmin yang boleh mengubah controller state lintas role.
        has_filter_params = any(
            k in request.query_params for k in ("bulan_go", "periode_spd", "periode_pnl", "reset_filters")
        )
        if is_superadmin and has_filter_params:
            reset_flag = str(request.query_params.get("reset_filters", "")).strip().lower() in ("1", "true", "yes")
            if reset_flag:
                ctrl_state = set_resume_new_store_controller_state(clear_filters=True)
            else:
                ctrl_state = set_resume_new_store_controller_state(
                    bulan_go_list=request.query_params.getlist("bulan_go"),
                    periode_spd=request.query_params.get("periode_spd"),
                    periode_pnl=request.query_params.get("periode_pnl"),
                    clear_filters=False,
                )
        else:
            ctrl_state = get_resume_new_store_controller_state()

        try:
            new_store_data = get_resume_new_store_performance(
                bulan_go_list=ctrl_state.get("bulan_go"),
                periode_spd=ctrl_state.get("periode_spd"),
                periode_pnl=ctrl_state.get("periode_pnl"),
            )
        except Exception as exc:
            supabase_error = str(exc)
            new_store_data = {
                "spd_periode": None,
                "pnl_periode": None,
                "bulan_go_options": [],
                "spd_periode_options": [],
                "pnl_periode_options": [],
                "active_filters": ctrl_state,
                "rows": [],
                "total": None,
            }

        if hasattr(new_store_data.get("spd_periode"), "strftime"):
            new_store_data["spd_periode"] = new_store_data["spd_periode"].strftime("%Y-%m-%d")
        if hasattr(new_store_data.get("pnl_periode"), "strftime"):
            new_store_data["pnl_periode"] = new_store_data["pnl_periode"].strftime("%Y-%m-%d")

        return Response(
            {
                "trend_data": trend_data,
                "new_store": new_store_data,
                "is_superadmin": is_superadmin,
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
            granularity=request.query_params.get("granularity", "monthly"),
            periode_bulan_list=request.query_params.getlist("periode_bulan"),
            n_periode=6,
        )
        return Response(data)


class DashboardBreakdownAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_dashboard_breakdown_data(
            user=request.user,
            periode_spd=request.query_params.get("periode_spd"),
            bulan_go_list=request.query_params.getlist("bulan_go"),
            sm_list=request.query_params.getlist("sm"),
            rlm_list=request.query_params.getlist("rlm"),
            locam_list=request.query_params.getlist("locam"),
            cabang_list=request.query_params.getlist("cabang"),
            investasi_range=request.query_params.get("investasi_range"),
        )
        return Response(data)

class DashboardDrilldownStoresAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_dashboard_drilldown_stores_data(
            user=request.user,
            source=request.query_params.get("source", "overview"),
            periode_spd=request.query_params.get("periode_spd"),
            granularity=request.query_params.get("granularity", "monthly"),
            bulan_go_list=request.query_params.getlist("bulan_go"),
            sm_list=request.query_params.getlist("sm"),
            rlm_list=request.query_params.getlist("rlm"),
            locam_list=request.query_params.getlist("locam"),
            cabang_list=request.query_params.getlist("cabang"),
            investasi_range=request.query_params.get("investasi_range"),
            store_type=request.query_params.get("store_type"),
            domain=request.query_params.get("domain"),
            modis=request.query_params.get("modis"),
            status=request.query_params.get("status"),
            under_bucket=request.query_params.get("under_bucket"),
        )
        return Response(data)
