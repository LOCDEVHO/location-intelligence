from django.urls import path

from apps.master_toko.views import (
    MasterTokoAdminResumeView,
    MasterTokoAdminSpdView,
    MasterTokoAdminStoreView,
    StoreOverviewView,
)

app_name = "master_toko"

urlpatterns = [
    path("overview/", StoreOverviewView.as_view(), name="store_overview"),
    path("admin/resume/", MasterTokoAdminResumeView.as_view(), name="admin_resume"),
    path("admin/store/", MasterTokoAdminStoreView.as_view(), name="admin_store"),
    path("admin/spd/", MasterTokoAdminSpdView.as_view(), name="admin_spd"),
]