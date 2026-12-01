from rest_framework import serializers

from apps.master_buka_toko.models import BankUlok, Ebt, GrandMap, SyncBatchLog


class GrandMapSerializer(serializers.ModelSerializer):
    class Meta:
        model = GrandMap
        fields = [
            "kode_gm",
            "locam",
            "cab",
            "nama_grand_map",
            "kota_kab",
            "kecamatan",
            "desa_kelurahan",
            "koordinat",
            "domain",
            "perijinan",
            "epipoint",
            "coding",
            "revisi_coding",
            "evaluasi_am_ho",
            "keterangan_am_dari_ho",
            "keterangan_am_cabang",
            "on_am_off_am",
            "progress",
            "on_off_gm",
            "nama_ulok",
            "r_f",
            "bentuk_lahan",
            "koordinat_ulok",
            "jarak_m",
            "kdtk",
            "nama_toko",
            "manager",
            "supervisor",
            "surveyor_finder",
            "surveyor_finder_2",
            "updated_at",
        ]


class BankUlokSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankUlok
        fields = [
            "id",
            "kode_ulok",
            "kode_gm",
            "cab",
            "locam",
            "nama_ulok",
            "r_f",
            "bentuk_lahan",
            "luas_tanah_m2",
            "luas_bangunan_m2",
            "lebar_toko_m",
            "koordinat",
            "jarak_gm_m",
            "status_ulok",
            "keterangan",
            "updated_at",
        ]


class EbtSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ebt
        fields = [
            "id",
            "kode_ulok",
            "kode_gm",
            "kode_toko",
            "nama_toko",
            "reg",
            "loc_sm",
            "rlm",
            "locam",
            "kode_dc",
            "cab",
            "r_f",
            "type_toko",
            "modul_coffee",
            "lokasi_corporate",
            "bentuk_bangunan",
            "provinsi",
            "kab_kota",
            "nama_kota_kab",
            "kec",
            "kel",
            "koordinat_lokasi",
            "domain",
            "ilc",
            "investasi",
            "spd",
            "std",
            "apc",
            "margin",
            "coding",
            "spl",
            "legalitas",
            "pra_proposal",
            "progres_proposal",
            "tahapan",
            "bulan_go",
            "tahun",
            "tgl_dapat_ulok",
            "tgl_estimasi_go",
            "tgl_realisasi_go",
            "on_off_gm",
            "keterangan",
            "nama_svy_finder_1",
            "nama_spv_finder",
            "nama_analis_sewa_1",
            "nama_manager",
            "updated_at",
        ]


class SyncBatchLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncBatchLog
        fields = [
            "id",
            "started_at",
            "finished_at",
            "triggered_by",
            "schedule_mode",
            "status",
            "gm_upserted",
            "gm_skipped",
            "ulok_upserted",
            "ulok_skipped",
            "ebt_upserted",
            "ebt_skipped",
            "notes",
        ]
