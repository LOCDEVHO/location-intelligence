from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.accounts.api_views import DEFAULT_RESET_PASSWORD
from apps.accounts.permissions import IsAdminOrSuperadmin, IsSuperadmin
from config.db_router import HybridDatabaseRouter

User = get_user_model()


class HybridDatabaseRouterTests(TestCase):
    """Memastikan tabel accounts diarahkan ke master_toko_db dan tidak ke default atau master_buka_toko_db."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.router = HybridDatabaseRouter()

    def test_accounts_routes_strictly_to_master_toko_db(self):
        self.assertEqual(self.router.db_for_read(User), "master_toko_db")
        self.assertEqual(self.router.db_for_write(User), "master_toko_db")
        self.assertTrue(self.router.allow_migrate("master_toko_db", "accounts"))
        self.assertFalse(self.router.allow_migrate("default", "accounts"))
        self.assertFalse(self.router.allow_migrate("master_buka_toko_db", "accounts"))


class UserModelValidationTests(TestCase):
    """Menguji aturan dasar NIK 10-digit, hashing password, dan keunikan username/NIK."""

    databases = {"default", "master_toko_db"}

    def test_valid_nik_10_digits_and_password_hashing(self):
        user = User.objects.create_user(
            nik=2015123456,
            username="sm_test01",
            password="StrongPassword123!",
            role="SM",
            full_name="Senior Manager Test",
        )
        self.assertEqual(user.nik, 2015123456)
        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertNotEqual(user.password, "StrongPassword123!")

    def test_invalid_nik_length_or_negative_raises_validation_error(self):
        short_nik = User(nik=12345, username="short_nik", role="SM")
        with self.assertRaises(ValidationError):
            short_nik.full_clean()

        neg_nik = User(nik=-2015123456, username="neg_nik", role="SM")
        with self.assertRaises(ValidationError):
            neg_nik.full_clean()

    def test_duplicate_nik_or_username_rejected(self):
        User.objects.create_user(nik=2015000001, username="dup_user", password="Password123!", role="HO")
        dup_nik = User(nik=2015000001, username="other_user", role="HO")
        with self.assertRaises(ValidationError):
            dup_nik.full_clean()

        dup_uname = User(nik=2015000002, username="dup_user", role="HO")
        with self.assertRaises(ValidationError):
            dup_uname.full_clean()


class UserHierarchyAndLifecycleTests(TestCase):
    """Menguji rotasi cabang, promosi dengan bawahan aktif, dan penghapusan atasan."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.sm = User.objects.create_user(nik=2010000001, username="sm_andi", password="Pw1!", role="SM")
        self.rlm = User.objects.create_user(
            nik=2012000001, username="rlm_budi", password="Pw1!", role="RLM", manager=self.sm
        )
        self.locam_a = User.objects.create_user(
            nik=2015000001, username="locam_a", password="Pw1!", role="LOCAM", manager=self.rlm
        )
        self.locam_b = User.objects.create_user(
            nik=2015000002, username="locam_b", password="Pw1!", role="LOCAM", manager=self.rlm
        )
        self.cabang_bdg = User.objects.create_user(
            nik=6666000001, username="BDG", password="Pw1!", role="CABANG", kode_cabang="BDG", manager=self.locam_a
        )

    def test_branch_rotation_a_to_b_to_c_to_a(self):
        self.cabang_bdg.manager = self.locam_b
        self.cabang_bdg.full_clean()
        self.cabang_bdg.save()
        self.assertEqual(User.objects.get(nik=6666000001).manager_id, self.locam_b.nik)

        self.cabang_bdg.manager = self.locam_a
        self.cabang_bdg.full_clean()
        self.cabang_bdg.save()
        self.assertEqual(User.objects.get(nik=6666000001).manager_id, self.locam_a.nik)

    def test_promotion_blocked_if_old_subordinates_not_reassigned(self):
        self.locam_a.role = "RLM"
        self.locam_a.manager = self.sm
        with self.assertRaises(ValidationError):
            self.locam_a.full_clean()

    def test_promotion_succeeds_after_reassignment_and_new_hire_joins(self):
        self.cabang_bdg.manager = self.locam_b
        self.cabang_bdg.save()

        self.locam_a.role = "RLM"
        self.locam_a.manager = self.sm
        self.locam_a.full_clean()
        self.locam_a.save()

        new_locam = User.objects.create_user(
            nik=2026000099, username="locam_baru", password="Pw1!", role="LOCAM", manager=self.locam_a
        )
        self.assertEqual(new_locam.manager_id, self.locam_a.nik)

    def test_delete_manager_sets_subordinates_manager_to_null(self):
        self.locam_a.delete()
        self.cabang_bdg.refresh_from_db()
        self.assertIsNone(self.cabang_bdg.manager)

    def test_self_referencing_and_invalid_pairing_rejected(self):
        self.locam_a.manager = self.locam_a
        with self.assertRaises(ValidationError):
            self.locam_a.full_clean()

        self.cabang_bdg.manager = self.sm
        with self.assertRaises(ValidationError):
            self.cabang_bdg.full_clean()


