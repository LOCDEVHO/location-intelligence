from unittest.mock import MagicMock, patch
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from apps.accounts.models import User
from config.db_router import HybridDatabaseRouter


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
        # Rotasi: LOCAM A -> Cab B, LOCAM B -> Cab C, LOCAM C -> Cab A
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
        # LOCAM_A masih membawahi cab_a, tidak boleh langsung dinaikkan menjadi RLM
        self.locam_a.role = User.RoleChoices.RLM
        self.locam_a.manager = self.sm
        with self.assertRaises(ValidationError):
            self.locam_a.save()

    def test_promotion_succeeds_after_reassignment_and_new_hire_joins(self):
        # 1. Pendatang baru masuk sebagai LOCAM pengganti
        new_locam = User.objects.create_user(
            nik=3000000010, username="LOCAM_NEW", password="123", role=User.RoleChoices.LOCAM, manager=self.rlm
        )
        # 2. Alihkan cab_a ke pendatang baru
        self.cab_a.manager = new_locam
        self.cab_a.save()

        # 3. LOCAM_A sekarang aman dipromosikan menjadi RLM di bawah SM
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
                manager=self.rlm,  # Harus LOCAM, bukan RLM
            )

    def test_delete_manager_sets_subordinates_manager_to_null(self):
        # Menghapus RLM tidak menghapus LOCAM maupun CABANG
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

        self.assertEqual(User.objects.count(), 19)  # 1 SA + 15 Admin + 3 Cabang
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