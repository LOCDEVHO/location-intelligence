import math
import os
import sys
import threading
from pathlib import Path

from django.conf import settings
from django.db.models import Q
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.permissions import IsSuperadmin
from apps.master_buka_toko.models import BankUlok, Ebt, GrandMap, SyncBatchLog
from apps.master_buka_toko.services import (
    build_ebt_monthly_pivot_payload,
    build_ebt_pivot_payload,
    filter_grand_map_by_user_scope,
)
from apps.master_buka_toko.serializers import (
    BankUlokSerializer,
    EbtSerializer,
    GrandMapSerializer,
    SyncBatchLogSerializer,
)

VALID_SYNC_TARGETS = {"all", "gm", "bank_ulok", "ebt"}


def _paginate_queryset(queryset, request):
    try:
        page = max(1, int(request.query_params.get("page", 1)))
    except (TypeError, ValueError):
        page = 1

    try:
        page_size = min(100, max(5, int(request.query_params.get("page_size", 20))))
    except (TypeError, ValueError):
        page_size = 20

    total_count = queryset.count()
    total_pages = max(1, math.ceil(total_count / page_size))
    if page > total_pages:
        page = total_pages

    offset = (page - 1) * page_size
    items = queryset[offset : offset + page_size]
    return items, {
        "page": page,
        "page_size": page_size,
        "total_count": total_count,
        "total_pages": total_pages,
    }


def _distinct_values(model_cls, field_name: str) -> list[str]:
    vals = (
        model_cls.objects.exclude(**{f"{field_name}__isnull": True})
        .exclude(**{field_name: ""})
        .values_list(field_name, flat=True)
        .distinct()
        .order_by(field_name)
    )
    return list(vals)


def _is_bank_ulok_configured() -> bool:
    sheet_id = os.getenv("SPREADSHEET_BANK_ULOK_ID", "").strip()
    return bool(sheet_id and not sheet_id.startswith("ISI_"))


def _prepare_sync_env(repo_root: Path) -> None:
    from urllib.parse import quote_plus

    # 1. Pastikan GOOGLE_SERVICE_ACCOUNT_JSON terisi dari root service-account.json jika belum ada di env
    if not os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip():
        for candidate in (repo_root / "service-account.json", Path(settings.BASE_DIR) / "service-account.json"):
            if candidate.exists():
                os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"] = candidate.read_text(encoding="utf-8")
                break

    # 2. Pastikan SUPABASE_BUKA_TOKO_URI terisi dari konfigurasi aktif Django DATABASES["master_buka_toko_db"]
    if not os.environ.get("SUPABASE_BUKA_TOKO_URI", "").strip():
        db_cfg = settings.DATABASES.get("master_buka_toko_db", {})
        user = db_cfg.get("USER") or os.getenv("BUKA_TOKO_DB_USER", "")
        pw = quote_plus(str(db_cfg.get("PASSWORD") or os.getenv("BUKA_TOKO_DB_PASS", "")))
        host = db_cfg.get("HOST") or os.getenv("BUKA_TOKO_DB_HOST", "")
        port = db_cfg.get("PORT") or os.getenv("BUKA_TOKO_DB_PORT", "6543")
        name = db_cfg.get("NAME") or os.getenv("BUKA_TOKO_DB_NAME", "postgres")
        if user and host:
            os.environ["SUPABASE_BUKA_TOKO_URI"] = f"postgresql://{user}:{pw}@{host}:{port}/{name}?sslmode=require"


