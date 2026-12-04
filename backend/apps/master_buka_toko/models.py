from django.db import models


class GrandMap(models.Model):
    kode_gm = models.CharField(max_length=50, primary_key=True)
    locam = models.CharField(max_length=30, null=True, blank=True)
    cab = models.CharField(max_length=30, null=True, blank=True)
    nama_grand_map = models.CharField(max_length=255)
    kota_kab = models.CharField(max_length=100, null=True, blank=True)
    kecamatan = models.CharField(max_length=100, null=True, blank=True)
    desa_kelurahan = models.CharField(max_length=100, null=True, blank=True)
    koordinat = models.CharField(max_length=100, null=True, blank=True)
    domain = models.CharField(max_length=80, null=True, blank=True)
    perijinan = models.CharField(max_length=30, null=True, blank=True)
    epipoint = models.CharField(max_length=20, null=True, blank=True)
    coding = models.CharField(max_length=20, null=True, blank=True)
    revisi_coding = models.CharField(max_length=20, null=True, blank=True)
    evaluasi_am_ho = models.CharField(max_length=50, null=True, blank=True)
    keterangan_am_dari_ho = models.TextField(null=True, blank=True)
    keterangan_am_cabang = models.TextField(null=True, blank=True)
    on_am_off_am = models.CharField(max_length=30, null=True, blank=True)
    progress = models.CharField(max_length=100, null=True, blank=True)
    on_off_gm = models.CharField(max_length=40, null=True, blank=True)
    nama_ulok = models.CharField(max_length=255, null=True, blank=True)
    r_f = models.CharField(max_length=10, null=True, blank=True)
    bentuk_lahan = models.CharField(max_length=80, null=True, blank=True)
    koordinat_ulok = models.CharField(max_length=100, null=True, blank=True)
    jarak_m = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    kdtk = models.CharField(max_length=20, null=True, blank=True)
    nama_toko = models.CharField(max_length=255, null=True, blank=True)
    manager = models.CharField(max_length=120, null=True, blank=True)
    supervisor = models.CharField(max_length=120, null=True, blank=True)
    surveyor_finder = models.CharField(max_length=120, null=True, blank=True)
    surveyor_finder_2 = models.CharField(max_length=120, null=True, blank=True)
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "gm"
        ordering = ["kode_gm"]

    def __str__(self):
        return f"{self.kode_gm} - {self.nama_grand_map}"


class BankUlok(models.Model):
    id = models.BigAutoField(primary_key=True)
    kode_ulok = models.CharField(max_length=50, unique=True, null=True, blank=True)
    kode_gm = models.CharField(max_length=50, null=True, blank=True)
    cab = models.CharField(max_length=30, null=True, blank=True)
    locam = models.CharField(max_length=30, null=True, blank=True)
    nama_ulok = models.CharField(max_length=255)
    r_f = models.CharField(max_length=10, null=True, blank=True)
    bentuk_lahan = models.CharField(max_length=80, null=True, blank=True)
    luas_tanah_m2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    luas_bangunan_m2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    lebar_toko_m = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    koordinat = models.CharField(max_length=100, null=True, blank=True)
    jarak_gm_m = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status_ulok = models.CharField(max_length=30, null=True, blank=True)
    keterangan = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "bank_ulok"
        ordering = ["-updated_at", "id"]

    def __str__(self):
        return f"{self.kode_ulok or '-'} - {self.nama_ulok}"


