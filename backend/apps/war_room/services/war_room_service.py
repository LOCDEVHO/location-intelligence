import io
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import connections, transaction
from django.utils import timezone
from PIL import Image, ImageOps

from apps.accounts.models import User
from apps.master_toko.models import Branch
from apps.master_toko.services.analytics import resolve_hierarchy_rows
from apps.reports.services.supabase_storage import (
    SupabaseStorageError,
    upload_storage_object,
)
from apps.war_room.models import (
    WarRoomBranchSession,
    WarRoomPublishSession,
    WarRoomStore,
)


def _compress_image_to_jpeg(file_obj, max_width: int = 1280, quality: int = 80) -> bytes:
    """Kompresi foto di memori (Pillow) ke JPEG max 1280px kualitas 80% (~180 KB)."""
    img = Image.open(file_obj)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "P", "LA"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    if img.width > max_width:
        ratio = max_width / float(img.width)
        new_height = max(1, int(img.height * ratio))
        img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

    out = io.BytesIO()
    img.save(out, format="JPEG", quality=quality, optimize=True)
    return out.getvalue()


def get_war_room_setup_options() -> dict:
    """Daftar Region, Periode SPD Monthly, dan Periode PNL yang tersedia di DB."""
    regions = sorted(
        {
            (r or "").strip().upper()
            for r in Branch.objects.using("master_toko_db").values_list("region", flat=True)
            if (r or "").strip()
        }
    )
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            "SELECT DISTINCT periode FROM fact_spd_monthly ORDER BY periode DESC LIMIT 24"
        )
        spd_periods = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]
        cursor.execute(
            "SELECT DISTINCT periode FROM fact_pnl ORDER BY periode DESC LIMIT 24"
        )
        pnl_periods = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

    return {
        "regions": regions,
        "periode_spd_options": spd_periods,
        "periode_pnl_options": pnl_periods,
    }


def get_candidate_stores(
    region: str,
    periode_spd_monthly: str,
    periode_pnl: str,
    exclude_go_months: list[str] | None = None,
) -> list[dict]:
    """Ambil kandidat toko di 1 Region beserta metrik snapshot terbaru."""
    reg_clean = (region or "").strip().upper()
    branches = list(
        Branch.objects.using("master_toko_db")
        .filter(region__iexact=reg_clean)
        .values_list("branch_id", flat=True)
    )
    branch_list = sorted({(b or "").strip().upper() for b in branches if (b or "").strip()})
    if not branch_list:
        return []

    sql = """
    SELECT
        TRIM(sl.branch_id) AS cabang,
        TRIM(sp.kdtk) AS kdtk,
        COALESCE(NULLIF(TRIM(sp.store_name), ''), TRIM(sp.kdtk)) AS nama_toko,
        sp.tglbuka,
        COALESCE(NULLIF(TRIM(sp.store_type), ''), '-') AS tipe_toko,
        COALESCE(NULLIF(TRIM(sp.domain), ''), '-') AS domain,
        COALESCE(sp.spdrab, 0)::float8 AS spdrab,
        COALESCE(spd.spd, 0)::float8 AS spd,
        pnl.pnl::float8 AS pnl
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN fact_spd_monthly spd
        ON TRIM(sp.kdtk) = TRIM(spd.kdtk) AND spd.periode = %s::date
    LEFT JOIN fact_pnl pnl
        ON TRIM(sp.kdtk) = TRIM(pnl.kdtk) AND pnl.periode = %s::date
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND TRIM(sl.branch_id) = ANY(%s)
    ORDER BY TRIM(sl.branch_id), COALESCE(pnl.pnl, 0) ASC, TRIM(sp.kdtk);
    """
    excluded = {m[:7] for m in (exclude_go_months or []) if m}
    rows = []
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [periode_spd_monthly, periode_pnl, branch_list])
        for r in cursor.fetchall():
            tgl_go = r[3]
            if tgl_go and tgl_go.strftime("%Y-%m") in excluded:
                continue
            rows.append(
                {
                    "cabang": (r[0] or "").strip().upper(),
                    "kdtk": (r[1] or "").strip().upper(),
                    "nama_toko": r[2],
                    "tgl_go": tgl_go.strftime("%Y-%m-%d") if tgl_go else None,
                    "tipe_toko": r[4],
                    "domain": r[5],
                    "spdrab": r[6],
                    "spd": r[7],
                    "pnl": r[8],
                }
            )
    return rows


