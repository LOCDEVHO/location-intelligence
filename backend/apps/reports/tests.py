import io
from decimal import Decimal
from unittest.mock import patch

import openpyxl
from django.db import connections
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.reports.models import NsaPublishSession, NsaUnderCategory, NsaUnderStore
from apps.reports.services.nsa_publisher import _compute_perf_and_bucket
from config.db_router import HybridDatabaseRouter


class ReportsNsaEndToEndTests(TestCase):
    databases = {"default", "master_toko_db"}

    def setUp(self):
        self.admin_user = User.objects.create_user(
            nik=9000000001,
            username="admin_nsa",
            email="admin_nsa@indomaret.co.id",
            role=User.RoleChoices.ADMIN,
            password="Password123!",
        )
        self.cabang_bdg = User.objects.create_user(
            nik=9000000002,
            username="cab_bdg",
            email="cab_bdg@indomaret.co.id",
            role=User.RoleChoices.CABANG,
            kode_cabang="BDG",
            password="Password123!",
        )
        self.cabang_jkt = User.objects.create_user(
            nik=9000000003,
            username="cab_jkt",
            email="cab_jkt@indomaret.co.id",
            role=User.RoleChoices.CABANG,
            kode_cabang="JKT",
            password="Password123!",
        )
        self.client = APIClient()

        # Tabel unmanaged branch di master_toko_db (skema dibuat oleh HybridMultiDbTestRunner)
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("DELETE FROM branch")
            cursor.execute(
                "INSERT INTO branch (branch_id, name, region) VALUES ('BDG', 'BANDUNG', 'REG 1'), ('JKT', 'JAKARTA', 'REG 1')"
            )

    def test_01_reports_models_route_to_master_toko_db(self):
        router = HybridDatabaseRouter()
        for model in (NsaUnderCategory, NsaPublishSession, NsaUnderStore):
            self.assertEqual(router.db_for_read(model), "master_toko_db")
            self.assertEqual(router.db_for_write(model), "master_toko_db")
            self.assertTrue(router.allow_migrate("master_toko_db", "reports"))
            self.assertFalse(router.allow_migrate("default", "reports"))

    def test_02_rbac_and_category_crud_permissions(self):
        self.client.force_authenticate(user=self.cabang_bdg)

        setup_resp = self.client.get("/api/v1/reports/nsa/setup-options/")
        self.assertEqual(setup_resp.status_code, status.HTTP_403_FORBIDDEN)

        pub_forbidden = self.client.post(
            "/api/v1/reports/nsa/sessions/",
            {
                "bulan_go_list": ["2026-07-01"],
                "periode_spd_monthly": "2026-07-01",
                "periode_spd_weekly_list": ["2026-08-07"],
                "periode_pnl": "2026-07-01",
            },
            format="json",
        )
        self.assertEqual(pub_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        get_cat = self.client.get("/api/v1/reports/nsa/categories/")
        self.assertEqual(get_cat.status_code, status.HTTP_200_OK)

        post_cat_forbidden = self.client.post(
            "/api/v1/reports/nsa/categories/",
            {"name": "Cuaca Ekstrem"},
            format="json",
        )
        self.assertEqual(post_cat_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin_user)
        create_resp = self.client.post(
            "/api/v1/reports/nsa/categories/",
            {"name": "Cuaca Ekstrem", "sort_order": 10},
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        cat_id = create_resp.data["id"]

        dup_resp = self.client.post(
            "/api/v1/reports/nsa/categories/",
            {"name": "  cuaca ekstrem  "},
            format="json",
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_400_BAD_REQUEST)

        patch_resp = self.client.patch(
            f"/api/v1/reports/nsa/categories/{cat_id}/",
            {"name": "Faktor Cuaca"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["name"], "Faktor Cuaca")

        del_resp = self.client.delete(f"/api/v1/reports/nsa/categories/{cat_id}/")
        self.assertEqual(del_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(del_resp.data["soft_deleted"])

    def test_03_empty_state_before_any_publish(self):
        self.client.force_authenticate(user=self.cabang_bdg)
        resp = self.client.get("/api/v1/reports/nsa/under-stores/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIsNone(resp.data.get("session"))
        self.assertEqual(resp.data.get("stores"), [])

    @patch("apps.reports.api_views.export_nsa_session_csv")
    @patch("apps.reports.api_views.publish_nsa_session")
    def test_04_end_to_end_publish_rbac_update_progress_recap_and_csv(self, mock_publish, mock_export_csv):
        cat_komp = NsaUnderCategory.objects.create(
            name="Kompetitor", sort_order=1, is_active=True
        )

        perf_bdg, bucket_bdg = _compute_perf_and_bucket(
            Decimal("10000000"), Decimal("8500000")
        )
        perf_jkt, bucket_jkt = _compute_perf_and_bucket(
            Decimal("20000000"), Decimal("9000000")
        )
        self.assertEqual((float(perf_bdg), bucket_bdg), (85.00, "B"))
        self.assertEqual((float(perf_jkt), bucket_jkt), (45.00, "F"))

        def _fake_publish(**kwargs):
            b_go_iso = [
                d.isoformat() if hasattr(d, "isoformat") else str(d)
                for d in kwargs["bulan_go_list"]
            ]
            w_iso = [
                d.isoformat() if hasattr(d, "isoformat") else str(d)
                for d in (kwargs.get("periode_spd_weekly_list") or ["2026-08-07"])
            ]
            sess = NsaPublishSession.objects.create(
                published_by_nik=kwargs["published_by_nik"],
                bulan_go_list=b_go_iso,
                periode_spd_monthly=kwargs["periode_spd_monthly"],
                periode_spd_weekly=w_iso[0],
                periode_spd_weekly_list=w_iso,
                periode_pnl=kwargs["periode_pnl"],
            )
            NsaUnderStore.objects.create(
                session=sess,
                cabang="BDG",
                kdtk="BDG001",
                nama_toko="INDO BDG UNDER",
                spdrab=Decimal("10000000"),
                spd=Decimal("8500000"),
                perf_pct=perf_bdg,
                range_bucket=bucket_bdg,
                cat="UNDER",
                pnl=Decimal("-1500000"),
            )
            NsaUnderStore.objects.create(
                session=sess,
                cabang="JKT",
                kdtk="JKT001",
                nama_toko="INDO JKT UNDER",
                spdrab=Decimal("20000000"),
                spd=Decimal("9000000"),
                perf_pct=perf_jkt,
                range_bucket=bucket_jkt,
                cat="UNDER",
                pnl=Decimal("-4200000"),
            )
            return sess

        mock_publish.side_effect = _fake_publish

        # 1. Admin menjalankan Publish via API
        self.client.force_authenticate(user=self.admin_user)
        pub_resp = self.client.post(
            "/api/v1/reports/nsa/sessions/",
            {
                "bulan_go_list": ["2026-07-01"],
                "periode_spd_monthly": "2026-07-01",
                "periode_spd_weekly_list": ["2026-08-07"],
                "periode_pnl": "2026-07-01",
            },
            format="json",
        )
        self.assertEqual(pub_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(pub_resp.data["total_under"], 2)
        session_id = pub_resp.data["session_id"]

        bdg_store = NsaUnderStore.objects.get(session_id=session_id, kdtk="BDG001")
        jkt_store = NsaUnderStore.objects.get(session_id=session_id, kdtk="JKT001")

        # 2. Sebelum sesi diaktifkan, cabang BDG tidak melihat toko apa pun
        self.client.force_authenticate(user=self.cabang_bdg)
        list_inactive = self.client.get("/api/v1/reports/nsa/under-stores/")
        self.assertEqual(list_inactive.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_inactive.data["stores"]), 0)

        # Aktifkan sesi (simulasi controller admin) lalu cabang BDG melihat BDG001
        from apps.reports.services.nsa_publisher import set_active_nsa_session
        set_active_nsa_session(session_id)

        list_bdg = self.client.get("/api/v1/reports/nsa/under-stores/")
        self.assertEqual(list_bdg.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_bdg.data["stores"]), 1)
        self.assertEqual(list_bdg.data["stores"][0]["kdtk"], "BDG001")

        forbidden_patch = self.client.patch(
            "/api/v1/reports/nsa/under-stores/",
            {
                "items": [
                    {
                        "id": jkt_store.id,
                        "category_id": cat_komp.id,
                        "penjelasan_action_plan": "Coba ubah toko cabang lain",
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(forbidden_patch.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Cabang BDG menyimpan Kategori & Action Plan untuk BDG001
        ok_patch = self.client.patch(
            "/api/v1/reports/nsa/under-stores/",
            {
                "items": [
                    {
                        "id": bdg_store.id,
                        "category_id": cat_komp.id,
                        "penjelasan_action_plan": "Ada minimarket kompetitor baru 100m, pasang spanduk promo.",
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(ok_patch.status_code, status.HTTP_200_OK)

        # 4. Admin memeriksa Progress Archive (1/2 = 50%), Rekap Kategori, & Export CSV
        self.client.force_authenticate(user=self.admin_user)
        sessions_resp = self.client.get("/api/v1/reports/nsa/sessions/")
        self.assertEqual(sessions_resp.status_code, status.HTTP_200_OK)
        sess_row = sessions_resp.data["results"][0]
        self.assertEqual(sess_row["total_under"], 2)
        self.assertEqual(sess_row["filled_count"], 1)
        self.assertEqual(sess_row["progress_pct"], 50.0)

        recap_resp = self.client.get(
            f"/api/v1/reports/nsa/sessions/{session_id}/category-recap/"
        )
        self.assertEqual(recap_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(recap_resp.data["filled_stores"], 1)
        self.assertEqual(recap_resp.data["unfilled_stores"], 1)

        def _fake_export_csv(session_id: int):
            stores = NsaUnderStore.objects.filter(session_id=session_id).select_related("category")
            lines = ["CABANG,KDTK,NAMA_TOKO,KATEGORI,ACTION_PLAN"]
            for st in stores:
                cat_name = st.category.name if st.category else ""
                lines.append(f"{st.cabang},{st.kdtk},{st.nama_toko},{cat_name},{st.penjelasan_action_plan}")
            return f"NSA_Session_{session_id}.csv", ("\n".join(lines)).encode("utf-8-sig")

        mock_export_csv.side_effect = _fake_export_csv

        csv_resp = self.client.get(
            f"/api/v1/reports/nsa/sessions/{session_id}/export-csv/"
        )
        self.assertEqual(csv_resp.status_code, status.HTTP_200_OK)
        csv_text = csv_resp.content.decode("utf-8-sig")
        self.assertIn("BDG001", csv_text)
        self.assertIn("Kompetitor", csv_text)

        # 5. Kategori yang sudah dipakai tidak terhapus permanen, melainkan soft-delete
        soft_del_resp = self.client.delete(
            f"/api/v1/reports/nsa/categories/{cat_komp.id}/"
        )
        self.assertEqual(soft_del_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(soft_del_resp.data["soft_deleted"])
        cat_komp.refresh_from_db()
        self.assertFalse(cat_komp.is_active)

    @patch("apps.reports.services.nsa_exports._collect_all_report_data")
    def test_05_export_xlsx_and_pdf_endpoints_200_ok(self, mock_collect):
        cat_loc = NsaUnderCategory.objects.create(
            name="Lokasi / Akses", sort_order=1, is_active=True
        )
        session = NsaPublishSession.objects.create(
            published_by_nik=self.admin_user.nik,
            bulan_go_list=["2026-07-01"],
            periode_spd_monthly="2026-07-01",
            periode_spd_weekly="2026-08-07",
            periode_spd_weekly_list=["2026-08-07"],
            periode_pnl="2026-07-01",
        )
        NsaUnderStore.objects.create(
            session=session,
            cabang="BDG",
            kdtk="BDG001",
            nama_toko="INDO BDG UNDER",
            spdrab=Decimal("10000000"),
            spd=Decimal("8500000"),
            perf_pct=Decimal("85.00"),
            range_bucket="B",
            cat="UNDER",
            pnl=Decimal("-1500000"),
            category=cat_loc,
            penjelasan_action_plan="Perbaikan akses parkir depan toko",
        )

        empty_bucket = {"A": 0, "B": 1, "C": 0, "D": 0, "E": 0, "F": 0}
        base_ov_row = {
            "SM": "SM01",
            "RLM": "RLM01",
            "LOCAM": "LOC01",
            "CAB": "BDG",
            "over": 1,
            "under": 1,
            "total": 2,
            "pct_over": 50.0,
            **empty_bucket,
        }
        base_inv_row = {
            "SM": "SM01",
            "RLM": "RLM01",
            "LOCAM": "LOC01",
            "cnt_over": 1,
            "cnt_over_profit": 1,
            "cnt_over_loss": 0,
            "pnl_over": 5000000.0,
            "cnt_under": 1,
            "cnt_under_profit": 0,
            "cnt_under_loss": 1,
            "pnl_under": -1500000.0,
            "cnt_total": 2,
            "pnl_total": 3500000.0,
            "pct_over": 50.0,
            "payback_period": 18.5,
            "avg_spd_rab": 10000000.0,
            "avg_spd_act": 10250000.0,
            **empty_bucket,
        }
        base_modis_role = {
            "SM": "SM01",
            "RLM": "RLM01",
            "LOCAM": "LOC01",
            "spd_over": 1,
            "spd_under": 1,
            "spd_total": 2,
            "dry_over": 1,
            "dry_under": 1,
            "dry_total": 2,
            "dry_pct": 50.0,
            "cof_over": 1,
            "cof_under": 1,
            "cof_total": 2,
            "cof_pct": 50.0,
            "non_over": 1,
            "non_under": 1,
            "non_total": 2,
            "non_pct": 50.0,
        }
        base_modis_cab = {
            "CAB": "BDG",
            "spd_over": 1,
            "spd_under": 1,
            "spd_total": 2,
            "dry_over": 1,
            "dry_under": 1,
            "dry_total": 2,
            "dry_pct": 50.0,
            "cof_over": 1,
            "cof_under": 1,
            "cof_total": 2,
            "cof_pct": 50.0,
            "non_over": 1,
            "non_under": 1,
            "non_total": 2,
            "non_pct": 50.0,
        }
        inv_cats = {
            code: {
                "title": f"KATEGORI {code}",
                "rows": [base_inv_row],
                "total": base_inv_row,
            }
            for code in ("A", "B", "C", "D", "E")
        }
        resume_item = {
            "usia_bulan": 1,
            "usia_label": "1 BULAN",
            "bulan_opening": "JUL 2026",
            "spd_over": 1,
            "spd_under": 1,
            "spd_total": 2,
            "spd_pct_over": 50,
            "pnl_profit": 1,
            "pnl_loss": 1,
            "pnl_total": 2,
            "pnl_pct_profit": 50,
            "k1": 1,
            "k2": 0,
            "k3": 0,
            "k4": 1,
            "k_total": 2,
        }

        mock_collect.return_value = {
            "session": session,
            "bulan_go_list": ["2026-07-01"],
            "periode_spd_iso": "2026-07-01",
            "periode_pnl_iso": "2026-07-01",
            "eval_date_iso": "2026-07-01",
            "eval_mode": "monthly",
            "periode_eval_lbl": "2026-07-01(monthly)",
            "footer_publish_text": "Published Test",
            "weekly_dates": ["2026-08-07"],
            "resume_trend": {
                "month_labels": [
                    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
                ],
                "table_rows": [
                    {
                        "year": 2026,
                        "values": [None, None, None, None, None, None, 50, None, None, None, None, None],
                        "avg": 50,
                    }
                ],
            },
            "resume_ns": {
                "rows": [resume_item],
                "total": resume_item,
            },
            "weekly_rows": [
                {
                    "bulan_go": "JUL 2026",
                    "weeks": [{"active": True, "over": 1, "under": 1, "total": 2, "pct_over": 50.0, "spd": 8500000.0, "dev": -1500000.0, "pct_spd": 0.85, "range": "B", "cat": "UNDER"}],
                    "tot_over": 1,
                    "tot_under": 1,
                    "tot_pct_over": 50.0,
                }
            ],
            "weekly_total": {
                "bulan_go": "TOTAL",
                "weeks": [{"active": True, "over": 1, "under": 1, "total": 2, "pct_over": 50.0, "spd": 8500000.0, "dev": -1500000.0, "pct_spd": 0.85, "range": "B", "cat": "UNDER"}],
                "tot_over": 1,
                "tot_under": 1,
                "tot_pct_over": 50.0,
            },
            "overview_months": [
                {
                    "bulan_go_iso": "2026-07-01",
                    "bulan_go_label": "JUL 2026",
                    "bulan_ke": 1,
                    "sm_rows": [base_ov_row],
                    "sm_total": base_ov_row,
                    "rlm_rows": [base_ov_row],
                    "rlm_total": base_ov_row,
                    "locam_rows": [base_ov_row],
                    "locam_total": base_ov_row,
                    "cab_rows": [base_ov_row],
                    "cab_total": base_ov_row,
                }
            ],
            "overview_year": {
                "tahun": 2026,
                "sm_rows": [base_ov_row],
                "sm_total": base_ov_row,
                "rlm_rows": [base_ov_row],
                "rlm_total": base_ov_row,
                "locam_rows": [base_ov_row],
                "locam_total": base_ov_row,
                "cab_rows": [base_ov_row],
                "cab_total": base_ov_row,
            },
            "inv": {
                "SM": inv_cats,
                "RLM": inv_cats,
                "LOCAM": inv_cats,
            },
            "modis": {
                "sm_rows": [base_modis_role],
                "sm_total": base_modis_role,
                "rlm_rows": [base_modis_role],
                "rlm_total": base_modis_role,
                "locam_rows": [base_modis_role],
                "locam_total": base_modis_role,
                "cab_rows": [base_modis_cab],
                "cab_total": base_modis_cab,
            },
            "raw_sheet": {
                "hist_months": ["2026-07-01"],
                "rows": [
                    {
                        "reg": "REG 1",
                        "sm": "SM01",
                        "rlm": "RLM01",
                        "locam": "LOC01",
                        "cab": "BDG",
                        "kdtk": "BDG001",
                        "store_name": "INDO BDG UNDER",
                        "tgl_go": "2026-07-10",
                        "format": "REG",
                        "tipe": "STAND ALONE",
                        "domain": "PERUMAHAN",
                        "provinsi": "JAWA BARAT",
                        "kota": "BANDUNG",
                        "spdrab": 10000000.0,
                        "hist": {
                            "2026-07-01": {
                                "spd": 8500000.0,
                                "dev": -1500000.0,
                                "pct": 85.0,
                                "range": "B",
                                "cat": "UNDER",
                            }
                        },
                        "pnl": -1500000.0,
                        "kuadran": "K4",
                    }
                ],
            },
        }

        self.client.force_authenticate(user=self.cabang_bdg)

        # 1. Uji Download XLSX (verifikasi sheet tergabung terbentuk lengkap)
        xlsx_resp = self.client.get(
            f"/api/v1/reports/nsa/sessions/{session.id}/export-xlsx/"
        )
        self.assertEqual(xlsx_resp.status_code, status.HTTP_200_OK)
        self.assertIn(
            "spreadsheetml.sheet", xlsx_resp.headers.get("Content-Type", "")
        )

        wb = openpyxl.load_workbook(io.BytesIO(xlsx_resp.content))
        for expected_sheet in (
            "1. Resume",
            "2. Weekly Trend",
            "GO JUL 2026",
            "GO 2026",
            "Inv SM",
            "Inv RLM",
            "Inv LOCAM",
            "MODIS",
            "Data Mentah",
        ):
            self.assertIn(expected_sheet, wb.sheetnames)

        # 2. Uji Download PDF & Preview PDF (?inline=1)
        pdf_dl_resp = self.client.get(
            f"/api/v1/reports/nsa/sessions/{session.id}/export-pdf/"
        )
        self.assertEqual(pdf_dl_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_dl_resp.headers.get("Content-Type"), "application/pdf")
        self.assertTrue(pdf_dl_resp.content.startswith(b"%PDF"))

        pdf_inline_resp = self.client.get(
            f"/api/v1/reports/nsa/sessions/{session.id}/export-pdf/?inline=1"
        )
        self.assertEqual(pdf_inline_resp.status_code, status.HTTP_200_OK)
        self.assertIn("inline;", pdf_inline_resp.headers.get("Content-Disposition", ""))

    @patch("apps.reports.api_views.get_investment_setup_options")
    def test_06_investment_setup_options_and_validation(self, mock_inv_setup):
        mock_inv_setup.return_value = {
            "periode_evaluasi_options": ["2026-11-01"],
            "periode_spd_options": ["2026-11-01"],
            "periode_pnl_options": ["2026-10-01"],
        }

        # Cabang ditolak (403)
        self.client.force_authenticate(user=self.cabang_bdg)
        resp_forbidden = self.client.get("/api/v1/reports/nsa/investment/setup-options/")
        self.assertEqual(resp_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Admin diizinkan (200)
        self.client.force_authenticate(user=self.admin_user)
        resp_ok = self.client.get("/api/v1/reports/nsa/investment/setup-options/")
        self.assertEqual(resp_ok.status_code, status.HTTP_200_OK)
        self.assertIn("periode_evaluasi_options", resp_ok.data)

        # Payload kosong ditolak (400) oleh NsaInvestmentReportRequestSerializer
        bad_xlsx = self.client.post(
            "/api/v1/reports/nsa/investment/export-xlsx/",
            {},
            format="json",
        )
        self.assertEqual(bad_xlsx.status_code, status.HTTP_400_BAD_REQUEST)

        bad_pdf = self.client.post(
            "/api/v1/reports/nsa/investment/export-pdf/",
            {},
            format="json",
        )
        self.assertEqual(bad_pdf.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("apps.reports.api_views.export_investment_pdf")
    @patch("apps.reports.api_views.export_investment_xlsx")
    @patch("apps.reports.api_views._collect_investment_report_data")
    def test_07_investment_export_xlsx_and_pdf_endpoints(
        self, mock_collect_inv, mock_export_xlsx, mock_export_pdf
    ):
        mock_collect_inv.return_value = {"dummy": True}
        mock_export_xlsx.return_value = (
            "Report_Investment_Test.xlsx",
            b"PK\x03\x04dummy-xlsx",
        )
        mock_export_pdf.return_value = (
            "Report_Investment_Test.pdf",
            b"%PDF-1.4 dummy-pdf",
        )

        # Ambil field required dari serializer agar payload selalu sinkron
        from apps.reports.serializers import NsaInvestmentReportRequestSerializer

        ser = NsaInvestmentReportRequestSerializer()
        sample_payload = {}
        for fname, field in ser.fields.items():
            if fname == "bulan_go_list":
                sample_payload[fname] = ["2026-07-01"]
            elif "date" in field.__class__.__name__.lower():
                sample_payload[fname] = "2026-11-01"
            elif fname == "periode_evaluasi":
                sample_payload[fname] = "2026-11-01"
            elif fname == "periode_spd_monthly":
                sample_payload[fname] = "2026-11-01"
            elif fname == "periode_pnl":
                sample_payload[fname] = "2026-10-01"
            elif field.required:
                sample_payload[fname] = "2026-11-01"

        # 1. Export XLSX oleh Admin -> 200 OK
        self.client.force_authenticate(user=self.admin_user)
        xlsx_resp = self.client.post(
            "/api/v1/reports/nsa/investment/export-xlsx/",
            sample_payload,
            format="json",
        )
        self.assertEqual(xlsx_resp.status_code, status.HTTP_200_OK)
        self.assertIn(
            "spreadsheetml.sheet", xlsx_resp.headers.get("Content-Type", "")
        )
        self.assertIn(
            "Report_Investment_Test.xlsx",
            xlsx_resp.headers.get("Content-Disposition", ""),
        )
        mock_collect_inv.assert_called()
        mock_export_xlsx.assert_called_once()

        # 2. Export PDF Download -> 200 OK
        pdf_resp = self.client.post(
            "/api/v1/reports/nsa/investment/export-pdf/",
            sample_payload,
            format="json",
        )
        self.assertEqual(pdf_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_resp.headers.get("Content-Type"), "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))
        mock_export_pdf.assert_called()

        # 3. Export PDF Inline Preview (?inline=1) -> 200 OK
        pdf_inline = self.client.post(
            "/api/v1/reports/nsa/investment/export-pdf/?inline=1",
            sample_payload,
            format="json",
        )
        self.assertEqual(pdf_inline.status_code, status.HTTP_200_OK)
        self.assertIn("inline;", pdf_inline.headers.get("Content-Disposition", ""))
