# from django.db import models


# class Branch(models.Model):
#     branch_id = models.CharField(primary_key=True)
#     region = models.CharField(blank=True, null=True)
#     name = models.CharField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'branch'

#     def __str__(self):
#         return f"{self.branch_id} - {self.name}"


# class StoreLocation(models.Model):
#     loc_id = models.CharField(primary_key=True)
#     branch = models.ForeignKey(
#         Branch,
#         models.DO_NOTHING,
#         db_column='branch_id',
#         related_name='locations',
#         blank=True,
#         null=True,
#     )
#     province = models.CharField(blank=True, null=True)
#     regency = models.CharField(blank=True, null=True)
#     district = models.CharField(blank=True, null=True)
#     village = models.CharField(blank=True, null=True)
#     coordinate = models.TextField(blank=True, null=True)
#     created_at = models.DateTimeField(blank=True, null=True)
#     status = models.CharField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'store_location'

#     def __str__(self):
#         return f"{self.loc_id} ({self.branch_id})"


# class StoreProfile(models.Model):
#     kdtk = models.CharField(primary_key=True)
#     loc = models.ForeignKey(
#         StoreLocation,
#         models.DO_NOTHING,
#         db_column='loc_id',
#         related_name='profiles',
#         blank=True,
#         null=True,
#     )
#     branch_name = models.CharField(blank=True, null=True)
#     predecessor = models.CharField(blank=True, null=True)
#     is_current = models.BooleanField(blank=True, null=True)
#     dc = models.CharField(blank=True, null=True)
#     store_name = models.CharField(blank=True, null=True)
#     store_format = models.CharField(blank=True, null=True)
#     class_field = models.CharField(db_column='class', blank=True, null=True)
#     subclass = models.CharField(blank=True, null=True)
#     domain = models.CharField(blank=True, null=True)
#     subdomain = models.CharField(blank=True, null=True)
#     socioclass = models.CharField(blank=True, null=True)
#     store_type = models.CharField(blank=True, null=True)
#     modis = models.IntegerField(blank=True, null=True)
#     cooler = models.IntegerField(blank=True, null=True)
#     spdrab = models.FloatField(blank=True, null=True)
#     spdrab_dry = models.FloatField(blank=True, null=True)
#     spdrab_coffee = models.FloatField(blank=True, null=True)
#     spdrab_noncoffee = models.FloatField(blank=True, null=True)
#     tglbuka = models.DateField(blank=True, null=True)
#     tglpkm = models.DateField(blank=True, null=True)
#     tgltutup = models.DateField(blank=True, null=True)
#     tokobaru = models.DateField(blank=True, null=True)
#     tokotutup = models.DateField(blank=True, null=True)
#     mutasiin = models.DateField(blank=True, null=True)
#     mutasiout = models.DateField(blank=True, null=True)
#     bentuk_bangunan = models.CharField(blank=True, null=True)
#     area_digunakan = models.CharField(blank=True, null=True)
#     daya_listrik_watt = models.FloatField(blank=True, null=True)
#     jumlah_lantai = models.CharField(blank=True, null=True)
#     lebar_tanah_m = models.FloatField(blank=True, null=True)
#     panjang_tanah_m = models.FloatField(blank=True, null=True)
#     luas_tanah_m2 = models.FloatField(blank=True, null=True)
#     lebar_bangunan_m = models.FloatField(blank=True, null=True)
#     panjang_bangunan_m = models.FloatField(blank=True, null=True)
#     luas_bangunan_m2 = models.FloatField(blank=True, null=True)
#     lebar_sales_area_m = models.FloatField(blank=True, null=True)
#     panjang_sales_area_m = models.FloatField(blank=True, null=True)
#     luas_sales_area_m2 = models.FloatField(blank=True, null=True)
#     luas_gudang_m2 = models.FloatField(blank=True, null=True)
#     luas_parkir_m2 = models.FloatField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'store_profile'

#     def __str__(self):
#         return f"{self.kdtk} - {self.store_name}"


# class PersonnelAccount(models.Model):
#     personnel_id = models.CharField(primary_key=True)
#     name = models.CharField(blank=True, null=True)
#     role = models.CharField(blank=True, null=True)
#     account_id = models.UUIDField()
#     auth_user_id = models.UUIDField(blank=True, null=True)
#     is_active = models.BooleanField(blank=True, null=True)
#     created_at = models.DateTimeField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'personnel_account'

#     def __str__(self):
#         return f"{self.personnel_id} - {self.name} ({self.role})"


