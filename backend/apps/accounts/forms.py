from django import forms
from django.contrib.auth import password_validation
from django.db import connections, transaction

from apps.accounts.models import User


def get_branch_choices():
    """Mengambil daftar cabang langsung dari Supabase master_toko_db untuk dropdown."""
    choices = [("", "— Tidak Terikat Cabang (HO / Nasional) —")]
    try:
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("SELECT branch_id, name, region FROM public.branch ORDER BY branch_id ASC;")
            for branch_id, name, region in cursor.fetchall():
                clean_id = str(branch_id).strip().upper()
                choices.append((clean_id, f"{clean_id} — {name} ({region})"))
    except Exception:
        pass
    return choices


class BranchChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        code = (obj.kode_cabang or obj.username).upper()
        curr_mgr = f"LOCAM: {obj.manager.username}" if obj.manager else "Belum di-assign"
        return f"{code} — {obj.full_name} ({curr_mgr})"


class UserAccountForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Wajib diisi untuk akun baru (kosongkan saat edit jika tidak diubah)",
                "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
            }
        ),
        label="Password",
    )
    kode_cabang = forms.ChoiceField(
        required=False,
        choices=[],
        widget=forms.Select(
            attrs={
                "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm bg-white focus:border-[#0066B3] focus:outline-hidden",
            }
        ),
        label="Kode Cabang (Master Toko)",
    )
    assigned_branches = BranchChoiceField(
        queryset=User.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Assign Banyak Cabang (Khusus Role LOCAM)",
        help_text="Centang satu atau lebih cabang yang berada di bawah tanggung jawab Location Area Manager (LOCAM) ini.",
    )

    class Meta:
        model = User
        fields = ["nik", "username", "full_name", "email", "role", "manager", "kode_cabang", "is_active"]
        widgets = {
            "nik": forms.NumberInput(
                attrs={
                    "placeholder": "10 digit angka (contoh: 2015735742)",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
            "username": forms.TextInput(
                attrs={
                    "placeholder": "Inisial personel / kode cabang (contoh: RTN, AFI, BDG)",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
            "full_name": forms.TextInput(
                attrs={
                    "placeholder": "Nama lengkap personel / cabang",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "placeholder": "nama@indomaret.co.id",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
            "role": forms.Select(
                attrs={
                    "id": "id_role",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm bg-white focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
            "manager": forms.Select(
                attrs={
                    "id": "id_manager",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm bg-white focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "w-4 h-4 rounded border-slate-300 text-[#0066B3] focus:ring-[#0066B3]",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kode_cabang"].choices = get_branch_choices()
        self.is_edit = bool(self.instance and self.instance.pk and User.objects.filter(pk=self.instance.pk).exists())

        qs = User.objects.filter(
            role__in=[
                User.RoleChoices.SUPERADMIN,
                User.RoleChoices.SM,
                User.RoleChoices.RLM,
                User.RoleChoices.LOCAM,
            ]
        ).order_by("role", "username")

        if self.is_edit:
            self.fields["nik"].disabled = True
            qs = qs.exclude(pk=self.instance.pk)
        else:
            self.fields["password"].required = True

        self.fields["manager"].queryset = qs
        self.fields["manager"].empty_label = "— Tanpa Atasan Langsung —"
        self.fields["manager"].label_from_instance = (
            lambda obj: f"[{obj.role}] {obj.username} — {obj.full_name or obj.nik}"
        )

        # Multi-select cabang untuk role LOCAM
        cabang_qs = (
            User.objects.filter(role=User.RoleChoices.CABANG, is_active=True)
            .select_related("manager")
            .order_by("kode_cabang", "username")
        )
        self.fields["assigned_branches"].queryset = cabang_qs
        if self.is_edit and self.instance.role == User.RoleChoices.LOCAM:
            self.fields["assigned_branches"].initial = list(
                cabang_qs.filter(manager=self.instance).values_list("pk", flat=True)
            )

    def clean_username(self):
        username = (self.cleaned_data.get("username") or "").strip()
        qs = User.objects.filter(username=username)
        if self.is_edit:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Username ini sudah digunakan oleh akun lain.")
        return username

    def clean_kode_cabang(self):
        val = self.cleaned_data.get("kode_cabang")
        return val.strip().upper() if val else None

    def save(self, commit=True):
        user = super().save(commit=False)
        raw_password = self.cleaned_data.get("password")
        if raw_password:
            user.set_password(raw_password)
        user.is_superuser = user.role == User.RoleChoices.SUPERADMIN
        user.is_staff = user.role == User.RoleChoices.SUPERADMIN
        if commit:
            with transaction.atomic(using="master_toko_db"):
                user.save()
                if user.role == User.RoleChoices.LOCAM:
                    selected_branches = list(self.cleaned_data.get("assigned_branches") or [])
                    selected_niks = {b.nik for b in selected_branches}

                    for old_branch in User.objects.filter(role=User.RoleChoices.CABANG, manager=user).exclude(
                        nik__in=selected_niks
                    ):
                        old_branch.manager = None
                        old_branch.save()

                    for branch_acc in selected_branches:
                        if branch_acc.manager_id != user.nik:
                            branch_acc.manager = user
                            branch_acc.save()
        return user


class AccountSettingsForm(forms.ModelForm):
    """Form mandiri bagi semua user (termasuk Superadmin) untuk mengubah nama & password sendiri."""

    old_password = forms.CharField(
        required=False,
        label="Password Saat Ini",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Wajib diisi jika ingin mengganti password",
                "class": "w-full px-3.5 py-2.5 pr-14 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
            }
        ),
    )
    new_password1 = forms.CharField(
        required=False,
        label="Password Baru",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Minimal 8 karakter",
                "class": "w-full px-3.5 py-2.5 pr-14 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
            }
        ),
    )
    new_password2 = forms.CharField(
        required=False,
        label="Konfirmasi Password Baru",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Ulangi password baru",
                "class": "w-full px-3.5 py-2.5 pr-14 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
            }
        ),
    )

    class Meta:
        model = User
        fields = ["full_name"]
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "placeholder": "Masukkan nama lengkap Anda",
                    "class": "w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-hidden",
                }
            ),
        }
        labels = {
            "full_name": "Nama Lengkap",
        }

    def clean(self):
        cleaned_data = super().clean()
        old_pwd = cleaned_data.get("old_password")
        new_pwd1 = cleaned_data.get("new_password1")
        new_pwd2 = cleaned_data.get("new_password2")

        if any([old_pwd, new_pwd1, new_pwd2]):
            if not old_pwd:
                self.add_error("old_password", "Masukkan password saat ini untuk memverifikasi perubahan.")
            elif not self.instance.check_password(old_pwd):
                self.add_error("old_password", "Password saat ini tidak sesuai.")

            if not new_pwd1:
                self.add_error("new_password1", "Password baru wajib diisi.")
            if new_pwd1 != new_pwd2:
                self.add_error("new_password2", "Konfirmasi password baru tidak cocok.")
            elif new_pwd1:
                password_validation.validate_password(new_pwd1, self.instance)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        new_pwd = self.cleaned_data.get("new_password1")
        if new_pwd:
            user.set_password(new_pwd)
        if commit:
            user.save()
        return user