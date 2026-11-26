from unittest.mock import MagicMock, patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.views import View
from rest_framework.test import APIRequestFactory

from apps.accounts.mixins import AdminOrSuperadminRequiredMixin, SuperadminRequiredMixin
from apps.accounts.models import User
from apps.accounts.permissions import IsAdminOrSuperadmin, IsSuperadmin
from config.db_router import HybridDatabaseRouter

MOCK_EMPTY_NEW_STORE = {"spd_periode": None, "pnl_periode": None, "rows": [], "total": None}
MOCK_SCOPE_BDG = {"allowed_branches": ["BDG"], "branch_map": {"BDG": "BANDUNG"}}


# ==============================================================================
# PHASE 2 TESTS: MODEL VALIDATION, HIERARCHY, SEEDER & DB ROUTER
# ==============================================================================


class UserModelValidationTests(TestCase):
    def test_valid_nik_10_digits_and_password_hashing(self):
        user = User.objects.create_user(
            nik=1234567890,
            username="RTN",
            email="rtn@locintel.local",
            password="StrongPassword123!",
            role=User.RoleChoices.HO,
        )
        self.assertEqual(user.nik, 1234567890)
        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertNotEqual(user.password, "StrongPassword123!")
        self.assertTrue(user.is_viewer)
        self.assertFalse(user.is_admin)
        self.assertFalse(user.is_superadmin)

    def test_invalid_nik_length_or_negative_raises_validation_error(self):
        invalid_niks = [-1234567890, 0, 123456789, 12345678901]
        for idx, bad_nik in enumerate(invalid_niks):
            with self.subTest(nik=bad_nik):
                with self.assertRaises(ValidationError):
                    User.objects.create_user(
                        nik=bad_nik,
                        username=f"baduser_{idx}",
                        password="Password123!",
                        role=User.RoleChoices.HO,
                    )

    def test_duplicate_nik_or_username_rejected(self):
        User.objects.create_user(nik=2000000001, username="ARA", password="123", role=User.RoleChoices.SM)
        with self.assertRaises(ValidationError):
            User.objects.create_user(nik=2000000001, username="ARA_2", password="123", role=User.RoleChoices.SM)
        with self.assertRaises(ValidationError):
            User.objects.create_user(nik=2000000002, username="ARA", password="123", role=User.RoleChoices.SM)


class UserHierarchyAndLifecycleTests(TestCase):
    def setUp(self):
        self.sm = User.objects.create_user(nik=3000000001, username="SM_1", password="123", role=User.RoleChoices.SM)
        self.rlm = User.objects.create_user(
            nik=3000000002, username="RLM_1", password="123", role=User.RoleChoices.RLM, manager=self.sm
        )
        self.locam_a = User.objects.create_user(
            nik=3000000003, username="LOCAM_A", password="123", role=User.RoleChoices.LOCAM, manager=self.rlm
        )
        self.locam_b = User.objects.create_user(
            nik=3000000004, username="LOCAM_B", password="123", role=User.RoleChoices.LOCAM, manager=self.rlm
        )
        self.locam_c = User.objects.create_user(
            nik=3000000005, username="LOCAM_C", password="123", role=User.RoleChoices.LOCAM, manager=self.rlm
        )
        self.cab_a = User.objects.create_user(
            nik=6666000001,
            username="CABA",
            password="123",
            role=User.RoleChoices.CABANG,
            kode_cabang="CABA",
            manager=self.locam_a,
        )
        self.cab_b = User.objects.create_user(
            nik=6666000002,
            username="CABB",
            password="123",
            role=User.RoleChoices.CABANG,
            kode_cabang="CABB",
            manager=self.locam_b,
        )
        self.cab_c = User.objects.create_user(
            nik=6666000003,
            username="CABC",
            password="123",
            role=User.RoleChoices.CABANG,
            kode_cabang="CABC",
            manager=self.locam_c,
        )

    def test_branch_rotation_a_to_b_to_c_to_a(self):
        self.cab_b.manager = self.locam_a
        self.cab_b.save()

        self.cab_c.manager = self.locam_b
        self.cab_c.save()

        self.cab_a.manager = self.locam_c
        self.cab_a.save()

        self.assertEqual(list(self.locam_a.subordinates.all()), [self.cab_b])
        self.assertEqual(list(self.locam_b.subordinates.all()), [self.cab_c])
        self.assertEqual(list(self.locam_c.subordinates.all()), [self.cab_a])

    def test_promotion_blocked_if_old_subordinates_not_reassigned(self):
        self.locam_a.role = User.RoleChoices.RLM
        self.locam_a.manager = self.sm
        with self.assertRaises(ValidationError):
            self.locam_a.save()

    def test_promotion_succeeds_after_reassignment_and_new_hire_joins(self):
        new_locam = User.objects.create_user(
            nik=3000000010, username="LOCAM_NEW", password="123", role=User.RoleChoices.LOCAM, manager=self.rlm
        )
        self.cab_a.manager = new_locam
        self.cab_a.save()

        self.locam_a.role = User.RoleChoices.RLM
        self.locam_a.manager = self.sm
        self.locam_a.save()

        self.locam_a.refresh_from_db()
        self.assertEqual(self.locam_a.role, User.RoleChoices.RLM)
        self.assertEqual(self.locam_a.manager, self.sm)
        self.assertEqual(self.cab_a.manager, new_locam)

    def test_self_referencing_and_invalid_pairing_rejected(self):
        self.sm.manager = self.sm
        with self.assertRaises(ValidationError):
            self.sm.save()

        with self.assertRaises(ValidationError):
            User.objects.create_user(
                nik=6666000099,
                username="BAD_CAB",
                password="123",
                role=User.RoleChoices.CABANG,
                kode_cabang="BDG",
                manager=self.rlm,
            )

    def test_delete_manager_sets_subordinates_manager_to_null(self):
        self.rlm.delete()
        self.locam_a.refresh_from_db()
        self.cab_a.refresh_from_db()
        self.assertIsNone(self.locam_a.manager)
        self.assertEqual(self.cab_a.manager, self.locam_a)


