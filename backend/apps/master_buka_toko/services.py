from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Q

from apps.accounts.models import User
from apps.master_buka_toko.models import Ebt, GrandMap, MasterBudget

MONTH_NAME_TO_NUM: dict[str, int] = {
    "JANUARI": 1,
    "FEBRUARI": 2,
    "MARET": 3,
    "APRIL": 4,
    "MEI": 5,
    "JUNI": 6,
    "JULI": 7,
    "AGUSTUS": 8,
    "SEPTEMBER": 9,
    "OKTOBER": 10,
    "NOVEMBER": 11,
    "DESEMBER": 12,
}

MONTH_NUM_TO_SHORT: dict[int, str] = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agt",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}

MONTH_NUM_TO_FULL: dict[int, str] = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}

PIPELINE_STAGES: list[tuple[int, str]] = [
    (13, "GO"),
    (14, "SERAH TERIMA PROJECT"),
    (15, "RENOVASI"),
    (16, "NOTARIS"),
    (17, "RENCANA NOTARIS"),
    (18, "IZIN"),
    (19, "PROPOSAL ACC"),
    (20, "PROP HO - DIREKSI"),
    (21, "PROP HO - AUDIT"),
    (22, "PROP HO - LOC"),
    (23, "PANEL FINAL OK"),
    (24, "PANEL FINAL NOTE"),
    (25, "SIAP PANEL FINAL"),
    (26, "PANEL BISNIS OK"),
    (27, "PANEL BISNIS NOTE"),
    (28, "SIAP PANEL BISNIS"),
    (29, "RAB"),
    (30, "LAYOUT HO"),
    (31, "LAYOUT CABANG"),
    (32, "UKUR"),
    (33, "OTS LOCAM OK"),
    (34, "BELUM OTS LOCAM"),
    (35, "SPTILOK"),
    (36, "SATILOK"),
    (37, "ULOK OTS LOCMAN"),
    (38, "ULOK FINDER"),
]

VALID_STAGE_SET = {label for _, label in PIPELINE_STAGES}


