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
    # 25 Location Area Manager (LOCAM)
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

# Format: (cab_raw, locam, rlm, sm)
BRANCH_HIERARCHY_ROWS = [
    ("JKT 1", "SKI", "YWS", "SHA"),
    ("JKT 2", "WLY", "WSN", "SHA"),
    ("TGR 2", "AHO", "HDY", "SHA"),
    ("LBK", "NAH", "MRI", "BIA"),
    ("PRG", "AJN", "ATN", "BIA"),
    ("TGR 1", "DIO", "ATN", "BIA"),
    ("BDG", "HRI", "STO", "RTG"),
    ("BDG 2", "HRI", "STO", "RTG"),
    ("PWK", "NCI", "STO", "RTG"),
    ("CRB", "NCI", "STO", "RTG"),
    ("KLN", "DJO", "YWS", "SHA"),
    ("SMG", "AFI", "HDY", "SHA"),
    ("YOG", "DJO", "YWS", "SHA"),
    ("BIA", "SMO", "ATN", "BIA"),
    ("FAK", "SMO", "ATN", "BIA"),
    ("GRS", "SMO", "ATN", "BIA"),
    ("JAP", "WDY", "MRI", "BIA"),
    ("JBG", "WDY", "MRI", "BIA"),
    ("MNK", "NAH", "MRI", "BIA"),
    ("MRK", "DIO", "ATN", "BIA"),
    ("NAB", "WDY", "MRI", "BIA"),
    ("SBY", "AJN", "ATN", "BIA"),
    ("SON", "DIO", "ATN", "BIA"),
    ("TIM", "NAH", "MRI", "BIA"),
    ("ABN", "SPN", "STO", "RTG"),
    ("BMS", "HWT", "YTO", "RTG"),
    ("GTO", "SPN", "STO", "RTG"),
    ("KRI", "HWT", "YTO", "RTG"),
    ("MDO", "SPN", "STO", "RTG"),
    ("MKS", "ISI", "YTO", "RTG"),
    ("PAL", "ISI", "YTO", "RTG"),
    ("PLP", "ISI", "YTO", "RTG"),
    ("TTE", "SPN", "STO", "RTG"),
    ("BLI", "ASR", "AUH", "CAN"),
    ("JBR", "DBS", "AUH", "CAN"),
    ("KPG", "DBS", "AUH", "CAN"),
    ("LBJ", "FAY", "YAO", "CAN"),
    ("LMB", "ASR", "AUH", "CAN"),
    ("MLG", "FAY", "YAO", "CAN"),
    ("SBA", "DBS", "AUH", "CAN"),
    ("SBW", "ASR", "AUH", "CAN"),
    ("BDL", "TYN", "YAO", "CAN"),
    ("BKA", "MJO", "AUH", "CAN"),
    ("BKU", "TYN", "YAO", "CAN"),
    ("BLT", "MJO", "AUH", "CAN"),
    ("JBI", "TYN", "YAO", "CAN"),
    ("PLG", "MJO", "AUH", "CAN"),
    ("PTK", "ASR", "AUH", "CAN"),
    ("ACH", "DKN", "BBO", "ARA"),
    ("BTM", "SLN", "GTO", "ARA"),
    ("BTN", "SLN", "GTO", "ARA"),
    ("GST", "DKN", "BBO", "ARA"),
    ("MDN", "DKN", "BBO", "ARA"),
    ("PKU", "AMI", "GTO", "ARA"),
    ("SMD", "ARN", "BBO", "ARA"),
    ("TAR", "ARN", "BBO", "ARA"),
    ("BLN", "ARN", "BBO", "ARA"),
    ("BGR 1", "AMI", "GTO", "ARA"),
    ("BGR 2", "SLN", "GTO", "ARA"),
    ("BKS", "WTO", "BBO", "ARA"),
]


def _to_code(raw_val: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9_]", "_", str(raw_val).strip().upper())
    return re.sub(r"_+", "_", cleaned).strip("_")


