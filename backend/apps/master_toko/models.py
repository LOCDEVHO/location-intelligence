from django.db import models


class AuditTrailMixin(models.Model):
    """Abstrak audit trail tanpa Cross-DB ForeignKey (merujuk ke accounts.User.nik)."""

    created_by_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    updated_by_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


class Branch(models.Model):
    branch_id = models.CharField(max_length=20, primary_key=True)
    region = models.CharField(max_length=100, null=True, blank=True)
    name = models.CharField(max_length=150, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "branch"
        ordering = ["branch_id"]

    def __str__(self):
        return f"{self.branch_id} - {self.name or ''}".strip(" -")


class StoreLocation(AuditTrailMixin):
    loc_id = models.CharField(max_length=50, primary_key=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.DO_NOTHING,
        db_column="branch_id",
        related_name="locations",
        null=True,
        blank=True,
    )
    province = models.CharField(max_length=100, null=True, blank=True)
    regency = models.CharField(max_length=100, null=True, blank=True)
    district = models.CharField(max_length=100, null=True, blank=True)
    village = models.CharField(max_length=100, null=True, blank=True)
    # Kolom asli di PostgreSQL: GEOGRAPHY(Point, 4326)
    coordinate = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=30, null=True, blank=True, db_index=True)

    class Meta:
        managed = False
        db_table = "store_location"
        ordering = ["loc_id"]

    def __str__(self):
        return f"{self.loc_id} ({self.branch_id or '-'}) - {self.status or '-'}"


class StoreProfile(AuditTrailMixin):
    kdtk = models.CharField(max_length=20, primary_key=True)
    location = models.ForeignKey(
        StoreLocation,
        on_delete=models.DO_NOTHING,
        db_column="loc_id",
        related_name="profiles",
        null=True,
        blank=True,
    )
    branch_name = models.CharField(max_length=150, null=True, blank=True)
    predecessor = models.CharField(max_length=50, null=True, blank=True)
    is_current = models.BooleanField(default=True, db_index=True)
    dc = models.CharField(max_length=50, null=True, blank=True)
    store_name = models.CharField(max_length=200, null=True, blank=True)
    store_format = models.CharField(max_length=50, null=True, blank=True)
    store_class = models.CharField(max_length=50, db_column="class", null=True, blank=True)
    subclass = models.CharField(max_length=50, null=True, blank=True)
    domain = models.CharField(max_length=100, null=True, blank=True)
    subdomain = models.CharField(max_length=100, null=True, blank=True)
    socioclass = models.CharField(max_length=50, null=True, blank=True)
    store_type = models.CharField(max_length=50, null=True, blank=True)
    modis = models.IntegerField(null=True, blank=True)
    cooler = models.IntegerField(null=True, blank=True)

    # Target SPDRAB
    spdrab = models.FloatField(null=True, blank=True)
    spdrab_dry = models.FloatField(null=True, blank=True)
    spdrab_coffee = models.FloatField(null=True, blank=True)
    spdrab_noncoffee = models.FloatField(null=True, blank=True)

    # Tanggal & Mutasi Operasional
    tglbuka = models.DateField(null=True, blank=True, db_index=True)
    tglpkm = models.DateField(null=True, blank=True)
    tgltutup = models.DateField(null=True, blank=True)
    tokobaru = models.CharField(max_length=50, null=True, blank=True)
    tokotutup = models.CharField(max_length=50, null=True, blank=True)
    mutasiin = models.CharField(max_length=50, null=True, blank=True)
    mutasiout = models.CharField(max_length=50, null=True, blank=True)

    # Dimensi Fisik Bangunan & Lahan
    bentuk_bangunan = models.CharField(max_length=100, null=True, blank=True)
    area_digunakan = models.CharField(max_length=100, null=True, blank=True)
    daya_listrik_watt = models.FloatField(null=True, blank=True)
    jumlah_lantai = models.IntegerField(null=True, blank=True)
    lebar_tanah_m = models.FloatField(null=True, blank=True)
    panjang_tanah_m = models.FloatField(null=True, blank=True)
    luas_tanah_m2 = models.FloatField(null=True, blank=True)
    lebar_bangunan_m = models.FloatField(null=True, blank=True)
    panjang_bangunan_m = models.FloatField(null=True, blank=True)
    luas_bangunan_m2 = models.FloatField(null=True, blank=True)
    lebar_sales_area_m = models.FloatField(null=True, blank=True)
    panjang_sales_area_m = models.FloatField(null=True, blank=True)
    luas_sales_area_m2 = models.FloatField(null=True, blank=True)
    luas_gudang_m2 = models.FloatField(null=True, blank=True)
    luas_parkir_m2 = models.FloatField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "store_profile"
        ordering = ["kdtk"]

    def __str__(self):
        return f"{self.kdtk} - {self.store_name or '-'}"


class FactPnl(models.Model):
    pk = models.CompositePrimaryKey("kdtk", "periode")
    kdtk = models.CharField(max_length=20)
    periode = models.DateField()
    pnl = models.FloatField(null=True, blank=True)
    ebit = models.FloatField(null=True, blank=True)
    ebitda = models.FloatField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "fact_pnl"
        ordering = ["-periode", "kdtk"]

    def __str__(self):
        return f"PNL {self.kdtk} @ {self.periode}"