class SeedAccountsCommandTests(TestCase):
    @patch("apps.accounts.management.commands.seed_accounts.connections")
    def test_seed_accounts_idempotent_with_mocked_supabase(self, mock_connections):
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            ("ABN", "EAST", "AMBON"),
            ("ACH", "SUMATERA", "ACEH"),
            ("BDG", "WEST", "BANDUNG"),
        ]
        mock_connections.__getitem__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

        call_command("seed_accounts", default_password="TestPassword123")
        call_command("seed_accounts", default_password="TestPassword123")

        # 1 Superadmin + 15 Admin + 41 Struktural (5 SM, 11 RLM, 25 LOCAM) + 3 Cabang = 60
        self.assertEqual(User.objects.count(), 60)
        bdg = User.objects.get(username="BDG")
        self.assertEqual(bdg.nik, 6666000003)
        self.assertEqual(bdg.kode_cabang, "BDG")
        self.assertTrue(bdg.check_password("TestPassword123"))


class HybridDatabaseRouterTests(TestCase):
    def test_accounts_routes_strictly_to_default_db(self):
        router = HybridDatabaseRouter()
        self.assertEqual(router.db_for_read(User), "default")
        self.assertEqual(router.db_for_write(User), "default")
        self.assertTrue(router.allow_migrate("default", "accounts"))
        self.assertFalse(router.allow_migrate("master_toko_db", "accounts"))


