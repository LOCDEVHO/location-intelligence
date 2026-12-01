from django.urls import path

from apps.master_buka_toko.api_views import (
    BankUlokListAPIView,
    EbtListAPIView,
    GrandMapListAPIView,
    SyncLogsAndStatsAPIView,
    TriggerSyncAPIView,
)

urlpatterns = [
    path("master-buka-toko/gm/", GrandMapListAPIView.as_view(), name="api_buka_toko_gm"),
    path("master-buka-toko/bank-ulok/", BankUlokListAPIView.as_view(), name="api_buka_toko_bank_ulok"),
    path("master-buka-toko/ebt/", EbtListAPIView.as_view(), name="api_buka_toko_ebt"),
    path("master-buka-toko/sync-logs/", SyncLogsAndStatsAPIView.as_view(), name="api_buka_toko_sync_logs"),
    path("master-buka-toko/trigger-sync/", TriggerSyncAPIView.as_view(), name="api_buka_toko_trigger_sync"),
]
