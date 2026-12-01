from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("apps.accounts.api_urls")),
    path("api/v1/", include("apps.dashboard.api_urls")),
    path("api/v1/", include("apps.master_toko.api_urls")),
    path("api/v1/", include("apps.master_buka_toko.api_urls")),
    path("", lambda request: redirect("dashboard:resume"), name="root"),
    path("django-admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("master-toko/", include("apps.master_toko.urls")),
    path("master-buka-toko/", include("apps.master_buka_toko.urls")),
]