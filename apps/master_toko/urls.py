from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import path

from apps.master_toko.views import (
    MasterTokoAdminResumeView,
    MasterTokoAdminSpdView,
    MasterTokoAdminStoreView,
)

app_name = "master_toko"


@login_required
def store_overview(request):
    return render(request, "master_toko/index.html")


urlpatterns = [
    path("", login_required(lambda request: redirect("master_toko:store_overview")), name="index"),
    path("overview/", store_overview, name="store_overview"),
    path("admin/resume/", MasterTokoAdminResumeView.as_view(), name="admin_resume"),
    path("admin/store/", MasterTokoAdminStoreView.as_view(), name="admin_store"),
    path("admin/spd/", MasterTokoAdminSpdView.as_view(), name="admin_spd"),
]