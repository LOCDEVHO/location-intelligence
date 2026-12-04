import re
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import connections, transaction
from apps.accounts.models import User


STRUCTURAL_PERSONNEL = [
    # 5 Senior Manager (SM)
    {"nik": 2013152953, "full_name": "RENALDO TUWONGKESONG", "username": "RTG", "role": User.RoleChoices.SM},
    {"nik": 1994000131, "full_name": "S. HANNIE KRISDIANTA", "username": "SHA", "role": User.RoleChoices.SM},
    {"nik": 1998004334, "full_name": "CANDRA PURNADI", "username": "CAN", "role": User.RoleChoices.SM},
    {"nik": 2001004029, "full_name": "BONNY INDRA CAHYA", "username": "BIA", "role": User.RoleChoices.SM},
    {"nik": 2008191359, "full_name": "ALDWIN RINDRA DJOENAEDY", "username": "ARA", "role": User.RoleChoices.SM},
    # 11 Regional Location Manager (RLM)
    {"nik": 1998000535, "full_name": "YANTO", "username": "YTO", "role": User.RoleChoices.RLM},
    {"nik": 1997000814, "full_name": "SLAMET RIYANTO", "username": "STO", "role": User.RoleChoices.RLM},
    {"nik": 2009402728, "full_name": "YULIUS WAHYU SANTOSA", "username": "YWS", "role": User.RoleChoices.RLM},
    {"nik": 1993000427, "full_name": "HENDRIYANTO WIJAYA", "username": "HDY", "role": User.RoleChoices.RLM},
    {"nik": 1992000167, "full_name": "WARSUN", "username": "WSN", "role": User.RoleChoices.RLM},
    {"nik": 1992000150, "full_name": "AANG UHANDA", "username": "AUH", "role": User.RoleChoices.RLM},
    {"nik": 2004004122, "full_name": "YESWAN AGUNG SUMBODO", "username": "YAO", "role": User.RoleChoices.RLM},
    {"nik": 1993000247, "full_name": "GUSTANTO PRATIKTIYO", "username": "GTO", "role": User.RoleChoices.RLM},
    {"nik": 2012028406, "full_name": "BAYU SETIANTO", "username": "BBO", "role": User.RoleChoices.RLM},
    {"nik": 2000002123, "full_name": "I MADE RAIMINAKARNA", "username": "MRI", "role": User.RoleChoices.RLM},
    {"nik": 1994000166, "full_name": "AGUS TRIHANDOYO", "username": "ATN", "role": User.RoleChoices.RLM},
    # 25 Location Manager (LOCAM)
    {"nik": 2000001697, "full_name": "ISMAIL SURYADI", "username": "ISI", "role": User.RoleChoices.LOCAM},
    {"nik": 1997000974, "full_name": "HERWANTO", "username": "HWT", "role": User.RoleChoices.LOCAM},
    {"nik": 1994000342, "full_name": "HERI", "username": "HRI", "role": User.RoleChoices.LOCAM},
    {"nik": 1998000393, "full_name": "NUR CHAMIDI", "username": "NCI", "role": User.RoleChoices.LOCAM},
    {"nik": 2004001407, "full_name": "SUPARMAN", "username": "SPN", "role": User.RoleChoices.LOCAM},
    {"nik": 1997000311, "full_name": "SUKARDI", "username": "SKI", "role": User.RoleChoices.LOCAM},
    {"nik": 2002001105, "full_name": "DJUPRIYONO", "username": "DJO", "role": User.RoleChoices.LOCAM},
    {"nik": 1999006587, "full_name": "AWAL HERMAWAN SANTOSO", "username": "AHO", "role": User.RoleChoices.LOCAM},
    {"nik": 1996065000, "full_name": "ASROFI", "username": "AFI", "role": User.RoleChoices.LOCAM},
    {"nik": 2004002430, "full_name": "WALUYO", "username": "WLY", "role": User.RoleChoices.LOCAM},
    {"nik": 2000000954, "full_name": "AGUS SUGENG RIYADI", "username": "ASR", "role": User.RoleChoices.LOCAM},
    {"nik": 2001000250, "full_name": "MUJIONO", "username": "MJO", "role": User.RoleChoices.LOCAM},
    {"nik": 2000006390, "full_name": "DENI BUDI SUSILO", "username": "DBS", "role": User.RoleChoices.LOCAM},
    {"nik": 2001001686, "full_name": "SIGIT FAJAR SETYAWAN", "username": "FAY", "role": User.RoleChoices.LOCAM},
    {"nik": 2000006136, "full_name": "TRIYONO", "username": "TYN", "role": User.RoleChoices.LOCAM},
    {"nik": 1995000930, "full_name": "SULAIMAN", "username": "SLN", "role": User.RoleChoices.LOCAM},
    {"nik": 2000000436, "full_name": "ASEP MISJI", "username": "AMI", "role": User.RoleChoices.LOCAM},
    {"nik": 2011020156, "full_name": "ANDRI RIZKI RUDIATUN", "username": "ARN", "role": User.RoleChoices.LOCAM},
    {"nik": 1999000900, "full_name": "WAHYU TRI UTOMO", "username": "WTO", "role": User.RoleChoices.LOCAM},
    {"nik": 2010020015, "full_name": "MUHAMMAD DEDI KURNIAWAN", "username": "DKN", "role": User.RoleChoices.LOCAM},
    {"nik": 2004000016, "full_name": "NOVI ADRIANSYAH", "username": "NAH", "role": User.RoleChoices.LOCAM},
    {"nik": 1999001105, "full_name": "WIDYA NURDIN ARDIYANTO", "username": "WDY", "role": User.RoleChoices.LOCAM},
    {"nik": 1991000087, "full_name": "DHYAS INDURETNO", "username": "DIO", "role": User.RoleChoices.LOCAM},
    {"nik": 1997001262, "full_name": "ACHMAD JAINUDIN", "username": "AJN", "role": User.RoleChoices.LOCAM},
    {"nik": 2000000734, "full_name": "SUMARYONO", "username": "SMO", "role": User.RoleChoices.LOCAM},
]


