from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from apps.accounts.mixins import AdminOrSuperadminRequiredMixin
from apps.master_toko.forms import ResumePerformanceForm, SpdCsvUploadForm, StoreUpdateForm
from apps.master_toko.models import Branch, FactSpdMonthly, ResumePerformance, StoreProfile
from apps.master_toko.services.bulk_csv_updater import process_spd_csv_upload


from django.contrib.auth.mixins import LoginRequiredMixin


class StoreOverviewView(LoginRequiredMixin, View):
    """Halaman Store Overview (Peta & Daftar Toko)."""

    def get(self, request):
        return render(request, "dashboard/index.html", {"section_title": "Master Toko — Store Overview"})

class MasterTokoAdminResumeView(AdminOrSuperadminRequiredMixin, View):
    """Sub-menu 1: Input & Manajemen ResumePerformance (SQLite default)."""

    template_name = "master_toko/admin_resume.html"

    def _context(self, request, form=None):
        edit_id = request.GET.get("edit")
        editing_obj = ResumePerformance.objects.filter(pk=edit_id).first() if edit_id else None
        if form is None:
            form = ResumePerformanceForm(instance=editing_obj)
        return {
            "resume_form": form,
            "editing_resume": editing_obj,
            "resume_list": ResumePerformance.objects.all().order_by("-periode"),
        }

    def get(self, request):
        return render(request, self.template_name, self._context(request))

    def post(self, request):
        action = request.POST.get("action")
        if action == "delete_resume":
            obj = get_object_or_404(ResumePerformance, pk=request.POST.get("resume_id"))
            label = f"{obj.periode:%Y-%m}"
            obj.delete()
            messages.success(request, f"Periode {label} berhasil dihapus.")
            return redirect("master_toko:admin_resume")

        form = ResumePerformanceForm(request.POST)
        if form.is_valid():
            p_val = form.cleaned_data["periode"]
            perf_val = form.cleaned_data["perf"]
            _, created = ResumePerformance.objects.update_or_create(
                periode=p_val,
                defaults={"perf": perf_val, "updated_by_id": request.user.nik},
            )
            verb = "ditambahkan" if created else "diperbarui"
            messages.success(request, f"Periode {p_val:%Y-%m} ({perf_val}%) berhasil {verb}.")
            return redirect("master_toko:admin_resume")

        messages.error(request, "Gagal menyimpan data. Periksa kembali input Anda.")
        return render(request, self.template_name, self._context(request, form=form))


