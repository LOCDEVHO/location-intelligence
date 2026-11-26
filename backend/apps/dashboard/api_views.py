from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master_toko.services.analytics import (
    get_resume_new_store_performance,
    get_resume_trend_pivot,
)


class DashboardResumeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        trend_data = get_resume_trend_pivot()
        supabase_error = None

        try:
            new_store_data = get_resume_new_store_performance()  # Bebas hierarki (Nasional)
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
