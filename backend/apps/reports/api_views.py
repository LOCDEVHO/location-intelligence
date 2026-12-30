from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrSuperadmin
from apps.reports.models import NsaPublishSession, NsaUnderCategory
from apps.reports.services.nsa_investment_exports import (
    _collect_investment_report_data,
    export_investment_pdf,
    export_investment_xlsx,
    get_investment_setup_options,
)
from apps.reports.serializers import (
    NsaPublishRequestSerializer,
    NsaUnderCategorySerializer,
    NsaInvestmentReportRequestSerializer,
    NsaUnderStoreBulkUpdateSerializer,
)
from apps.reports.services.nsa_exports import (
    export_nsa_session_pdf,
    export_nsa_session_xlsx,
    filter_xlsx_base_for_user,
    generate_and_store_nsa_artifacts,
)
from apps.reports.services.supabase_storage import download_nsa_artifact
from apps.reports.services.nsa_publisher import (
    set_active_nsa_session,
    bulk_update_under_stores,
    delete_nsa_session,
    export_nsa_session_csv,
    get_latest_under_stores_for_user,
    get_nsa_category_recap,
    get_nsa_setup_options,
    list_nsa_sessions_with_progress,
    publish_nsa_session,
)


class NsaUnderCategoryListCreateAPIView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated()]
        return [IsAdminOrSuperadmin()]

    def get(self, request):
        include_inactive = request.query_params.get("include_inactive") in {"1", "true", "True"}
        is_admin = bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superadmin or request.user.is_admin)
        )

        qs = NsaUnderCategory.objects.annotate(usage_count=Count("under_stores")).order_by(
            "sort_order", "name"
        )
        if not (include_inactive and is_admin):
            qs = qs.filter(is_active=True)

        serializer = NsaUnderCategorySerializer(qs, many=True)
        return Response({"results": serializer.data})

    def post(self, request):
        serializer = NsaUnderCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        instance.usage_count = 0
        return Response(NsaUnderCategorySerializer(instance).data, status=status.HTTP_201_CREATED)


class NsaUnderCategoryDetailAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def _get_object(self, pk: int) -> NsaUnderCategory:
        return get_object_or_404(
            NsaUnderCategory.objects.annotate(usage_count=Count("under_stores")),
            pk=pk,
        )

    def patch(self, request, pk: int):
        instance = self._get_object(pk)
        serializer = NsaUnderCategorySerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        updated.usage_count = instance.usage_count
        return Response(NsaUnderCategorySerializer(updated).data)

    def delete(self, request, pk: int):
        instance = self._get_object(pk)
        if instance.usage_count > 0:
            if instance.is_active:
                instance.is_active = False
                instance.save(update_fields=["is_active", "updated_at"])
            return Response(
                {
                    "detail": "Kategori sudah dipakai pada histori laporan sehingga dinonaktifkan (is_active=False).",
                    "soft_deleted": True,
                    "category": NsaUnderCategorySerializer(instance).data,
                },
                status=status.HTTP_200_OK,
            )

        deleted_id = instance.id
        instance.delete()
        return Response(
            {
                "detail": "Kategori berhasil dihapus permanen.",
                "soft_deleted": False,
                "deleted_id": deleted_id,
            },
            status=status.HTTP_200_OK,
        )


class NsaSetupOptionsAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get(self, request):
        return Response(get_nsa_setup_options())


