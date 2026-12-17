from datetime import date
from unittest.mock import MagicMock, patch
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.master_toko.services.analytics import (
    get_dashboard_breakdown_data,
    get_dashboard_drilldown_stores_data,
    get_dashboard_trend_data,
)


class _DummyCursorContext:
    def __init__(self, rows_sequence):
        self._rows_sequence = list(rows_sequence)
        self.executed = []
        self._current_rows = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False

    def execute(self, sql, params=None):
        self.executed.append((sql, params))
        self._current_rows = self._rows_sequence.pop(0) if self._rows_sequence else []

    def fetchall(self):
        return self._current_rows


class DashboardPhase2Tests(TestCase):
    def setUp(self):
        self.sm_user = User.objects.create_user(
            nik=2000000001,
            username="SM_A",
            full_name="Senior Manager A",
            role=User.RoleChoices.SM,
            password="Password123!",
        )
        self.rlm_user = User.objects.create_user(
            nik=2000000002,
            username="RLM_B",
            full_name="RLM B",
            role=User.RoleChoices.RLM,
            manager=self.sm_user,
            password="Password123!",
        )
        self.locam_user = User.objects.create_user(
            nik=2000000003,
            username="LOCAM_C",
            full_name="LOCAM C",
            role=User.RoleChoices.LOCAM,
            manager=self.rlm_user,
            password="Password123!",
        )
        self.cab_user = User.objects.create_user(
            nik=6666000004,
            username="TGR1",
            full_name="Cabang TGR1",
            role=User.RoleChoices.CABANG,
            kode_cabang="TGR1",
            manager=self.locam_user,
            password="Password123!",
        )
        self.client = APIClient()

    @patch("apps.master_toko.services.analytics.get_merged_evaluation_periods", return_value=[{"value": "2026-10-01", "label": "OCT 2026", "source": "monthly"}])
    @patch("apps.master_toko.services.analytics.connections")
    @patch("apps.master_toko.services.analytics.Branch")
    def test_breakdown_4_tabs_investment_hierarchy_and_modis(self, mock_branch, mock_conns, _mock_merged):
        mock_branch.objects.using.return_value.values_list.return_value = ["TGR1"]

        # 3 cursor calls: periode_options, weekly_month_options, bulan_go_options, lalu query_breakdown
        dummy_cursor = _DummyCursorContext(
            [
                [(date(2026, 10, 1),)],
                [(date(2026, 10, 1),)],
                [(date(2026, 9, 1),)],
                [
                    ("STORE_TYPE", "RUKO", date(2026, 10, 1), 2, 1, 3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                    ("DOMAIN", "PERUMAHAN", date(2026, 10, 1), 2, 1, 3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                    ("INVESTASI_CABANG", "TGR1", date(2026, 10, 1), 2, 1, 3, 0, 0, 0, 0, 0, 0, 1500000000.0, 1000000000.0, 500000000.0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                    ("MODIS", "DRY", date(2026, 10, 1), 2, 1, 3, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                    ("MODIS", "COFFEE", date(2026, 10, 1), 1, 2, 3, 1, 1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                    ("MODIS", "NON-COFFEE", date(2026, 10, 1), 3, 0, 3, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                ],
            ]
        )
        mock_db = MagicMock()
        mock_db.cursor.return_value = dummy_cursor
        mock_conns.__getitem__.return_value = mock_db

        res = get_dashboard_breakdown_data(self.sm_user)
        self.assertEqual(res["by_store_type"]["row_count"], 1)
        self.assertEqual(res["by_domain"]["row_count"], 1)
        self.assertEqual(res["by_investment"]["levels"], ["RLM", "LOCAM", "CABANG"])
        self.assertEqual(len(res["by_investment"]["tables"]), 3)
        cab_tbl = res["by_investment"]["tables"][2]
        self.assertEqual(cab_tbl["rows"][0]["total_investasi"], 1500000000.0)
        self.assertEqual(cab_tbl["rows"][0]["avg_investasi"], 500000000.0)

        modis_labels = [r["label"] for r in res["by_modis"]["rows"]]
        self.assertEqual(modis_labels, ["DRY", "COFFEE", "NON-COFFEE"])
        self.assertEqual(res["by_modis"]["rows"][2]["pct_over"], "100.00%")

    @patch("apps.master_toko.services.analytics.get_merged_evaluation_periods", return_value=[{"value": "2026-10-01", "label": "OCT 2026", "source": "monthly"}])
    @patch("apps.master_toko.services.analytics.connections")
    @patch("apps.master_toko.services.analytics.Branch")
    def test_trend_monthly_and_weekly(self, mock_branch, mock_conns, _mock_merged):
        mock_branch.objects.using.return_value.values_list.return_value = ["TGR1"]

        dummy_cursor = _DummyCursorContext(
            [
                [(date(2026, 10, 1),)],
                [(date(2026, 10, 1),), (date(2026, 9, 1),)],
                [(date(2026, 9, 1),)],
                [(date(2026, 10, 7), 4, 2, 1, 6, 7, 66.67)],
            ]
        )
        mock_db = MagicMock()
        mock_db.cursor.return_value = dummy_cursor
        mock_conns.__getitem__.return_value = mock_db

        res = get_dashboard_trend_data(self.cab_user, granularity="weekly")
        self.assertEqual(res["granularity"], "weekly")
        self.assertEqual(res["locked_branch"], "TGR1")
        self.assertEqual(res["active_periode_bulan"], ["2026-09-01", "2026-10-01"])
        self.assertEqual(res["series"][0]["label"], "07 OCT 2026")
        self.assertEqual(res["table_rows"][0]["pct_over"], "66.67%")

    @patch("apps.master_toko.services.analytics.connections")
    @patch("apps.master_toko.services.analytics.Branch")
    def test_drilldown_endpoint_rbac_and_filters(self, mock_branch, mock_conns):
        mock_branch.objects.using.return_value.values_list.return_value = ["TGR1", "JKT1"]

        dummy_cursor = _DummyCursorContext(
            [
                [
                    (
                        "F123",
                        "TOKO TEST",
                        "TGR1",
                        "RUKO",
                        "PERUMAHAN",
                        date(2026, 8, 15),
                        date(2026, 10, 1),
                        15000000.0,
                        16500000.0,
                        850000000.0,
                        1,
                        1,
                        0.0,
                    )
                ]
            ]
        )
        mock_db = MagicMock()
        mock_db.cursor.return_value = dummy_cursor
        mock_conns.__getitem__.return_value = mock_db

        self.client.force_authenticate(user=self.cab_user)

        # 1. RBAC Negative Case: User TGR1 meminta cabang luar (JKT1) -> irisan kosong (0 baris, tanpa query DB)
        resp_blocked = self.client.get(
            "/api/v1/dashboard/drilldown-stores/",
            {"source": "breakdown_modis", "modis": "DRY", "status": "OVER", "cabang": "JKT1"},
        )
        self.assertEqual(resp_blocked.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_blocked.json()["row_count"], 0)
        self.assertEqual(len(dummy_cursor.executed), 0)

        # 2. RBAC Positive Case: User TGR1 mengakses scope sah -> terkunci ke TGR1 & mengembalikan 1 baris
        resp = self.client.get(
            "/api/v1/dashboard/drilldown-stores/",
            {"source": "breakdown_modis", "modis": "DRY", "status": "OVER"},
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        payload = resp.json()
        self.assertEqual(payload["row_count"], 1)
        self.assertEqual(payload["rows"][0]["kdtk"], "F123")
        self.assertEqual(payload["rows"][0]["status"], "OVER")
        self.assertEqual(payload["rows"][0]["investasi"], 850000000.0)
        _, sql_params = dummy_cursor.executed[0]
        self.assertEqual(sql_params[1], ["TGR1"])


def _make_mock_cursor_cm(fetch_one_sequence=None, fetch_all_sequence=None):
    one_items = list(fetch_one_sequence or [])
    all_items = list(fetch_all_sequence or [])

    cursor = MagicMock()
    cursor.execute.return_value = None
    cursor.fetchone.side_effect = lambda: one_items.pop(0) if one_items else None
    cursor.fetchall.side_effect = lambda: all_items.pop(0) if all_items else []

    cm = MagicMock()
    cm.__enter__.return_value = cursor
    cm.__exit__.return_value = False
    return cm


class DashboardResumeNewStoreControllerTests(TestCase):
    """Menguji filter Resume New Store, controller superadmin lintas role, dan edge case."""

    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.client = APIClient()
        self.superadmin = User.objects.create_user(
            nik=9999000010,
            username="sa_resume",
            password="TestPassword123!",
            role="SUPERADMIN",
            full_name="Superadmin Resume",
        )
        self.cabang_user = User.objects.create_user(
            nik=6666000010,
            username="BDG_RESUME",
            password="TestPassword123!",
            role="CABANG",
            kode_cabang="BDG",
            full_name="Cabang Bandung Resume",
        )

    @patch("apps.master_toko.services.analytics.connections")
    def test_superadmin_filter_controls_all_roles_and_non_superadmin_cannot_mutate(self, mock_conns):
        mock_db = MagicMock()
        mock_db.cursor.return_value = _make_mock_cursor_cm(
            fetch_one_sequence=[
                (
                    [date(2026, 10, 1), date(2026, 9, 1)],
                    [date(2026, 10, 1), date(2026, 9, 1)],
                    [date(2026, 9, 1), date(2026, 8, 1)],
                    [date(2026, 8, 1), date(2026, 7, 1)],
                ),
            ],
            fetch_all_sequence=[
                [
                    (date(2026, 8, 1), 2, date(2026, 9, 1), date(2026, 8, 1), 2, 1, 3, 2, 1, 3, 2, 0, 0, 1),
                ],
            ],
        )
        mock_conns.__getitem__.return_value = mock_db

        self.client.force_authenticate(user=self.superadmin)
        res_sa = self.client.get(
            "/api/v1/dashboard/resume/",
            {
                "bulan_go": ["2026-07-01", "2026-08-01"],
                "periode_spd": "2026-09-01",
                "periode_pnl": "2026-08-01",
            },
        )
        self.assertEqual(res_sa.status_code, status.HTTP_200_OK)
        self.assertTrue(res_sa.data["is_superadmin"])
        self.assertEqual(
            res_sa.data["new_store"]["active_filters"],
            {
                "bulan_go": ["2026-07-01", "2026-08-01"],
                "periode_spd": "2026-09-01",
                "periode_pnl": "2026-08-01",
            },
        )

        # Role CABANG mencoba mengirim parameter berbeda, tetapi state controller superadmin tetap dipertahankan.
        mock_db.cursor.return_value = _make_mock_cursor_cm(
            fetch_one_sequence=[
                (
                    [date(2026, 10, 1), date(2026, 9, 1)],
                    [date(2026, 10, 1), date(2026, 9, 1)],
                    [date(2026, 9, 1), date(2026, 8, 1)],
                    [date(2026, 8, 1), date(2026, 7, 1)],
                ),
            ],
            fetch_all_sequence=[
                [
                    (date(2026, 8, 1), 2, date(2026, 9, 1), date(2026, 8, 1), 2, 1, 3, 2, 1, 3, 2, 0, 0, 1),
                ],
            ],
        )
        self.client.force_authenticate(user=self.cabang_user)
        res_cab = self.client.get(
            "/api/v1/dashboard/resume/",
            {
                "bulan_go": ["2026-07-01"],
                "periode_spd": "2026-10-01",
                "periode_pnl": "2026-09-01",
            },
        )
        self.assertEqual(res_cab.status_code, status.HTTP_200_OK)
        self.assertFalse(res_cab.data["is_superadmin"])
        self.assertEqual(
            res_cab.data["new_store"]["active_filters"],
            {
                "bulan_go": ["2026-07-01", "2026-08-01"],
                "periode_spd": "2026-09-01",
                "periode_pnl": "2026-08-01",
            },
        )

    @patch("apps.master_toko.services.analytics.get_merged_evaluation_periods", return_value=[])
    @patch("apps.master_toko.services.analytics.connections")
    def test_edge_cases_empty_rows_null_pnl_zero_spdrab_and_invalid_dates(self, mock_conns, _mock_merged):
        from apps.master_toko.services.analytics import get_resume_new_store_performance

        # Kasus 1: Baris kosong -> tidak division-by-zero
        mock_db = MagicMock()
        mock_db.cursor.return_value = _make_mock_cursor_cm(
            fetch_one_sequence=[([date(2026, 10, 1)], [date(2026, 10, 1)], [date(2026, 10, 1)], [date(2026, 9, 1)])],
            fetch_all_sequence=[[]],
        )
        mock_conns.__getitem__.return_value = mock_db

        empty_res = get_resume_new_store_performance(
            bulan_go_list=["invalid-month", "9999-13-45"],
            periode_spd="not-a-date",
            periode_pnl="2026-99-99",
        )
        self.assertEqual(empty_res["rows"], [])
        self.assertIsNone(empty_res["total"])
        self.assertEqual(empty_res["active_filters"]["bulan_go"], [])
        self.assertIsNone(empty_res["active_filters"]["periode_spd"])
        self.assertIsNone(empty_res["active_filters"]["periode_pnl"])

        # Kasus 2: spd <= spdrab (termasuk spdrab=0) masuk spd_under, pnl NULL tidak masuk pnl_total
        mock_db.cursor.return_value = _make_mock_cursor_cm(
            fetch_one_sequence=[([date(2026, 10, 1)], [date(2026, 10, 1)], [date(2026, 10, 1)], [date(2026, 9, 1)])],
            fetch_all_sequence=[[
                # open_month, usia, spd_per, pnl_per, s_over, s_under, s_tot, p_prof, p_loss, p_tot, k1, k2, k3, k4
                (date(2026, 9, 1), 1, date(2026, 10, 1), date(2026, 10, 1), 0, 2, 2, 0, 0, 0, 0, 0, 0, 0),
            ]],
        )
        null_pnl_res = get_resume_new_store_performance()
        row0 = null_pnl_res["rows"][0]
        self.assertEqual(row0["spd_under"], 2)
        self.assertEqual(row0["spd_pct_over"], 0)
        self.assertEqual(row0["pnl_total"], 0)
        self.assertEqual(row0["pnl_pct_profit"], 0)
        self.assertEqual(row0["k_total"], 0)
