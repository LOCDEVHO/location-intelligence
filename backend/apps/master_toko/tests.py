from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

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
from apps.master_toko.services.store_lifecycle_csv import (
    PROFILE_INHERITABLE_COLS,
    process_close_store_csv,
    process_mutate_store_csv,
    process_new_store_csv,
)
from config.db_router import HybridDatabaseRouter

User = get_user_model()


def _make_csv_file(filename: str, content: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(filename, content.encode("utf-8"), content_type="text/csv")


def _build_mock_db_context(cursor: MagicMock):
    cm = MagicMock()
    cm.__enter__.return_value = cursor
    cm.__exit__.return_value = False
    conn = MagicMock()
    conn.cursor.return_value = cm
    return conn


class HybridMasterTokoRouterTests(TestCase):
    """Memastikan isolasi routing tabel master_toko ke master_toko_db."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.router = HybridDatabaseRouter()

    def test_resume_performance_routes_to_master_toko_db(self):
        self.assertEqual(self.router.db_for_read(ResumePerformance), "master_toko_db")
        self.assertEqual(self.router.db_for_write(ResumePerformance), "master_toko_db")
        self.assertTrue(self.router.allow_migrate("master_toko_db", "master_toko", model_name="resumeperformance"))
        self.assertFalse(self.router.allow_migrate("default", "master_toko", model_name="resumeperformance"))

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
    """Menguji Store Directory service & pembatasan akses lintas cabang."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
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
            mock_conns.__getitem__.return_value = _build_mock_db_context(mock_cursor)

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
            # 1) fetchone() pertama -> opt_row: (store_formats, store_types, domains, statuses)
            # 2) fetchone() kedua -> total_count: (1,)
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
            mock_conns.__getitem__.return_value = _build_mock_db_context(mock_cursor)

            res = get_store_directory_data(self.superadmin, q="BDG001")
            self.assertEqual(res["total_count"], 1)
            self.assertEqual(res["items"][0]["kdtk"], "BDG001")


class AdminMasterTokoApiTests(APITestCase):
    """Menguji RBAC, Resume CRUD, Bulk SPD/P&L Upsert (COALESCE), dan Endpoint Siklus Hidup Toko."""

    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            nik=9999000001,
            username="admin01",
            password="TestPassword123!",
            role="ADMIN",
            full_name="Admin Operasional 01",
        )
        self.cabang = User.objects.create_user(
            nik=6666000011,
            username="BDG",
            password="TestPassword123!",
            role="CABANG",
            full_name="Cabang Bandung",
            kode_cabang="BDG",
        )

    def test_rbac_forbids_non_admin_roles_across_all_admin_endpoints(self):
        self.client.force_authenticate(user=self.cabang)

        res_resume = self.client.get("/api/v1/admin/master-toko/resume/")
        self.assertEqual(res_resume.status_code, status.HTTP_403_FORBIDDEN)

        for endpoint in (
            "/api/v1/admin/master-toko/upload-spd/",
            "/api/v1/admin/master-toko/upload-pnl/",
            "/api/v1/master-toko/admin/upload-toko-baru/",
            "/api/v1/master-toko/admin/upload-toko-tutup/",
            "/api/v1/master-toko/admin/upload-mutasi-toko/",
        ):
            res = self.client.post(endpoint, {}, format="multipart")
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, f"Endpoint {endpoint} tidak memblokir CABANG")

    def test_resume_performance_crud_and_audit_nik(self):
        self.client.force_authenticate(user=self.admin)

        # Create
        res_create = self.client.post(
            "/api/v1/admin/master-toko/resume/",
            {"periode": "2026-10-01", "perf": "55.25"},
            format="json",
        )
        self.assertIn(res_create.status_code, (status.HTTP_200_OK, status.HTTP_201_CREATED))
        obj = ResumePerformance.objects.get(periode=date(2026, 10, 1))
        self.assertEqual(obj.perf, Decimal("55.25"))
        self.assertEqual(obj.updated_by_id, self.admin.nik)

        # Upsert periode yang sama
        res_upsert = self.client.post(
            "/api/v1/admin/master-toko/resume/",
            {"periode": "2026-10-01", "perf": "61.00"},
            format="json",
        )
        self.assertIn(res_upsert.status_code, (status.HTTP_200_OK, status.HTTP_201_CREATED))
        self.assertEqual(ResumePerformance.objects.filter(periode=date(2026, 10, 1)).count(), 1)
        obj.refresh_from_db()
        self.assertEqual(obj.perf, Decimal("61.00"))

        # Delete (hanya ResumePerformance lokal yang mendukung delete)
        res_del = self.client.delete(f"/api/v1/admin/master-toko/resume/{obj.id}/")
        self.assertEqual(res_del.status_code, status.HTTP_200_OK)
        self.assertFalse(ResumePerformance.objects.filter(pk=obj.id).exists())

    def test_upload_csv_requires_at_least_one_metric_column(self):
        self.client.force_authenticate(user=self.admin)
        csv_file = _make_csv_file("spd.csv", "kdtk,spd\nF001,15000000\n")

        res_spd = self.client.post(
            "/api/v1/admin/master-toko/upload-spd/",
            {"csv_file": csv_file, "periode": "2026-10-01", "col_kdtk": "A"},
            format="multipart",
        )
        self.assertEqual(res_spd.status_code, status.HTTP_400_BAD_REQUEST)

        csv_pnl = _make_csv_file("pnl.csv", "kdtk,pnl\nF001,2500000\n")
        res_pnl = self.client.post(
            "/api/v1/admin/master-toko/upload-pnl/",
            {"csv_file": csv_pnl, "periode": "2026-10-01", "col_kdtk": "A"},
            format="multipart",
        )
        self.assertEqual(res_pnl.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("apps.master_toko.services.bulk_csv_updater.connections")
    def test_partial_spd_and_pnl_upload_uses_coalesce_and_never_deletes(self, mock_conns):
        mock_cursor = MagicMock()
        mock_cursor.rowcount = 1
        mock_conns.__getitem__.return_value = _build_mock_db_context(mock_cursor)

        self.client.force_authenticate(user=self.admin)

        # 1. Upload parsial SPD (hanya kolom 'spd', kolom 'std/apc/gm' dikosongkan) + duplikat baris F001
        csv_spd = _make_csv_file("partial_spd.csv", "kdtk,spd\nF001,10000000\nF001,12500000\n")
        res_spd = self.client.post(
            "/api/v1/admin/master-toko/upload-spd/",
            {"csv_file": csv_spd, "periode": "2026-10-01", "col_kdtk": "A", "col_spd": "B"},
            format="multipart",
        )
        self.assertEqual(res_spd.status_code, status.HTTP_200_OK)
        spd_stats = res_spd.data.get("stats", res_spd.data)
        self.assertEqual(spd_stats["processed_rows"], 1)
        self.assertEqual(spd_stats["duplicates_removed"], 1)

        executed_sqls = " ".join(str(call.args[0]) for call in mock_cursor.execute.call_args_list)
        self.assertIn("ON CONFLICT (kdtk, periode) DO UPDATE", executed_sqls)
        self.assertIn("COALESCE(EXCLUDED.spd, fact_spd_monthly.spd)", executed_sqls)
        self.assertNotIn("DELETE FROM fact_spd_monthly", executed_sqls.upper())

        # 2. Upload parsial P&L (hanya kolom 'ebitda', kolom 'pnl' dan 'ebit' tidak ditimpa NULL)
        mock_cursor.reset_mock()
        csv_pnl = _make_csv_file("partial_pnl.csv", "kdtk;ebitda\nF001;4.500.000\n")
        res_pnl = self.client.post(
            "/api/v1/admin/master-toko/upload-pnl/",
            {"csv_file": csv_pnl, "periode": "2026-10-01", "col_kdtk": "A", "col_ebitda": "B"},
            format="multipart",
        )
        self.assertEqual(res_pnl.status_code, status.HTTP_200_OK)
        executed_pnl_sql = " ".join(str(call.args[0]) for call in mock_cursor.execute.call_args_list)
        self.assertIn("COALESCE(EXCLUDED.ebitda, fact_pnl.ebitda)", executed_pnl_sql)
        self.assertNotIn("DELETE FROM fact_pnl", executed_pnl_sql.upper())


class StoreLifecycleCsvTests(TestCase):
    """Menguji 3 skenario siklus hidup toko: Toko Baru, Toko Tutup (INACTIVE), dan Mutasi KDTK."""

    def setUp(self):
        self.admin = User.objects.create_user(
            nik=9999000002,
            username="admin02",
            password="TestPassword123!",
            role="ADMIN",
            full_name="Admin Operasional 02",
        )

    @patch("apps.master_toko.services.new_store_csv.transaction.atomic")
    @patch("apps.master_toko.services.new_store_csv.connections")
    def test_new_store_csv_auto_generates_sequential_loc_id_and_skips_existing_kdtk(self, mock_conns, mock_atomic):
        mock_atomic.return_value.__enter__.return_value = None
        mock_atomic.return_value.__exit__.return_value = False

        mock_cursor = MagicMock()
        mock_cursor.fetchall.side_effect = [
            [("OLD1",)],
            [("BDG", "BANDUNG")],
        ]
        mock_cursor.fetchone.side_effect = [
            (28089,),
            ("LOC_28089",),
            ("LOC_00001",),
        ]
        mock_conns.__getitem__.return_value = _build_mock_db_context(mock_cursor)

        from apps.master_toko.services.csv_helpers import clean_date
        from datetime import date
        self.assertEqual(clean_date("2026-11-12"), date(2026, 11, 12))
        self.assertEqual(clean_date("12/11/2026"), date(2026, 11, 12))

        csv_content = (
            "kdtk,branch_id,store_name,province,spdrab\n"
            "OLD1,BDG,TOKO LAMA SUDAH ADA,JAWA BARAT,10000000\n"
            "NEW1,BDG,INDO BUAH BATU BARU,JAWA BARAT,14500000\n"
            "NEW2,BDG,INDO DAGO BARU,,\n"
        )
        res = process_new_store_csv(
            uploaded_file=_make_csv_file("toko_baru.csv", csv_content),
            col_map={
                "col_kdtk": "A",
                "col_branch_id": "B",
                "col_store_name": "C",
                "col_province": "D",
                "col_spdrab": "E",
            },
            user=self.admin,
        )

        self.assertEqual(res["inserted_count"], 2)
        self.assertEqual(res["updated_existing_count"], 1)
        self.assertEqual(res["updated_existing_kdtk"], ["OLD1"])
        self.assertEqual(res["sample_inserted"][0]["loc_id"], "LOC_28090")
        self.assertEqual(res["sample_inserted"][1]["loc_id"], "LOC_28091")

    @patch("apps.master_toko.services.close_store_csv.transaction.atomic")
    @patch("apps.master_toko.services.close_store_csv.connections")
    def test_close_store_csv_sets_status_inactive_without_deleting_records(self, mock_conns, mock_atomic):
        mock_atomic.return_value.__enter__.return_value = None
        mock_atomic.return_value.__exit__.return_value = False

        mock_cursor = MagicMock()
        # Bulk SELECT mengembalikan tuple (kdtk_norm, kdtk_raw, loc_id) hanya untuk KDTK01
        mock_cursor.fetchall.return_value = [
            ("KDTK01", "KDTK01", "LOC_00555"),
        ]
        mock_conns.__getitem__.return_value = _build_mock_db_context(mock_cursor)

        csv_content = "kdtk,tgltutup\nKDTK01,2026-11-30\nKDTK99,2026-11-30\n"
        res = process_close_store_csv(
            uploaded_file=_make_csv_file("toko_tutup.csv", csv_content),
            col_kdtk="A",
            col_tgltutup="B",
            col_tokotutup=None,
            user=self.admin,
        )

        self.assertEqual(res["updated_count"], 1)
        self.assertEqual(res["not_found_count"], 1)
        self.assertEqual(res["not_found_kdtk"], ["KDTK99"])

        executed_sqls = " ".join(str(call.args[0]) for call in mock_cursor.execute.call_args_list)
        self.assertIn("SET status = 'INACTIVE'", executed_sqls)
        self.assertNotIn("DELETE", executed_sqls.upper())

    @patch("apps.master_toko.services.mutate_store_csv.transaction.atomic")
    @patch("apps.master_toko.services.mutate_store_csv.connections")
    def test_mutate_store_csv_deactivates_old_kdtk_and_inherits_null_attributes(self, mock_conns, mock_atomic):
        mock_atomic.return_value.__enter__.return_value = None
        mock_atomic.return_value.__exit__.return_value = False

        from apps.master_toko.services.store_lifecycle_csv import PROFILE_INHERITABLE_COLS

        old_values = {col: None for col in PROFILE_INHERITABLE_COLS}
        old_values["branch_name"] = "BANDUNG"
        old_values["dc"] = "DC_BDG"
        old_values["store_name"] = "INDO PASTEUR LAMA"
        old_values["store_format"] = "REG"
        old_values["spdrab"] = Decimal("15000000")
        old_values["modis"] = 18

        old_row_tuple = ("LOC_01234",) + tuple(old_values[c] for c in PROFILE_INHERITABLE_COLS)

        mock_cursor = MagicMock()
        # Urutan fetchone di mutate_store_csv.py:
        # 1) SELECT TRIM(loc_id), ... FROM store_profile WHERE kdtk = 'OLDK' -> old_row_tuple
        # 2) SELECT 1 FROM store_profile WHERE kdtk = 'NEWK' -> None (belum ada)
        mock_cursor.fetchone.side_effect = [old_row_tuple, None]
        mock_conns.__getitem__.return_value = _build_mock_db_context(mock_cursor)

        csv_content = "kdtk_old,kdtk_new,store_name,spdrab\nOLDK,NEWK,INDO PASTEUR RENOVASI,\n"
        res = process_mutate_store_csv(
            uploaded_file=_make_csv_file("mutasi_kdtk.csv", csv_content),
            col_map={
                "col_kdtk_old": "A",
                "col_kdtk_new": "B",
                "col_store_name": "C",
                "col_spdrab": "D",
            },
            user=self.admin,
        )

        self.assertEqual(res["mutated_count"], 1)
        self.assertEqual(res["sample_mutated"][0]["loc_id"], "LOC_01234")
        self.assertEqual(res["sample_mutated"][0]["store_name"], "INDO PASTEUR RENOVASI")

        # Verifikasi SQL execute: UPDATE old kdtk is_current = FALSE dan INSERT new kdtk mewarisi atribut NULL
        exec_calls = mock_cursor.execute.call_args_list
        deactivate_sql = exec_calls[1].args[0]
        self.assertIn("SET is_current = FALSE", deactivate_sql)

        insert_call = exec_calls[3]
        insert_sql = insert_call.args[0]
        insert_params = insert_call.args[1]
        self.assertIn("INSERT INTO store_profile", insert_sql)
        self.assertIn("LOC_01234", insert_params)
        self.assertIn("OLDK", insert_params)
        self.assertIn("DC_BDG", insert_params)
        self.assertIn(Decimal("15000000"), insert_params)
        self.assertIn(18, insert_params)
        self.assertIn("INDO PASTEUR RENOVASI", insert_params)


class FactLeaseScd2SyncTests(TestCase):
    databases = {"default", "master_toko_db"}

    def setUp(self):
        from django.db import connections
        with connections["master_toko_db"].cursor() as c:
            c.execute("DELETE FROM fact_lease WHERE kdtk IN ('T901', 'T902');")

    def tearDown(self):
        from django.db import connections
        with connections["master_toko_db"].cursor() as c:
            c.execute("DELETE FROM fact_lease WHERE kdtk IN ('T901', 'T902');")

    def test_scd2_insert_transition_and_partial_coalesce(self):
        from datetime import date
        from decimal import Decimal
        from django.db import connections
        from apps.master_toko.services.lease_sync import sync_fact_lease_scd2

        # 1. Insert awal periode 2025-01-01 dengan mapping kepemilikan & jenis_bangunan
        res1 = sync_fact_lease_scd2([
            {
                "kdtk": "t901",
                "awal_periode_sewa": "2025-01-01",
                "estimasi_opsi": "2030-01-01",
                "akhir_periode_sewa": "2030-06-01",
                "ppn": "110,000,000",
                "total_investasi_pph": "1,000,000,000",
                "total_investasi_pph_ppn": "1,110,000,000",
                "nilai_sipil": "450,000,000",
                "ebitda_investasi": "35,000,000",
                "payback": "31.714",
                "jenis_bangunan": "Ruko/Ruang Usaha",
                "kepemilikan": "sewa",
            }
        ])
        self.assertEqual(res1["processed"], 1)
        self.assertEqual(res1["deactivated"], 0)

        # 2. Update parsial pada periode yang sama (2025-01-01): kolom lama tidak boleh tertimpa NULL
        res2 = sync_fact_lease_scd2([
            {
                "kdtk": "T901",
                "awal_periode_sewa": "2025-01-01",
                "sewa_per_tahun": "150,000,000",
            }
        ])
        self.assertEqual(res2["processed"], 1)
        self.assertEqual(res2["deactivated"], 0)

        with connections["master_toko_db"].cursor() as c:
            c.execute(
                """
                SELECT awal_periode_sewa, total_investasi_pph_ppn, sewa_per_tahun,
                       payback, jenis_bangunan, kepemilikan, is_current
                FROM fact_lease
                WHERE kdtk = 'T901';
                """
            )
            row = c.fetchone()
            self.assertEqual(str(row[0])[:10], "2025-01-01")
            self.assertEqual(row[1], 1110000000.0)
            self.assertEqual(row[2], 150000000.0)
            self.assertAlmostEqual(float(row[3]), 31.71, places=2)
            self.assertEqual(row[4], "Ruko/Rukan")
            self.assertEqual(row[5], "Landlord")
            self.assertTrue(row[6])

        # 3. Periode sewa baru (2026-06-01): baris 2025-01-01 otomatis menjadi is_current = False
        res3 = sync_fact_lease_scd2([
            {
                "kdtk": "T901",
                "awal_periode_sewa": "2026-06-01",
                "total_investasi_pph_ppn": "1,250,000,000",
                "kepemilikan": "Milik sendiri",
                "jenis_bangunan": "BOT/Tanah kosong",
            }
        ])
        self.assertEqual(res3["processed"], 1)
        self.assertEqual(res3["deactivated"], 1)

        with connections["master_toko_db"].cursor() as c:
            c.execute(
                """
                SELECT awal_periode_sewa, is_current, kepemilikan, jenis_bangunan
                FROM fact_lease
                WHERE kdtk = 'T901'
                ORDER BY awal_periode_sewa ASC;
                """
            )
            rows = c.fetchall()
            self.assertEqual(len(rows), 2)
            self.assertEqual((str(rows[0][0])[:10], bool(rows[0][1]), rows[0][2], rows[0][3]), ("2025-01-01", False, "Landlord", "Ruko/Rukan"))
            self.assertEqual((str(rows[1][0])[:10], bool(rows[1][1]), rows[1][2], rows[1][3]), ("2026-06-01", True, "Indomaret", "BOT/Tanah kosong"))


class AdminStoreCabangAndLeaseApiTests(TestCase):
    databases = {"default", "master_toko_db"}

    def setUp(self):
        from django.db import connections
        from rest_framework.test import APIClient
        from apps.accounts.models import User

        self.client = APIClient()
        self.user_cab_bdg = User.objects.create_user(
            username="cab_bdg_test",
            nik=6666001122,
            email="bdg@example.com",
            password="Password123!",
            role=User.RoleChoices.CABANG,
            kode_cabang="BDG",
        )
        self.user_ho = User.objects.create_user(
            username="ho_viewer_test",
            nik=5555001122,
            email="ho@example.com",
            password="Password123!",
            role=User.RoleChoices.HO,
        )

        with connections["master_toko_db"].cursor() as c:
            c.execute("DELETE FROM fact_lease WHERE kdtk IN ('KB01', 'KJ01');")
            c.execute("DELETE FROM store_profile WHERE kdtk IN ('KB01', 'KJ01');")
            c.execute("DELETE FROM store_location WHERE loc_id IN ('LOCB01', 'LOCJ01');")
            c.execute("DELETE FROM branch WHERE branch_id IN ('BDG', 'JKT');")

            c.execute("INSERT INTO branch (branch_id, name, region) VALUES ('BDG', 'BANDUNG', 'REG 1'), ('JKT', 'JAKARTA', 'REG 1');")
            c.execute(
                """
                INSERT INTO store_location (loc_id, branch_id, status)
                VALUES ('LOCB01', 'BDG', 'ACTIVE'), ('LOCJ01', 'JKT', 'ACTIVE');
                """
            )
            c.execute(
                """
                INSERT INTO store_profile (kdtk, loc_id, store_name, is_current)
                VALUES ('KB01', 'LOCB01', 'TOKO BANDUNG 1', TRUE),
                       ('KJ01', 'LOCJ01', 'TOKO JAKARTA 1', TRUE);
                """
            )
            c.execute(
                """
                INSERT INTO fact_lease (
                    kdtk, awal_periode_sewa, total_investasi_pph_ppn, ebitda_investasi,
                    jenis_bangunan, kepemilikan, is_current
                )
                VALUES ('KB01', '2025-01-01', 900000000, 30000000, 'Ruko/Rukan', 'Landlord', TRUE);
                """
            )

    def tearDown(self):
        from django.db import connections
        with connections["master_toko_db"].cursor() as c:
            c.execute("DELETE FROM fact_lease WHERE kdtk IN ('KB01', 'KJ01');")
            c.execute("DELETE FROM store_profile WHERE kdtk IN ('KB01', 'KJ01');")
            c.execute("DELETE FROM store_location WHERE loc_id IN ('LOCB01', 'LOCJ01');")
            c.execute("DELETE FROM branch WHERE branch_id IN ('BDG', 'JKT');")

    def test_cabang_rbac_scoping_and_cross_branch_forbidden(self):
        # 1. Role HO ditolak (403)
        self.client.force_authenticate(user=self.user_ho)
        res_ho = self.client.get("/api/v1/admin/master-toko/stores/")
        self.assertEqual(res_ho.status_code, 403)

        # 2. Role CABANG BDG hanya melihat toko BDG & cabang dikunci otomatis
        self.client.force_authenticate(user=self.user_cab_bdg)
        res_search = self.client.get("/api/v1/admin/master-toko/stores/")
        self.assertEqual(res_search.status_code, 200)
        self.assertEqual(res_search.data["locked_branch_id"], "BDG")
        kdtks = [item["kdtk"] for item in res_search.data["results"]]
        self.assertEqual(kdtks, ["KB01"])

        # 3. Akses GET & PATCH ke toko cabang lain (KJ01 - JKT) ditolak 403
        res_other_get = self.client.get("/api/v1/admin/master-toko/stores/KJ01/")
        self.assertEqual(res_other_get.status_code, 403)

        res_other_patch = self.client.patch(
            "/api/v1/admin/master-toko/stores/KJ01/",
            {"profile": {"store_name": "HACKED"}},
            format="json",
        )
        self.assertEqual(res_other_patch.status_code, 403)

        # 4. PATCH ke toko cabang sendiri (KB01 - BDG) sukses
        res_own_patch = self.client.patch(
            "/api/v1/admin/master-toko/stores/KB01/",
            {"profile": {"store_name": "TOKO BANDUNG 1 REVISI"}},
            format="json",
        )
        self.assertEqual(res_own_patch.status_code, 200)
        self.assertEqual(res_own_patch.data["profile"]["store_name"], "TOKO BANDUNG 1 REVISI")
        self.assertEqual(res_own_patch.data["context"]["status"], "ACTIVE")

    def test_lease_row_update_and_scd2_insert_validation(self):
        self.client.force_authenticate(user=self.user_cab_bdg)

        # 1. Flow Save: edit baris sewa eksisting (KB01 @ 2025-01-01)
        res_save = self.client.patch(
            "/api/v1/admin/master-toko/stores/KB01/leases/2025-01-01/",
            {
                "sewa_per_tahun": 125000000,
                "payback": 30.256,
                "kepemilikan": "Indomaret",
            },
            format="json",
        )
        self.assertEqual(res_save.status_code, 200)
        self.assertEqual(len(res_save.data["leases"]), 1)
        self.assertEqual(res_save.data["leases"][0]["sewa_per_tahun"], 125000000.0)
        self.assertEqual(res_save.data["leases"][0]["payback"], 30.26)
        self.assertEqual(res_save.data["leases"][0]["kepemilikan"], "Indomaret")

        # 2. Flow Insert gagal jika 5 kolom wajib tidak lengkap
        res_invalid = self.client.post(
            "/api/v1/admin/master-toko/stores/KB01/leases/",
            {
                "awal_periode_sewa": "2026-07-01",
                "estimasi_opsi": "2031-07-01",
                # kurang akhir_periode_sewa, total_investasi_pph_ppn, ebitda_investasi
            },
            format="json",
        )
        self.assertEqual(res_invalid.status_code, 400)

        # 3. Flow Insert valid: baris lama menjadi is_current=False, baris baru is_current=True
        res_insert = self.client.post(
            "/api/v1/admin/master-toko/stores/KB01/leases/",
            {
                "awal_periode_sewa": "2026-07-01",
                "estimasi_opsi": "2031-07-01",
                "akhir_periode_sewa": "2031-12-31",
                "total_investasi_pph_ppn": 1350000000,
                "ppn": 135000000,
                "total_investasi_pph": 1215000000,
                "ebitda_investasi": 45000000,
                "payback": 30.0,
                "jenis_bangunan": "BOT/Tanah kosong",
                "kepemilikan": "Landlord",
            },
            format="json",
        )
        self.assertEqual(res_insert.status_code, 201)
        leases = res_insert.data["leases"]
        self.assertEqual(len(leases), 2)
        # Urutan: is_current DESC, awal_periode_sewa DESC
        self.assertEqual(leases[0]["awal_periode_sewa"], "2026-07-01")
        self.assertTrue(leases[0]["is_current"])
        self.assertEqual(leases[1]["awal_periode_sewa"], "2025-01-01")
        self.assertFalse(leases[1]["is_current"])