@transaction.atomic(using="master_toko_db")
def publish_war_room_session(
    *,
    published_by_nik: int,
    publish_date: date,
    region: str,
    periode_spd_monthly: date,
    periode_pnl: date,
    kdtks: list[str],
) -> WarRoomPublishSession:
    """
    1x Publish per Region -> auto-split 1 WarRoomBranchSession per cabang
    dan snapshot seluruh WarRoomStore yang dipilih.
    """
    reg_clean = (region or "").strip().upper()
    clean_kdtks = sorted({(k or "").strip().upper() for k in kdtks if (k or "").strip()})
    if not clean_kdtks:
        raise ValueError("Daftar KDTK wajib dipilih minimal 1 toko.")

    session = WarRoomPublishSession.objects.using("master_toko_db").create(
        publish_date=publish_date,
        region=reg_clean,
        periode_spd_monthly=periode_spd_monthly,
        periode_pnl=periode_pnl,
        published_by_nik=published_by_nik,
    )

    sql = """
    SELECT
        TRIM(sl.branch_id) AS cabang,
        TRIM(sp.kdtk) AS kdtk,
        COALESCE(NULLIF(TRIM(sp.store_name), ''), TRIM(sp.kdtk)) AS nama_toko,
        sp.tglbuka,
        sp.spdrab,
        COALESCE(spd.spd, 0) AS spd,
        pnl.pnl
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN fact_spd_monthly spd
        ON TRIM(sp.kdtk) = TRIM(spd.kdtk) AND spd.periode = %s::date
    LEFT JOIN fact_pnl pnl
        ON TRIM(sp.kdtk) = TRIM(pnl.kdtk) AND pnl.periode = %s::date
    WHERE sp.is_current = TRUE
      AND TRIM(sp.kdtk) = ANY(%s)
    ORDER BY TRIM(sl.branch_id), TRIM(sp.kdtk);
    """

    by_branch: dict[str, list[tuple]] = {}
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            sql,
            [
                periode_spd_monthly.strftime("%Y-%m-%d"),
                periode_pnl.strftime("%Y-%m-%d"),
                clean_kdtks,
            ],
        )
        for row in cursor.fetchall():
            cab = (row[0] or "").strip().upper()
            by_branch.setdefault(cab, []).append(row)

    for cab, store_rows in by_branch.items():
        branch_session = WarRoomBranchSession.objects.using("master_toko_db").create(
            session=session,
            cabang=cab,
            status=WarRoomBranchSession.StatusChoices.REVIEW,
        )
        stores_to_create = [
            WarRoomStore(
                branch_session=branch_session,
                kdtk=(r[1] or "").strip().upper(),
                nama_toko=r[2],
                tgl_go=r[3],
                spdrab=Decimal(str(r[4])) if r[4] is not None else None,
                spd=Decimal(str(r[5])) if r[5] is not None else None,
                pnl=Decimal(str(r[6])) if r[6] is not None else None,
                status=WarRoomStore.StatusChoices.NOT_SUBMITTED,
            )
            for r in store_rows
        ]
        WarRoomStore.objects.using("master_toko_db").bulk_create(stores_to_create)

    return session