class Ebt(models.Model):
    id = models.BigAutoField(primary_key=True)
    kode_ulok = models.CharField(max_length=50, null=True, blank=True)
    kode_gm = models.CharField(max_length=50, null=True, blank=True)
    kode_toko = models.CharField(max_length=20, null=True, blank=True)
    nama_toko = models.CharField(max_length=255)
    reg = models.CharField(max_length=20, null=True, blank=True)
    loc_sm = models.CharField(max_length=30, null=True, blank=True)
    rlm = models.CharField(max_length=30, null=True, blank=True)
    locam = models.CharField(max_length=30, null=True, blank=True)
    kode_dc = models.CharField(max_length=20, null=True, blank=True)
    cab = models.CharField(max_length=30, null=True, blank=True)
    r_f = models.CharField(max_length=10, null=True, blank=True)
    type_toko = models.CharField(max_length=50, null=True, blank=True)
    modul_coffee = models.CharField(max_length=80, null=True, blank=True)
    lokasi_corporate = models.CharField(max_length=80, null=True, blank=True)
    bentuk_bangunan = models.CharField(max_length=80, null=True, blank=True)
    provinsi = models.CharField(max_length=100, null=True, blank=True)
    kab_kota = models.CharField(max_length=30, null=True, blank=True)
    nama_kota_kab = models.CharField(max_length=100, null=True, blank=True)
    kec = models.CharField(max_length=100, null=True, blank=True)
    kel = models.CharField(max_length=100, null=True, blank=True)
    koordinat_lokasi = models.CharField(max_length=100, null=True, blank=True)
    domain = models.CharField(max_length=80, null=True, blank=True)
    ilc = models.CharField(max_length=40, null=True, blank=True)
    investasi = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    spd = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    std = models.IntegerField(null=True, blank=True)
    apc = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    margin = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    coding = models.CharField(max_length=20, null=True, blank=True)
    spl = models.CharField(max_length=30, null=True, blank=True)
    legalitas = models.CharField(max_length=30, null=True, blank=True)
    pra_proposal = models.CharField(max_length=40, null=True, blank=True)
    progres_proposal = models.CharField(max_length=120, null=True, blank=True)
    tahapan = models.CharField(max_length=80, null=True, blank=True)
    bulan_go = models.CharField(max_length=30, null=True, blank=True)
    tahun = models.IntegerField(null=True, blank=True)
    tgl_dapat_ulok = models.DateField(null=True, blank=True)
    tgl_estimasi_go = models.DateField(null=True, blank=True)
    tgl_realisasi_go = models.DateField(null=True, blank=True)
    on_off_gm = models.CharField(max_length=40, null=True, blank=True)
    keterangan = models.TextField(null=True, blank=True)
    nama_svy_finder_1 = models.CharField(max_length=120, null=True, blank=True)
    nama_spv_finder = models.CharField(max_length=120, null=True, blank=True)
    nama_analis_sewa_1 = models.CharField(max_length=120, null=True, blank=True)
    nama_manager = models.CharField(max_length=120, null=True, blank=True)
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "ebt"
        ordering = ["-updated_at", "id"]

    def __str__(self):
        return f"{self.kode_ulok or self.kode_toko or '-'} - {self.nama_toko}"


class SyncBatchLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    triggered_by = models.CharField(max_length=60)
    schedule_mode = models.CharField(max_length=20)
    status = models.CharField(max_length=20)
    gm_upserted = models.IntegerField(default=0)
    gm_skipped = models.IntegerField(default=0)
    ulok_upserted = models.IntegerField(default=0)
    ulok_skipped = models.IntegerField(default=0)
    ebt_upserted = models.IntegerField(default=0)
    ebt_skipped = models.IntegerField(default=0)
    rejected_rows = models.JSONField(default=list)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "sync_batch_log"
        ordering = ["-started_at", "-id"]

    def __str__(self):
        return f"Batch #{self.id} [{self.status}] - {self.started_at}"


class MasterBudget(models.Model):
    pk = models.CompositePrimaryKey("cab", "periode")
    cab = models.CharField(max_length=30)
    periode = models.DateField()
    sm = models.CharField(max_length=30, null=True, blank=True)
    rlm = models.CharField(max_length=30, null=True, blank=True)
    locam = models.CharField(max_length=30, null=True, blank=True)
    budget_net = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "master_budget"
        ordering = ["periode", "cab"]

    def __str__(self):
        return f"BUDGET {self.cab} @ {self.periode}: {self.budget_net}"