# ==============================================================================
# PHASE 3 TESTS: AUTHENTICATION, RBAC, SIDEBAR UI, ACCOUNT SETTINGS & CRUD
# ==============================================================================


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.password = "LocIntel@2026"
        self.active_user = User.objects.create_user(
            nik=9999000001,
            username="admin01",
            full_name="Admin Operasional 01",
            password=self.password,
            role=User.RoleChoices.ADMIN,
        )
        self.inactive_user = User.objects.create_user(
            nik=9999000002,
            username="admin02",
            full_name="Admin Nonaktif",
            password=self.password,
            role=User.RoleChoices.ADMIN,
            is_active=False,
        )

    def test_anonymous_user_redirected_to_login_from_protected_routes(self):
        protected_urls = [
            reverse("dashboard:index"),
            reverse("accounts:settings"),
            reverse("accounts:user_list"),
            reverse("master_toko:index"),
            reverse("master_buka_toko:index"),
        ]
        login_url = reverse("accounts:login")
        for url in protected_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(login_url, response.url)

    @patch("apps.dashboard.views.get_resume_new_store_performance", return_value=MOCK_EMPTY_NEW_STORE)
    @patch("apps.dashboard.views.get_user_hierarchy_scope", return_value=MOCK_SCOPE_BDG)
    def test_login_success_and_authenticated_user_redirected_from_login_page(self, *_mocks):
        login_url = reverse("accounts:login")
        response = self.client.post(
            login_url,
            {"username": "admin01", "password": self.password},
        )
        self.assertRedirects(response, reverse("dashboard:index"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

        get_login_again = self.client.get(login_url)
        self.assertRedirects(get_login_again, reverse("dashboard:index"))

    def test_login_fails_for_wrong_password_or_inactive_user(self):
        login_url = reverse("accounts:login")

        res_wrong = self.client.post(login_url, {"username": "admin01", "password": "WrongPassword!"})
        self.assertEqual(res_wrong.status_code, 200)
        self.assertFalse(res_wrong.wsgi_request.user.is_authenticated)

        res_inactive = self.client.post(login_url, {"username": "admin02", "password": self.password})
        self.assertEqual(res_inactive.status_code, 200)
        self.assertFalse(res_inactive.wsgi_request.user.is_authenticated)

    def test_logout_requires_post_and_clears_session(self):
        self.client.force_login(self.active_user)
        logout_url = reverse("accounts:logout")

        res_get = self.client.get(logout_url)
        self.assertEqual(res_get.status_code, 405)

        res_post = self.client.post(logout_url)
        self.assertRedirects(res_post, reverse("accounts:login"))
        self.assertFalse(res_post.wsgi_request.user.is_authenticated)


class RBACAccessAndSidebarTests(TestCase):
    def setUp(self):
        self.superadmin = User.objects.create_user(
            nik=9999000000,
            username="superadmin",
            full_name="Superadmin Pusat",
            password="LocIntel@2026",
            role=User.RoleChoices.SUPERADMIN,
        )
        self.admin = User.objects.create_user(
            nik=9999000001,
            username="admin01",
            full_name="Admin 01",
            password="LocIntel@2026",
            role=User.RoleChoices.ADMIN,
        )
        self.viewer_cabang = User.objects.create_user(
            nik=6666000001,
            username="BDG",
            full_name="Cabang Bandung",
            password="LocIntel@2026",
            role=User.RoleChoices.CABANG,
            kode_cabang="BDG",
        )
        self.factory = RequestFactory()
        self.api_factory = APIRequestFactory()

    @patch("apps.accounts.forms.connections")
    def test_master_akun_routes_accessible_only_by_superadmin(self, mock_connections):
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [("BDG", "BANDUNG", "WEST")]
        mock_connections.__getitem__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

        master_akun_urls = [
            reverse("accounts:user_list"),
            reverse("accounts:user_create"),
            reverse("accounts:user_edit", kwargs={"nik": self.viewer_cabang.nik}),
        ]

        self.client.force_login(self.superadmin)
        for url in master_akun_urls:
            with self.subTest(role="SUPERADMIN", url=url):
                res = self.client.get(url)
                self.assertEqual(res.status_code, 200)

        for non_sa_user in [self.admin, self.viewer_cabang]:
            self.client.force_login(non_sa_user)
            for url in master_akun_urls:
                with self.subTest(role=non_sa_user.role, url=url):
                    res = self.client.get(url)
                    self.assertEqual(res.status_code, 403)

    @patch("apps.dashboard.views.get_resume_new_store_performance", return_value=MOCK_EMPTY_NEW_STORE)
    @patch("apps.dashboard.views.get_user_hierarchy_scope", return_value=MOCK_SCOPE_BDG)
    def test_sidebar_menu_visibility_per_role(self, *_mocks):
        dashboard_url = reverse("dashboard:index")
        master_akun_url = reverse("accounts:user_list")
        settings_url = reverse("accounts:settings")

        self.client.force_login(self.superadmin)
        res_sa = self.client.get(dashboard_url)
        self.assertContains(res_sa, master_akun_url)
        self.assertContains(res_sa, settings_url)

        for non_sa in [self.admin, self.viewer_cabang]:
            self.client.force_login(non_sa)
            res = self.client.get(dashboard_url)
            self.assertNotContains(res, master_akun_url)
            self.assertContains(res, settings_url)

    def test_rbac_mixins_and_drf_permissions_contracts(self):
        class DummyAdminWriteView(AdminOrSuperadminRequiredMixin, View):
            def get(self, request):
                return HttpResponse("ok")

        class DummySuperadminOnlyView(SuperadminRequiredMixin, View):
            def get(self, request):
                return HttpResponse("ok")

        admin_view = DummyAdminWriteView.as_view()
        sa_view = DummySuperadminOnlyView.as_view()

        req_sa = self.factory.get("/dummy/")
        req_sa.user = self.superadmin
        self.assertEqual(admin_view(req_sa).status_code, 200)
        self.assertEqual(sa_view(req_sa).status_code, 200)

        req_adm = self.factory.get("/dummy/")
        req_adm.user = self.admin
        self.assertEqual(admin_view(req_adm).status_code, 200)
        with self.assertRaises(PermissionDenied):
            sa_view(req_adm)

        req_vw = self.factory.get("/dummy/")
        req_vw.user = self.viewer_cabang
        with self.assertRaises(PermissionDenied):
            admin_view(req_vw)
        with self.assertRaises(PermissionDenied):
            sa_view(req_vw)

        drf_req_adm = self.api_factory.post("/api/dummy/")
        drf_req_adm.user = self.admin
        drf_req_vw = self.api_factory.post("/api/dummy/")
        drf_req_vw.user = self.viewer_cabang

        self.assertTrue(IsAdminOrSuperadmin().has_permission(drf_req_adm, None))
        self.assertFalse(IsSuperadmin().has_permission(drf_req_adm, None))
        self.assertFalse(IsAdminOrSuperadmin().has_permission(drf_req_vw, None))


class AccountSettingsTests(TestCase):
    def setUp(self):
        self.old_password = "OldPassword@2026"
        self.user = User.objects.create_user(
            nik=6666000015,
            username="SBY",
            full_name="Cabang Surabaya Lama",
            password=self.old_password,
            role=User.RoleChoices.CABANG,
            kode_cabang="SBY",
        )
        self.settings_url = reverse("accounts:settings")

    def test_update_full_name_without_changing_password(self):
        self.client.force_login(self.user)
        old_hash = self.user.password

        res = self.client.post(
            self.settings_url,
            {
                "full_name": "Cabang Surabaya Baru",
                "old_password": "",
                "new_password1": "",
                "new_password2": "",
            },
        )
        self.assertRedirects(res, self.settings_url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.full_name, "Cabang Surabaya Baru")
        self.assertEqual(self.user.password, old_hash)

    @patch("apps.dashboard.views.get_resume_new_store_performance", return_value=MOCK_EMPTY_NEW_STORE)
    @patch("apps.dashboard.views.get_user_hierarchy_scope", return_value={"allowed_branches": ["SBY"], "branch_map": {"SBY": "SURABAYA"}})
    def test_update_password_retains_active_session_and_invalidates_old_password(self, *_mocks):
        self.client.force_login(self.user)
        new_password = "NewStrongPassword@2026"

        res = self.client.post(
            self.settings_url,
            {
                "full_name": "Cabang Surabaya Baru",
                "old_password": self.old_password,
                "new_password1": new_password,
                "new_password2": new_password,
            },
        )
        self.assertRedirects(res, self.settings_url)

        dash_res = self.client.get(reverse("dashboard:index"))
        self.assertEqual(dash_res.status_code, 200)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new_password))
        self.assertFalse(self.user.check_password(self.old_password))

    def test_wrong_old_password_or_mismatched_confirmation_rejected_and_role_cannot_be_tampered(self):
        self.client.force_login(self.user)

        res = self.client.post(
            self.settings_url,
            {
                "full_name": "Cabang Hacked",
                "role": User.RoleChoices.SUPERADMIN,
                "old_password": "SalahPassword123",
                "new_password1": "ValidNewPass@2026",
                "new_password2": "ValidNewPass@2026",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.RoleChoices.CABANG)
        self.assertTrue(self.user.check_password(self.old_password))


class MasterAkunCRUDTests(TestCase):
    def setUp(self):
        self.superadmin = User.objects.create_user(
            nik=9999000000,
            username="superadmin",
            full_name="Superadmin Pusat",
            password="LocIntel@2026",
            role=User.RoleChoices.SUPERADMIN,
        )
        self.sm = User.objects.create_user(
            nik=3000000001, username="SM_JKT", full_name="SM Jakarta", password="123", role=User.RoleChoices.SM
        )
        self.rlm = User.objects.create_user(
            nik=3000000002,
            username="RLM_JKT",
            full_name="RLM Jakarta",
            password="123",
            role=User.RoleChoices.RLM,
            manager=self.sm,
        )
        self.locam_a = User.objects.create_user(
            nik=3000000003,
            username="LOCAM_A",
            full_name="Locam A",
            password="123",
            role=User.RoleChoices.LOCAM,
            manager=self.rlm,
        )
        self.locam_b = User.objects.create_user(
            nik=3000000004,
            username="LOCAM_B",
            full_name="Locam B",
            password="123",
            role=User.RoleChoices.LOCAM,
            manager=self.rlm,
        )
        self.cab_bdg = User.objects.create_user(
            nik=6666000001,
            username="BDG",
            full_name="Cabang Bandung",
            password="OldCabPassword@2026",
            role=User.RoleChoices.CABANG,
            kode_cabang="BDG",
            manager=self.locam_a,
        )

    def _mock_branch_cursor(self, mock_connections):
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            ("BDG", "BANDUNG", "WEST"),
            ("JKT1", "JAKARTA 1", "JABODETABEK"),
        ]
        mock_connections.__getitem__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

    @patch("apps.accounts.forms.connections")
    def test_superadmin_can_create_user_and_reset_another_users_password(self, mock_connections):
        self._mock_branch_cursor(mock_connections)
        self.client.force_login(self.superadmin)

        # 1. Create akun cabang baru (JKT1) di bawah LOCAM_A
        create_res = self.client.post(
            reverse("accounts:user_create"),
            {
                "nik": 6666000099,
                "username": "JKT1",
                "full_name": "Cabang Jakarta 1",
                "email": "jkt1@indomaret.co.id",
                "role": User.RoleChoices.CABANG,
                "kode_cabang": "JKT1",
                "manager": self.locam_a.nik,
                "password": "InitPassword@2026",
                "is_active": True,
            },
        )
        self.assertRedirects(create_res, reverse("accounts:user_list"))
        new_cab = User.objects.get(nik=6666000099)
        self.assertEqual(new_cab.manager, self.locam_a)
        self.assertTrue(new_cab.check_password("InitPassword@2026"))

        # 2. Superadmin me-reset password akun BDG sekaligus memindahkannya ke LOCAM_B
        edit_url = reverse("accounts:user_edit", kwargs={"nik": self.cab_bdg.nik})
        edit_res = self.client.post(
            edit_url,
            {
                "nik": self.cab_bdg.nik,
                "username": "BDG",
                "full_name": "Cabang Bandung Updated",
                "email": "",
                "role": User.RoleChoices.CABANG,
                "kode_cabang": "BDG",
                "manager": self.locam_b.nik,
                "password": "ResetBySuperadmin@2026",
                "is_active": True,
            },
        )
        self.assertRedirects(edit_res, reverse("accounts:user_list"))
        self.cab_bdg.refresh_from_db()
        self.assertEqual(self.cab_bdg.manager, self.locam_b)
        self.assertTrue(self.cab_bdg.check_password("ResetBySuperadmin@2026"))

        # 3. Superadmin meng-assign banyak cabang sekaligus ke LOCAM_A (multi-select)
        locam_edit_url = reverse("accounts:user_edit", kwargs={"nik": self.locam_a.nik})
        locam_res = self.client.post(
            locam_edit_url,
            {
                "nik": self.locam_a.nik,
                "username": "LOCAM_A",
                "full_name": "Locam A",
                "email": "",
                "role": User.RoleChoices.LOCAM,
                "kode_cabang": "",
                "manager": self.rlm.nik,
                "assigned_branches": [self.cab_bdg.nik, new_cab.nik],
                "password": "",
                "is_active": True,
            },
        )
        self.assertRedirects(locam_res, reverse("accounts:user_list"))
        self.cab_bdg.refresh_from_db()
        new_cab.refresh_from_db()
        self.assertEqual(self.cab_bdg.manager, self.locam_a)
        self.assertEqual(new_cab.manager, self.locam_a)
        self.assertEqual(self.locam_a.get_role_display(), "Location Area Manager (LOCAM)")

    @patch("apps.accounts.forms.connections")
    def test_invalid_promotion_via_form_shows_validation_error_without_500(self, mock_connections):
        self._mock_branch_cursor(mock_connections)
        self.client.force_login(self.superadmin)

        edit_url = reverse("accounts:user_edit", kwargs={"nik": self.locam_a.nik})
        res = self.client.post(
            edit_url,
            {
                "nik": self.locam_a.nik,
                "username": "LOCAM_A",
                "full_name": "Locam A",
                "email": "",
                "role": User.RoleChoices.RLM,
                "kode_cabang": "",
                "manager": self.sm.nik,
                "password": "",
                "is_active": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        self.locam_a.refresh_from_db()
        self.assertEqual(self.locam_a.role, User.RoleChoices.LOCAM)

    def test_toggle_active_works_for_other_users_and_blocks_self_deactivation(self):
        self.client.force_login(self.superadmin)

        toggle_other_url = reverse("accounts:user_toggle_active", kwargs={"nik": self.cab_bdg.nik})
        res_other = self.client.post(toggle_other_url)
        self.assertRedirects(res_other, reverse("accounts:user_list"))
        self.cab_bdg.refresh_from_db()
        self.assertFalse(self.cab_bdg.is_active)

        toggle_self_url = reverse("accounts:user_toggle_active", kwargs={"nik": self.superadmin.nik})
        res_self = self.client.post(toggle_self_url)
        self.assertRedirects(res_self, reverse("accounts:user_list"))
        self.superadmin.refresh_from_db()
        self.assertTrue(self.superadmin.is_active)