from datetime import date
from rest_framework import serializers
from apps.master_toko.models import ResumePerformance


def _parse_periode_month(value) -> date:
    """
    Menerima string 'YYYY-MM' atau 'YYYY-MM-DD' dan menormalisasinya menjadi date(YYYY, MM, 1).
    """
    if isinstance(value, date):
        return date(value.year, value.month, 1)
    raw = str(value or "").strip()
    parts = raw.split("-")
    if len(parts) not in (2, 3):
        raise serializers.ValidationError("Format periode harus YYYY-MM atau YYYY-MM-01.")
    try:
        year = int(parts[0])
        month = int(parts[1])
        return date(year, month, 1)
    except ValueError as exc:
        raise serializers.ValidationError("Nilai tahun atau bulan periode tidak valid.") from exc


class ResumePerformanceSerializer(serializers.ModelSerializer):
    periode_display = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ResumePerformance
        fields = [
            "id",
            "periode",
            "periode_display",
            "perf",
            "updated_by_id",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_by_id", "updated_at"]

    def get_periode_display(self, obj):
        return obj.periode.strftime("%Y-%m") if obj.periode else None


class ResumePerformanceUpsertSerializer(serializers.Serializer):
    periode = serializers.CharField(required=True)
    perf = serializers.DecimalField(max_digits=6, decimal_places=2, required=True)

    def validate_periode(self, value):
        return _parse_periode_month(value)


class StoreLocationUpdateSerializer(serializers.Serializer):
    branch_id = serializers.CharField(max_length=10, required=False, allow_blank=False)
    status = serializers.ChoiceField(
        choices=["ACTIVE", "INACTIVE", "CLOSED"],
        required=False,
    )
    province = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    regency = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    district = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    village = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)


