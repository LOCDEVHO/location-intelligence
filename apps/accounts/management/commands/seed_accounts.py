from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import connections, transaction
from apps.accounts.models import User
import re


class Command(BaseCommand):
    help = "Seeding awal: 1 Superadmin, 15 Admin (9999xxxxxx), dan 60 Cabang (6666xxxxxx) dari Supabase master_toko."

    def add_arguments(self, parser):
        parser.add_argument(
            "--default-password",
            type=str,
            default="LocIntel@2026",
            help="Password default untuk akun hasil seeding (default: LocIntel@2026)",
        )

    def handle(self, *args, **options):
        default_password = options["default_password"]
        hashed_password = make_password(default_password)

        with transaction.atomic(using="default"):
            # 1. Buat / Update 1 Akun Superadmin (NIK: 9999000000)
            superadmin, _ = User.objects.update_or_create(
                nik=9999000000,
                defaults={
                    "username": "superadmin",
                    "full_name": "Superadmin Location Intelligence",
                    "email": "superadmin@locintel.local",
                    "password": hashed_password,
                    "role": User.RoleChoices.SUPERADMIN,
                    "is_superuser": True,
                    "is_staff": True,
                    "is_active": True,
                    "abilities": {"can_crud_all": True, "can_manage_users": True},
                },
            )
            self.stdout.write(self.style.SUCCESS(f"✅ Superadmin siap: {superadmin.username} (NIK: {superadmin.nik})"))

            # 2. Buat / Update 15 Akun Admin (NIK: 9999000001 s/d 9999000015)
            admin_count = 0
            for idx in range(1, 16):
                nik_admin = 9999000000 + idx
                username_admin = f"admin{idx:02d}"
                User.objects.update_or_create(
                    nik=nik_admin,
                    defaults={
                        "username": username_admin,
                        "full_name": f"Admin Operasional {idx:02d}",
                        "email": f"{username_admin}@locintel.local",
                        "password": hashed_password,
                        "role": User.RoleChoices.ADMIN,
                        "manager": superadmin,
                        "is_superuser": False,
                        "is_staff": False,
                        "is_active": True,
                        "abilities": {"can_crud_toko": True, "can_crud_buka_toko": True},
                    },
                )
                admin_count += 1
            self.stdout.write(self.style.SUCCESS(f"✅ {admin_count} Akun Admin siap (admin01 - admin15 | NIK: 9999000001..9999000015)"))

            # 3. Tarik 60 Cabang dari Supabase master_toko_db & Buat Akun Cabang (6666000001 s/d 6666000060)
            self.stdout.write("🔄 Mengambil daftar cabang dari Supabase master_toko_db...")
            with connections["master_toko_db"].cursor() as cursor:
                cursor.execute("SELECT branch_id, region, name FROM public.branch ORDER BY branch_id ASC;")
                branches = cursor.fetchall()

            if not branches:
                self.stdout.write(self.style.WARNING("⚠️ Tabel branch di master_toko_db kosong!"))
                return

            branch_count = 0
            for idx, (branch_id, region, branch_name) in enumerate(branches, start=1):
                nik_cabang = 6666000000 + idx
                raw_branch_id = str(branch_id).strip().upper()
                # Bersihkan karakter selain huruf, angka, dan underscore untuk username & email
                safe_username = re.sub(r"[^A-Z0-9_]", "_", raw_branch_id)
                safe_username = re.sub(r"_+", "_", safe_username).strip("_")

                User.objects.update_or_create(
                    nik=nik_cabang,
                    defaults={
                        "username": safe_username,
                        "full_name": f"Cabang {branch_name} ({region})",
                        "email": f"{safe_username.lower()}@locintel.local",
                        "password": hashed_password,
                        "role": User.RoleChoices.CABANG,
                        "kode_cabang": raw_branch_id,
                        "is_superuser": False,
                        "is_staff": False,
                        "is_active": True,
                        "abilities": {"read_only": True, "scope": "BRANCH"},
                    },
                )
                branch_count += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {branch_count} Akun Cabang siap (NIK: 6666000001..{6666000000 + branch_count}) | Password default: '{default_password}'"
                )
            )