from django.db import transaction
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import logging
import threading

from django.db import connections, transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.accounts.models import User
from apps.master_toko.services.analytics import (
    normalize_month_list,
    resolve_hierarchy_rows,
)
from apps.reports.models import NsaPublishSession, NsaUnderCategory, NsaUnderStore
from apps.reports.services.nsa_eval_period import (
    get_merged_evaluation_periods,
    resolve_eval_source_table,
)
from apps.reports.services.nsa_priority_csv import (
    build_nsa_csv_bytes,
    shift_months_ym,
    to_month_key,
)

logger = logging.getLogger(__name__)


def _parse_iso_date(val: str | date) -> date:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    return datetime.strptime(str(val).strip()[:10], "%Y-%m-%d").date()


def _compute_perf_and_bucket(spdrab: Decimal, spd: Decimal) -> tuple[Decimal, str]:
    if spdrab <= Decimal("0"):
        return Decimal("0.00"), "F"

    perf_pct = ((spd / spdrab) * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    pct_under = ((spdrab - spd) / spdrab) * Decimal("100")

    if pct_under <= Decimal("10"):
        bucket = "A"
    elif pct_under <= Decimal("20"):
        bucket = "B"
    elif pct_under <= Decimal("30"):
        bucket = "C"
    elif pct_under <= Decimal("40"):
        bucket = "D"
    elif pct_under <= Decimal("50"):
        bucket = "E"
    else:
        bucket = "F"

    return perf_pct, bucket


def _next_month_start(d: date) -> date:
    if d.month == 12:
        return date(d.year + 1, 1, 1)
    return date(d.year, d.month + 1, 1)


def get_nsa_setup_options() -> dict:
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT sp.tglbuka
            FROM store_profile sp
            JOIN store_location sl ON sp.loc_id = sl.loc_id
            WHERE sl.status = 'ACTIVE'
              AND sp.is_current = TRUE
              AND sp.store_format = 'REG'
              AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
              AND sp.tglbuka IS NOT NULL
            """
        )
        month_set = set()
        for (raw_dt,) in cursor.fetchall():
            if not raw_dt:
                continue
            dt_obj = _parse_iso_date(raw_dt)
            month_set.add(dt_obj.replace(day=1).strftime("%Y-%m-%d"))
        bulan_go_options = sorted(month_set, reverse=True)[:36]

        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_spd_monthly
            ORDER BY periode DESC
            LIMIT 36
            """
        )
        spd_monthly_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_spd_weekly
            ORDER BY periode DESC
            LIMIT 52
            """
        )
        spd_weekly_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_pnl
            ORDER BY periode DESC
            LIMIT 36
            """
        )
        pnl_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

    eval_options = get_merged_evaluation_periods()

    return {
        "bulan_go_options": bulan_go_options,
        "periode_spd_monthly_options": spd_monthly_options,
        "periode_spd_weekly_options": spd_weekly_options,
        "periode_pnl_options": pnl_options,
        "periode_evaluasi_options": eval_options,
    }


def _normalize_weekly_dates(weekly_list: list[str | date]) -> list[date]:
    return sorted({_parse_iso_date(d) for d in (weekly_list or []) if d})


def _session_weekly_list(session: NsaPublishSession) -> list[str]:
    if session.periode_spd_weekly_list:
        return [str(x)[:10] for x in session.periode_spd_weekly_list]
    if session.periode_spd_weekly:
        return [session.periode_spd_weekly.strftime("%Y-%m-%d")]
    return []


def _session_eval_str(session: NsaPublishSession) -> str:
    if session.periode_evaluasi:
        return session.periode_evaluasi.strftime("%Y-%m-%d")
    return session.periode_spd_monthly.strftime("%Y-%m-%d")


def _bg_generate_artifacts(session_id: int) -> None:
    try:
        from apps.reports.services.nsa_exports import generate_and_store_nsa_artifacts
        generate_and_store_nsa_artifacts(session_id)
    except Exception as exc:
        logger.exception("Gagal pre-generate artefak NSA session %s: %s", session_id, exc)
        NsaPublishSession.objects.using("master_toko_db").filter(pk=session_id).update(
            artifact_status="FAILED"
        )
    finally:
        connections.close_all()


