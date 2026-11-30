from django.urls import path
from apps.master_toko.api_views import StoreDetailAPIView, StoreDirectoryAPIView

urlpatterns = [
    path("stores/", StoreDirectoryAPIView.as_view(), name="api_store_directory"),
    path("stores/<str:kdtk>/", StoreDetailAPIView.as_view(), name="api_store_detail"),
]


from apps.master_toko.api_views import (
    AdminPnlCsvUploadAPIView,
    AdminResumePerformanceDeleteAPIView,
    AdminResumePerformanceListCreateAPIView,
    AdminSpdCsvUploadAPIView,
    AdminStoreDetailUpdateAPIView,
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
        "admin/master-toko/upload-pnl/",
        AdminPnlCsvUploadAPIView.as_view(),
        name="api_admin_upload_pnl",
    ),
]
