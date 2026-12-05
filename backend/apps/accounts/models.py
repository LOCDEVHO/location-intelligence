from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(AbstractUser):
    class RoleChoices(models.TextChoices):
        SUPERADMIN = "SUPERADMIN", "Superadmin"
        ADMIN = "ADMIN", "Admin"
        HO = "HO", "Head Office (HO)"
        SM = "SM", "Senior Manager (SM)"
        RLM = "RLM", "Regional Location Manager (RLM)"
        LOCAM = "LOCAM", "Location Area Manager (LOCAM)"
        CABANG = "CABANG", "Cabang (Branch)"

    ALLOWED_MANAGER_ROLE = {
        RoleChoices.RLM: RoleChoices.SM,
        RoleChoices.LOCAM: RoleChoices.RLM,
        RoleChoices.CABANG: RoleChoices.LOCAM,
    }

    ALLOWED_SUBORDINATE_ROLE = {
        RoleChoices.SUPERADMIN: RoleChoices.ADMIN,
        RoleChoices.SM: RoleChoices.RLM,
        RoleChoices.RLM: RoleChoices.LOCAM,
        RoleChoices.LOCAM: RoleChoices.CABANG,
    }

    NON_HIERARCHY_UPDATE_FIELDS = frozenset({"last_login", "password", "is_active", "full_name", "email"})

    nik = models.BigIntegerField(
        primary_key=True,
        verbose_name="NIK / Account ID (10 Digit)",
        validators=[
            MinValueValidator(1000000000, message="NIK harus tepat 10 digit (minimal 1000000000)."),
            MaxValueValidator(9999999999, message="NIK harus tepat 10 digit (maksimal 9999999999)."),
        ],
    )
    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.CABANG,
        db_index=True,
    )
    manager = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subordinates",
        help_text="Atasan langsung dalam hierarki (SM -> RLM -> LOCAM -> CABANG)",
    )
    kode_cabang = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        db_index=True,
        help_text="Merujuk ke branch_id pada master_toko (contoh: ABN, ACH, BDG)",
    )
    assigned_branches = models.JSONField(
        default=list,
        blank=True,
        help_text="Daftar kode cabang khusus role HO. Jika kosong ([]), akses berlaku nasional.",
    )
    abilities = models.JSONField(default=dict, blank=True)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["nik", "email"]

    class Meta:
        managed = False
        db_table = "accounts_user"
        ordering = ["role", "username"]

    def __str__(self):
        return f"{self.username} ({self.nik}) - {self.role}"

    def clean(self):
        super().clean()

        if self.manager_id and self.manager_id == self.nik:
            raise ValidationError({"manager": "User tidak boleh menjadi manager bagi dirinya sendiri."})

        if self.role in self.ALLOWED_MANAGER_ROLE:
            expected_manager_role = self.ALLOWED_MANAGER_ROLE[self.role]
            if self.manager is not None and self.manager.role != expected_manager_role:
                raise ValidationError(
                    {
                        "manager": f"Role {self.role} hanya boleh memiliki atasan ber-role {expected_manager_role}, "
                        f"bukan {self.manager.role}."
                    }
                )
        elif self.role == self.RoleChoices.ADMIN:
            if self.manager is not None and self.manager.role != self.RoleChoices.SUPERADMIN:
                raise ValidationError({"manager": "Admin hanya boleh memiliki atasan SUPERADMIN atau kosong."})
        else:
            if self.manager is not None:
                raise ValidationError({"manager": f"Role {self.role} tidak boleh memiliki atasan (manager)."})

        if self.pk and User.objects.filter(pk=self.pk).exists():
            expected_sub_role = self.ALLOWED_SUBORDINATE_ROLE.get(self.role)
            existing_subs = self.subordinates.all()
            if existing_subs.exists():
                if expected_sub_role is None:
                    raise ValidationError(
                        {"role": f"Role {self.role} tidak boleh memiliki bawahan. Pindahkan bawahan terlebih dahulu."}
                    )
                invalid_subs = existing_subs.exclude(role=expected_sub_role)
                if invalid_subs.exists():
                    raise ValidationError(
                        {
                            "role": f"Tidak dapat mengubah role menjadi {self.role} karena masih memiliki bawahan "
                            f"non-{expected_sub_role}. Pindahkan bawahan lama terlebih dahulu."
                        }
                    )

        if self.role == self.RoleChoices.CABANG and not self.kode_cabang:
            raise ValidationError({"kode_cabang": "Akun dengan role CABANG wajib memiliki kode_cabang."})

        visited = {self.nik}
        current = self.manager
        while current is not None:
            if current.nik in visited:
                raise ValidationError({"manager": "Terdeteksi circular reference pada hierarki manager."})
            visited.add(current.nik)
            current = current.manager

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        skip_full_clean = bool(update_fields) and set(update_fields).issubset(self.NON_HIERARCHY_UPDATE_FIELDS)

        if not skip_full_clean:
            if self.kode_cabang:
                self.kode_cabang = self.kode_cabang.strip().upper()
            if self.role == self.RoleChoices.HO:
                if not isinstance(self.assigned_branches, list):
                    raise ValidationError({"assigned_branches": "assigned_branches harus berupa list kode cabang."})
                seen = set()
                cleaned_branches = []
                for b in self.assigned_branches:
                    code = str(b).strip().upper()
                    if code and code not in seen:
                        seen.add(code)
                        cleaned_branches.append(code)
                self.assigned_branches = cleaned_branches
            else:
                self.assigned_branches = []
            self.full_clean()

        super().save(*args, **kwargs)

    @property
    def is_superadmin(self):
        return self.is_superuser or self.role == self.RoleChoices.SUPERADMIN

    @property
    def is_admin(self):
        return self.role == self.RoleChoices.ADMIN

    @property
    def is_viewer(self):
        return self.role in {
            self.RoleChoices.HO,
            self.RoleChoices.SM,
            self.RoleChoices.RLM,
            self.RoleChoices.LOCAM,
            self.RoleChoices.CABANG,
        }
