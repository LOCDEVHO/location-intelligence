from django.shortcuts import render
from django.views import View

from apps.accounts.mixins import AdminOrSuperadminRequiredMixin


class MasterBukaTokoPlaceholderView(AdminOrSuperadminRequiredMixin, View):
    """Placeholder modul Master Buka Toko (dijadwalkan di Phase 5)."""
    sub_title = "Master Buka Toko"

    def get(self, request):
        return render(request, "master_buka_toko/index.html", {"sub_title": self.sub_title})