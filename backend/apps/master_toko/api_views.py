from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master_toko.services.store_directory import (
    get_store_detail_data,
    get_store_directory_data,
)


class StoreDirectoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_store_directory_data(
            user=request.user,
            q=request.query_params.get("q", ""),
            sm=request.query_params.get("sm", ""),
            rlm=request.query_params.get("rlm", ""),
            locam=request.query_params.get("locam", ""),
            branch_id=request.query_params.get("branch_id", ""),
            status=request.query_params.get("status", ""),
            store_format=request.query_params.get("store_format", ""),
            store_type=request.query_params.get("store_type", ""),
            domain=request.query_params.get("domain", ""),
            is_current=request.query_params.get("is_current", "true"),
            bulan_go=request.query_params.getlist("bulan_go"),
            page=request.query_params.get("page", 1),
            page_size=request.query_params.get("page_size", 20),
        )
        return Response(data)


class StoreDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, kdtk: str):
        data = get_store_detail_data(user=request.user, kdtk=kdtk)
        if data is None:
            return Response(
                {"detail": f"Toko dengan KDTK '{kdtk}' tidak ditemukan atau berada di luar hak akses Anda."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(data)


# ==============================================================================
# TAHAP 6: ADMIN MASTER TOKO API (SUPERADMIN & ADMIN ONLY)
# ==============================================================================
from django.db import connections
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminOrSuperadmin, IsCabangOrAdminOrSuperadmin
from apps.master_toko.models import ResumePerformance
from apps.master_toko.serializers import (
    AdminStorePatchSerializer,
    PnlCsvUploadSerializer,
    ResumePerformanceSerializer,
    ResumePerformanceUpsertSerializer,
    SpdCsvUploadSerializer,
    SpdWeeklyCsvUploadSerializer,
)
from apps.master_toko.services.bulk_csv_updater import (
    process_pnl_csv_upload,
    process_spd_csv_upload,
    process_spd_weekly_csv_upload,
)
from apps.master_toko.services.store_admin import (
    get_admin_store_detail,
    get_all_branches_list,
    get_store_branch_code,
    delete_single_lease_row,
    insert_new_lease_period,
    search_admin_stores,
    update_admin_store,
    update_single_lease_row,
)


class AdminResumePerformanceListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]

    def get(self, request):
        records = ResumePerformance.objects.order_by("-periode")
        serializer = ResumePerformanceSerializer(records, many=True)

        # Resolusi nama pengubah terakhir dari SQLite default
        niks = {r.updated_by_id for r in records if r.updated_by_id}
        user_map = {
            u["nik"]: (u["full_name"] or u["username"])
            for u in User.objects
            .filter(nik__in=niks)
            .values("nik", "username", "full_name")
        }

        items = []
        for item in serializer.data:
            uid = item.get("updated_by_id")
            item["updated_by_name"] = user_map.get(uid) if uid else None
            items.append(item)

        return Response({"count": len(items), "results": items})

    def post(self, request):
        serializer = ResumePerformanceUpsertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        periode_norm = serializer.validated_data["periode"]
        perf_val = serializer.validated_data["perf"]

        obj, created = ResumePerformance.objects.update_or_create(
            periode=periode_norm,
            defaults={
                "perf": perf_val,
                "updated_by_id": request.user.nik,
            },
        )
        out = ResumePerformanceSerializer(obj).data
        out["updated_by_name"] = request.user.full_name or request.user.username
        return Response(
            {
                "detail": f"Resume Performance periode {periode_norm:%Y-%m} berhasil {'ditambahkan' if created else 'diperbarui'}.",
                "created": created,
                "item": out,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class AdminResumePerformanceDeleteAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]

    def delete(self, request, pk: int):
        obj = get_object_or_404(ResumePerformance.objects, pk=pk)
        periode_str = obj.periode.strftime("%Y-%m")
        obj.delete(using="master_toko_db")
        return Response(
            {"detail": f"Resume Performance periode {periode_str} berhasil dihapus."},
            status=status.HTTP_200_OK,
        )


def _get_scoped_cabang_code(user: User) -> str | None:
    """Mengembalikan kode_cabang wajib jika user berperan CABANG; None jika SUPERADMIN/ADMIN."""
    if user.role == User.RoleChoices.CABANG:
        return (user.kode_cabang or "").strip().upper()
    return None


def _authorize_store_cabang_access(user: User, kdtk: str) -> Response | None:
    """Memvalidasi akses cabang atas KDTK. Mengembalikan Response 403/404 jika ditolak, None jika valid."""
    scoped_branch = _get_scoped_cabang_code(user)
    if scoped_branch is None:
        return None
    if not scoped_branch:
        return Response(
            {"detail": "Akun Cabang Anda belum memiliki kode_cabang yang terkonfigurasi."},
            status=status.HTTP_403_FORBIDDEN,
        )
    store_branch = get_store_branch_code(kdtk)
    if store_branch is None:
        return Response(
            {"detail": f"Toko dengan KDTK '{kdtk.upper()}' tidak ditemukan."},
            status=status.HTTP_404_NOT_FOUND,
        )
    if store_branch != scoped_branch:
        return Response(
            {
                "detail": f"Akses ditolak: Toko {kdtk.upper()} terdaftar pada cabang '{store_branch}', "
                f"bukan cabang Anda ('{scoped_branch}')."
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


class AdminStoreSearchAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCabangOrAdminOrSuperadmin]

    def get(self, request):
        q = request.query_params.get("q", "")
        requested_branch = (request.query_params.get("branch_id", "") or "").strip().upper()
        limit = int(request.query_params.get("limit", 30))

        scoped_branch = _get_scoped_cabang_code(request.user)
        if scoped_branch is not None:
            if not scoped_branch:
                return Response(
                    {"detail": "Akun Cabang Anda belum memiliki kode_cabang."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if requested_branch and requested_branch != scoped_branch:
                return Response(
                    {"detail": f"Akses ditolak: Anda hanya dapat melihat data cabang '{scoped_branch}'."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            effective_branch = scoped_branch
        else:
            effective_branch = requested_branch

        stores = search_admin_stores(q=q, branch_id=effective_branch, limit=limit)
        branches = get_all_branches_list(allowed_branch_id=scoped_branch)
        return Response(
            {
                "count": len(stores),
                "results": stores,
                "branches": branches,
                "locked_branch_id": scoped_branch,
            }
        )


class AdminStoreDetailUpdateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCabangOrAdminOrSuperadmin]

    def get(self, request, kdtk: str):
        denied = _authorize_store_cabang_access(request.user, kdtk)
        if denied is not None:
            return denied

        detail = get_admin_store_detail(kdtk)
        if not detail:
            return Response(
                {"detail": f"Toko dengan KDTK '{kdtk.upper()}' tidak ditemukan."},
                status=status.HTTP_404_NOT_FOUND,
            )
        scoped_branch = _get_scoped_cabang_code(request.user)
        detail["branches"] = get_all_branches_list(allowed_branch_id=scoped_branch)
        detail["locked_branch_id"] = scoped_branch
        return Response(detail)

    def patch(self, request, kdtk: str):
        denied = _authorize_store_cabang_access(request.user, kdtk)
        if denied is not None:
            return denied

        serializer = AdminStorePatchSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        loc_payload = dict(serializer.validated_data.get("location") or {})
        scoped_branch = _get_scoped_cabang_code(request.user)
        if scoped_branch is not None:
            target_branch = (loc_payload.get("branch_id") or "").strip().upper()
            if target_branch and target_branch != scoped_branch:
                return Response(
                    {"detail": f"Akses ditolak: Akun Cabang tidak dapat memindahkan toko ke cabang '{target_branch}'."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            loc_payload["branch_id"] = scoped_branch

        try:
            updated = update_admin_store(
                kdtk=kdtk,
                location_data=loc_payload,
                profile_data=serializer.validated_data.get("profile") or {},
                updated_by_nik=request.user.nik,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memperbarui data Master Toko: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not updated:
            return Response(
                {"detail": f"Toko dengan KDTK '{kdtk.upper()}' tidak ditemukan."},
                status=status.HTTP_404_NOT_FOUND,
            )

        updated["branches"] = get_all_branches_list(allowed_branch_id=scoped_branch)
        updated["locked_branch_id"] = scoped_branch
        return Response(
            {
                "detail": f"Data Master Toko {kdtk.upper()} berhasil diperbarui.",
                **updated,
            }
        )


class AdminStoreLeaseCreateAPIView(APIView):
    """POST /api/v1/admin/master-toko/stores/<kdtk>/leases/ -> Insert periode sewa baru (SCD Type 2)."""

    permission_classes = [permissions.IsAuthenticated, IsCabangOrAdminOrSuperadmin]

    def post(self, request, kdtk: str):
        denied = _authorize_store_cabang_access(request.user, kdtk)
        if denied is not None:
            return denied

        if not isinstance(request.data, dict):
            return Response({"detail": "Payload JSON tidak valid."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            leases = insert_new_lease_period(
                kdtk=kdtk,
                payload=request.data,
                updated_by_nik=request.user.nik,
            )
        except LookupError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal menyisipkan periode sewa baru: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": f"Periode sewa baru untuk {kdtk.upper()} berhasil ditambahkan (SCD Type 2).",
                "leases": leases,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminStoreLeaseUpdateAPIView(APIView):
    """PATCH /api/v1/admin/master-toko/stores/<kdtk>/leases/<awal_periode_sewa>/ -> Save perubahan baris sewa."""

    permission_classes = [permissions.IsAuthenticated, IsCabangOrAdminOrSuperadmin]

    def patch(self, request, kdtk: str, awal_periode_sewa: str):
        denied = _authorize_store_cabang_access(request.user, kdtk)
        if denied is not None:
            return denied

        if not isinstance(request.data, dict):
            return Response({"detail": "Payload JSON tidak valid."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            leases = update_single_lease_row(
                kdtk=kdtk,
                awal_periode_sewa_raw=awal_periode_sewa,
                payload=request.data,
                updated_by_nik=request.user.nik,
            )
        except LookupError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memperbarui baris sewa: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": f"Data sewa {kdtk.upper()} periode {awal_periode_sewa} berhasil disimpan.",
                "leases": leases,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, kdtk: str, awal_periode_sewa: str):
        denied = _authorize_store_cabang_access(request.user, kdtk)
        if denied is not None:
            return denied

        try:
            leases = delete_single_lease_row(
                kdtk=kdtk,
                awal_periode_sewa_raw=awal_periode_sewa,
                updated_by_nik=request.user.nik,
            )
        except LookupError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal menghapus baris sewa: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": f"Data sewa {kdtk.upper()} periode {awal_periode_sewa} berhasil dihapus.",
                "leases": leases,
            },
            status=status.HTTP_200_OK,
        )


class AdminSpdCsvUploadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("SELECT MAX(periode) FROM fact_spd_monthly;")
            latest = cursor.fetchone()[0]
        return Response(
            {
                "latest_periode": latest.strftime("%Y-%m-%d") if latest else None,
                "latest_periode_display": latest.strftime("%Y-%m") if latest else None,
            }
        )

    def post(self, request):
        serializer = SpdCsvUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cd = serializer.validated_data

        try:
            stats = process_spd_csv_upload(
                uploaded_file=cd["csv_file"],
                periode=cd["periode"],
                col_kdtk=cd["col_kdtk"],
                col_spd=cd.get("col_spd") or "",
                col_spd_dry=cd.get("col_spd_dry") or "",
                col_spd_coffee=cd.get("col_spd_coffee") or "",
                col_spd_noncoffee=cd.get("col_spd_noncoffee") or "",
                col_std=cd.get("col_std") or "",
                col_apc=cd.get("col_apc") or "",
                col_gm=cd.get("col_gm") or "",
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memproses CSV siklus hidup toko: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memproses CSV SPD: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": (
                    f"Upload SPD periode {stats['periode'][:7]} berhasil! "
                    f"{stats['processed_rows']:,} baris di-upsert (kolom: {', '.join(stats['updated_columns'])})."
                ),
                "stats": stats,
            },
            status=status.HTTP_200_OK,
        )


class AdminSpdWeeklyCsvUploadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("SELECT MAX(periode) FROM fact_spd_weekly;")
            latest = cursor.fetchone()[0]
        return Response(
            {
                "latest_periode": latest.strftime("%Y-%m-%d") if latest else None,
                "latest_periode_display": latest.strftime("%Y-%m-%d") if latest else None,
            }
        )

    def post(self, request):
        serializer = SpdWeeklyCsvUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cd = serializer.validated_data

        try:
            stats = process_spd_weekly_csv_upload(
                uploaded_file=cd["csv_file"],
                periode=cd["periode"],
                col_kdtk=cd["col_kdtk"],
                col_spd=cd["col_spd"],
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memproses CSV siklus hidup toko: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memproses CSV SPD Weekly: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": (
                    f"Upload SPD Weekly periode {stats['periode']} berhasil! "
                    f"{stats['processed_rows']:,} baris di-upsert ke fact_spd_weekly."
                ),
                "stats": stats,
            },
            status=status.HTTP_200_OK,
        )


class AdminPnlCsvUploadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("SELECT MAX(periode) FROM fact_pnl;")
            latest = cursor.fetchone()[0]
        return Response(
            {
                "latest_periode": latest.strftime("%Y-%m-%d") if latest else None,
                "latest_periode_display": latest.strftime("%Y-%m") if latest else None,
            }
        )

    def post(self, request):
        serializer = PnlCsvUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cd = serializer.validated_data

        try:
            stats = process_pnl_csv_upload(
                uploaded_file=cd["csv_file"],
                periode=cd["periode"],
                col_kdtk=cd["col_kdtk"],
                col_pnl=cd.get("col_pnl") or "",
                col_ebit=cd.get("col_ebit") or "",
                col_ebitda=cd.get("col_ebitda") or "",
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memproses CSV siklus hidup toko: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {"detail": f"Gagal memproses CSV P&L: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": (
                    f"Upload P&L periode {stats['periode'][:7]} berhasil! "
                    f"{stats['processed_rows']:,} baris di-upsert (kolom: {', '.join(stats['updated_columns'])})."
                ),
                "stats": stats,
            },
            status=status.HTTP_200_OK,
        )


# ==============================================================================
# TAHAP 6.1: ADMIN API VIEWS SIKLUS HIDUP TOKO (TOKO BARU, TUTUP, MUTASI KDTK)
# ==============================================================================
import logging
from apps.master_toko.serializers import (
    CloseStoreCsvUploadSerializer,
    MutateStoreCsvUploadSerializer,
    NewStoreCsvUploadSerializer,
)
from apps.master_toko.services.store_lifecycle_csv import (
    process_close_store_csv,
    process_mutate_store_csv,
    process_new_store_csv,
)

logger = logging.getLogger(__name__)


class AdminUploadNewStoreCsvAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = NewStoreCsvUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        col_map = {k: v for k, v in d.items() if k.startswith("col_")}
        try:
            result = process_new_store_csv(
                uploaded_file=d["csv_file"],
                col_map=col_map,
                user=request.user,
            )
            return Response(
                {
                    "detail": (
                    f"Berhasil menambahkan {result['inserted_count']} toko baru"
                    + (
                        f" dan memperbarui {result['updated_existing_count']} toko eksisting."
                        if result.get("updated_existing_count")
                        else "."
                    )
                ),
                    **result,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            logger.exception("Error upload toko baru CSV")
            return Response(
                {"detail": f"Gagal memproses CSV Toko Baru: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminUploadCloseStoreCsvAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = CloseStoreCsvUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            result = process_close_store_csv(
                uploaded_file=d["csv_file"],
                col_kdtk=d["col_kdtk"],
                col_tgltutup=d.get("col_tgltutup"),
                col_tokotutup=d.get("col_tokotutup"),
                user=request.user,
            )
            return Response(
                {
                    "detail": f"Berhasil memperbarui status INACTIVE untuk {result['updated_count']} toko.",
                    **result,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            logger.exception("Error upload toko tutup CSV")
            return Response(
                {"detail": f"Gagal memproses CSV Toko Tutup: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminUploadMutateStoreCsvAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = MutateStoreCsvUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        col_map = {k: v for k, v in d.items() if k.startswith("col_")}
        try:
            result = process_mutate_store_csv(
                uploaded_file=d["csv_file"],
                col_map=col_map,
                user=request.user,
            )
            return Response(
                {
                    "detail": f"Berhasil memproses mutasi KDTK untuk {result['mutated_count']} toko.",
                    **result,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            logger.exception("Error upload mutasi toko CSV")
            return Response(
                {"detail": f"Gagal memproses CSV Mutasi / TO Toko: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

# ==============================================================================
# 2-STAGE APPROVAL WORKFLOW: EDIT MASTER TOKO
# ==============================================================================
from apps.accounts.permissions import IsLocamOrSuperadmin
from apps.master_toko.services.store_edit_workflow import (
    WorkflowConflictError,
    WorkflowNotFoundError,
    WorkflowPermissionError,
    WorkflowStateError,
    approve_store_edit_request,
    create_store_edit_request,
    get_store_edit_request_detail,
    list_store_edit_requests,
    publish_store_edit_request,
    reject_store_edit_request,
    revert_store_edit_request,
    serialize_request,
    submit_store_edit_draft,
)


def _workflow_error_response(exc: Exception) -> Response:
    if isinstance(exc, WorkflowPermissionError):
        return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
    if isinstance(exc, WorkflowNotFoundError):
        return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
    if isinstance(exc, WorkflowConflictError):
        return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
    if isinstance(exc, WorkflowStateError):
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class StoreEditRequestListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = list_store_edit_requests(
            user=request.user,
            status_filter=request.query_params.get("status", ""),
            branch_id=request.query_params.get("branch_id", ""),
            kdtk=request.query_params.get("kdtk", ""),
            limit=int(request.query_params.get("limit", 100)),
        )
        return Response(
            {
                "count": len(items),
                "results": [serialize_request(r, include_payloads=False) for r in items],
            }
        )

    def post(self, request):
        kdtk = (request.data.get("kdtk") or "").strip().upper()
        if not kdtk:
            return Response({"detail": "Field kdtk wajib diisi."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            req = create_store_edit_request(user=request.user, kdtk=kdtk)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(
            {
                "detail": f"Request edit toko {req.kdtk} berhasil diajukan (status: {req.status}).",
                "item": serialize_request(req, include_payloads=True),
            },
            status=status.HTTP_201_CREATED,
        )


class StoreEditRequestDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, request_id: int):
        try:
            req = get_store_edit_request_detail(user=request.user, request_id=request_id)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(serialize_request(req, include_payloads=True))


class StoreEditRequestApproveAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsLocamOrSuperadmin]

    def post(self, request, request_id: int):
        try:
            req = approve_store_edit_request(user=request.user, request_id=request_id)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(
            {
                "detail": f"Request #{req.id} ({req.kdtk}) berhasil di-approve (status: ALLOWED).",
                "item": serialize_request(req, include_payloads=True),
            }
        )


class StoreEditRequestRejectAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsLocamOrSuperadmin]

    def post(self, request, request_id: int):
        reason = request.data.get("reason") or ""
        try:
            req = reject_store_edit_request(user=request.user, request_id=request_id, reason=reason)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(
            {
                "detail": f"Request #{req.id} ({req.kdtk}) telah di-reject.",
                "item": serialize_request(req, include_payloads=True),
            }
        )


class StoreEditRequestSubmitDraftAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, request_id: int):
        draft_payload = {
            "location": request.data.get("location") or {},
            "profile": request.data.get("profile") or {},
            "leases": request.data.get("leases") if "leases" in request.data else None,
            "deleted_leases": request.data.get("deleted_leases") or [],
        }
        try:
            req = submit_store_edit_draft(user=request.user, request_id=request_id, draft_payload=draft_payload)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(
            {
                "detail": f"Draft perubahan toko {req.kdtk} berhasil dikirim untuk review final (status: EDITED).",
                "item": serialize_request(req, include_payloads=True),
            }
        )


class StoreEditRequestPublishAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsLocamOrSuperadmin]

    def post(self, request, request_id: int):
        try:
            req = publish_store_edit_request(user=request.user, request_id=request_id)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(
            {
                "detail": f"Perubahan toko {req.kdtk} (Request #{req.id}) berhasil di-PUBLISH ke Master Toko.",
                "item": serialize_request(req, include_payloads=True),
            }
        )


class StoreEditRequestRevertAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsLocamOrSuperadmin]

    def post(self, request, request_id: int):
        reason = request.data.get("reason") or ""
        try:
            req = revert_store_edit_request(user=request.user, request_id=request_id, reason=reason)
        except Exception as exc:
            return _workflow_error_response(exc)
        return Response(
            {
                "detail": f"Draft Request #{req.id} ({req.kdtk}) telah di-revert.",
                "item": serialize_request(req, include_payloads=True),
            }
        )
