from datetime import date
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.master_toko.models import (
    Branch,
    FactPnl,
    FactSpdMonthly,
    ResumePerformance,
    StoreLocation,
    StoreProfile,
)
from apps.master_toko.services.store_directory import (
    get_store_detail_data,
    get_store_directory_data,
)
from config.db_router import HybridDatabaseRouter

User = get_user_model()


class HybridMasterTokoRouterTests(TestCase):
    """Memastikan isolasi routing SQLite (ResumePerformance) vs Supabase (5 tabel)."""

    def setUp(self):
        self.router = HybridDatabaseRouter()

    def test_resume_performance_routes_to_default_sqlite(self):
        self.assertEqual(self.router.db_for_read(ResumePerformance), "default")
        self.assertEqual(self.router.db_for_write(ResumePerformance), "default")
        self.assertTrue(self.router.allow_migrate("default", "master_toko", model_name="resumeperformance"))
        self.assertFalse(self.router.allow_migrate("master_toko_db", "master_toko", model_name="resumeperformance"))

    def test_supabase_models_route_to_master_toko_db_and_never_migrate_default(self):
        for model_cls in (Branch, StoreLocation, StoreProfile, FactPnl, FactSpdMonthly):
            self.assertEqual(self.router.db_for_read(model_cls), "master_toko_db")
            self.assertEqual(self.router.db_for_write(model_cls), "master_toko_db")
            self.assertFalse(
                self.router.allow_migrate(
                    "default",
                    "master_toko",
                    model_name=model_cls._meta.model_name,
                )
            )


class StoreDirectoryAndDetailRBACTests(TestCase):
    """Menguji Store Directory service & proteksi RBAC admin master_toko."""

    def setUp(self):
        self.client = APIClient()
        self.cabang_bdg = User.objects.create_user(
            nik=6666000011,
            username="BDG",
            password="TestPassword123!",
            role="CABANG",
            full_name="Cabang Bandung",
            kode_cabang="BDG",
        )
        self.superadmin = User.objects.create_user(
            nik=9999000000,
            username="superadmin",
            password="TestPassword123!",
            role="SUPERADMIN",
            full_name="Super Admin",
        )

    @patch("apps.master_toko.services.store_directory.resolve_hierarchy_rows")
    def test_store_detail_blocks_unauthorized_branch_store(self, mock_hier):
        mock_hier.return_value = ([{"CABANG": "BDG"}], ["CABANG"])

        with patch("apps.master_toko.services.store_directory.connections") as mock_conns:
            mock_cursor = MagicMock()
            mock_cursor.fetchone.return_value = None
            cm = MagicMock()
            cm.__enter__.return_value = mock_cursor
            cm.__exit__.return_value = False
            mock_conns.__getitem__.return_value.cursor.return_value = cm

            result = get_store_detail_data(self.cabang_bdg, "JKT999")
            self.assertIsNone(result)

    @patch("apps.master_toko.services.store_directory.resolve_hierarchy_rows")
    def test_store_directory_returns_paginated_payload_for_authenticated_user(self, mock_hier):
        mock_hier.return_value = (
            [{"SM": "SM_ANDI", "RLM": "RLM_BUDI", "LOCAM": "LOCAM_CITRA", "CABANG": "BDG"}],
            ["SM", "RLM", "LOCAM", "CABANG"],
        )

        with patch("apps.master_toko.services.store_directory.connections") as mock_conns:
            mock_cursor = MagicMock()
            # Urutan aktual di store_directory.py:
            # 1. fetchone() #1 -> opt_row: (store_formats, store_types, domains, statuses)
            # 2. fetchone() #2 -> total_count: (1,)
            # 3. fetchall() #1 -> daftar baris toko terpaginasi
            mock_cursor.fetchone.side_effect = [
                (["REG"], ["MINIMARKET"], ["URBAN"], ["ACTIVE"]),
                (1,),
            ]
            mock_cursor.description = [
                ("kdtk",), ("loc_id",), ("store_name",), ("branch_id",),
                ("status",), ("store_format",), ("tglbuka",), ("spdrab",), ("latest_spd",),
            ]
            mock_cursor.fetchall.return_value = [
                ("BDG001", "LOC_001", "INDO BANDUNG 1", "BDG", "ACTIVE", "REG", date(2025, 1, 1), 10000000, 12000000),
            ]
            cm = MagicMock()
            cm.__enter__.return_value = mock_cursor
            cm.__exit__.return_value = False
            mock_conns.__getitem__.return_value.cursor.return_value = cm

            res = get_store_directory_data(self.superadmin, q="BDG001")
            self.assertEqual(res["total_count"], 1)
            self.assertEqual(res["items"][0]["kdtk"], "BDG001")
