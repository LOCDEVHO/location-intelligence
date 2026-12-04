from django.urls import path

from apps.master_buka_toko.api_views import (
    BankUlokListAPIView,
    EbtListAPIView,
    EbtMonthlyPivotAPIView,
    EbtPivotAPIView,
    GrandMapListAPIView,
    ScopedGrandMapListAPIView,
    SyncLogsAndStatsAPIView,
    TriggerSyncAPIView,
)

urlpatterns = [
    # Menu / Buka Toko (Scope Hierarki — All Authenticated Roles)
    path("buka-toko/ebt-pivot/", EbtPivotAPIView.as_view(), name="api_menu_buka_toko_ebt_pivot"),
    path("buka-toko/ebt-monthly-pivot/", EbtMonthlyPivotAPIView.as_view(), name="api_menu_buka_toko_ebt_monthly_pivot"),
    path("buka-toko/gm/", ScopedGrandMapListAPIView.as_view(), name="api_menu_buka_toko_gm"),
    # Administrator / Master Buka Toko (Superadmin)
    path("master-buka-toko/gm/", GrandMapListAPIView.as_view(), name="api_buka_toko_gm"),
    path("master-buka-toko/bank-ulok/", BankUlokListAPIView.as_view(), name="api_buka_toko_bank_ulok"),
    path("master-buka-toko/ebt/", EbtListAPIView.as_view(), name="api_buka_toko_ebt"),
    path("master-buka-toko/sync-logs/", SyncLogsAndStatsAPIView.as_view(), name="api_buka_toko_sync_logs"),
    path("master-buka-toko/trigger-sync/", TriggerSyncAPIView.as_view(), name="api_buka_toko_trigger_sync"),
]
