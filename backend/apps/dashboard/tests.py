from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.master_toko.models import ResumePerformance
from apps.master_toko.services.analytics import (
    get_dashboard_overview_data,
    get_dashboard_trend_data,
    resolve_hierarchy_rows,
)

User = get_user_model()


def _make_mock_cursor_cm(fetchall_side_effects):
    """Helper membuat context manager cursor mock untuk connections['master_toko_db']."""
    mock_cursor = MagicMock()
    mock_cursor.fetchall.side_effect = fetchall_side_effects
    cm = MagicMock()
    cm.__enter__.return_value = mock_cursor
    cm.__exit__.return_value = False
    return cm


class Phase4HierarchyAndAnalyticsBaseTestCase(TestCase):
    """Setup hierarki SM -> RLM -> LOCAM -> CABANG."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.client = APIClient()

        self.superadmin = User.objects.create_user(
            nik=9999000000,
            username="superadmin_test",
            password="TestPassword123!",
            role="SUPERADMIN",
            full_name="Super Admin",
        )
        self.ho_user = User.objects.create_user(
            nik=8888000001,
            username="ho_test",
            password="TestPassword123!",
            role="HO",
            full_name="Head Office",
        )

        self.sm_a = User.objects.create_user(
            nik=1000000001,
            username="SM_ANDI",
            password="TestPassword123!",
            role="SM",
            full_name="Andi SM",
        )
        self.rlm_a1 = User.objects.create_user(
            nik=2000000001,
            username="RLM_BUDI",
            password="TestPassword123!",
            role="RLM",
            full_name="Budi RLM",
            manager=self.sm_a,
        )
        self.locam_a1 = User.objects.create_user(
            nik=3000000001,
            username="LOCAM_CITRA",
            password="TestPassword123!",
            role="LOCAM",
            full_name="Citra LOCAM",
            manager=self.rlm_a1,
            kode_cabang="BDG,JKT1",
        )
        self.locam_empty = User.objects.create_user(
            nik=3000000002,
            username="LOCAM_KOSONG",
            password="TestPassword123!",
            role="LOCAM",
            full_name="Kosong LOCAM",
            manager=self.rlm_a1,
            kode_cabang="SBY",
        )

        self.cabang_bdg = User.objects.create_user(
            nik=6666000001,
            username="BDG",
            password="TestPassword123!",
            role="CABANG",
            full_name="Cabang Bandung",
            manager=self.locam_a1,
            kode_cabang="BDG",
        )
        self.cabang_jkt1 = User.objects.create_user(
            nik=6666000002,
            username="JKT1",
            password="TestPassword123!",
            role="CABANG",
            full_name="Cabang Jakarta 1",
            manager=self.locam_a1,
            kode_cabang="JKT1",
        )
        self.cabang_sby = User.objects.create_user(
            nik=6666000003,
            username="SBY",
            password="TestPassword123!",
            role="CABANG",
            full_name="Cabang Surabaya",
            manager=self.locam_empty,
            kode_cabang="SBY",
        )

        ResumePerformance.objects.create(
            periode=date(2026, 9, 1),
            perf=Decimal("52.50"),
            updated_by_id=9999000000,
        )
        ResumePerformance.objects.create(
            periode=date(2026, 10, 1),
            perf=Decimal("60.00"),
            updated_by_id=9999000000,
        )


class HierarchyScopeResolutionTests(Phase4HierarchyAndAnalyticsBaseTestCase):
    """Menguji pemetaan hierarki & pembatasan cakupan RBAC lintas role."""

    @patch("apps.master_toko.services.analytics.Branch.objects")
    def test_hierarchy_scope_per_role(self, mock_branch_mgr):
        mock_branch_mgr.using.return_value.values_list.return_value = ["BDG", "JKT1", "SBY"]

        # Nasional (SUPERADMIN) melihat semua 3 cabang
        rows_sa, levels_sa = resolve_hierarchy_rows(self.superadmin)
        self.assertTrue({"BDG", "JKT1", "SBY"}.issubset({r["CABANG"] for r in rows_sa}))
        self.assertEqual(levels_sa, ["SM", "RLM", "LOCAM", "CABANG"])

        # LOCAM_CITRA hanya melihat BDG & JKT1
        rows_locam, levels_locam = resolve_hierarchy_rows(self.locam_a1)
        self.assertEqual({r["CABANG"] for r in rows_locam if r["CABANG"]}, {"BDG", "JKT1"})
        self.assertEqual(levels_locam, ["CABANG"])
        self.assertTrue(all(r["SM"] == "SM_ANDI" and r["RLM"] == "RLM_BUDI" for r in rows_locam))

        # CABANG BDG terkunci hanya pada BDG
        rows_cabang, levels_cabang = resolve_hierarchy_rows(self.cabang_bdg)
        self.assertEqual(len(rows_cabang), 1)
        self.assertEqual(rows_cabang[0]["CABANG"], "BDG")
        self.assertEqual(levels_cabang, ["CABANG"])


class DashboardOverviewAnalyticsTests(Phase4HierarchyAndAnalyticsBaseTestCase):
    """Menguji kalkulasi OVER/UNDER, bucket proporsional, zero-store visibility & API."""

    @patch("apps.master_toko.services.analytics.connections")
    @patch("apps.master_toko.services.analytics.Branch.objects")
    def test_overview_buckets_zero_store_and_sorting(self, mock_branch_mgr, mock_conns):
        mock_branch_mgr.using.return_value.values_list.return_value = ["BDG", "JKT1", "SBY"]

        # Urutan eksekusi cursor.fetchall() di get_dashboard_overview_data:
        # 1. periode_options
        # 2. bulan_go_options
        # 3. query_branch_agg: (cabang, periode_spd, over, under, total, u_0_10, u_10_20, u_20_30, u_30_40, u_40_50, u_gt_50)
        mock_db = MagicMock()
        mock_db.cursor.return_value = _make_mock_cursor_cm([
            [(date(2026, 10, 1),), (date(2026, 9, 1),)],
            [(date(2026, 7, 1),), (date(2026, 8, 1),)],
            [
                ("BDG", date(2026, 10, 1), 1, 1, 2, 0, 1, 0, 0, 0, 0),
                ("JKT1", date(2026, 10, 1), 0, 1, 1, 0, 0, 0, 0, 0, 1),
            ],
        ])
        mock_conns.__getitem__.return_value = mock_db

        data = get_dashboard_overview_data(
            self.sm_a,
            periode_spd="2026-10-01",
            bulan_go_list=["2026-07-01", "2026-08-01"],
        )

        # SM melihat 3 level tabel: RLM, LOCAM, CABANG
        self.assertEqual(data["levels"], ["RLM", "LOCAM", "CABANG"])

        # Cek tabel LOCAM: LOCAM_CITRA (3 toko, 1 OVER -> 33.33%), LOCAM_KOSONG (0 toko di paling bawah)
        locam_tbl = next(t for t in data["tables"] if t["level"] == "LOCAM")
        locam_rows = locam_tbl["rows"]
        self.assertEqual(len(locam_rows), 2)
        self.assertEqual(locam_rows[0]["LOCAM"], "LOCAM_CITRA")
        self.assertEqual(locam_rows[0]["over"], 1)
        self.assertEqual(locam_rows[0]["under"], 2)
        self.assertEqual(locam_rows[0]["total"], 3)
        self.assertEqual(locam_rows[0]["pct_over"], "33.33%")
        self.assertEqual(locam_rows[0]["u_10_20"], 1)
        self.assertEqual(locam_rows[0]["u_gt_50"], 1)

        # Zero-store entity visibility
        self.assertEqual(locam_rows[1]["LOCAM"], "LOCAM_KOSONG")
        self.assertEqual(locam_rows[1]["total"], 0)
        self.assertEqual(locam_rows[1]["pct_over"], "0.00%")
        self.assertEqual(locam_rows[1]["u_0_10"], "-")

    def test_overview_endpoint_requires_authentication(self):
        res_anon = self.client.get("/api/v1/dashboard/overview/")
        self.assertIn(res_anon.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))


class DashboardTrendAnalyticsTests(Phase4HierarchyAndAnalyticsBaseTestCase):
    """Menguji tren 6 periode terakhir, pemisahan NOT OPENED YET & pembagian 0."""

    @patch("apps.master_toko.services.analytics.connections")
    @patch("apps.master_toko.services.analytics.Branch.objects")
    def test_trend_excludes_not_opened_yet_from_pct_over(self, mock_branch_mgr, mock_conns):
        mock_branch_mgr.using.return_value.values_list.return_value = ["BDG", "JKT1"]

        # Urutan eksekusi cursor.fetchall() di get_dashboard_trend_data:
        # 1. periode_options
        # 2. bulan_go_options
        # 3. query_6_periode: (periode, kdtk_over, kdtk_under, not_opened_yet, total_opened, total_kdtk, pct_over)
        mock_db = MagicMock()
        mock_db.cursor.return_value = _make_mock_cursor_cm([
            [(date(2026, 10, 1),), (date(2026, 9, 1),)],
            [(date(2026, 10, 1),)],
            [
                (date(2026, 9, 1), 0, 0, 2, 0, 2, None),
                (date(2026, 10, 1), 1, 1, 0, 2, 2, Decimal("50.00")),
            ],
        ])
        mock_conns.__getitem__.return_value = mock_db

        trend_data = get_dashboard_trend_data(
            self.locam_a1,
            bulan_go_list=["2026-10-01"],
        )
        series = trend_data["series"]
        table_rows = trend_data["table_rows"]
        self.assertEqual(len(series), 2)

        # Titik pertama: belum buka -> total_opened = 0, pct_over = None
        self.assertEqual(table_rows[0]["not_opened_yet"], 2)
        self.assertEqual(series[0]["total_opened"], 0)
        self.assertIsNone(series[0]["pct_over"])
        self.assertEqual(table_rows[0]["pct_over"], "-")

        # Titik kedua: sudah buka -> 1 / 2 = 50.0%
        self.assertEqual(series[1]["total_opened"], 2)
        self.assertEqual(table_rows[1]["total_toko"], 2)
        self.assertAlmostEqual(series[1]["pct_over"], 50.0, places=1)