def _import_run_sync():
    repo_root = Path(settings.BASE_DIR).resolve().parent
    _prepare_sync_env(repo_root)
    scripts_dir = str(repo_root / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from sync_master_buka_toko import run_sync  # noqa: PLC0415

    return run_sync


class GrandMapListAPIView(APIView):
    permission_classes = [IsSuperadmin]

    def get(self, request):
        qs = GrandMap.objects.all().order_by("kode_gm")

        q = request.query_params.get("q", "").strip()
        cab = request.query_params.get("cab", "").strip()
        locam = request.query_params.get("locam", "").strip()
        on_off_gm = request.query_params.get("on_off_gm", "").strip()
        perijinan = request.query_params.get("perijinan", "").strip()

        if q:
            qs = qs.filter(
                Q(kode_gm__icontains=q)
                | Q(nama_grand_map__icontains=q)
                | Q(cab__icontains=q)
                | Q(locam__icontains=q)
                | Q(kota_kab__icontains=q)
                | Q(kecamatan__icontains=q)
                | Q(nama_ulok__icontains=q)
                | Q(kdtk__icontains=q)
                | Q(nama_toko__icontains=q)
            )
        if cab:
            qs = qs.filter(cab=cab)
        if locam:
            qs = qs.filter(locam=locam)
        if on_off_gm:
            qs = qs.filter(on_off_gm=on_off_gm)
        if perijinan:
            qs = qs.filter(perijinan=perijinan)

        items, pagination = _paginate_queryset(qs, request)
        serializer = GrandMapSerializer(items, many=True)

        return Response(
            {
                "items": serializer.data,
                "pagination": pagination,
                "filters": {
                    "cab": _distinct_values(GrandMap, "cab"),
                    "locam": _distinct_values(GrandMap, "locam"),
                    "on_off_gm": _distinct_values(GrandMap, "on_off_gm"),
                    "perijinan": _distinct_values(GrandMap, "perijinan"),
                },
            }
        )


class BankUlokListAPIView(APIView):
    permission_classes = [IsSuperadmin]

    def get(self, request):
        configured = _is_bank_ulok_configured()
        qs = BankUlok.objects.all().order_by("-updated_at", "id")

        q = request.query_params.get("q", "").strip()
        cab = request.query_params.get("cab", "").strip()
        locam = request.query_params.get("locam", "").strip()
        status_ulok = request.query_params.get("status_ulok", "").strip()

        if q:
            qs = qs.filter(
                Q(kode_ulok__icontains=q)
                | Q(kode_gm__icontains=q)
                | Q(nama_ulok__icontains=q)
                | Q(cab__icontains=q)
                | Q(locam__icontains=q)
            )
        if cab:
            qs = qs.filter(cab=cab)
        if locam:
            qs = qs.filter(locam=locam)
        if status_ulok:
            qs = qs.filter(status_ulok=status_ulok)

        items, pagination = _paginate_queryset(qs, request)
        serializer = BankUlokSerializer(items, many=True)

        return Response(
            {
                "items": serializer.data,
                "pagination": pagination,
                "spreadsheet_configured": configured,
                "empty_reason": (
                    None
                    if configured or pagination["total_count"] > 0
                    else "SPREADSHEET_BANK_ULOK_ID belum dikonfigurasi pada environment server. Tabel Bank ULOK akan terisi otomatis setelah Spreadsheet ID ditautkan."
                ),
                "filters": {
                    "cab": _distinct_values(BankUlok, "cab"),
                    "locam": _distinct_values(BankUlok, "locam"),
                    "status_ulok": _distinct_values(BankUlok, "status_ulok"),
                },
            }
        )


class EbtListAPIView(APIView):
    permission_classes = [IsSuperadmin]

    def get(self, request):
        qs = Ebt.objects.all().order_by("-updated_at", "id")

        q = request.query_params.get("q", "").strip()
        cab = request.query_params.get("cab", "").strip()
        locam = request.query_params.get("locam", "").strip()
        tahapan = request.query_params.get("tahapan", "").strip()
        tahun = request.query_params.get("tahun", "").strip()

        if q:
            qs = qs.filter(
                Q(kode_ulok__icontains=q)
                | Q(kode_gm__icontains=q)
                | Q(kode_toko__icontains=q)
                | Q(nama_toko__icontains=q)
                | Q(cab__icontains=q)
                | Q(locam__icontains=q)
                | Q(nama_kota_kab__icontains=q)
                | Q(kec__icontains=q)
            )
        if cab:
            qs = qs.filter(cab=cab)
        if locam:
            qs = qs.filter(locam=locam)
        if tahapan:
            qs = qs.filter(tahapan=tahapan)
        if tahun and tahun.isdigit():
            qs = qs.filter(tahun=int(tahun))

        tahun_vals = (
            Ebt.objects.exclude(tahun__isnull=True)
            .values_list("tahun", flat=True)
            .distinct()
            .order_by("-tahun")
        )

        items, pagination = _paginate_queryset(qs, request)
        serializer = EbtSerializer(items, many=True)

        return Response(
            {
                "items": serializer.data,
                "pagination": pagination,
                "filters": {
                    "cab": _distinct_values(Ebt, "cab"),
                    "locam": _distinct_values(Ebt, "locam"),
                    "tahapan": _distinct_values(Ebt, "tahapan"),
                    "tahun": [str(y) for y in tahun_vals],
                },
            }
        )


_SYNC_LOCK = threading.Lock()
_SYNC_STATE: dict[str, object] = {
    "is_running": False,
    "target": None,
    "last_error": None,
}


class SyncLogsAndStatsAPIView(APIView):
    permission_classes = [IsSuperadmin]

    def get(self, request):
        logs_qs = SyncBatchLog.objects.all().order_by("-started_at", "-id")[:20]
        latest_log = logs_qs[0] if logs_qs else None

        return Response(
            {
                "summary": {
                    "gm_count": GrandMap.objects.count(),
                    "bank_ulok_count": BankUlok.objects.count(),
                    "ebt_count": Ebt.objects.count(),
                    "bank_ulok_configured": _is_bank_ulok_configured(),
                    "last_sync_at": latest_log.finished_at or latest_log.started_at if latest_log else None,
                    "last_sync_status": latest_log.status if latest_log else None,
                    "last_sync_notes": latest_log.notes if latest_log else None,
                    "is_syncing": bool(_SYNC_STATE["is_running"]),
                    "active_target": _SYNC_STATE["target"],
                    "last_sync_error": _SYNC_STATE["last_error"],
                },
                "logs": SyncBatchLogSerializer(logs_qs, many=True).data,
            }
        )


class TriggerSyncAPIView(APIView):
    permission_classes = [IsSuperadmin]

    def post(self, request):
        target = str(request.data.get("target", "all")).strip().lower()
        if target not in VALID_SYNC_TARGETS:
            return Response(
                {"detail": f"Target sinkronisasi '{target}' tidak valid. Gunakan: all, gm, bank_ulok, atau ebt."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target == "bank_ulok" and not _is_bank_ulok_configured():
            return Response(
                {
                    "detail": "Sinkronisasi khusus Bank ULOK belum dapat dijalankan karena SPREADSHEET_BANK_ULOK_ID belum dikonfigurasi pada environment."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        with _SYNC_LOCK:
            if _SYNC_STATE["is_running"]:
                return Response(
                    {
                        "message": f"Sinkronisasi target '{_SYNC_STATE['target']}' sedang berjalan di latar belakang.",
                        "is_syncing": True,
                        "target": _SYNC_STATE["target"],
                    },
                    status=status.HTTP_202_ACCEPTED,
                )
            _SYNC_STATE["is_running"] = True
            _SYNC_STATE["target"] = target
            _SYNC_STATE["last_error"] = None

        run_sync = _import_run_sync()
        triggered_by = f"superadmin:{request.user.username}"

        def _worker():
            try:
                run_sync(target=target, triggered_by=triggered_by, schedule_mode="manual_ui")
            except Exception as exc:
                _SYNC_STATE["last_error"] = str(exc)
            finally:
                with _SYNC_LOCK:
                    _SYNC_STATE["is_running"] = False
                    _SYNC_STATE["target"] = None

        threading.Thread(target=_worker, daemon=True).start()

        return Response(
            {
                "message": f"Sinkronisasi target '{target}' dimulai di latar belakang...",
                "is_syncing": True,
                "target": target,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class EbtPivotAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = {k: str(v) for k, v in request.query_params.items()}
        payload = build_ebt_pivot_payload(request.user, params)
        return Response(payload)


class ScopedGrandMapListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = {k: str(v) for k, v in request.query_params.items()}
        qs, filter_payload = filter_grand_map_by_user_scope(request.user, params)
        items, pagination = _paginate_queryset(qs, request)
        serializer = GrandMapSerializer(items, many=True)
        return Response(
            {
                "items": serializer.data,
                "pagination": pagination,
                "meta": filter_payload["meta"],
                "filters": {
                    "selected": filter_payload["selected"],
                    "options": filter_payload["options"],
                },
            }
        )


class EbtMonthlyPivotAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = {k: str(v) for k, v in request.query_params.items()}
        payload = build_ebt_monthly_pivot_payload(request.user, params)
        return Response(payload)
