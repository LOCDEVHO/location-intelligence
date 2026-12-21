from apps.master_toko.api_views import (
    AdminUploadCloseStoreCsvAPIView,
    AdminUploadMutateStoreCsvAPIView,
    AdminUploadNewStoreCsvAPIView,
)
from django.urls import path
from apps.master_toko.api_views import StoreDetailAPIView, StoreDirectoryAPIView

urlpatterns = [
    path("stores/", StoreDirectoryAPIView.as_view(), name="api_store_directory"),
    path("stores/<str:kdtk>/", StoreDetailAPIView.as_view(), name="api_store_detail"),
    path("master-toko/admin/upload-toko-baru/", AdminUploadNewStoreCsvAPIView.as_view(), name="api_admin_upload_toko_baru"),
    path("master-toko/admin/upload-toko-tutup/", AdminUploadCloseStoreCsvAPIView.as_view(), name="api_admin_upload_toko_tutup"),
    path("master-toko/admin/upload-mutasi-toko/", AdminUploadMutateStoreCsvAPIView.as_view(), name="api_admin_upload_mutasi_toko"),
]


from apps.master_toko.api_views import (
    AdminPnlCsvUploadAPIView,
    AdminResumePerformanceDeleteAPIView,
    AdminResumePerformanceListCreateAPIView,
    AdminSpdCsvUploadAPIView,
    AdminSpdWeeklyCsvUploadAPIView,
    AdminStoreDetailUpdateAPIView,
    AdminStoreLeaseCreateAPIView,
    AdminStoreLeaseUpdateAPIView,
    AdminStoreSearchAPIView,
)

urlpatterns += [
    path(
        "admin/master-toko/resume/",
        AdminResumePerformanceListCreateAPIView.as_view(),
        name="api_admin_resume_list_create",
    ),
    path(
        "admin/master-toko/resume/<int:pk>/",
        AdminResumePerformanceDeleteAPIView.as_view(),
        name="api_admin_resume_delete",
    ),
    path(
        "admin/master-toko/stores/",
        AdminStoreSearchAPIView.as_view(),
        name="api_admin_store_search",
    ),
    path(
        "admin/master-toko/stores/<str:kdtk>/",
        AdminStoreDetailUpdateAPIView.as_view(),
        name="api_admin_store_detail_update",
    ),
    path(
        "admin/master-toko/upload-spd/",
        AdminSpdCsvUploadAPIView.as_view(),
        name="api_admin_upload_spd",
    ),
    path(
        "admin/master-toko/upload-spd-weekly/",
        AdminSpdWeeklyCsvUploadAPIView.as_view(),
        name="api_admin_upload_spd_weekly",
    ),
    path(
        "admin/master-toko/upload-pnl/",
        AdminPnlCsvUploadAPIView.as_view(),
        name="api_admin_upload_pnl",
    ),
]

urlpatterns += [
    path(
        "admin/master-toko/stores/<str:kdtk>/leases/",
        AdminStoreLeaseCreateAPIView.as_view(),
        name="api_admin_store_lease_create",
    ),
    path(
        "admin/master-toko/stores/<str:kdtk>/leases/<str:awal_periode_sewa>/",
        AdminStoreLeaseUpdateAPIView.as_view(),
        name="api_admin_store_lease_update",
    ),
]

from apps.master_toko.api_views import (
    StoreEditRequestApproveAPIView,
    StoreEditRequestDetailAPIView,
    StoreEditRequestListCreateAPIView,
    StoreEditRequestPublishAPIView,
    StoreEditRequestRejectAPIView,
    StoreEditRequestRevertAPIView,
    StoreEditRequestSubmitDraftAPIView,
)

urlpatterns += [
    path(
        "admin/master-toko/store-edit-requests/",
        StoreEditRequestListCreateAPIView.as_view(),
        name="api_store_edit_request_list_create",
    ),
    path(
        "admin/master-toko/store-edit-requests/<int:request_id>/",
        StoreEditRequestDetailAPIView.as_view(),
        name="api_store_edit_request_detail",
    ),
    path(
        "admin/master-toko/store-edit-requests/<int:request_id>/approve/",
        StoreEditRequestApproveAPIView.as_view(),
        name="api_store_edit_request_approve",
    ),
    path(
        "admin/master-toko/store-edit-requests/<int:request_id>/reject/",
        StoreEditRequestRejectAPIView.as_view(),
        name="api_store_edit_request_reject",
    ),
    path(
        "admin/master-toko/store-edit-requests/<int:request_id>/submit-draft/",
        StoreEditRequestSubmitDraftAPIView.as_view(),
        name="api_store_edit_request_submit_draft",
    ),
    path(
        "admin/master-toko/store-edit-requests/<int:request_id>/publish/",
        StoreEditRequestPublishAPIView.as_view(),
        name="api_store_edit_request_publish",
    ),
    path(
        "admin/master-toko/store-edit-requests/<int:request_id>/revert/",
        StoreEditRequestRevertAPIView.as_view(),
        name="api_store_edit_request_revert",
    ),
]