class JwtAuthenticationAndSettingsApiTests(APITestCase):
    """Menguji alur JWT Login, Refresh, /auth/me/, dan /auth/settings/."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            nik=9999000001,
            username="admin01",
            password="InitialPassword123!",
            role="ADMIN",
            full_name="Admin 01",
        )
        self.cabang = User.objects.create_user(
            nik=6666000001,
            username="BDG",
            password="CabangPassword123!",
            role="CABANG",
            kode_cabang="BDG",
            full_name="Cabang Bandung",
        )
        self.inactive_user = User.objects.create_user(
            nik=9999000002,
            username="admin_off",
            password="InitialPassword123!",
            role="ADMIN",
            is_active=False,
        )

    def test_protected_endpoints_reject_unauthenticated_requests(self):
        for url in ("/api/v1/auth/me/", "/api/v1/users/"):
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_jwt_login_refresh_and_me_profile(self):
        res = self.client.post(
            "/api/v1/auth/login/",
            {"username": "admin01", "password": "InitialPassword123!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertEqual(res.data["user"]["nik"], 9999000001)
        self.assertEqual(res.data["user"]["role"], "ADMIN")

        refresh_res = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh": res.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh_res.data['access']}")
        me_res = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["username"], "admin01")

        cabang_res = self.client.post(
            "/api/v1/auth/login/",
            {"username": "BDG", "password": "CabangPassword123!"},
            format="json",
        )
        self.assertEqual(cabang_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cabang_res.data["user"]["kode_cabang"], "BDG")

    def test_login_fails_for_wrong_credentials_missing_fields_or_inactive_user(self):
        res_empty = self.client.post("/api/v1/auth/login/", {}, format="json")
        self.assertEqual(res_empty.status_code, status.HTTP_400_BAD_REQUEST)

        res_unknown = self.client.post(
            "/api/v1/auth/login/",
            {"username": "tidak_ada", "password": "InitialPassword123!"},
            format="json",
        )
        self.assertEqual(res_unknown.status_code, status.HTTP_401_UNAUTHORIZED)

        res_wrong = self.client.post(
            "/api/v1/auth/login/",
            {"username": "admin01", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(res_wrong.status_code, status.HTTP_401_UNAUTHORIZED)

        res_inactive = self.client.post(
            "/api/v1/auth/login/",
            {"username": "admin_off", "password": "InitialPassword123!"},
            format="json",
        )
        self.assertEqual(res_inactive.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_account_settings_updates_name_and_password_and_blocks_role_tampering(self):
        self.client.force_authenticate(user=self.admin)

        res_name = self.client.patch(
            "/api/v1/auth/settings/",
            {"full_name": "Admin Operasional Utama", "role": "SUPERADMIN"},
            format="json",
        )
        self.assertEqual(res_name.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.full_name, "Admin Operasional Utama")
        self.assertEqual(self.admin.role, "ADMIN")

        res_bad_pw = self.client.patch(
            "/api/v1/auth/settings/",
            {
                "old_password": "SalahPassword!",
                "new_password1": "NewStrongPass2026!",
                "new_password2": "NewStrongPass2026!",
            },
            format="json",
        )
        self.assertEqual(res_bad_pw.status_code, status.HTTP_400_BAD_REQUEST)

        res_ok_pw = self.client.patch(
            "/api/v1/auth/settings/",
            {
                "old_password": "InitialPassword123!",
                "new_password1": "NewStrongPass2026!",
                "new_password2": "NewStrongPass2026!",
            },
            format="json",
        )
        self.assertEqual(res_ok_pw.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password("NewStrongPass2026!"))


class MasterAkunRbacAndCrudApiTests(APITestCase):
    """Menguji RBAC & CRUD Master Akun (/api/v1/users/) khusus SUPERADMIN."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.client = APIClient()
        self.superadmin = User.objects.create_user(
            nik=9999000000,
            username="superadmin",
            password="SuperPassword123!",
            role="SUPERADMIN",
            full_name="Super Admin",
        )
        self.admin = User.objects.create_user(
            nik=9999000001,
            username="admin01",
            password="AdminPassword123!",
            role="ADMIN",
            full_name="Admin 01",
        )
        self.cabang = User.objects.create_user(
            nik=6666000001,
            username="BDG",
            password="CabangPassword123!",
            role="CABANG",
            kode_cabang="BDG",
        )

    def test_rbac_permission_classes_and_non_superadmin_forbidden(self):
        self.assertTrue(hasattr(IsSuperadmin, "has_permission"))
        self.assertTrue(hasattr(IsAdminOrSuperadmin, "has_permission"))

        for non_sa in (self.admin, self.cabang):
            self.client.force_authenticate(user=non_sa)
            for url in ("/api/v1/users/", "/api/v1/users/options/", "/api/v1/users/6666000001/"):
                res = self.client.get(url)
                self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_superadmin_crud_reset_password_and_toggle_active(self):
        self.client.force_authenticate(user=self.superadmin)

        res_create = self.client.post(
            "/api/v1/users/",
            {
                "nik": 2026000123,
                "username": "ho_analis01",
                "full_name": "Analis HO 01",
                "email": "ho01@indomaret.co.id",
                "role": "HO",
            },
            format="json",
        )
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        created = User.objects.get(nik=2026000123)
        self.assertTrue(created.check_password(DEFAULT_RESET_PASSWORD))

        res_invalid = self.client.patch(
            f"/api/v1/users/{self.cabang.nik}/",
            {"manager": self.superadmin.nik},
            format="json",
        )
        self.assertEqual(res_invalid.status_code, status.HTTP_400_BAD_REQUEST)

        res_reset = self.client.post(f"/api/v1/users/{self.admin.nik}/reset-password/")
        self.assertEqual(res_reset.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(DEFAULT_RESET_PASSWORD))

        res_toggle = self.client.delete(f"/api/v1/users/{self.admin.nik}/")
        self.assertEqual(res_toggle.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_active)

        res_self = self.client.delete(f"/api/v1/users/{self.superadmin.nik}/")
        self.assertEqual(res_self.status_code, status.HTTP_400_BAD_REQUEST)

    def test_ho_scope_and_locam_branch_assignment_contracts(self):
        self.client.force_authenticate(user=self.superadmin)

        # 1. Buat akun HO dengan scope cabang spesifik (ho_assigned_branches -> User.assigned_branches)
        res_ho = self.client.post(
            "/api/v1/users/",
            {
                "nik": 2026000201,
                "username": "ho_regional",
                "full_name": "HO Regional Jawa",
                "email": "ho_reg@indomaret.co.id",
                "role": "HO",
                "ho_assigned_branches": ["bdg", "jkt1", "BDG"],
            },
            format="json",
        )
        self.assertEqual(res_ho.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_ho.data["ho_assigned_branches"], ["BDG", "JKT1"])
        ho_user = User.objects.get(nik=2026000201)
        self.assertEqual(ho_user.assigned_branches, ["BDG", "JKT1"])

        # 2. Buat akun LOCAM dan assign cabang via assigned_branches (list NIK)
        res_locam = self.client.post(
            "/api/v1/users/",
            {
                "nik": 2026000202,
                "username": "locam_test01",
                "full_name": "LOCAM Test 01",
                "role": "LOCAM",
                "assigned_branches": [self.cabang.nik],
            },
            format="json",
        )
        self.assertEqual(res_locam.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_locam.data["assigned_branch_niks"], [self.cabang.nik])
        self.cabang.refresh_from_db()
        self.assertEqual(self.cabang.manager_id, 2026000202)


class SeedAccountsCommandTests(TestCase):
    """Menguji idempotensi management command seed_accounts dengan mock Supabase."""

    databases = {"default", "master_toko_db"}

    @patch("apps.accounts.management.commands.seed_accounts.connections")
    def test_seed_accounts_idempotent_with_mocked_supabase(self, mock_conns):
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            ("BDG", "WEST", "BANDUNG"),
            ("JKT", "JABODETABEK", "JAKARTA"),
            ("SBY", "EAST", "SURABAYA"),
        ]
        cm = MagicMock()
        cm.__enter__.return_value = mock_cursor
        cm.__exit__.return_value = False
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = cm
        mock_conns.__getitem__.return_value = mock_conn

        call_command("seed_accounts")
        count_first = User.objects.count()
        self.assertGreater(count_first, 50)

        call_command("seed_accounts")
        self.assertEqual(User.objects.count(), count_first)
