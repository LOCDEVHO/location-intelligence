from django.shortcuts import render
from django.urls import path
from django.views import View

from apps.accounts.mixins import AdminOrSuperadminRequiredMixin

app_name = "master_buka_toko"


class MasterBukaTokoEditView(AdminOrSuperadminRequiredMixin, View):
    def get(self, request):
        return render(request, "master_buka_toko/index.html", {"sub_title": "Edit Calon Toko"})


class MasterBukaTokoUpdateView(AdminOrSuperadminRequiredMixin, View):
    def get(self, request):
        return render(request, "master_buka_toko/index.html", {"sub_title": "Update Progres / Sync"})


urlpatterns = [
    path("edit/", MasterBukaTokoEditView.as_view(), name="edit"),
    path("update/", MasterBukaTokoUpdateView.as_view(), name="update"),
]