class Command(BaseCommand):
    help = (
        "Seeding idempoten akun & hierarki: 1 Superadmin, 15 Admin, "
        "41 Struktural (5 SM, 11 RLM, 25 LOCAM), dan 60 Cabang beserta relasi manager."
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
        users_by_username: dict[str, User] = {}

        with transaction.atomic(using="master_toko_db"):
            # 1. Superadmin
            superadmin, _ = User.objects.update_or_create(
                nik=9999000000,
                defaults={
                    "username": "superadmin",
                    "full_name": "Superadmin Location Intelligence",
                    "email": "superadmin@locintel.local",
                    "password": hashed_password,
                    "role": User.RoleChoices.SUPERADMIN,
                    "manager": None,
                    "is_superuser": True,
                    "is_staff": True,
                    "is_active": True,
                    "abilities": {"can_crud_all": True, "can_manage_users": True},
                },
            )
            users_by_username["SUPERADMIN"] = superadmin

            # 2. 15 Admin -> manager ke Superadmin
            for idx in range(1, 16):
                nik_admin = 9999000000 + idx
                username_admin = f"admin{idx:02d}"
                admin_obj, _ = User.objects.update_or_create(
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
                users_by_username[username_admin.upper()] = admin_obj

            # 3. 41 Pejabat Struktural (5 SM, 11 RLM, 25 LOCAM)
            for person in STRUCTURAL_PERSONNEL:
                uname = person["username"].strip().upper()
                target_nik = person["nik"]

                conflict = User.objects.filter(username__iexact=uname).exclude(nik=target_nik).first()
                if conflict:
                    User.objects.filter(pk=conflict.pk).update(
                        username=f"{conflict.username}_OLD_{conflict.nik}",
                        is_active=False,
                    )

                obj, _ = User.objects.update_or_create(
                    nik=target_nik,
                    defaults={
                        "username": uname,
                        "full_name": person["full_name"].strip().upper(),
                        "email": f"{uname.lower()}@locintel.local",
                        "password": hashed_password,
                        "role": person["role"],
                        "is_superuser": False,
                        "is_staff": False,
                        "is_active": True,
                        "abilities": {"read_only": True, "scope": person["role"]},
                    },
                )
                users_by_username[uname] = obj

            # Hubungkan RLM -> SM dan LOCAM -> RLM berdasarkan tabel hierarki
            rlm_to_sm: dict[str, str] = {}
            locam_to_rlm: dict[str, str] = {}
            for _, locam_raw, rlm_raw, sm_raw in BRANCH_HIERARCHY_ROWS:
                locam_u = _to_code(locam_raw)
                rlm_u = _to_code(rlm_raw)
                sm_u = _to_code(sm_raw)
                if rlm_u and sm_u:
                    rlm_to_sm[rlm_u] = sm_u
                if locam_u and rlm_u:
                    locam_to_rlm[locam_u] = rlm_u

            for rlm_u, sm_u in rlm_to_sm.items():
                rlm_obj = users_by_username.get(rlm_u)
                sm_obj = users_by_username.get(sm_u)
                if rlm_obj and sm_obj and rlm_obj.manager_id != sm_obj.pk:
                    rlm_obj.manager = sm_obj
                    rlm_obj.save()

            for locam_u, rlm_u in locam_to_rlm.items():
                locam_obj = users_by_username.get(locam_u)
                rlm_obj = users_by_username.get(rlm_u)
                if locam_obj and rlm_obj and locam_obj.manager_id != rlm_obj.pk:
                    locam_obj.manager = rlm_obj
                    locam_obj.save()

            # 4. Metadata cabang opsional dari master_toko_db
            branch_meta: dict[str, tuple[str, str]] = {}
            try:
                with connections["master_toko_db"].cursor() as cursor:
                    cursor.execute("SELECT branch_id, region, name FROM public.branch;")
                    for b_id, region, b_name in cursor.fetchall():
                        if b_id:
                            branch_meta[str(b_id).strip().upper()] = (
                                str(region or "").strip(),
                                str(b_name or "").strip(),
                            )
            except Exception as exc:
                self.stdout.write(
                    self.style.WARNING(f"⚠️ Metadata public.branch dilewati ({exc}); memakai data cabang lokal.")
                )

            # 5. 60 Akun Cabang (6666000001..6666000060) + relasi CABANG -> LOCAM
            branch_count = 0
            for idx, (cab_raw, locam_raw, _, _) in enumerate(BRANCH_HIERARCHY_ROWS, start=1):
                nik_cabang = 6666000000 + idx
                branch_code = _to_code(cab_raw)
                username_cabang = branch_code

                conflict_cab = User.objects.filter(username__iexact=username_cabang).exclude(nik=nik_cabang).first()
                if conflict_cab:
                    User.objects.filter(pk=conflict_cab.pk).update(
                        username=f"{conflict_cab.username}_OLD_{conflict_cab.nik}",
                        is_active=False,
                    )

                region, b_name = branch_meta.get(branch_code, ("", ""))
                label_name = f"Cabang {b_name} ({region})".strip() if b_name else f"Cabang {branch_code}"
                locam_obj = users_by_username.get(_to_code(locam_raw))

                cab_obj, _ = User.objects.update_or_create(
                    nik=nik_cabang,
                    defaults={
                        "username": username_cabang,
                        "full_name": label_name,
                        "email": f"{username_cabang.lower().replace(' ', '_')}@locintel.local",
                        "password": hashed_password,
                        "role": User.RoleChoices.CABANG,
                        "kode_cabang": branch_code,
                        "manager": locam_obj,
                        "is_superuser": False,
                        "is_staff": False,
                        "is_active": True,
                        "abilities": {"read_only": True, "scope": "BRANCH"},
                    },
                )
                users_by_username[username_cabang] = cab_obj
                branch_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Seeding selesai: 1 Superadmin, 15 Admin, 41 Struktural, dan {branch_count} Cabang "
                f"| Password default: '{default_password}'"
            )
        )