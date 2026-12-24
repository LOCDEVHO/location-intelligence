from django.db import models


class WarRoomPublishSession(models.Model):
    publish_date = models.DateField(db_index=True)
    region = models.CharField(max_length=30, db_index=True)
    periode_spd_monthly = models.DateField()
    periode_pnl = models.DateField()
    published_by_nik = models.BigIntegerField(db_index=True)
    is_active = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = "war_room_publish_session"
        ordering = ["-publish_date", "-id"]
        verbose_name = "War Room Publish Session"
        verbose_name_plural = "War Room Publish Sessions"

    def __str__(self) -> str:
        return f"WR #{self.id} {self.region} ({self.publish_date})"


class WarRoomBranchSession(models.Model):
    class StatusChoices(models.TextChoices):
        REVIEW = "REVIEW", "Review"
        RELEASED = "RELEASED", "Released"

    session = models.ForeignKey(
        WarRoomPublishSession,
        on_delete=models.CASCADE,
        related_name="branch_sessions",
    )
    cabang = models.CharField(max_length=30, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.REVIEW,
        db_index=True,
    )
    pdf_storage_path = models.CharField(max_length=255, blank=True, default="")
    xlsx_storage_path = models.CharField(max_length=255, blank=True, default="")
    released_by_nik = models.BigIntegerField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = "war_room_branch_session"
        ordering = ["-session__publish_date", "cabang"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "cabang"],
                name="uq_war_room_branch_session_cabang",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["REVIEW", "RELEASED"]),
                name="chk_war_room_branch_session_status",
            ),
        ]
        verbose_name = "War Room Branch Session"
        verbose_name_plural = "War Room Branch Sessions"

    def __str__(self) -> str:
        return f"[{self.session_id}] {self.cabang} ({self.status})"


class WarRoomStore(models.Model):
    class StatusChoices(models.TextChoices):
        NOT_SUBMITTED = "NOT_SUBMITTED", "Not Submitted"
        SUBMITTED = "SUBMITTED", "Submitted"

    branch_session = models.ForeignKey(
        WarRoomBranchSession,
        on_delete=models.CASCADE,
        related_name="stores",
    )
    kdtk = models.CharField(max_length=20, db_index=True)
    nama_toko = models.CharField(max_length=200)
    tgl_go = models.DateField(null=True, blank=True)
    jenis_bangunan = models.CharField(max_length=100, null=True, blank=True)
    harga_sewa = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    gps = models.CharField(max_length=100, null=True, blank=True)
    sewa_akhir = models.DateField(null=True, blank=True)
    investasi = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    spdrab = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    spd = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    pnl = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    pnl_12bulan = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    # Inputan Cabang
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.NOT_SUBMITTED,
        db_index=True,
    )
    foto_toko_path = models.CharField(max_length=255, blank=True, default="")
    evaluasi = models.TextField(blank=True, default="")
    gps_bulan = models.PositiveIntegerField(null=True, blank=True)
    foto_kompetitor_path = models.CharField(max_length=255, blank=True, default="")
    nama_kompetitor = models.CharField(max_length=150, blank=True, default="")
    jarak_kompetitor_m = models.IntegerField(null=True, blank=True)
    est_spd_kompetitor = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    submitted_by_nik = models.BigIntegerField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = "war_room_store"
        ordering = ["kdtk"]
        constraints = [
            models.UniqueConstraint(
                fields=["branch_session", "kdtk"],
                name="uq_war_room_store_kdtk",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["NOT_SUBMITTED", "SUBMITTED"]),
                name="chk_war_room_store_status",
            ),
        ]
        verbose_name = "War Room Store"
        verbose_name_plural = "War Room Stores"

    def __str__(self) -> str:
        return f"[{self.branch_session_id}] {self.kdtk} - {self.nama_toko}"