def publish_nsa_session(
    *,
    published_by_nik: int,
    bulan_go_list: list[str],
    periode_spd_monthly: str | date,
    periode_spd_weekly_list: list[str | date],
    periode_pnl: str | date,
    periode_evaluasi: str | date | None = None,
) -> NsaPublishSession:
    bulan_go_norm = normalize_month_list(bulan_go_list)
    if not bulan_go_norm:
        raise ValueError("Minimal satu Bulan GO wajib dipilih.")

    weekly_dates = _normalize_weekly_dates(periode_spd_weekly_list)
    p_spd_m = _parse_iso_date(periode_spd_monthly).replace(day=1)
    p_spd_w_latest = weekly_dates[-1] if weekly_dates else None
    weekly_iso_list = [d.strftime("%Y-%m-%d") for d in weekly_dates]
    p_pnl = _parse_iso_date(periode_pnl).replace(day=1)

    if periode_evaluasi:
        p_eval = _parse_iso_date(periode_evaluasi)
    elif p_spd_w_latest:
        p_eval = p_spd_w_latest
    else:
        p_eval = p_spd_m

    eval_iso = p_eval.strftime("%Y-%m-%d")
    fallback_w_iso = p_spd_w_latest.strftime("%Y-%m-%d") if p_spd_w_latest else None
    eval_table = resolve_eval_source_table(eval_iso, fallback_weekly_iso=fallback_w_iso)
    eval_query_date = p_eval if eval_table == "fact_spd_weekly" else p_eval.replace(day=1)

    month_clauses = []
    month_params: list[date] = []
    for m_str in bulan_go_norm:
        m_start = _parse_iso_date(m_str).replace(day=1)
        m_end = _next_month_start(m_start)
        month_clauses.append("(sp.tglbuka >= %s AND sp.tglbuka < %s)")
        month_params.extend([m_start, m_end])

    month_sql = " OR ".join(month_clauses)

    query = f"""
    SELECT
        TRIM(sl.branch_id) AS cabang,
        TRIM(sp.kdtk) AS kdtk,
        COALESCE(NULLIF(TRIM(sp.store_name), ''), TRIM(sp.kdtk)) AS nama_toko,
        sp.tglbuka AS tgl_go,
        COALESCE(sp.spdrab, 0) AS spdrab,
        COALESCE(spde.spd, 0) AS spd,
        pnl.pnl AS pnl
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN {eval_table} spde
        ON TRIM(sp.kdtk) = TRIM(spde.kdtk) AND spde.periode = %s
    LEFT JOIN fact_pnl pnl
        ON TRIM(sp.kdtk) = TRIM(pnl.kdtk) AND pnl.periode = %s
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format = 'REG'
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka IS NOT NULL
      AND ({month_sql})
    ORDER BY TRIM(sl.branch_id), TRIM(sp.kdtk)
    """

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(query, [eval_query_date, p_pnl, *month_params])
        raw_rows = cursor.fetchall()

    now_ts = timezone.now()
    with transaction.atomic(using="master_toko_db"):
        existing_session = (
            NsaPublishSession.objects.using("master_toko_db")
            .filter(periode_evaluasi=p_eval)
            .order_by("-published_at", "-id")
            .first()
        )

        if existing_session:
            session = existing_session
            session.published_at = now_ts
            session.published_by_nik = published_by_nik
            session.bulan_go_list = bulan_go_norm
            session.periode_evaluasi = p_eval
            session.periode_spd_monthly = p_spd_m
            session.periode_spd_weekly = p_spd_w_latest
            session.periode_spd_weekly_list = weekly_iso_list
            session.periode_pnl = p_pnl
            session.artifact_status = "PENDING"
            session.save(
                using="master_toko_db",
                update_fields=[
                    "published_at",
                    "published_by_nik",
                    "bulan_go_list",
                    "periode_evaluasi",
                    "periode_spd_monthly",
                    "periode_spd_weekly",
                    "periode_spd_weekly_list",
                    "periode_pnl",
                    "artifact_status",
                ],
            )
            NsaPublishSession.objects.using("master_toko_db").filter(
                periode_evaluasi=p_eval
            ).exclude(pk=session.id).delete()
        else:
            session = NsaPublishSession.objects.using("master_toko_db").create(
                published_by_nik=published_by_nik,
                bulan_go_list=bulan_go_norm,
                periode_evaluasi=p_eval,
                periode_spd_monthly=p_spd_m,
                periode_spd_weekly=p_spd_w_latest,
                periode_spd_weekly_list=weekly_iso_list,
                periode_pnl=p_pnl,
                artifact_status="PENDING",
            )

        existing_store_map = {
            st.kdtk.strip().upper(): st
            for st in NsaUnderStore.objects.using("master_toko_db").filter(session=session)
        }

        to_create: list[NsaUnderStore] = []
        to_update: list[NsaUnderStore] = []
        active_under_kdtks: set[str] = set()

        for cabang, kdtk, nama_toko, tgl_go, raw_spdrab, raw_spd, raw_pnl in raw_rows:
            spdrab_dec = Decimal(str(raw_spdrab or 0)).quantize(Decimal("0.01"))
            spd_dec = Decimal(str(raw_spd or 0)).quantize(Decimal("0.01"))

            if spd_dec >= spdrab_dec and spdrab_dec > Decimal("0"):
                continue

            norm_kdtk = (kdtk or "").strip().upper()
            norm_cab = (cabang or "").strip().upper()
            norm_nama = (nama_toko or "").strip()
            perf_pct, bucket = _compute_perf_and_bucket(spdrab_dec, spd_dec)
            pnl_dec = (
                Decimal(str(raw_pnl)).quantize(Decimal("0.01"))
                if raw_pnl is not None
                else None
            )

            active_under_kdtks.add(norm_kdtk)
            prev = existing_store_map.get(norm_kdtk)
            if prev:
                prev.cabang = norm_cab
                prev.nama_toko = norm_nama
                prev.tgl_go = tgl_go
                prev.spdrab = spdrab_dec
                prev.spd = spd_dec
                prev.perf_pct = perf_pct
                prev.range_bucket = bucket
                prev.cat = "UNDER"
                prev.pnl = pnl_dec
                to_update.append(prev)
            else:
                to_create.append(
                    NsaUnderStore(
                        session=session,
                        cabang=norm_cab,
                        kdtk=norm_kdtk,
                        nama_toko=norm_nama,
                        tgl_go=tgl_go,
                        spdrab=spdrab_dec,
                        spd=spd_dec,
                        perf_pct=perf_pct,
                        range_bucket=bucket,
                        cat="UNDER",
                        pnl=pnl_dec,
                    )
                )

        if to_create:
            NsaUnderStore.objects.using("master_toko_db").bulk_create(
                to_create, batch_size=500
            )
        if to_update:
            NsaUnderStore.objects.using("master_toko_db").bulk_update(
                to_update,
                ["cabang", "nama_toko", "tgl_go", "spdrab", "spd", "perf_pct", "range_bucket", "cat", "pnl"],
                batch_size=500,
            )
        if existing_store_map:
            obsolete_kdtks = set(existing_store_map.keys()) - active_under_kdtks
            if obsolete_kdtks:
                NsaUnderStore.objects.using("master_toko_db").filter(
                    session=session, kdtk__in=list(obsolete_kdtks)
                ).delete()

    # Pre-generate PDF & Master XLSX di background thread agar HTTP Publish langsung merespons cepat
    threading.Thread(
        target=_bg_generate_artifacts,
        args=(session.id,),
        daemon=True,
    ).start()

    return session