class Command(BaseCommand):
    help = (
        "Seeding awal: 1 Superadmin, 15 Admin (9999xxxxxx), "
        "41 Pejabat Struktural (5 SM, 11 RLM, 25 LOCAM), dan 60 Cabang (6666xxxxxx)."
    )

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

        with transaction.atomic(using="master_toko_db"):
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
            self.stdout.write(
                self.style.SUCCESS(f"✅ Superadmin siap: {superadmin.username} (NIK: {superadmin.nik})")
            )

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
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {admin_count} Akun Admin siap (admin01 - admin15 | NIK: 9999000001..9999000015)"
                )
            )

            # 3. Buat / Update 41 Akun Pejabat Struktural (5 SM, 11 RLM, 25 LOCAM)
            structural_counts = {User.RoleChoices.SM: 0, User.RoleChoices.RLM: 0, User.RoleChoices.LOCAM: 0}
            for person in STRUCTURAL_PERSONNEL:
                uname = person["username"].strip().upper()
                role = person["role"]
                target_nik = person["nik"]

                # Jika ada akun lama dengan username yang sama tapi NIK berbeda, hapus agar tidak bentrok unique username
                conflicting_user = User.objects.filter(username__iexact=uname).exclude(nik=target_nik).first()
                if conflicting_user:
                    self.stdout.write(
                        self.style.WARNING(
                            f"⚠️ Mengganti akun lama username '{conflicting_user.username}' (NIK: {conflicting_user.nik}) -> NIK baru: {target_nik}"
                        )
                    )
                    conflicting_user.delete()

                User.objects.update_or_create(
                    nik=target_nik,
                    defaults={
                        "username": uname,
                        "full_name": person["full_name"].strip().upper(),
                        "email": f"{uname.lower()}@locintel.local",
                        "password": hashed_password,
                        "role": role,
                        "is_superuser": False,
                        "is_staff": False,
                        "is_active": True,
                        "abilities": {"read_only": True, "scope": role},
                    },
                )
                structural_counts[role] += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {sum(structural_counts.values())} Akun Struktural siap "
                    f"({structural_counts[User.RoleChoices.SM]} SM, "
                    f"{structural_counts[User.RoleChoices.RLM]} RLM, "
                    f"{structural_counts[User.RoleChoices.LOCAM]} LOCAM)"
                )
            )

            # 4. Tarik 60 Cabang dari Supabase master_toko_db & Buat Akun Cabang (6666000001 s/d 6666000060)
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
                safe_username = re.sub(r"[^A-Z0-9_]", "_", raw_branch_id)
                safe_username = re.sub(r"_+", "_", safe_username).strip("_")

                conflicting_branch_user = (
                    User.objects.filter(username__iexact=safe_username).exclude(nik=nik_cabang).first()
                )
                if conflicting_branch_user:
                    User.objects.filter(pk=conflicting_branch_user.pk).delete()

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
                    f"✅ {branch_count} Akun Cabang siap (NIK: 6666000001..{6666000000 + branch_count}) | "
                    f"Password default: '{default_password}'"
                )
            )