class NsaSessionListPublishAPIView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated()]
        return [IsAdminOrSuperadmin()]

    def get(self, request):
        sessions = list_nsa_sessions_with_progress(user=request.user)
        return Response({"count": len(sessions), "results": sessions})

    def post(self, request):
        serializer = NsaPublishRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cd = serializer.validated_data

        try:
            session = publish_nsa_session(
                published_by_nik=request.user.nik,
                bulan_go_list=cd["bulan_go_list"],
                periode_spd_monthly=cd["periode_spd_monthly"],
                periode_spd_weekly_list=cd.get("periode_spd_weekly_list") or [],
                periode_pnl=cd["periode_pnl"],
                periode_evaluasi=cd.get("periode_evaluasi"),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        total_under = session.under_stores.count()
        return Response(
            {
                "detail": f"Publish berhasil! Ditemukan {total_under} toko UNDER untuk diisi cabang.",
                "session_id": session.id,
                "total_under": total_under,
            },
            status=status.HTTP_201_CREATED,
        )


class NsaSessionCategoryRecapAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get(self, request, session_id: int):
        get_object_or_404(NsaPublishSession.objects.using("master_toko_db"), pk=session_id)
        return Response(get_nsa_category_recap(session_id=session_id))


class NsaSessionExportCsvAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get(self, request, session_id: int):
        get_object_or_404(NsaPublishSession.objects.using("master_toko_db"), pk=session_id)
        filename, csv_bytes = export_nsa_session_csv(session_id=session_id)
        response = HttpResponse(csv_bytes, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class NsaUnderStoreListUpdateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _parse_session_id(self, request) -> int | None:
        raw = request.query_params.get("session_id") or (
            request.data.get("session_id") if isinstance(request.data, dict) else None
        )
        if raw in (None, ""):
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    def get(self, request):
        sid = self._parse_session_id(request)
        return Response(get_latest_under_stores_for_user(request.user, session_id=sid))

    def patch(self, request):
        sid = self._parse_session_id(request)
        serializer = NsaUnderStoreBulkUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated_count = bulk_update_under_stores(
                user=request.user,
                updates=serializer.validated_data["items"],
                session_id=sid,
            )
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        refreshed = get_latest_under_stores_for_user(request.user, session_id=sid)
        return Response(
            {
                "detail": f"Berhasil menyimpan {updated_count} evaluasi toko.",
                "updated_count": updated_count,
                **refreshed,
            },
            status=status.HTTP_200_OK,
        )


class NsaSessionDetailAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def delete(self, request, session_id: int):
        try:
            result = delete_nsa_session(session_id=session_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)

        return Response(
            {
                "detail": f"Sesi publish #{session_id} ({result['deleted_stores_count']} toko) berhasil dihapus.",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class NsaSessionExportXlsxAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, session_id: int):
        session = get_object_or_404(NsaPublishSession.objects.using("master_toko_db"), pk=session_id)
        filename = f"Report_New_Store_Achievement_Session_{session.id}_{session.published_at:%Y%m%d}.xlsx"
        xlsx_bytes: bytes | None = None

        if session.artifact_status == "READY" and session.xlsx_storage_path:
            try:
                base_bytes = download_nsa_artifact(session.xlsx_storage_path)
                xlsx_bytes = filter_xlsx_base_for_user(base_bytes, request.user)
            except Exception:
                xlsx_bytes = None

        if xlsx_bytes is None:
            # Lazy backfill ke Supabase Storage jika sesi lama atau upload sebelumnya sempat gagal
            try:
                _, xlsx_path = generate_and_store_nsa_artifacts(session.id)
                base_bytes = download_nsa_artifact(xlsx_path)
                xlsx_bytes = filter_xlsx_base_for_user(base_bytes, request.user)
            except Exception:
                filename, xlsx_bytes = export_nsa_session_xlsx(session_id=session.id, user=request.user)

        response = HttpResponse(
            xlsx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class NsaSessionExportPdfAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, session_id: int):
        session = get_object_or_404(NsaPublishSession.objects.using("master_toko_db"), pk=session_id)
        filename = f"Report_New_Store_Achievement_Session_{session.id}_{session.published_at:%Y%m%d}.pdf"
        pdf_bytes: bytes | None = None

        if session.artifact_status == "READY" and session.pdf_storage_path:
            try:
                pdf_bytes = download_nsa_artifact(session.pdf_storage_path)
            except Exception:
                pdf_bytes = None

        if pdf_bytes is None:
            # Lazy backfill ke Supabase Storage jika sesi lama atau upload sebelumnya sempat gagal
            try:
                pdf_path, _ = generate_and_store_nsa_artifacts(session.id)
                pdf_bytes = download_nsa_artifact(pdf_path)
            except Exception:
                filename, pdf_bytes = export_nsa_session_pdf(session_id=session.id)

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        disposition = "inline" if request.query_params.get("inline") == "1" else "attachment"
        response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
        return response


class NsaInvestmentSetupOptionsAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get(self, request):
        return Response(get_investment_setup_options())


def _build_last_12_months_iso(end_date) -> list[str]:
    base = end_date.replace(day=1)
    y, m = base.year, base.month
    months = []
    for offset in range(11, -1, -1):
        total_m = (y * 12 + (m - 1)) - offset
        yy, mm = divmod(total_m, 12)
        months.append(f"{yy:04d}-{mm + 1:02d}-01")
    return months


def _build_investment_data_from_session_id(session_id: int) -> dict:
    session = get_object_or_404(
        NsaPublishSession.objects.using("master_toko_db"),
        pk=session_id,
    )
    bulan_go_12m = _build_last_12_months_iso(session.periode_spd_monthly)
    return _collect_investment_report_data(
        bulan_go_list=bulan_go_12m,
        periode_spd_iso=session.periode_spd_monthly.strftime("%Y-%m-%d"),
        periode_pnl_iso=session.periode_pnl.strftime("%Y-%m-%d"),
        session_label=f"SESSION-{session.id}",
    )


class NsaInvestmentExportXlsxAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated()]
        return [IsAdminOrSuperadmin()]

    def get(self, request):
        session_id = request.query_params.get("session_id")
        if not session_id:
            return Response({"detail": "Parameter session_id wajib diisi."}, status=400)
        data = _build_investment_data_from_session_id(int(session_id))
        filename, xlsx_bytes = export_investment_xlsx(data, user=request.user)
        response = HttpResponse(
            xlsx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    def post(self, request):
        serializer = NsaInvestmentReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cd = serializer.validated_data
        data = _collect_investment_report_data(
            bulan_go_list=cd["bulan_go_list"],
            periode_spd_iso=cd["periode_spd_monthly"].strftime("%Y-%m-%d"),
            periode_pnl_iso=cd["periode_pnl"].strftime("%Y-%m-%d"),
            session_label="ON-DEMAND",
        )
        filename, xlsx_bytes = export_investment_xlsx(data, user=request.user)
        response = HttpResponse(
            xlsx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class NsaInvestmentExportPdfAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated()]
        return [IsAdminOrSuperadmin()]

    def get(self, request):
        session_id = request.query_params.get("session_id")
        if not session_id:
            return Response({"detail": "Parameter session_id wajib diisi."}, status=400)
        data = _build_investment_data_from_session_id(int(session_id))
        filename, pdf_bytes = export_investment_pdf(data)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        disposition = "inline" if request.query_params.get("inline") == "1" else "attachment"
        response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
        return response

    def post(self, request):
        serializer = NsaInvestmentReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cd = serializer.validated_data
        data = _collect_investment_report_data(
            bulan_go_list=cd["bulan_go_list"],
            periode_spd_iso=cd["periode_spd_monthly"].strftime("%Y-%m-%d"),
            periode_pnl_iso=cd["periode_pnl"].strftime("%Y-%m-%d"),
            session_label="ON-DEMAND",
        )
        filename, pdf_bytes = export_investment_pdf(data)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        disposition = "inline" if request.query_params.get("inline") == "1" else "attachment"
        response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
        return response


class NsaSessionSetActiveAPIView(APIView):
    def post(self, request, session_id: int):
        user = request.user
        is_admin = bool(
            getattr(user, "is_superadmin", False) or getattr(user, "is_admin", False)
        )
        if not is_admin:
            return Response(
                {"detail": "Hanya Admin/Superadmin yang dapat mengubah sesi aktif."},
                status=status.HTTP_403_FORBIDDEN,
            )

        deactivate_all = bool(request.data.get("deactivate_all", False))
        target_id = None if deactivate_all else session_id
        try:
            result = set_active_nsa_session(target_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)


class NsaSessionExportUnderStoreXlsxAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, session_id: int):
        from io import BytesIO
        from openpyxl import Workbook
        from apps.reports.models import NsaUnderStore

        session = get_object_or_404(
            NsaPublishSession.objects.using("master_toko_db"),
            pk=session_id,
        )
        qs = (
            NsaUnderStore.objects.using("master_toko_db")
            .filter(session=session)
            .select_related("category")
            .order_by("cabang", "kdtk")
        )

        wb = Workbook()
        ws = wb.active
        ws.title = "Under Stores"
        ws.append([
            "Cabang",
            "KDTK",
            "Nama Toko",
            "Tgl GO",
            "SPD RAB",
            "SPD Aktual",
            "Ach (%)",
            "Bucket",
            "PNL",
            "Kategori Under",
            "Penjelasan / Action Plan",
        ])
        for st in qs:
            ws.append([
                st.cabang,
                st.kdtk,
                st.nama_toko,
                st.tgl_go.strftime("%Y-%m-%d") if st.tgl_go else "",
                float(st.spdrab or 0),
                float(st.spd_aktual or 0),
                float(st.perf_pct or 0),
                st.bucket or "",
                float(st.pnl or 0) if st.pnl is not None else "",
                st.category.name if st.category else "",
                st.penjelasan_action_plan or "",
            ])

        buf = BytesIO()
        wb.save(buf)
        filename = f"Report_Under_Store_Session_{session.id}_{session.published_at:%Y%m%d}.xlsx"
        response = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