class StoreProfileUpdateSerializer(serializers.Serializer):
    store_name = serializers.CharField(max_length=255, required=False, allow_blank=False)
    is_current = serializers.BooleanField(required=False)
    store_format = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    store_type = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    subclass = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    domain = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    subdomain = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    socioclass = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    dc = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    spdrab = serializers.FloatField(required=False, allow_null=True)
    spdrab_dry = serializers.FloatField(required=False, allow_null=True)
    spdrab_coffee = serializers.FloatField(required=False, allow_null=True)
    spdrab_noncoffee = serializers.FloatField(required=False, allow_null=True)
    tglbuka = serializers.DateField(required=False, allow_null=True)
    tglpkm = serializers.DateField(required=False, allow_null=True)
    tgltutup = serializers.DateField(required=False, allow_null=True)
    modis = serializers.IntegerField(required=False, allow_null=True)
    cooler = serializers.IntegerField(required=False, allow_null=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Tambahkan field 'class' secara dinamis karena 'class' adalah reserved keyword Python
        self.fields["class"] = serializers.CharField(
            max_length=50, required=False, allow_blank=True, allow_null=True
        )


class AdminStorePatchSerializer(serializers.Serializer):
    location = StoreLocationUpdateSerializer(required=False)
    profile = StoreProfileUpdateSerializer(required=False)

    def validate(self, attrs):
        if not attrs.get("location") and not attrs.get("profile"):
            raise serializers.ValidationError("Payload harus menyertakan bagian 'location' dan/atau 'profile'.")
        return attrs


class SpdCsvUploadSerializer(serializers.Serializer):
    csv_file = serializers.FileField(required=True)
    periode = serializers.CharField(required=True)
    col_kdtk = serializers.CharField(required=False, default="E")
    col_spd = serializers.CharField(required=False, allow_blank=True, default="")
    col_spd_dry = serializers.CharField(required=False, allow_blank=True, default="")
    col_spd_coffee = serializers.CharField(required=False, allow_blank=True, default="")
    col_spd_noncoffee = serializers.CharField(required=False, allow_blank=True, default="")
    col_std = serializers.CharField(required=False, allow_blank=True, default="")
    col_apc = serializers.CharField(required=False, allow_blank=True, default="")
    col_gm = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_periode(self, value):
        return _parse_periode_month(value)

    def validate(self, attrs):
        metric_keys = [
            "col_spd",
            "col_spd_dry",
            "col_spd_coffee",
            "col_spd_noncoffee",
            "col_std",
            "col_apc",
            "col_gm",
        ]
        if not any((attrs.get(k) or "").strip() for k in metric_keys):
            raise serializers.ValidationError(
                "Pilih minimal 1 kolom metrik SPD (SPD Total, SPD Dry, SPD Coffee, SPD Non-Coffee, STD, APC, atau GM)."
            )
        return attrs


class SpdWeeklyCsvUploadSerializer(serializers.Serializer):
    csv_file = serializers.FileField(required=True)
    periode = serializers.DateField(required=True)
    col_kdtk = serializers.CharField(required=False, default="A")
    col_spd = serializers.CharField(required=True)

    def validate_col_spd(self, value):
        if not (value or "").strip():
            raise serializers.ValidationError("Kolom SPD wajib diisi untuk upload SPD Weekly.")
        return value.strip()


class PnlCsvUploadSerializer(serializers.Serializer):
    csv_file = serializers.FileField(required=True)
    periode = serializers.CharField(required=True)
    col_kdtk = serializers.CharField(required=False, default="E")
    col_pnl = serializers.CharField(required=False, allow_blank=True, default="")
    col_ebit = serializers.CharField(required=False, allow_blank=True, default="")
    col_ebitda = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_periode(self, value):
        return _parse_periode_month(value)

    def validate(self, attrs):
        metric_keys = ["col_pnl", "col_ebit", "col_ebitda"]
        if not any((attrs.get(k) or "").strip() for k in metric_keys):
            raise serializers.ValidationError(
                "Pilih minimal 1 kolom metrik P&L (Net P&L, EBIT, atau EBITDA)."
            )
        return attrs


# ==============================================================================
# TAHAP 6.1: SERIALIZERS SIKLUS HIDUP TOKO (TOKO BARU, TUTUP, MUTASI KDTK)
# ==============================================================================
class NewStoreCsvUploadSerializer(serializers.Serializer):
    csv_file = serializers.FileField(required=True)
    col_kdtk = serializers.CharField(required=True)
    col_branch_id = serializers.CharField(required=True)
    col_store_name = serializers.CharField(required=True)

    # Opsional Lokasi & Koordinat
    col_province = serializers.CharField(required=False, allow_blank=True, default="")
    col_regency = serializers.CharField(required=False, allow_blank=True, default="")
    col_district = serializers.CharField(required=False, allow_blank=True, default="")
    col_village = serializers.CharField(required=False, allow_blank=True, default="")
    col_latitude = serializers.CharField(required=False, allow_blank=True, default="")
    col_longitude = serializers.CharField(required=False, allow_blank=True, default="")

    # Opsional Profil, Klasifikasi & RAB
    col_branch_name = serializers.CharField(required=False, allow_blank=True, default="")
    col_dc = serializers.CharField(required=False, allow_blank=True, default="")
    col_store_format = serializers.CharField(required=False, allow_blank=True, default="")
    col_class = serializers.CharField(required=False, allow_blank=True, default="")
    col_subclass = serializers.CharField(required=False, allow_blank=True, default="")
    col_domain = serializers.CharField(required=False, allow_blank=True, default="")
    col_subdomain = serializers.CharField(required=False, allow_blank=True, default="")
    col_socioclass = serializers.CharField(required=False, allow_blank=True, default="")
    col_store_type = serializers.CharField(required=False, allow_blank=True, default="")
    col_modis = serializers.CharField(required=False, allow_blank=True, default="")
    col_cooler = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab_dry = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab_coffee = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab_noncoffee = serializers.CharField(required=False, allow_blank=True, default="")
    col_tglbuka = serializers.CharField(required=False, allow_blank=True, default="")
    col_tglpkm = serializers.CharField(required=False, allow_blank=True, default="")
    col_tokobaru = serializers.CharField(required=False, allow_blank=True, default="")

    # Opsional Dimensi Fisik & Utilitas
    col_bentuk_bangunan = serializers.CharField(required=False, allow_blank=True, default="")
    col_area_digunakan = serializers.CharField(required=False, allow_blank=True, default="")
    col_daya_listrik_watt = serializers.CharField(required=False, allow_blank=True, default="")
    col_jumlah_lantai = serializers.CharField(required=False, allow_blank=True, default="")
    col_lebar_tanah_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_panjang_tanah_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_tanah_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_lebar_bangunan_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_panjang_bangunan_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_bangunan_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_lebar_sales_area_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_panjang_sales_area_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_sales_area_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_gudang_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_parkir_m2 = serializers.CharField(required=False, allow_blank=True, default="")


class CloseStoreCsvUploadSerializer(serializers.Serializer):
    csv_file = serializers.FileField(required=True)
    col_kdtk = serializers.CharField(required=True)
    col_tgltutup = serializers.CharField(required=False, allow_blank=True, default="")
    col_tokotutup = serializers.CharField(required=False, allow_blank=True, default="")


class MutateStoreCsvUploadSerializer(serializers.Serializer):
    csv_file = serializers.FileField(required=True)
    col_kdtk_old = serializers.CharField(required=True)
    col_kdtk_new = serializers.CharField(required=True)

    # Opsional Atribut Baru (jika kosong/NULL akan mewarisi nilai kdtk_old)
    col_branch_name = serializers.CharField(required=False, allow_blank=True, default="")
    col_dc = serializers.CharField(required=False, allow_blank=True, default="")
    col_store_name = serializers.CharField(required=False, allow_blank=True, default="")
    col_store_format = serializers.CharField(required=False, allow_blank=True, default="")
    col_class = serializers.CharField(required=False, allow_blank=True, default="")
    col_subclass = serializers.CharField(required=False, allow_blank=True, default="")
    col_domain = serializers.CharField(required=False, allow_blank=True, default="")
    col_subdomain = serializers.CharField(required=False, allow_blank=True, default="")
    col_socioclass = serializers.CharField(required=False, allow_blank=True, default="")
    col_store_type = serializers.CharField(required=False, allow_blank=True, default="")
    col_modis = serializers.CharField(required=False, allow_blank=True, default="")
    col_cooler = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab_dry = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab_coffee = serializers.CharField(required=False, allow_blank=True, default="")
    col_spdrab_noncoffee = serializers.CharField(required=False, allow_blank=True, default="")
    col_tglbuka = serializers.CharField(required=False, allow_blank=True, default="")
    col_tglpkm = serializers.CharField(required=False, allow_blank=True, default="")
    col_mutasiin = serializers.CharField(required=False, allow_blank=True, default="")
    col_mutasiout = serializers.CharField(required=False, allow_blank=True, default="")
    col_bentuk_bangunan = serializers.CharField(required=False, allow_blank=True, default="")
    col_area_digunakan = serializers.CharField(required=False, allow_blank=True, default="")
    col_daya_listrik_watt = serializers.CharField(required=False, allow_blank=True, default="")
    col_jumlah_lantai = serializers.CharField(required=False, allow_blank=True, default="")
    col_lebar_tanah_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_panjang_tanah_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_tanah_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_lebar_bangunan_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_panjang_bangunan_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_bangunan_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_lebar_sales_area_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_panjang_sales_area_m = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_sales_area_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_gudang_m2 = serializers.CharField(required=False, allow_blank=True, default="")
    col_luas_parkir_m2 = serializers.CharField(required=False, allow_blank=True, default="")
