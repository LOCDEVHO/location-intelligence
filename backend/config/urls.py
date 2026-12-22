from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import include, path, re_path
from django.views.generic import TemplateView


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "location-intelligence"})


urlpatterns = [
    path("api/v1/health/", health_check, name="api_health"),
    path("api/v1/", include("apps.accounts.api_urls")),
    path("api/v1/", include("apps.dashboard.api_urls")),
    path("api/v1/", include("apps.master_toko.api_urls")),
    path("api/v1/", include("apps.master_buka_toko.api_urls")),
    path("api/v1/reports/", include("apps.reports.api_urls")),
    path("api/v1/war-room/", include("apps.war_room.api_urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("master-toko/", include("apps.master_toko.urls")),
    path("master-buka-toko/", include("apps.master_buka_toko.urls")),
]

# Jika frontend/dist/index.html sudah dibuild (produksi), layani seluruh rute React SPA
if (settings.FRONTEND_DIST_DIR / "index.html").exists():
    urlpatterns += [
        re_path(
            r"^(?!api/|static/|assets/).*$",
            TemplateView.as_view(template_name="index.html"),
            name="spa_fallback",
        ),
    ]
else:
    urlpatterns += [
        path("", lambda request: redirect("dashboard:resume"), name="root"),
    ]
