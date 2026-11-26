from datetime import date
from django import forms
from apps.master_toko.models import Branch, ResumePerformance, StoreLocation, StoreProfile


class ResumePerformanceForm(forms.ModelForm):
    class Meta:
        model = ResumePerformance
        fields = ["periode", "perf"]
        widgets = {
            "periode": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "w-full rounded-lg border-slate-300 text-sm focus:border-blue-500 focus:ring-blue-500",
                }
            ),
            "perf": forms.NumberInput(
                attrs={
                    "step": "0.01",
                    "placeholder": "Contoh: 67.50",
                    "class": "w-full rounded-lg border-slate-300 text-sm focus:border-blue-500 focus:ring-blue-500",
                }
            ),
        }

    def clean_periode(self):
        val = self.cleaned_data["periode"]
        # Paksa selalu tanggal 1 setiap bulan agar konsisten dengan struktur periode
        return date(val.year, val.month, 1)


class StoreUpdateForm(forms.Form):
    """Form gabungan untuk mengedit atribut utama StoreProfile & StoreLocation."""

    STATUS_CHOICES = [
        ("ACTIVE", "ACTIVE"),
        ("INACTIVE", "INACTIVE"),
        ("CLOSED", "CLOSED"),
    ]

    # StoreLocation fields
    branch_id = forms.ModelChoiceField(
        queryset=Branch.objects.all().order_by("branch_id"),
        required=True,
        label="Cabang (Branch)",
    )
    status = forms.ChoiceField(choices=STATUS_CHOICES, label="Status Lokasi")
    province = forms.CharField(max_length=100, required=False, label="Provinsi")
    regency = forms.CharField(max_length=100, required=False, label="Kota / Kabupaten")
    district = forms.CharField(max_length=100, required=False, label="Kecamatan")
    village = forms.CharField(max_length=100, required=False, label="Kelurahan / Desa")

    # StoreProfile fields
    store_name = forms.CharField(max_length=200, required=True, label="Nama Toko")
    is_current = forms.BooleanField(required=False, label="Toko Aktif Saat Ini (is_current)")
    store_format = forms.CharField(max_length=50, required=False, label="Format Toko")
    store_class = forms.CharField(max_length=50, required=False, label="Class")
    subclass = forms.CharField(max_length=50, required=False, label="Subclass")
    dc = forms.CharField(max_length=50, required=False, label="DC")
    spdrab = forms.FloatField(required=False, label="SPD RAB Total")
    spdrab_dry = forms.FloatField(required=False, label="SPD RAB Dry")
    spdrab_coffee = forms.FloatField(required=False, label="SPD RAB Coffee")
    spdrab_noncoffee = forms.FloatField(required=False, label="SPD RAB Non-Coffee")
    tglbuka = forms.DateField(
        required=False,
        label="Tanggal Buka",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    tgltutup = forms.DateField(
        required=False,
        label="Tanggal Tutup",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        base_cls = "w-full rounded-lg border-slate-300 text-sm focus:border-blue-500 focus:ring-blue-500"
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            else:
                field.widget.attrs["class"] = base_cls


class SpdCsvUploadForm(forms.Form):
    csv_file = forms.FileField(
        label="File CSV SPD (1 Periode)",
        help_text="Format .csv (delimiter koma atau titik koma). Default kolom sesuai template Cutoff Sales: E=KDTK, S=APC, T=SPD, V=STD.",
    )
    periode = forms.DateField(
        label="Periode SPD (Tanggal Awal Bulan)",
        widget=forms.DateInput(attrs={"type": "date"}),
        help_text="Otomatis dinormalisasi ke tanggal 1 (contoh: 2026-10-01).",
    )
    col_kdtk = forms.CharField(max_length=5, initial="E", label="Kolom KDTK")
    col_spd = forms.CharField(max_length=5, initial="T", label="Kolom SPD")
    col_std = forms.CharField(max_length=5, initial="V", label="Kolom STD")
    col_apc = forms.CharField(max_length=5, initial="S", label="Kolom APC")
    col_spd_dry = forms.CharField(max_length=5, required=False, label="Kolom SPD Dry (Opsional)")
    col_spd_coffee = forms.CharField(max_length=5, required=False, label="Kolom SPD Coffee (Opsional)")
    col_spd_noncoffee = forms.CharField(max_length=5, required=False, label="Kolom SPD Non-Coffee (Opsional)")
    col_gm = forms.CharField(max_length=5, required=False, label="Kolom GM (Opsional)")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        base_cls = "w-full rounded-lg border-slate-300 text-sm focus:border-blue-500 focus:ring-blue-500"
        for name, field in self.fields.items():
            if name == "csv_file":
                field.widget.attrs["class"] = (
                    "block w-full text-sm text-slate-600 file:mr-4 file:py-2 file:px-4 "
                    "file:rounded-lg file:border-0 file:text-sm file:font-semibold "
                    "file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                )
            else:
                field.widget.attrs["class"] = base_cls