def _is_monthly_cutoff_session(session: NsaPublishSession) -> bool:
    """True jika sesi menggunakan evaluasi cut-off bulanan."""
    if not session.periode_evaluasi:
        return True
    return session.periode_evaluasi == session.periode_spd_monthly


def set_active_nsa_session(session_id: int | None) -> dict:
    """
    Set 1 sesi cut-off bulanan sebagai active publish session untuk cabang.
    Jika session_id=None, seluruh sesi dinonaktifkan (tutup input cabang).
    """
    with transaction.atomic(using="master_toko_db"):
        qs = NsaPublishSession.objects.using("master_toko_db")
        if session_id is None:
            qs.filter(is_active=True).update(is_active=False)
            return {"active_session_id": None, "detail": "Seluruh sesi dinonaktifkan. Input cabang ditutup."}

        target = qs.filter(pk=session_id).first()
        if not target:
            raise ValueError(f"Sesi #{session_id} tidak ditemukan.")
        if not _is_monthly_cutoff_session(target):
            raise ValueError("Hanya sesi dengan evaluasi cut-off bulanan yang dapat diaktifkan untuk input cabang.")

        qs.filter(is_active=True).exclude(pk=target.id).update(is_active=False)
        if not target.is_active:
            target.is_active = True
            target.save(update_fields=["is_active"])

        return {
            "active_session_id": target.id,
            "periode_evaluasi": _session_eval_str(target),
            "detail": f"Sesi #{target.id} berhasil diaktifkan untuk input cabang.",
        }