# class PersonnelAssignment(models.Model):
#     assignment_id = models.CharField(primary_key=True)
#     personnel = models.ForeignKey(
#         PersonnelAccount,
#         models.DO_NOTHING,
#         db_column='personnel_id',
#         related_name='assignments',
#         blank=True,
#         null=True,
#     )
#     branch = models.ForeignKey(
#         Branch,
#         models.DO_NOTHING,
#         db_column='branch_id',
#         related_name='assignments',
#         blank=True,
#         null=True,
#     )
#     reports_to_assignment = models.ForeignKey(
#         'self',
#         models.DO_NOTHING,
#         db_column='reports_to_assignment_id',
#         related_name='subordinates',
#         blank=True,
#         null=True,
#     )
#     valid_from = models.DateField(blank=True, null=True)
#     valid_to = models.DateField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'personnel_assignment'

#     def __str__(self):
#         return f"{self.assignment_id} ({self.personnel_id} -> {self.branch_id})"


# class FactSpdMonthly(models.Model):
#     pk = models.CompositePrimaryKey('store', 'periode')
#     store = models.ForeignKey(
#         StoreProfile,
#         models.DO_NOTHING,
#         db_column='kdtk',
#         related_name='spd_monthly',
#         db_constraint=False,
#     )
#     periode = models.DateField()
#     spd = models.FloatField(blank=True, null=True)
#     spd_dry = models.FloatField(blank=True, null=True)
#     spd_coffee = models.FloatField(blank=True, null=True)
#     spd_noncoffee = models.FloatField(blank=True, null=True)
#     std = models.FloatField(blank=True, null=True)
#     apc = models.FloatField(blank=True, null=True)
#     gm = models.FloatField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'fact_spd_monthly'

#     @property
#     def perf_pct(self):
#         """Hitung rasio SPD terhadap SPDRAB (dibulatkan 2 desimal)."""
#         if self.spd is None or not self.store or not self.store.spdrab:
#             return None
#         return round((self.spd / self.store.spdrab) * 100, 2)

#     @property
#     def category(self):
#         """Kategori OVER jika SPD >= SPDRAB, UNDER jika SPD < SPDRAB."""
#         if self.spd is None or not self.store or self.store.spdrab is None:
#             return None
#         return "OVER" if self.spd >= self.store.spdrab else "UNDER"

#     @property
#     def perf_range(self):
#         """Klasifikasi range performa berdasarkan PERF%."""
#         pct = self.perf_pct
#         if pct is None:
#             return None
#         if pct >= 100:
#             return "OVER"
#         if pct >= 90:
#             return "A"
#         if pct >= 80:
#             return "B"
#         if pct >= 70:
#             return "C"
#         if pct >= 60:
#             return "D"
#         if pct >= 50:
#             return "E"
#         return "F"

#     def __str__(self):
#         return f"{self.store_id} | {self.periode}"


# class FactPnl(models.Model):
#     pk = models.CompositePrimaryKey('store', 'periode')
#     store = models.ForeignKey(
#         StoreProfile,
#         models.DO_NOTHING,
#         db_column='kdtk',
#         related_name='pnl_monthly',
#         db_constraint=False,
#     )
#     periode = models.DateField()
#     pnl = models.FloatField(blank=True, null=True)
#     ebit = models.FloatField(blank=True, null=True)
#     ebitda = models.FloatField(blank=True, null=True)

#     class Meta:
#         managed = False
#         db_table = 'fact_pnl'

#     @property
#     def category(self):
#         """Kategori PROFIT jika PNL >= 0, LOSS jika PNL < 0."""
#         if self.pnl is None:
#             return None
#         return "PROFIT" if self.pnl >= 0 else "LOSS"

#     def __str__(self):
#         return f"{self.store_id} | {self.periode}"

from django.db import models
from accounts.models import Branch


class StoreLocation(models.Model):
    loc_id = models.CharField(primary_key=True)
    branch = models.ForeignKey(
        Branch,
        models.DO_NOTHING,
        db_column='branch_id',
        related_name='locations',
        blank=True,
        null=True,
    )
    province = models.CharField(blank=True, null=True)
    regency = models.CharField(blank=True, null=True)
    district = models.CharField(blank=True, null=True)
    village = models.CharField(blank=True, null=True)
    coordinate = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'store_location'

    def __str__(self):
        return f"{self.loc_id} ({self.branch_id})"