def _norm_code(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip().upper()
    if s in {"", "-", "NAN", "NONE", "NULL", "N/A", "#N/A"}:
        return ""
    return s


def _parse_est_go_period(bulan_go: Any, tahun: Any) -> date | None:
    if not bulan_go or tahun is None:
        return None
    try:
        yr = int(tahun)
    except (TypeError, ValueError):
        return None
    if yr < 2020 or yr > 2100:
        return None
    m_num = MONTH_NAME_TO_NUM.get(str(bulan_go).strip().upper())
    if not m_num:
        return None
    return date(yr, m_num, 1)


def _parse_periode_param(raw: str) -> date | None:
    s = (raw or "").strip()
    if not s:
        return None
    parts = s.split("-")
    try:
        if len(parts) >= 2:
            yr = int(parts[0])
            mo = int(parts[1])
            if 2020 <= yr <= 2100 and 1 <= mo <= 12:
                return date(yr, mo, 1)
    except ValueError:
        return None
    return None


def _format_periode_label(d: date) -> str:
    return f"{MONTH_NUM_TO_SHORT[d.month]} {d.year}"


def resolve_user_hierarchy_scope(user: User) -> dict[str, Any]:
    """
    Mengevaluasi hierarki SM -> RLM -> LOCAM -> CABANG dari SQLite (accounts.User),
    lalu melengkapi mapping cabang -> (sm, rlm, locam) dengan fallback dari master_budget & ebt
    agar tidak ada cabang operasional yang terlewat.
    """
    role = (user.role or User.RoleChoices.CABANG).upper()
    if user.is_superuser:
        role = User.RoleChoices.SUPERADMIN

    # 1. Bangun peta resmi dari SQLite (accounts_user)
    sqlite_users = list(
        User.objects.filter(is_active=True).select_related("manager", "manager__manager", "manager__manager__manager")
    )

    cab_to_chain: dict[str, dict[str, str]] = {}
    for u in sqlite_users:
        if u.role == User.RoleChoices.CABANG:
            cab_code = _norm_code(u.kode_cabang or u.username)
            if not cab_code:
                continue
            locam_u = u.manager if u.manager and u.manager.role == User.RoleChoices.LOCAM else None
            rlm_u = locam_u.manager if locam_u and locam_u.manager and locam_u.manager.role == User.RoleChoices.RLM else None
            sm_u = rlm_u.manager if rlm_u and rlm_u.manager and rlm_u.manager.role == User.RoleChoices.SM else None
            cab_to_chain[cab_code] = {
                "cab": cab_code,
                "locam": _norm_code(locam_u.username) if locam_u else "",
                "rlm": _norm_code(rlm_u.username) if rlm_u else "",
                "sm": _norm_code(sm_u.username) if sm_u else "",
            }

    # 2. Lengkapi fallback chain dari MasterBudget (jika ada cabang di budget yang belum di-assign di SQLite)
    for row in MasterBudget.objects.values("cab", "sm", "rlm", "locam").distinct():
        c = _norm_code(row["cab"])
        if not c:
            continue
        existing = cab_to_chain.get(c, {"cab": c, "locam": "", "rlm": "", "sm": ""})
        if not existing["locam"]:
            existing["locam"] = _norm_code(row["locam"])
        if not existing["rlm"]:
            existing["rlm"] = _norm_code(row["rlm"])
        if not existing["sm"]:
            existing["sm"] = _norm_code(row["sm"])
        cab_to_chain[c] = existing

    # 3. Tentukan himpunan cabang yang diizinkan berdasarkan role user yang login
    uname = _norm_code(user.username)
    user_cab = _norm_code(user.kode_cabang or user.username)

    if role in {User.RoleChoices.SUPERADMIN, User.RoleChoices.ADMIN}:
        allowed_cabs = set(cab_to_chain.keys())
    elif role == User.RoleChoices.HO:
        ho_branches = {
            _norm_code(b)
            for b in (getattr(user, "assigned_branches", None) or [])
            if _norm_code(b)
        }
        if ho_branches:
            allowed_cabs = {c for c in cab_to_chain.keys() if c in ho_branches}
        else:
            allowed_cabs = set(cab_to_chain.keys())
    elif role == User.RoleChoices.SM:
        allowed_cabs = {c for c, ch in cab_to_chain.items() if ch["sm"] == uname}
    elif role == User.RoleChoices.RLM:
        allowed_cabs = {c for c, ch in cab_to_chain.items() if ch["rlm"] == uname}
    elif role == User.RoleChoices.LOCAM:
        allowed_cabs = {c for c, ch in cab_to_chain.items() if ch["locam"] == uname}
    else:  # CABANG
        allowed_cabs = {user_cab} if user_cab else set()
        if user_cab and user_cab not in cab_to_chain:
            cab_to_chain[user_cab] = {"cab": user_cab, "locam": "", "rlm": "", "sm": ""}

    # 4. Aturan visibilitas grup kolom & filter sesuai role
    is_top_level = role in {
        User.RoleChoices.SUPERADMIN,
        User.RoleChoices.ADMIN,
        User.RoleChoices.HO,
        User.RoleChoices.SM,
    }
    show_cab_cols = role in {
        User.RoleChoices.SUPERADMIN,
        User.RoleChoices.ADMIN,
        User.RoleChoices.HO,
        User.RoleChoices.SM,
        User.RoleChoices.RLM,
        User.RoleChoices.LOCAM,
    }
    show_locam_cols = role in {
        User.RoleChoices.SUPERADMIN,
        User.RoleChoices.ADMIN,
        User.RoleChoices.HO,
        User.RoleChoices.SM,
        User.RoleChoices.RLM,
    }
    show_rlm_cols = is_top_level

    visible_filters = {
        "sm": role in {User.RoleChoices.SUPERADMIN, User.RoleChoices.ADMIN, User.RoleChoices.HO},
        "rlm": is_top_level,
        "locam": role in {
            User.RoleChoices.SUPERADMIN,
            User.RoleChoices.ADMIN,
            User.RoleChoices.HO,
            User.RoleChoices.SM,
            User.RoleChoices.RLM,
        },
        "cab": role != User.RoleChoices.CABANG,
    }

    return {
        "role": role,
        "username": uname,
        "user_cab": user_cab,
        "cab_to_chain": cab_to_chain,
        "allowed_cabs": allowed_cabs,
        "visible_column_groups": {
            "cab": show_cab_cols,
            "locam": show_locam_cols,
            "rlm": show_rlm_cols,
        },
        "visible_filters": visible_filters,
    }


def _to_number(val: Decimal | int | float) -> int | float:
    if isinstance(val, Decimal):
        return int(val) if val == val.to_integral_value() else float(round(val, 2))
    return val


def build_ebt_pivot_payload(user: User, query_params: dict[str, str]) -> dict[str, Any]:
    scope = resolve_user_hierarchy_scope(user)
    cab_to_chain: dict[str, dict[str, str]] = scope["cab_to_chain"]
    allowed_cabs: set[str] = scope["allowed_cabs"]

    # Kumpulkan daftar periode tersedia (dari MasterBudget dan EBT yang punya pasangan bulan_go & tahun valid)
    budget_periods = set(MasterBudget.objects.values_list("periode", flat=True).distinct())

    ebt_raw_rows = list(
        Ebt.objects.values("cab", "loc_sm", "rlm", "locam", "tahapan", "bulan_go", "tahun")
    )

    ebt_parsed_rows: list[dict[str, Any]] = []
    ebt_periods: set[date] = set()

    for r in ebt_raw_rows:
        cab = _norm_code(r["cab"])
        chain = cab_to_chain.get(cab, {})
        sm = chain.get("sm") or _norm_code(r["loc_sm"])
        rlm = chain.get("rlm") or _norm_code(r["rlm"])
        locam = chain.get("locam") or _norm_code(r["locam"])
        tahapan = _norm_code(r["tahapan"])
        est_period = _parse_est_go_period(r["bulan_go"], r["tahun"])
        if est_period:
            ebt_periods.add(est_period)

        ebt_parsed_rows.append(
            {
                "cab": cab,
                "sm": sm,
                "rlm": rlm,
                "locam": locam,
                "tahapan": tahapan,
                "est_period": est_period,
            }
        )

    all_periods = sorted(budget_periods | ebt_periods)
    if not all_periods:
        all_periods = [date(2027, m, 1) for m in range(1, 13)]

    selected_period = _parse_periode_param(query_params.get("est_go", ""))
    if selected_period is None or selected_period not in all_periods:
        selected_period = all_periods[0]

    # Cascading filter params
    sel_sm = _norm_code(query_params.get("sm", "")) if scope["visible_filters"]["sm"] else ""
    sel_rlm = _norm_code(query_params.get("rlm", "")) if scope["visible_filters"]["rlm"] else ""
    sel_locam = _norm_code(query_params.get("locam", "")) if scope["visible_filters"]["locam"] else ""
    sel_cab = _norm_code(query_params.get("cab", "")) if scope["visible_filters"]["cab"] else ""

    # Validasi pilihan filter agar tetap berada di dalam scope hierarki user
    scoped_chains = [cab_to_chain[c] for c in sorted(allowed_cabs) if c in cab_to_chain]

    avail_sms = sorted({ch["sm"] for ch in scoped_chains if ch["sm"]})
    if sel_sm and sel_sm not in avail_sms:
        sel_sm = ""

    chains_after_sm = [ch for ch in scoped_chains if not sel_sm or ch["sm"] == sel_sm]
    avail_rlms = sorted({ch["rlm"] for ch in chains_after_sm if ch["rlm"]})
    if sel_rlm and sel_rlm not in avail_rlms:
        sel_rlm = ""

    chains_after_rlm = [ch for ch in chains_after_sm if not sel_rlm or ch["rlm"] == sel_rlm]
    avail_locams = sorted({ch["locam"] for ch in chains_after_rlm if ch["locam"]})
    if sel_locam and sel_locam not in avail_locams:
        sel_locam = ""

    chains_after_locam = [ch for ch in chains_after_rlm if not sel_locam or ch["locam"] == sel_locam]
    avail_cabs = sorted({ch["cab"] for ch in chains_after_locam if ch["cab"]})
    if sel_cab and sel_cab not in avail_cabs:
        sel_cab = ""

    active_chains = [ch for ch in chains_after_locam if not sel_cab or ch["cab"] == sel_cab]
    active_cabs = {ch["cab"] for ch in active_chains}

    # Daftar kolom dinamis yang ditampilkan sesuai role & filter aktif
    cab_cols = sorted({ch["cab"] for ch in active_chains if ch["cab"]}) if scope["visible_column_groups"]["cab"] else []
    locam_cols = (
        sorted({ch["locam"] for ch in active_chains if ch["locam"]}) if scope["visible_column_groups"]["locam"] else []
    )
    rlm_cols = sorted({ch["rlm"] for ch in active_chains if ch["rlm"]}) if scope["visible_column_groups"]["rlm"] else []

    # Ambil data MasterBudget dari Jan s/d selected_period pada tahun terpilih
    ytd_start = date(selected_period.year, 1, 1)
    budget_qs = MasterBudget.objects.filter(
        cab__in=active_cabs,
        periode__gte=ytd_start,
        periode__lte=selected_period,
    ).values("cab", "periode", "sm", "rlm", "locam", "budget_net")

    # Struktur akumulator per entitas kolom: entity_key -> metric_dict
    # entity_key: ("cab", code), ("locam", code), ("rlm", code), ("total", "TOTAL")
    def _empty_bucket() -> dict[str, Any]:
        return {
            "budget_net_month": Decimal("0"),
            "budget_net_ytd": Decimal("0"),
            "aktual_gross_month": 0,
            "aktual_gross_ytd": 0,
            "stages": defaultdict(int),
        }

    buckets: dict[tuple[str, str], dict[str, Any]] = defaultdict(_empty_bucket)

    def _target_keys_for_chain(cab: str, locam: str, rlm: str) -> list[tuple[str, str]]:
        keys: list[tuple[str, str]] = [("total", "TOTAL")]
        if cab and cab in cab_cols:
            keys.append(("cab", cab))
        if locam and locam in locam_cols:
            keys.append(("locam", locam))
        if rlm and rlm in rlm_cols:
            keys.append(("rlm", rlm))
        return keys

    # 1. Agregasi MasterBudget (Monthly & YTD)
    for b in budget_qs:
        cab = _norm_code(b["cab"])
        if cab not in active_cabs:
            continue
        chain = cab_to_chain.get(cab, {})
        locam = chain.get("locam") or _norm_code(b["locam"])
        rlm = chain.get("rlm") or _norm_code(b["rlm"])
        val = Decimal(b["budget_net"] or 0)
        is_current_month = b["periode"] == selected_period

        for k in _target_keys_for_chain(cab, locam, rlm):
            buckets[k]["budget_net_ytd"] += val
            if is_current_month:
                buckets[k]["budget_net_month"] += val

    # 2. Agregasi EBT (Aktual Buka Gross Monthly & YTD + Pipeline Tahapan pada bulan filter)
    for r in ebt_parsed_rows:
        cab = r["cab"]
        if cab not in active_cabs:
            continue
        est_p: date | None = r["est_period"]
        if est_p is None:
            continue

        locam = r["locam"]
        rlm = r["rlm"]
        tahapan = r["tahapan"]

        in_ytd = ytd_start <= est_p <= selected_period
        in_month = est_p == selected_period

        if not in_ytd and not in_month:
            continue

        target_keys = _target_keys_for_chain(cab, locam, rlm)
        for k in target_keys:
            if in_ytd:
                buckets[k]["aktual_gross_ytd"] += 1
            if in_month:
                buckets[k]["aktual_gross_month"] += 1
                if tahapan in VALID_STAGE_SET:
                    buckets[k]["stages"][tahapan] += 1

    # 3. Bangun 43 baris matriks pivot sesuai spesifikasi
    col_descriptors: list[tuple[str, str]] = (
        [("cab", c) for c in cab_cols]
        + [("locam", l) for l in locam_cols]
        + [("rlm", r) for r in rlm_cols]
        + [("total", "TOTAL")]
    )

    def _compute_43_metrics_for_bucket(bkt: dict[str, Any]) -> dict[int, int | float]:
        tutup_month = Decimal("0")
        budget_net_month: Decimal = bkt["budget_net_month"]
        budget_gross_month = budget_net_month + tutup_month

        aktual_gross_month = bkt["aktual_gross_month"]
        aktual_net_month = Decimal(aktual_gross_month) - tutup_month
        aktual_vs_budget_month = aktual_net_month - budget_net_month

        tutup_ytd = Decimal("0")
        budget_net_ytd: Decimal = bkt["budget_net_ytd"]
        budget_gross_ytd = budget_net_ytd + tutup_ytd

        aktual_gross_ytd = bkt["aktual_gross_ytd"]
        aktual_net_ytd = Decimal(aktual_gross_ytd) - tutup_ytd
        aktual_vs_budget_ytd = aktual_net_ytd - budget_net_ytd

        m: dict[int, int | float] = {
            1: _to_number(budget_gross_month),
            2: _to_number(tutup_month),
            3: _to_number(budget_net_month),
            4: aktual_gross_month,
            5: _to_number(aktual_net_month),
            6: _to_number(aktual_vs_budget_month),
            7: _to_number(budget_gross_ytd),
            8: _to_number(tutup_ytd),
            9: _to_number(budget_net_ytd),
            10: aktual_gross_ytd,
            11: _to_number(aktual_net_ytd),
            12: _to_number(aktual_vs_budget_ytd),
        }

        for row_no, stage_label in PIPELINE_STAGES:
            m[row_no] = int(bkt["stages"].get(stage_label, 0))

        # #39 JUMLAH = SUM(#13 s/d #38)
        m[39] = sum(int(m[i]) for i in range(13, 39))
        # #40 SUDAH GO = #13 (GO)
        m[40] = int(m[13])
        # #41 PROP. ACC = SUM(#14 s/d #19)
        m[41] = sum(int(m[i]) for i in range(14, 20))
        # #42 PROP. KIRIM HO = SUM(#20 s/d #23)
        m[42] = sum(int(m[i]) for i in range(20, 24))
        # #43 PROP. MASIH DI CABANG = SUM(#23 s/d #38)
        m[43] = sum(int(m[i]) for i in range(23, 39))

        return m

    computed_by_col: dict[tuple[str, str], dict[int, int | float]] = {
        desc: _compute_43_metrics_for_bucket(buckets[desc]) for desc in col_descriptors
    }

    row_definitions: list[tuple[int, str, str, bool]] = [
        (1, "BUDGET GROSS", "budget", True),
        (2, "TUTUP", "budget", True),
        (3, "BUDGET NET", "budget", True),
        (4, "AKTUAL BUKA GROSS", "actual", True),
        (5, "AKTUAL BUKA NET", "actual", True),
        (6, "AKTUAL VS BUDGET", "variance", True),
        (7, "YTD BUDGET GROSS", "ytd", True),
        (8, "YTD TUTUP", "ytd", False),
        (9, "YTD BUDGET NET", "ytd", False),
        (10, "YTD AKTUAL BUKA GROSS", "ytd", False),
        (11, "YTD AKTUAL BUKA NET", "ytd", False),
        (12, "YTD AKTUAL VS BUDGET", "ytd_variance", False),
        *[(no, lbl, "stage", False) for no, lbl in PIPELINE_STAGES],
        (39, "JUMLAH", "subtotal_total", False),
        (40, "SUDAH GO", "subtotal", False),
        (41, "PROP. ACC", "subtotal", False),
        (42, "PROP. KIRIM HO", "subtotal", False),
        (43, "PROP. MASIH DI CABANG", "subtotal", False),
    ]

    rows_payload = []
    for row_no, label, row_type, is_freeze in row_definitions:
        cab_vals = {c: computed_by_col[("cab", c)][row_no] for c in cab_cols}
        locam_vals = {l: computed_by_col[("locam", l)][row_no] for l in locam_cols}
        rlm_vals = {r: computed_by_col[("rlm", r)][row_no] for r in rlm_cols}
        total_val = computed_by_col[("total", "TOTAL")][row_no]

        rows_payload.append(
            {
                "no": row_no,
                "label": label,
                "row_type": row_type,
                "freeze": is_freeze,
                "cab": cab_vals,
                "locam": locam_vals,
                "rlm": rlm_vals,
                "total": total_val,
            }
        )

    return {
        "meta": {
            "role": scope["role"],
            "selected_est_go": selected_period.strftime("%Y-%m-%d"),
            "selected_est_go_label": f"{MONTH_NUM_TO_FULL[selected_period.month]} {selected_period.year}",
            "visible_column_groups": scope["visible_column_groups"],
            "visible_filters": scope["visible_filters"],
            "locked_cab": scope["user_cab"] if scope["role"] == User.RoleChoices.CABANG else None,
        },
        "filters": {
            "selected": {
                "sm": sel_sm,
                "rlm": sel_rlm,
                "locam": sel_locam,
                "cab": sel_cab,
                "est_go": selected_period.strftime("%Y-%m-%d"),
            },
            "options": {
                "sm": avail_sms,
                "rlm": avail_rlms,
                "locam": avail_locams,
                "cab": avail_cabs,
                "est_go": [
                    {
                        "value": p.strftime("%Y-%m-%d"),
                        "label": _format_periode_label(p),
                    }
                    for p in all_periods
                ],
            },
        },
        "columns": {
            "cab": cab_cols,
            "locam": locam_cols,
            "rlm": rlm_cols,
        },
        "rows": rows_payload,
    }


def filter_grand_map_by_user_scope(user: User, query_params: dict[str, str]):
    """
    Mengembalikan queryset GrandMap yang otomatis disaring sesuai cakupan hierarki cabang user.
    """
    scope = resolve_user_hierarchy_scope(user)
    cab_to_chain: dict[str, dict[str, str]] = scope["cab_to_chain"]
    allowed_cabs: set[str] = scope["allowed_cabs"]

    sel_sm = _norm_code(query_params.get("sm", "")) if scope["visible_filters"]["sm"] else ""
    sel_rlm = _norm_code(query_params.get("rlm", "")) if scope["visible_filters"]["rlm"] else ""
    sel_locam = _norm_code(query_params.get("locam", "")) if scope["visible_filters"]["locam"] else ""
    sel_cab = _norm_code(query_params.get("cab", "")) if scope["visible_filters"]["cab"] else ""

    scoped_chains = [cab_to_chain[c] for c in sorted(allowed_cabs) if c in cab_to_chain]

    avail_sms = sorted({ch["sm"] for ch in scoped_chains if ch["sm"]})
    if sel_sm and sel_sm not in avail_sms:
        sel_sm = ""

    chains_after_sm = [ch for ch in scoped_chains if not sel_sm or ch["sm"] == sel_sm]
    avail_rlms = sorted({ch["rlm"] for ch in chains_after_sm if ch["rlm"]})
    if sel_rlm and sel_rlm not in avail_rlms:
        sel_rlm = ""

    chains_after_rlm = [ch for ch in chains_after_sm if not sel_rlm or ch["rlm"] == sel_rlm]
    avail_locams = sorted({ch["locam"] for ch in chains_after_rlm if ch["locam"]})
    if sel_locam and sel_locam not in avail_locams:
        sel_locam = ""

    chains_after_locam = [ch for ch in chains_after_rlm if not sel_locam or ch["locam"] == sel_locam]
    avail_cabs = sorted({ch["cab"] for ch in chains_after_locam if ch["cab"]})
    if sel_cab and sel_cab not in avail_cabs:
        sel_cab = ""

    active_cabs = sorted({ch["cab"] for ch in chains_after_locam if not sel_cab or ch["cab"] == sel_cab})

    if not active_cabs:
        qs = GrandMap.objects.none()
    else:
        qs = GrandMap.objects.filter(cab__in=active_cabs).order_by("kode_gm")

    q = (query_params.get("q") or "").strip()
    on_off_gm = (query_params.get("on_off_gm") or "").strip()
    perijinan = (query_params.get("perijinan") or "").strip()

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
    if on_off_gm:
        qs = qs.filter(on_off_gm=on_off_gm)
    if perijinan:
        qs = qs.filter(perijinan=perijinan)

    base_scope_qs = GrandMap.objects.filter(cab__in=sorted(allowed_cabs)) if allowed_cabs else GrandMap.objects.none()
    on_off_vals = list(
        base_scope_qs.exclude(on_off_gm__isnull=True)
        .exclude(on_off_gm="")
        .values_list("on_off_gm", flat=True)
        .distinct()
        .order_by("on_off_gm")
    )
    perijinan_vals = list(
        base_scope_qs.exclude(perijinan__isnull=True)
        .exclude(perijinan="")
        .values_list("perijinan", flat=True)
        .distinct()
        .order_by("perijinan")
    )

    return qs, {
        "meta": {
            "role": scope["role"],
            "visible_filters": scope["visible_filters"],
            "locked_cab": scope["user_cab"] if scope["role"] == User.RoleChoices.CABANG else None,
        },
        "selected": {
            "sm": sel_sm,
            "rlm": sel_rlm,
            "locam": sel_locam,
            "cab": sel_cab,
            "on_off_gm": on_off_gm,
            "perijinan": perijinan,
        },
        "options": {
            "sm": avail_sms,
            "rlm": avail_rlms,
            "locam": avail_locams,
            "cab": avail_cabs,
            "on_off_gm": on_off_vals,
            "perijinan": perijinan_vals,
        },
    }


def build_ebt_monthly_pivot_payload(user: User, query_params: dict[str, str]) -> dict[str, Any]:
    """
    Pivot EBT Bulanan (12 bulan Jan-Des pada tahun terpilih + kolom TOTAL).
    - Baris #1-#6: Budget & Aktual bulan kolom terkait.
    - Baris #7-#12: Akumulasi YTD dari Januari s/d bulan kolom terkait (TOTAL = akumulasi setahun).
    - Baris #13-#43: Pipeline tahapan & rekap pada bulan kolom terkait (TOTAL = setahun).
    - Default view: SM/RLM/LOCAM/HO/ADMIN agregat seluruh cabang dalam scope; CABANG terkunci ke cabangnya sendiri.
    """
    scope = resolve_user_hierarchy_scope(user)
    cab_to_chain: dict[str, dict[str, str]] = scope["cab_to_chain"]
    allowed_cabs: set[str] = scope["allowed_cabs"]

    # Kumpulkan daftar tahun tersedia dari MasterBudget & EBT
    budget_years = {
        p.year for p in MasterBudget.objects.values_list("periode", flat=True).distinct() if p is not None
    }

    ebt_raw_rows = list(
        Ebt.objects.values("cab", "loc_sm", "rlm", "locam", "tahapan", "bulan_go", "tahun")
    )

    ebt_parsed_rows: list[dict[str, Any]] = []
    ebt_years: set[int] = set()

    for r in ebt_raw_rows:
        cab = _norm_code(r["cab"])
        chain = cab_to_chain.get(cab, {})
        sm = chain.get("sm") or _norm_code(r["loc_sm"])
        rlm = chain.get("rlm") or _norm_code(r["rlm"])
        locam = chain.get("locam") or _norm_code(r["locam"])
        tahapan = _norm_code(r["tahapan"])
        est_period = _parse_est_go_period(r["bulan_go"], r["tahun"])
        if est_period:
            ebt_years.add(est_period.year)

        ebt_parsed_rows.append(
            {
                "cab": cab,
                "sm": sm,
                "rlm": rlm,
                "locam": locam,
                "tahapan": tahapan,
                "est_period": est_period,
            }
        )

    all_years = sorted(budget_years | ebt_years)
    if not all_years:
        all_years = [2027]

    raw_year = (query_params.get("tahun") or "").strip()
    try:
        selected_year = int(raw_year) if raw_year else all_years[-1]
    except ValueError:
        selected_year = all_years[-1]
    if selected_year not in all_years:
        selected_year = all_years[-1]

    # Cascading filter params: SM > RLM > LOCAM > CAB (CABANG tidak punya filter wilayah)
    is_cabang_role = scope["role"] == User.RoleChoices.CABANG
    sel_sm = _norm_code(query_params.get("sm", "")) if (not is_cabang_role and scope["visible_filters"]["sm"]) else ""
    sel_rlm = _norm_code(query_params.get("rlm", "")) if (not is_cabang_role and scope["visible_filters"]["rlm"]) else ""
    sel_locam = _norm_code(query_params.get("locam", "")) if (not is_cabang_role and scope["visible_filters"]["locam"]) else ""
    sel_cab = _norm_code(query_params.get("cab", "")) if (not is_cabang_role and scope["visible_filters"]["cab"]) else ""

    scoped_chains = [cab_to_chain[c] for c in sorted(allowed_cabs) if c in cab_to_chain]

    avail_sms = sorted({ch["sm"] for ch in scoped_chains if ch["sm"]})
    if sel_sm and sel_sm not in avail_sms:
        sel_sm = ""

    chains_after_sm = [ch for ch in scoped_chains if not sel_sm or ch["sm"] == sel_sm]
    avail_rlms = sorted({ch["rlm"] for ch in chains_after_sm if ch["rlm"]})
    if sel_rlm and sel_rlm not in avail_rlms:
        sel_rlm = ""

    chains_after_rlm = [ch for ch in chains_after_sm if not sel_rlm or ch["rlm"] == sel_rlm]
    avail_locams = sorted({ch["locam"] for ch in chains_after_rlm if ch["locam"]})
    if sel_locam and sel_locam not in avail_locams:
        sel_locam = ""

    chains_after_locam = [ch for ch in chains_after_rlm if not sel_locam or ch["locam"] == sel_locam]
    avail_cabs = sorted({ch["cab"] for ch in chains_after_locam if ch["cab"]})
    if sel_cab and sel_cab not in avail_cabs:
        sel_cab = ""

    active_chains = [ch for ch in chains_after_locam if not sel_cab or ch["cab"] == sel_cab]
    active_cabs = {ch["cab"] for ch in active_chains}

    # Agregasi MasterBudget untuk 12 bulan pada tahun terpilih
    year_start = date(selected_year, 1, 1)
    year_end = date(selected_year, 12, 1)
    budget_qs = MasterBudget.objects.filter(
        cab__in=active_cabs,
        periode__gte=year_start,
        periode__lte=year_end,
    ).values("cab", "periode", "budget_net")

    monthly_budget_net: dict[int, Decimal] = {m: Decimal("0") for m in range(1, 13)}
    for b in budget_qs:
        cab = _norm_code(b["cab"])
        if cab not in active_cabs or not b["periode"]:
            continue
        mo = b["periode"].month
        if 1 <= mo <= 12:
            monthly_budget_net[mo] += Decimal(b["budget_net"] or 0)

    # Agregasi EBT untuk 12 bulan pada tahun terpilih
    monthly_aktual_gross: dict[int, int] = {m: 0 for m in range(1, 13)}
    monthly_stages: dict[int, dict[str, int]] = {m: defaultdict(int) for m in range(1, 13)}

    for r in ebt_parsed_rows:
        if r["cab"] not in active_cabs:
            continue
        est_p: date | None = r["est_period"]
        if est_p is None or est_p.year != selected_year:
            continue
        mo = est_p.month
        monthly_aktual_gross[mo] += 1
        tahapan = r["tahapan"]
        if tahapan in VALID_STAGE_SET:
            monthly_stages[mo][tahapan] += 1

    # Hitung 43 metrik untuk tiap bulan (1..12) dan kolom TOTAL
    metrics_by_month: dict[int, dict[int, int | float]] = {}
    cum_budget_net = Decimal("0")
    cum_aktual_gross = 0
    cum_tutup = Decimal("0")

    for mo in range(1, 13):
        tutup_mo = Decimal("0")
        b_net_mo = monthly_budget_net[mo]
        b_gross_mo = b_net_mo + tutup_mo

        akt_gross_mo = monthly_aktual_gross[mo]
        akt_net_mo = Decimal(akt_gross_mo) - tutup_mo
        akt_vs_b_mo = akt_net_mo - b_net_mo

        cum_tutup += tutup_mo
        cum_budget_net += b_net_mo
        cum_budget_gross = cum_budget_net + cum_tutup
        cum_aktual_gross += akt_gross_mo
        cum_aktual_net = Decimal(cum_aktual_gross) - cum_tutup
        cum_aktual_vs_b = cum_aktual_net - cum_budget_net

        m_dict: dict[int, int | float] = {
            1: _to_number(b_gross_mo),
            2: _to_number(tutup_mo),
            3: _to_number(b_net_mo),
            4: akt_gross_mo,
            5: _to_number(akt_net_mo),
            6: _to_number(akt_vs_b_mo),
            7: _to_number(cum_budget_gross),
            8: _to_number(cum_tutup),
            9: _to_number(cum_budget_net),
            10: cum_aktual_gross,
            11: _to_number(cum_aktual_net),
            12: _to_number(cum_aktual_vs_b),
        }

        for row_no, stage_label in PIPELINE_STAGES:
            m_dict[row_no] = int(monthly_stages[mo].get(stage_label, 0))

        m_dict[39] = sum(int(m_dict[i]) for i in range(13, 39))
        m_dict[40] = int(m_dict[13])
        m_dict[41] = sum(int(m_dict[i]) for i in range(14, 20))
        m_dict[42] = sum(int(m_dict[i]) for i in range(20, 24))
        m_dict[43] = sum(int(m_dict[i]) for i in range(23, 39))

        metrics_by_month[mo] = m_dict

    # Kolom TOTAL: Penjumlahan setahun penuh (Jan..Des) untuk monthly & pipeline, dan Des YTD untuk YTD
    total_metrics: dict[int, int | float] = {}
    for row_no in range(1, 44):
        if 7 <= row_no <= 12:
            total_metrics[row_no] = metrics_by_month[12][row_no]
        else:
            total_metrics[row_no] = _to_number(sum(Decimal(str(metrics_by_month[mo][row_no])) for mo in range(1, 13)))

    row_definitions: list[tuple[int, str, str, bool]] = [
        (1, "BUDGET GROSS", "budget", True),
        (2, "TUTUP", "budget", True),
        (3, "BUDGET NET", "budget", True),
        (4, "AKTUAL BUKA GROSS", "actual", True),
        (5, "AKTUAL BUKA NET", "actual", True),
        (6, "AKTUAL VS BUDGET", "variance", False),
        (7, "YTD BUDGET GROSS", "ytd", False),
        (8, "YTD TUTUP", "ytd", False),
        (9, "YTD BUDGET NET", "ytd", False),
        (10, "YTD AKTUAL BUKA GROSS", "ytd", False),
        (11, "YTD AKTUAL BUKA NET", "ytd", False),
        (12, "YTD AKTUAL VS BUDGET", "ytd_variance", False),
        *[(no, lbl, "stage", False) for no, lbl in PIPELINE_STAGES],
        (39, "JUMLAH", "subtotal_total", False),
        (40, "SUDAH GO", "subtotal", False),
        (41, "PROP. ACC", "subtotal", False),
        (42, "PROP. KIRIM HO", "subtotal", False),
        (43, "PROP. MASIH DI CABANG", "subtotal", False),
    ]

    month_cols = [
        {
            "key": f"{selected_year}-{mo:02d}",
            "month": mo,
            "label": f"{MONTH_NUM_TO_SHORT[mo]} {selected_year}",
            "short_label": MONTH_NUM_TO_SHORT[mo],
        }
        for mo in range(1, 13)
    ]

    rows_payload = []
    for row_no, label, row_type, is_freeze in row_definitions:
        months_map = {
            f"{selected_year}-{mo:02d}": metrics_by_month[mo][row_no]
            for mo in range(1, 13)
        }
        rows_payload.append(
            {
                "no": row_no,
                "label": label,
                "row_type": row_type,
                "freeze": is_freeze,
                "months": months_map,
                "total": total_metrics[row_no],
            }
        )

    visible_filters = (
        {"sm": False, "rlm": False, "locam": False, "cab": False}
        if is_cabang_role
        else scope["visible_filters"]
    )

    return {
        "meta": {
            "role": scope["role"],
            "selected_year": selected_year,
            "active_cab_count": len(active_cabs),
            "visible_filters": visible_filters,
            "locked_cab": scope["user_cab"] if is_cabang_role else None,
        },
        "filters": {
            "selected": {
                "sm": sel_sm,
                "rlm": sel_rlm,
                "locam": sel_locam,
                "cab": sel_cab,
                "tahun": str(selected_year),
            },
            "options": {
                "sm": avail_sms,
                "rlm": avail_rlms,
                "locam": avail_locams,
                "cab": avail_cabs,
                "tahun": [str(y) for y in all_years],
            },
        },
        "columns": {
            "months": month_cols,
        },
        "rows": rows_payload,
    }