def list_nsa_sessions_with_progress(user: User | None = None) -> list[dict]:
    allowed_branches = None
    if user is not None:
        scoped_rows, _ = resolve_hierarchy_rows(user)
        allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    store_filter = Q()
    if allowed_branches is not None:
        if not allowed_branches:
            return []
        store_filter = Q(under_stores__cabang__in=allowed_branches)

    sessions = (
        NsaPublishSession.objects.using("master_toko_db")
        .annotate(
            total_under=Count("under_stores", filter=store_filter),
            filled_count=Count(
                "under_stores",
                filter=store_filter
                & Q(under_stores__category__isnull=False)
                & ~Q(under_stores__penjelasan_action_plan=""),
            ),
        )
        .order_by("-published_at", "-id")
    )

    niks = {s.published_by_nik for s in sessions if s.published_by_nik}
    user_map = {
        u["nik"]: (u["full_name"] or u["username"])
        for u in User.objects.filter(nik__in=niks).values("nik", "username", "full_name")
    }

    results = []
    for s in sessions:
        total = s.total_under or 0
        filled = s.filled_count or 0
        pct = round((filled * 100.0 / total), 1) if total > 0 else 100.0
        results.append(
            {
                "id": s.id,
                "published_at": s.published_at.isoformat(),
                "published_by_nik": s.published_by_nik,
                "published_by_name": user_map.get(s.published_by_nik, str(s.published_by_nik)),
                "bulan_go_list": s.bulan_go_list,
                "periode_evaluasi": _session_eval_str(s),
                "periode_spd_monthly": s.periode_spd_monthly.strftime("%Y-%m-%d"),
                "periode_spd_weekly": s.periode_spd_weekly.strftime("%Y-%m-%d") if s.periode_spd_weekly else None,
                "periode_spd_weekly_list": _session_weekly_list(s),
                "periode_pnl": s.periode_pnl.strftime("%Y-%m-%d"),
                "artifact_status": s.artifact_status,
                "is_active": bool(s.is_active),
                "is_monthly_cutoff": _is_monthly_cutoff_session(s),
                "total_under": total,
                "filled_count": filled,
                "progress_pct": pct,
            }
        )
    return results


def get_nsa_category_recap(session_id: int | None = None) -> dict:
    qs_session = NsaPublishSession.objects.using("master_toko_db")
    session = (
        qs_session.filter(pk=session_id).first()
        if session_id
        else qs_session.order_by("-published_at", "-id").first()
    )
    if not session:
        return {
            "session": None,
            "total_stores": 0,
            "filled_stores": 0,
            "unfilled_stores": 0,
            "recap": [],
        }

    stores = list(
        NsaUnderStore.objects.using("master_toko_db")
        .filter(session=session)
        .select_related("category")
    )
    total_stores = len(stores)

    categories = list(
        NsaUnderCategory.objects.using("master_toko_db").order_by("sort_order", "name")
    )
    counts_by_cat_id: dict[int | None, int] = {c.id: 0 for c in categories}
    unfilled_count = 0

    for st in stores:
        if st.category_id is None:
            unfilled_count += 1
        else:
            counts_by_cat_id[st.category_id] = counts_by_cat_id.get(st.category_id, 0) + 1

    recap_rows = []
    for c in categories:
        cnt = counts_by_cat_id.get(c.id, 0)
        if not c.is_active and cnt == 0:
            continue
        pct = round((cnt * 100.0 / total_stores), 1) if total_stores > 0 else 0.0
        recap_rows.append(
            {
                "category_id": c.id,
                "category_name": c.name,
                "is_active": c.is_active,
                "store_count": cnt,
                "percentage": pct,
            }
        )

    unfilled_pct = round((unfilled_count * 100.0 / total_stores), 1) if total_stores > 0 else 0.0
    recap_rows.append(
        {
            "category_id": None,
            "category_name": "Belum Diisi",
            "is_active": True,
            "store_count": unfilled_count,
            "percentage": unfilled_pct,
        }
    )

    return {
        "session": {
            "id": session.id,
            "published_at": session.published_at.isoformat(),
            "bulan_go_list": session.bulan_go_list,
            "periode_evaluasi": _session_eval_str(session),
            "periode_spd_monthly": session.periode_spd_monthly.strftime("%Y-%m-%d"),
            "periode_spd_weekly": session.periode_spd_weekly.strftime("%Y-%m-%d") if session.periode_spd_weekly else None,
            "periode_spd_weekly_list": _session_weekly_list(session),
            "periode_pnl": session.periode_pnl.strftime("%Y-%m-%d"),
        },
        "total_stores": total_stores,
        "filled_stores": total_stores - unfilled_count,
        "unfilled_stores": unfilled_count,
        "recap": recap_rows,
    }