class MasterTokoAdminStoreView(AdminOrSuperadminRequiredMixin, View):
    """Sub-menu 2: Pencarian & Modifikasi Master Toko (Supabase master_toko_db)."""

    template_name = "master_toko/admin_store.html"

    def _context(self, request, form=None):
        q_store = request.GET.get("q", "").strip()
        branch_filter = request.GET.get("branch", "").strip()
        selected_kdtk = request.GET.get("kdtk", "").strip()

        stores_qs = StoreProfile.objects.select_related("location", "location__branch").all()
        if q_store:
            stores_qs = stores_qs.filter(
                Q(kdtk__icontains=q_store)
                | Q(store_name__icontains=q_store)
                | Q(location__loc_id__icontains=q_store)
            )
        if branch_filter:
            stores_qs = stores_qs.filter(location__branch_id=branch_filter)

        store_results = stores_qs.order_by("-is_current", "kdtk")[:25] if (q_store or branch_filter) else []
        selected_store = None
        if selected_kdtk:
            selected_store = (
                StoreProfile.objects.select_related("location", "location__branch")
                .filter(kdtk=selected_kdtk)
                .first()
            )
            if selected_store and form is None:
                loc = selected_store.location
                form = StoreUpdateForm(
                    initial={
                        "branch_id": loc.branch_id if loc else None,
                        "status": loc.status if loc else "ACTIVE",
                        "province": loc.province if loc else "",
                        "regency": loc.regency if loc else "",
                        "district": loc.district if loc else "",
                        "village": loc.village if loc else "",
                        "store_name": selected_store.store_name,
                        "is_current": selected_store.is_current,
                        "store_format": selected_store.store_format,
                        "store_class": selected_store.store_class,
                        "subclass": selected_store.subclass,
                        "dc": selected_store.dc,
                        "spdrab": selected_store.spdrab,
                        "spdrab_dry": selected_store.spdrab_dry,
                        "spdrab_coffee": selected_store.spdrab_coffee,
                        "spdrab_noncoffee": selected_store.spdrab_noncoffee,
                        "tglbuka": selected_store.tglbuka,
                        "tgltutup": selected_store.tgltutup,
                    }
                )

        return {
            "branches": Branch.objects.all().order_by("branch_id"),
            "q_store": q_store,
            "branch_filter": branch_filter,
            "store_results": store_results,
            "selected_store": selected_store,
            "store_form": form,
        }

    def get(self, request):
        return render(request, self.template_name, self._context(request))

    def post(self, request):
        kdtk = request.POST.get("kdtk", "").strip()
        store = get_object_or_404(StoreProfile.objects.select_related("location"), kdtk=kdtk)
        form = StoreUpdateForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            now_ts = timezone.now()
            with transaction.atomic(using="master_toko_db"):
                if store.location:
                    loc = store.location
                    loc.branch = cd["branch_id"]
                    loc.status = cd["status"]
                    loc.province = cd["province"] or None
                    loc.regency = cd["regency"] or None
                    loc.district = cd["district"] or None
                    loc.village = cd["village"] or None
                    loc.updated_by_id = request.user.nik
                    loc.updated_at = now_ts
                    loc.save(
                        using="master_toko_db",
                        update_fields=[
                            "branch", "status", "province", "regency",
                            "district", "village", "updated_by_id", "updated_at",
                        ],
                    )

                store.branch_name = cd["branch_id"].name
                store.store_name = cd["store_name"]
                store.is_current = cd["is_current"]
                store.store_format = cd["store_format"] or None
                store.store_class = cd["store_class"] or None
                store.subclass = cd["subclass"] or None
                store.dc = cd["dc"] or None
                store.spdrab = cd["spdrab"]
                store.spdrab_dry = cd["spdrab_dry"]
                store.spdrab_coffee = cd["spdrab_coffee"]
                store.spdrab_noncoffee = cd["spdrab_noncoffee"]
                store.tglbuka = cd["tglbuka"]
                store.tgltutup = cd["tgltutup"]
                store.updated_by_id = request.user.nik
                store.updated_at = now_ts
                store.save(
                    using="master_toko_db",
                    update_fields=[
                        "branch_name", "store_name", "is_current", "store_format",
                        "store_class", "subclass", "dc", "spdrab", "spdrab_dry",
                        "spdrab_coffee", "spdrab_noncoffee", "tglbuka", "tgltutup",
                        "updated_by_id", "updated_at",
                    ],
                )

            messages.success(request, f"Data toko {store.kdtk} ({store.store_name}) berhasil diperbarui.")
            return redirect(f"{request.path}?q={store.kdtk}&kdtk={store.kdtk}")

        messages.error(request, "Gagal memperbarui data toko. Periksa input Anda.")
        return render(request, self.template_name, self._context(request, form=form))


class MasterTokoAdminSpdView(AdminOrSuperadminRequiredMixin, View):
    """Sub-menu 3: Upload CSV Bulk Upsert fact_spd_monthly (1 Periode)."""

    template_name = "master_toko/admin_spd.html"

    def _context(self, form=None):
        latest_spd_period = (
            FactSpdMonthly.objects.order_by("-periode").values_list("periode", flat=True).first()
        )
        return {
            "spd_form": form or SpdCsvUploadForm(),
            "latest_spd_period": latest_spd_period,
        }

    def get(self, request):
        return render(request, self.template_name, self._context())

    def post(self, request):
        form = SpdCsvUploadForm(request.POST, request.FILES)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                stats = process_spd_csv_upload(
                    uploaded_file=cd["csv_file"],
                    periode=cd["periode"],
                    col_kdtk=cd["col_kdtk"],
                    col_spd=cd["col_spd"],
                    col_std=cd["col_std"],
                    col_apc=cd["col_apc"],
                    col_spd_dry=cd.get("col_spd_dry") or "",
                    col_spd_coffee=cd.get("col_spd_coffee") or "",
                    col_spd_noncoffee=cd.get("col_spd_noncoffee") or "",
                    col_gm=cd.get("col_gm") or "",
                )
                messages.success(
                    request,
                    f"Upload SPD periode {stats['periode']:%Y-%m} sukses! "
                    f"{stats['processed_rows']:,} baris di-upsert (duplikat dihapus: {stats['duplicates_removed']:,}).",
                )
                return redirect("master_toko:admin_spd")
            except Exception as exc:
                messages.error(request, f"Gagal memproses CSV SPD: {exc}")
        else:
            messages.error(request, "Form upload tidak valid. Pastikan file CSV dan periode terisi.")

        return render(request, self.template_name, self._context(form=form))