from django.urls import path

from apps.war_room.api_views import (
    WarRoomActiveStoresAPIView,
    WarRoomBranchExportPDFAPIView,
    WarRoomBranchExportXLSXAPIView,
    WarRoomBranchReleaseAPIView,
    WarRoomCandidateStoresAPIView,
    WarRoomSessionDetailAPIView,
    WarRoomSessionListPublishAPIView,
    WarRoomSetupOptionsAPIView,
    WarRoomStoreDetailAPIView,
    WarRoomStoreResetAPIView,
    WarRoomStoreSubmitAPIView,
)

urlpatterns = [
    path("setup-options/", WarRoomSetupOptionsAPIView.as_view(), name="wr_setup_options"),
    path("candidates/", WarRoomCandidateStoresAPIView.as_view(), name="wr_candidates"),
    path("sessions/", WarRoomSessionListPublishAPIView.as_view(), name="wr_sessions"),
    path("sessions/<int:session_id>/", WarRoomSessionDetailAPIView.as_view(), name="wr_session_detail"),
    path("active-stores/", WarRoomActiveStoresAPIView.as_view(), name="wr_active_stores"),
    path("stores/<int:store_id>/", WarRoomStoreDetailAPIView.as_view(), name="wr_store_detail"),
    path("stores/<int:store_id>/submit/", WarRoomStoreSubmitAPIView.as_view(), name="wr_store_submit"),
    path("stores/<int:store_id>/reset/", WarRoomStoreResetAPIView.as_view(), name="wr_store_reset"),
    path("branches/<int:branch_session_id>/release/", WarRoomBranchReleaseAPIView.as_view(), name="wr_branch_release"),
    path("branches/<int:branch_session_id>/export/pdf/", WarRoomBranchExportPDFAPIView.as_view(), name="wr_branch_pdf"),
    path("branches/<int:branch_session_id>/export/xlsx/", WarRoomBranchExportXLSXAPIView.as_view(), name="wr_branch_xlsx"),
]