def export_nsa_session_csv(session_id: int) -> tuple[str, bytes]:
    session = NsaPublishSession.objects.using("master_toko_db").get(pk=session_id)
    stores = list(
        NsaUnderStore.objects.using("master_toko_db")
        .filter(session=session)
        .select_related("category")
        .order_by("cabang", "kdtk")
    )

    eval_iso = _session_eval_str(session)
    ym_curr = to_month_key(eval_iso)
    ym_m2 = shift_months_ym(ym_curr, -1)
    ym_m3 = shift_months_ym(ym_curr, -2)
    target_ym_list = [ym_m3, ym_m2, ym_curr]
    target_dates = [datetime.strptime(f"{ym}-01", "%Y-%m-%d").date() for ym in target_ym_list]

    kdtk_list = [st.kdtk for st in stores]
    spd_hist: dict[tuple[str, str], float] = {}
    pnl_hist: dict[tuple[str, str], float] = {}

    if kdtk_list:
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                SELECT TRIM(kdtk), TO_CHAR(periode, 'YYYY-MM'), COALESCE(spd, 0)::float8
                FROM fact_spd_monthly
                WHERE TRIM(kdtk) = ANY(%s)
                  AND DATE_TRUNC('month', periode)::date = ANY(%s)
                """,
                [kdtk_list, target_dates],
            )
            for k, ym, val in cursor.fetchall():
                spd_hist[(k.strip().upper(), ym)] = float(val or 0.0)

            cursor.execute(
                """
                SELECT TRIM(kdtk), TO_CHAR(periode, 'YYYY-MM'), pnl::float8
                FROM fact_pnl
                WHERE TRIM(kdtk) = ANY(%s)
                  AND DATE_TRUNC('month', periode)::date = ANY(%s)
                """,
                [kdtk_list, target_dates],
            )
            for k, ym, val in cursor.fetchall():
                if val is not None:
                    pnl_hist[(k.strip().upper(), ym)] = float(val)

    csv_rows = []
    for st in stores:
        spdrab_val = float(st.spdrab or 0)
        spdrab_dec = Decimal(str(spdrab_val))
        periods_payload: dict[str, dict] = {}

        for ym in target_ym_list:
            if ym == ym_curr:
                spd_v = float(st.spd)
                pct_v = float(st.perf_pct)
                rng_v = st.range_bucket
                cat_v = st.cat or ("OVER" if spd_v >= spdrab_val else "UNDER")
                pnl_v = float(st.pnl) if st.pnl is not None else pnl_hist.get((st.kdtk, ym))
            else:
                spd_v = spd_hist.get((st.kdtk, ym), 0.0)
                pct_dec, rng_v = _compute_perf_and_bucket(
                    spdrab_dec, Decimal(str(spd_v))
                )
                pct_v = float(pct_dec)
                cat_v = "OVER" if spd_v >= spdrab_val and spdrab_val > 0 else "UNDER"
                pnl_v = pnl_hist.get((st.kdtk, ym))

            periods_payload[ym] = {
                "spd": spd_v,
                "pct_perf": pct_v,
                "range": rng_v,
                "cat": cat_v,
                "pnl": pnl_v,
            }

        csv_rows.append(
            {
                "cabang": st.cabang,
                "kdtk": st.kdtk,
                "nama_toko": st.nama_toko,
                "tgl_go": st.tgl_go.strftime("%Y-%m-%d") if st.tgl_go else "",
                "spdrab": spdrab_val,
                "periods": periods_payload,
                "kategori_under": st.category.name if st.category else "",
                "action_plan": st.penjelasan_action_plan or "",
                "updated_at": st.updated_at.strftime("%Y-%m-%d %H:%M:%S") if st.updated_at else "",
            }
        )

    csv_bytes = build_nsa_csv_bytes(current_ym=ym_curr, rows=csv_rows)
    filename = f"NSA_Under_Performance_Session_{session.id}_{eval_iso}.csv"
    return filename, csv_bytes


def get_latest_under_stores_for_user(user: User, session_id: int | None = None) -> dict:
    base_qs = NsaPublishSession.objects.using("master_toko_db").filter(is_active=True)

    all_sessions = list(
        base_qs.order_by("-is_active", "-periode_evaluasi", "-published_at", "-id")
    )
    available_sessions = [
        {
            "id": s.id,
            "periode_evaluasi": _session_eval_str(s),
            "published_at": s.published_at.isoformat(),
            "bulan_go_list": s.bulan_go_list,
            "is_active": bool(s.is_active),
            "is_monthly_cutoff": _is_monthly_cutoff_session(s),
        }
        for s in all_sessions
    ]

    if not all_sessions:
        return {
            "session": None,
            "available_sessions": [],
            "categories": [],
            "stores": [],
            "summary": {"total": 0, "filled": 0, "progress_pct": 0.0},
        }

    session = next((s for s in all_sessions if s.id == session_id), None) if session_id else all_sessions[0]
    if not session:
        session = all_sessions[0]

    scoped_rows, _ = resolve_hierarchy_rows(user)
    allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    categories = list(
        NsaUnderCategory.objects.using("master_toko_db")
        .filter(is_active=True)
        .order_by("sort_order", "name")
        .values("id", "name", "sort_order")
    )

    pub_date_str = session.published_at.strftime("%Y-%m-%d")
    eval_date_str = _session_eval_str(session)

    if not allowed_branches:
        stores = []
    else:
        qs = (
            NsaUnderStore.objects.using("master_toko_db")
            .filter(session=session, cabang__in=allowed_branches)
            .select_related("category")
            .order_by("cabang", "kdtk")
        )
        eval_dt = _parse_iso_date(eval_date_str)
        stores = [
            {
                "id": st.id,
                "tgl_publish": pub_date_str,
                "periode_evaluasi": eval_date_str,
                "cabang": st.cabang,
                "kdtk": st.kdtk,
                "nama_toko": st.nama_toko,
                "tgl_go": st.tgl_go.strftime("%Y-%m-%d") if st.tgl_go else None,
                "usia_toko": (
                    max(0, (eval_dt.year - st.tgl_go.year) * 12 + (eval_dt.month - st.tgl_go.month))
                    if st.tgl_go
                    else None
                ),
                "spdrab": float(st.spdrab),
                "spd": float(st.spd),
                "perf_pct": float(st.perf_pct),
                "range_bucket": st.range_bucket,
                "cat": st.cat,
                "pnl": float(st.pnl) if st.pnl is not None else None,
                "category_id": st.category_id,
                "category_name": st.category.name if st.category else None,
                "penjelasan_action_plan": st.penjelasan_action_plan or "",
                "updated_by_nik": st.updated_by_nik,
                "updated_at": st.updated_at.isoformat() if st.updated_at else None,
            }
            for st in qs
        ]

    total = len(stores)
    filled = sum(
        1
        for s in stores
        if s["category_id"] is not None and s["penjelasan_action_plan"].strip() != ""
    )
    progress_pct = round((filled * 100.0 / total), 1) if total > 0 else 100.0

    return {
        "session": {
            "id": session.id,
            "published_at": session.published_at.isoformat(),
            "bulan_go_list": session.bulan_go_list,
            "periode_evaluasi": eval_date_str,
            "periode_spd_monthly": session.periode_spd_monthly.strftime("%Y-%m-%d"),
            "periode_spd_weekly": session.periode_spd_weekly.strftime("%Y-%m-%d") if session.periode_spd_weekly else None,
            "periode_spd_weekly_list": _session_weekly_list(session),
            "periode_pnl": session.periode_pnl.strftime("%Y-%m-%d"),
        },
        "available_sessions": available_sessions,
        "categories": categories,
        "stores": stores,
        "summary": {
            "total": total,
            "filled": filled,
            "progress_pct": progress_pct,
        },
    }


def bulk_update_under_stores(user: User, updates: list[dict], session_id: int | None = None) -> int:
    if not updates:
        return 0

    qs_sess = NsaPublishSession.objects.using("master_toko_db").filter(is_active=True)

    target_session = (
        qs_sess.filter(pk=session_id).first()
        if session_id
        else qs_sess.order_by("-is_active", "-periode_evaluasi", "-published_at", "-id").first()
    )
    if not target_session:
        raise ValueError("Belum ada sesi publish New Store Achievement yang aktif.")

    scoped_rows, _ = resolve_hierarchy_rows(user)
    allowed_branches = {r["CABANG"] for r in scoped_rows if r["CABANG"]}
    if not allowed_branches:
        raise PermissionError("Anda tidak memiliki akses cabang untuk memperbarui data ini.")

    valid_category_ids = set(
        NsaUnderCategory.objects.using("master_toko_db").values_list("id", flat=True)
    )

    store_ids = [item["id"] for item in updates]
    store_map = {
        st.id: st
        for st in NsaUnderStore.objects.using("master_toko_db").filter(
            id__in=store_ids,
            session=target_session,
        )
    }

    now = timezone.now()
    to_update = []

    for item in updates:
        st = store_map.get(item["id"])
        if not st:
            raise ValueError(f"Record toko ID {item['id']} tidak ditemukan pada sesi evaluasi terpilih.")
        if st.cabang not in allowed_branches:
            raise PermissionError(
                f"Toko {st.kdtk} (Cabang {st.cabang}) berada di luar cakupan RBAC Anda."
            )

        cat_id = item.get("category_id")
        if cat_id is not None and cat_id not in valid_category_ids:
            raise ValueError(f"Kategori Under ID {cat_id} tidak valid.")

        st.category_id = cat_id
        st.penjelasan_action_plan = (item.get("penjelasan_action_plan") or "").strip()
        st.updated_by_nik = user.nik
        st.updated_at = now
        to_update.append(st)

    if to_update:
        NsaUnderStore.objects.using("master_toko_db").bulk_update(
            to_update,
            ["category_id", "penjelasan_action_plan", "updated_by_nik", "updated_at"],
            batch_size=200,
        )

    return len(to_update)


def delete_nsa_session(*, session_id: int) -> dict:
    with transaction.atomic(using="master_toko_db"):
        session = (
            NsaPublishSession.objects.using("master_toko_db")
            .filter(pk=session_id)
            .first()
        )
        if not session:
            raise ValueError(f"Sesi publish #{session_id} tidak ditemukan.")

        storage_paths = [session.pdf_storage_path, session.xlsx_storage_path]
        deleted_stores_count, _ = (
            NsaUnderStore.objects.using("master_toko_db")
            .filter(session_id=session.id)
            .delete()
        )
        session.delete()

    from apps.reports.services.supabase_storage import delete_nsa_artifacts
    delete_nsa_artifacts(storage_paths)

    return {
        "deleted_session_id": session_id,
        "deleted_stores_count": deleted_stores_count,
    }


def export_nsa_under_store_xlsx(session_id: int) -> tuple[str, bytes]:
    """
    Generate Report Under-store (XLSX) dengan histori 3 bulan terakhir
    (SPD, DEV, %Perf, Range, Cat per bulan) + kolom PRIORITY dari aturan baru.
    """
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from apps.reports.services.nsa_priority_csv import (
        compute_priority_from_history,
        shift_months_ym,
        to_month_key,
    )

    session = NsaPublishSession.objects.using("master_toko_db").filter(pk=session_id).first()
    if not session:
        raise ValueError(f"Sesi #{session_id} tidak ditemukan.")

    curr_ym = to_month_key(session.periode_spd_monthly)
    ym_prev2 = shift_months_ym(curr_ym, -1)
    ym_prev3 = shift_months_ym(curr_ym, -2)
    periods = [ym_prev3, ym_prev2, curr_ym]
    period_dates = [datetime.strptime(f"{p}-01", "%Y-%m-%d").date() for p in periods]

    stores = list(
        NsaUnderStore.objects.using("master_toko_db")
        .filter(session=session)
        .select_related("category")
        .order_by("cabang", "kdtk")
    )

    kdtk_list = [st.kdtk.strip().upper() for st in stores if st.kdtk]
    spd_hist_map: dict[tuple[str, str], Decimal] = {}
    if kdtk_list:
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                SELECT TRIM(kdtk), TO_CHAR(periode, 'YYYY-MM'), spd
                FROM fact_spd_monthly
                WHERE UPPER(TRIM(kdtk)) = ANY(%s)
                  AND DATE_TRUNC('month', periode)::date = ANY(%s::date[])
                """,
                [kdtk_list, period_dates],
            )
            for kdtk_val, ym_val, spd_val in cursor.fetchall():
                if kdtk_val and ym_val and spd_val is not None:
                    spd_hist_map[(kdtk_val.upper(), ym_val)] = Decimal(str(spd_val))

    wb = Workbook()
    ws = wb.active
    ws.title = "Report Under-Store"

    headers = ["Cabang", "KDTK", "Nama Toko", "Tgl GO", "SPDRAB"]
    for p in periods:
        headers.extend([f"SPD {p}", f"DEV {p}", f"%Perf {p}", f"Range {p}", f"Cat {p}"])
    headers.extend(["PRIORITY", "Kategori Under", "Penjelasan dan Action Plan", "Updated At"])

    fill_hdr = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    font_hdr = Font(color="FFFFFF", bold=True)
    align_c = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill = fill_hdr
        cell.font = font_hdr
        cell.alignment = align_c

    for r_idx, st in enumerate(stores, start=2):
        spdrab_dec = Decimal(str(st.spdrab or 0))
        go_ym = to_month_key(st.tgl_go) if st.tgl_go else ""
        period_cells = []
        prio_hist = []

        for p in periods:
            # Abaikan bulan sebelum toko buka (GO)
            if go_ym and p < go_ym:
                period_cells.extend(["-", "-", "-", "-", "-"])
                continue

            raw_spd = spd_hist_map.get((st.kdtk.strip().upper(), p))
            if raw_spd is None and p == curr_ym:
                raw_spd = Decimal(str(st.spd or 0))

            if raw_spd is None:
                period_cells.extend(["-", "-", "-", "-", "-"])
                continue

            dev_dec = raw_spd - spdrab_dec
            if raw_spd > spdrab_dec:
                cat_v = "OVER"
                perf_pct = (
                    ((raw_spd / spdrab_dec) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    if spdrab_dec > 0
                    else Decimal("0.00")
                )
                rng_v = "-"
            else:
                cat_v = "UNDER"
                perf_pct, rng_v = _compute_perf_and_bucket(spdrab_dec, raw_spd)

            prio_hist.append({"cat": cat_v, "range": rng_v})
            period_cells.extend([
                round(float(raw_spd), 2),
                round(float(dev_dec), 2),
                round(float(perf_pct), 2),
                rng_v,
                cat_v,
            ])

        priority = compute_priority_from_history(prio_hist)
        row_vals = [
            st.cabang,
            st.kdtk,
            st.nama_toko,
            st.tgl_go.strftime("%Y-%m-%d") if st.tgl_go else "",
            round(float(spdrab_dec), 2),
            *period_cells,
            priority,
            st.category.name if st.category else "",
            st.penjelasan_action_plan or "",
            st.updated_at.strftime("%Y-%m-%d %H:%M") if st.updated_at else "",
        ]
        for c_idx, val in enumerate(row_vals, start=1):
            ws.cell(row=r_idx, column=c_idx, value=val)

    for col_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, len(stores) + 2)),
            default=10,
        )
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 11), 36)

    ws.freeze_panes = "D2"
    buf = io.BytesIO()
    wb.save(buf)
    filename = f"Report_Under_Store_Session_{session.id}_{session.published_at:%Y%m%d}.xlsx"
    return filename, buf.getvalue()