def get_active_stores_for_user(user: User) -> dict:
    """Ambil sesi War Room terbaru dan toko yang berada dalam cakupan RBAC user."""
    latest = (
        WarRoomPublishSession.objects.using("master_toko_db")
        .order_by("-publish_date", "-id")
        .first()
    )
    if not latest:
        return {"session": None, "stores": []}

    scoped_rows, _ = resolve_hierarchy_rows(user)
    allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    qs = (
        WarRoomStore.objects.using("master_toko_db")
        .select_related("branch_session")
        .filter(branch_session__session=latest)
    )
    if not (user.is_superadmin or user.is_admin):
        qs = qs.filter(branch_session__cabang__in=allowed_branches)

    stores = []
    for s in qs.order_by("branch_session__cabang", "kdtk"):
        stores.append(
            {
                "id": s.id,
                "branch_session_id": s.branch_session_id,
                "cabang": s.branch_session.cabang,
                "branch_status": s.branch_session.status,
                "kdtk": s.kdtk,
                "nama_toko": s.nama_toko,
                "tgl_go": s.tgl_go.strftime("%Y-%m-%d") if s.tgl_go else None,
                "spdrab": float(s.spdrab) if s.spdrab is not None else None,
                "spd": float(s.spd) if s.spd is not None else None,
                "pnl": float(s.pnl) if s.pnl is not None else None,
                "status": s.status,
                "foto_toko_path": s.foto_toko_path,
                "foto_kompetitor_path": s.foto_kompetitor_path,
                "evaluasi": s.evaluasi,
                "nama_kompetitor": s.nama_kompetitor,
                "jarak_kompetitor_m": s.jarak_kompetitor_m,
                "est_spd_kompetitor": float(s.est_spd_kompetitor)
                if s.est_spd_kompetitor is not None
                else None,
            }
        )

    return {
        "session": {
            "id": latest.id,
            "publish_date": latest.publish_date.strftime("%Y-%m-%d"),
            "region": latest.region,
            "periode_spd_monthly": latest.periode_spd_monthly.strftime("%Y-%m-%d"),
            "periode_pnl": latest.periode_pnl.strftime("%Y-%m-%d"),
        },
        "stores": stores,
    }


def submit_war_room_store(
    *,
    store: WarRoomStore,
    user: User,
    evaluasi: str,
    nama_kompetitor: str = "",
    jarak_kompetitor_m: int | None = None,
    est_spd_kompetitor=None,
    foto_toko_file=None,
    foto_kompetitor_file=None,
) -> WarRoomStore:
    """Simpan input cabang + kompresi & upload foto ke bucket war-room-photos."""
    session = store.branch_session.session
    photos_bucket = getattr(settings, "SUPABASE_WAR_ROOM_PHOTOS_BUCKET", "war-room-photos")
    prefix = f"{session.publish_date:%Y-%m-%d}/{session.region}"

    if foto_toko_file is not None:
        jpeg_bytes = _compress_image_to_jpeg(foto_toko_file)
        path = f"{prefix}/{store.kdtk}_toko.jpg"
        upload_storage_object(path, jpeg_bytes, "image/jpeg", bucket=photos_bucket)
        store.foto_toko_path = path

    if foto_kompetitor_file is not None:
        jpeg_bytes = _compress_image_to_jpeg(foto_kompetitor_file)
        path = f"{prefix}/{store.kdtk}_kompetitor.jpg"
        upload_storage_object(path, jpeg_bytes, "image/jpeg", bucket=photos_bucket)
        store.foto_kompetitor_path = path

    store.evaluasi = (evaluasi or "").strip()
    store.nama_kompetitor = (nama_kompetitor or "").strip()
    store.jarak_kompetitor_m = jarak_kompetitor_m
    store.est_spd_kompetitor = (
        Decimal(str(est_spd_kompetitor)) if est_spd_kompetitor not in (None, "") else None
    )
    store.status = WarRoomStore.StatusChoices.SUBMITTED
    store.submitted_by_nik = user.nik
    store.submitted_at = timezone.now()
    store.save(using="master_toko_db")
    return store
