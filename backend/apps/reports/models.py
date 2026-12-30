from django.db import models


class NsaUnderCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    sort_order = models.IntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = "nsa_under_category"
        ordering = ["sort_order", "name"]
        verbose_name = "NSA Under Category"
        verbose_name_plural = "NSA Under Categories"

    def __str__(self) -> str:
        return self.name


class NsaPublishSession(models.Model):
    published_at = models.DateTimeField(auto_now_add=True, db_index=True)
    published_by_nik = models.BigIntegerField(db_index=True)
    bulan_go_list = models.JSONField(default=list)
    periode_evaluasi = models.DateField(null=True, blank=True)
    periode_spd_monthly = models.DateField()
    periode_spd_weekly = models.DateField(null=True, blank=True)
    periode_spd_weekly_list = models.JSONField(default=list)
    periode_pnl = models.DateField()
    pdf_storage_path = models.CharField(max_length=255, blank=True, default="")
    xlsx_storage_path = models.CharField(max_length=255, blank=True, default="")
    artifact_status = models.CharField(max_length=20, default="PENDING", db_index=True)
    is_active = models.BooleanField(default=False, db_index=True)

    class Meta:
        managed = True
        db_table = "nsa_publish_session"
        ordering = ["-published_at", "-id"]
        verbose_name = "NSA Publish Session"
        verbose_name_plural = "NSA Publish Sessions"

    def __str__(self) -> str:
        return f"Session #{self.id} ({self.published_at:%Y-%m-%d %H:%M})"


class NsaUnderStore(models.Model):
    session = models.ForeignKey(
        NsaPublishSession,
        on_delete=models.CASCADE,
        related_name="under_stores",
    )
    cabang = models.CharField(max_length=30, db_index=True)
    kdtk = models.CharField(max_length=30, db_index=True)
    nama_toko = models.CharField(max_length=200)
    tgl_go = models.DateField(null=True, blank=True)
    spdrab = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    spd = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    perf_pct = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    range_bucket = models.CharField(max_length=5, db_index=True)
    cat = models.CharField(max_length=10, default="UNDER", db_index=True)
    pnl = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    category = models.ForeignKey(
        NsaUnderCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="under_stores",
    )
    penjelasan_action_plan = models.TextField(blank=True, default="")
    updated_by_nik = models.BigIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = True
        db_table = "nsa_under_store"
        ordering = ["cabang", "kdtk"]
        unique_together = (("session", "kdtk"),)
        verbose_name = "NSA Under Store"
        verbose_name_plural = "NSA Under Stores"

    def __str__(self) -> str:
        return f"[{self.session_id}] {self.kdtk} - {self.nama_toko}"


class NsaInvestmentSession(models.Model):
    published_at = models.DateTimeField(auto_now=True, db_index=True)
    published_by_nik = models.BigIntegerField(db_index=True)
    periode_evaluasi = models.DateField(unique=True)
    periode_pnl = models.DateField()
    bulan_go_list = models.JSONField(default=list)
    pdf_storage_path = models.CharField(max_length=255, blank=True, default="")
    xlsx_storage_path = models.CharField(max_length=255, blank=True, default="")
    artifact_status = models.CharField(max_length=20, default="PENDING", db_index=True)

    class Meta:
        managed = True
        db_table = "nsa_investment_session"
        ordering = ["-periode_evaluasi", "-id"]
        verbose_name = "NSA Investment Session"
        verbose_name_plural = "NSA Investment Sessions"

    def __str__(self) -> str:
        return f"Investment Session #{self.id} ({self.periode_evaluasi:%Y-%m})"