class StoreProfile(models.Model):
    kdtk = models.CharField(primary_key=True)
    loc = models.ForeignKey(
        StoreLocation,
        models.DO_NOTHING,
        db_column='loc_id',
        related_name='profiles',
        blank=True,
        null=True,
    )
    branch_name = models.CharField(blank=True, null=True)
    predecessor = models.CharField(blank=True, null=True)
    is_current = models.BooleanField(blank=True, null=True)
    dc = models.CharField(blank=True, null=True)
    store_name = models.CharField(blank=True, null=True)
    store_format = models.CharField(blank=True, null=True)
    class_field = models.CharField(db_column='class', blank=True, null=True)
    subclass = models.CharField(blank=True, null=True)
    domain = models.CharField(blank=True, null=True)
    subdomain = models.CharField(blank=True, null=True)
    socioclass = models.CharField(blank=True, null=True)
    store_type = models.CharField(blank=True, null=True)
    modis = models.IntegerField(blank=True, null=True)
    cooler = models.IntegerField(blank=True, null=True)
    spdrab = models.FloatField(blank=True, null=True)
    spdrab_dry = models.FloatField(blank=True, null=True)
    spdrab_coffee = models.FloatField(blank=True, null=True)
    spdrab_noncoffee = models.FloatField(blank=True, null=True)
    tglbuka = models.DateField(blank=True, null=True)
    tglpkm = models.DateField(blank=True, null=True)
    tgltutup = models.DateField(blank=True, null=True)
    tokobaru = models.DateField(blank=True, null=True)
    tokotutup = models.DateField(blank=True, null=True)
    mutasiin = models.DateField(blank=True, null=True)
    mutasiout = models.DateField(blank=True, null=True)
    bentuk_bangunan = models.CharField(blank=True, null=True)
    area_digunakan = models.CharField(blank=True, null=True)
    daya_listrik_watt = models.FloatField(blank=True, null=True)
    jumlah_lantai = models.CharField(blank=True, null=True)
    lebar_tanah_m = models.FloatField(blank=True, null=True)
    panjang_tanah_m = models.FloatField(blank=True, null=True)
    luas_tanah_m2 = models.FloatField(blank=True, null=True)
    lebar_bangunan_m = models.FloatField(blank=True, null=True)
    panjang_bangunan_m = models.FloatField(blank=True, null=True)
    luas_bangunan_m2 = models.FloatField(blank=True, null=True)
    lebar_sales_area_m = models.FloatField(blank=True, null=True)
    panjang_sales_area_m = models.FloatField(blank=True, null=True)
    luas_sales_area_m2 = models.FloatField(blank=True, null=True)
    luas_gudang_m2 = models.FloatField(blank=True, null=True)
    luas_parkir_m2 = models.FloatField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'store_profile'

    def __str__(self):
        return f"{self.kdtk} - {self.store_name}"


class FactSpdMonthly(models.Model):
    pk = models.CompositePrimaryKey('store', 'periode')
    store = models.ForeignKey(
        StoreProfile,
        models.DO_NOTHING,
        db_column='kdtk',
        related_name='spd_monthly',
        db_constraint=False,
    )
    periode = models.DateField()
    spd = models.FloatField(blank=True, null=True)
    spd_dry = models.FloatField(blank=True, null=True)
    spd_coffee = models.FloatField(blank=True, null=True)
    spd_noncoffee = models.FloatField(blank=True, null=True)
    std = models.FloatField(blank=True, null=True)
    apc = models.FloatField(blank=True, null=True)
    gm = models.FloatField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_spd_monthly'

    @property
    def perf_pct(self):
        if self.spd is None or not self.store or not self.store.spdrab:
            return None
        return round((self.spd / self.store.spdrab) * 100, 2)

    @property
    def perf_category(self):
        if self.spd is None or not self.store or self.store.spdrab is None:
            return None
        return "OVER" if self.spd >= self.store.spdrab else "UNDER"

    @property
    def perf_range(self):
        pct = self.perf_pct
        if pct is None:
            return None
        if pct >= 100:
            return "OVER"
        if pct >= 90:
            return "A"
        if pct >= 80:
            return "B"
        if pct >= 70:
            return "C"
        if pct >= 60:
            return "D"
        if pct >= 50:
            return "E"
        return "F"

    def __str__(self):
        return f"{self.store_id} | {self.periode}"


class FactPnl(models.Model):
    pk = models.CompositePrimaryKey('store', 'periode')
    store = models.ForeignKey(
        StoreProfile,
        models.DO_NOTHING,
        db_column='kdtk',
        related_name='pnl_monthly',
        db_constraint=False,
    )
    periode = models.DateField()
    pnl = models.FloatField(blank=True, null=True)
    ebit = models.FloatField(blank=True, null=True)
    ebitda = models.FloatField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_pnl'

    @property
    def category(self):
        if self.pnl is None:
            return None
        return "PROFIT" if self.pnl >= 0 else "LOSS"

    def __str__(self):
        return f"{self.store_id} | {self.periode}"