class FactSpdMonthly(models.Model):
    pk = models.CompositePrimaryKey("kdtk", "periode")
    kdtk = models.CharField(max_length=20)
    periode = models.DateField()
    spd = models.FloatField(null=True, blank=True)
    spd_dry = models.FloatField(null=True, blank=True)
    spd_coffee = models.FloatField(null=True, blank=True)
    spd_noncoffee = models.FloatField(null=True, blank=True)
    std = models.FloatField(null=True, blank=True)
    apc = models.FloatField(null=True, blank=True)
    gm = models.FloatField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "fact_spd_monthly"
        ordering = ["-periode", "kdtk"]

    def __str__(self):
        return f"SPD {self.kdtk} @ {self.periode}"


class ResumePerformance(models.Model):
    """
    Disimpan di database 'default' (SQLite) untuk mencatat target/realisasi
    performa bulanan (Resume) yang diinput Admin/Superadmin.
    """

    periode = models.DateField(unique=True, help_text="Tanggal awal bulan periode (YYYY-MM-01)")
    perf = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        help_text="Persentase performa (contoh: 95.50)",
    )
    updated_by_id = models.BigIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "resume_performance"
        ordering = ["-periode"]

    def __str__(self):
        return f"{self.periode:%Y-%m} : {self.perf}%"

class FactSpdWeekly(models.Model):
    kdtk = models.CharField(max_length=20)
    periode = models.DateField()
    spd = models.FloatField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "fact_spd_weekly"
        unique_together = (("kdtk", "periode"),)

    def __str__(self):
        return f"SPD WEEKLY {self.kdtk} @ {self.periode}"


class FactLease(models.Model):
    pk = models.CompositePrimaryKey("kdtk", "awal_periode_sewa")
    kdtk = models.CharField(max_length=20)
    awal_periode_sewa = models.DateField()
    estimasi_opsi = models.FloatField(null=True, blank=True)
    akhir_periode_sewa = models.DateField(null=True, blank=True)
    ppn = models.FloatField(null=True, blank=True)
    total_investasi_pph = models.FloatField(null=True, blank=True)
    total_investasi_pph_ppn = models.FloatField(null=True, blank=True)
    nilai_sipil = models.FloatField(null=True, blank=True)
    ebitda_investasi = models.FloatField(null=True, blank=True)
    payback = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    jenis_bangunan = models.CharField(max_length=100, null=True, blank=True)
    kepemilikan = models.CharField(max_length=50, null=True, blank=True)
    sewa_per_tahun = models.FloatField(null=True, blank=True)
    sewa_murah = models.FloatField(null=True, blank=True)
    sewa_wajar = models.FloatField(null=True, blank=True)
    sewa_mahal = models.FloatField(null=True, blank=True)
    sipil_murah = models.FloatField(null=True, blank=True)
    sipil_wajar = models.FloatField(null=True, blank=True)
    sipil_mahal = models.FloatField(null=True, blank=True)
    is_current = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = "fact_lease"
        ordering = ["-awal_periode_sewa", "kdtk"]

    def __str__(self):
        return f"LEASE {self.kdtk} @ {self.awal_periode_sewa}"

class StoreEditRequest(models.Model):
    class StatusChoices(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        ALLOWED = "ALLOWED", "Allowed"
        EDITED = "EDITED", "Edited"
        PUBLISHED = "PUBLISHED", "Published"
        REJECTED = "REJECTED", "Rejected"
        REVERTED = "REVERTED", "Reverted"

    ACTIVE_STATUSES = (
        StatusChoices.REQUESTED,
        StatusChoices.ALLOWED,
        StatusChoices.EDITED,
    )
    TERMINAL_STATUSES = (
        StatusChoices.PUBLISHED,
        StatusChoices.REJECTED,
        StatusChoices.REVERTED,
    )

    kdtk = models.CharField(max_length=20, db_index=True)
    loc_id = models.CharField(max_length=50, null=True, blank=True)
    store_name = models.CharField(max_length=200, null=True, blank=True)
    branch_id = models.CharField(max_length=20, db_index=True)
    requester_role = models.CharField(max_length=20)
    requested_by_nik = models.BigIntegerField()
    requested_by_name = models.CharField(max_length=150, null=True, blank=True)
    requested_at = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.REQUESTED,
        db_index=True,
    )
    before_snapshot = models.JSONField(null=True, blank=True)
    draft_payload = models.JSONField(null=True, blank=True)
    changed_fields = models.JSONField(null=True, blank=True)
    reviewed_by_nik = models.BigIntegerField(null=True, blank=True)
    reviewed_by_name = models.CharField(max_length=150, null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    published_by_nik = models.BigIntegerField(null=True, blank=True)
    published_by_name = models.CharField(max_length=150, null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "store_edit_requests"
        ordering = ["-requested_at", "-id"]

    def __str__(self):
        return f"REQ#{self.id} {self.kdtk} ({self.status})"
