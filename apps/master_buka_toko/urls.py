from django.urls import path

from apps.master_buka_toko.views import MasterBukaTokoPlaceholderView

app_name = "master_buka_toko"

urlpatterns = [
    path("edit/", MasterBukaTokoPlaceholderView.as_view(sub_title="Edit Calon Toko"), name="edit"),
    path("update/", MasterBukaTokoPlaceholderView.as_view(sub_title="Update Progres / Sync"), name="update"),
]