import csv
import io
from datetime import date, datetime


def to_month_key(value) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m")
    if isinstance(value, date):
        return value.strftime("%Y-%m")
    s = str(value or "").strip()
    return s[:7] if len(s) >= 7 else s


def shift_months_ym(ym: str, delta_months: int) -> str:
    year, month = map(int, ym[:7].split("-"))
    total_months = (year * 12 + (month - 1)) + delta_months
    new_year = total_months // 12
    new_month = (total_months % 12) + 1
    return f"{new_year:04d}-{new_month:02d}"


def compute_priority(
    spd_current: float,
    spdrab: float,
    pct_perf_current: float,
    avg_spd_l3m: float,
) -> str:
    if spd_current >= spdrab and avg_spd_l3m >= spdrab:
        return "HEALTHY"
    if spd_current < spdrab and pct_perf_current > 80.0:
        return "PRIORITY I"
    if spd_current > spdrab and avg_spd_l3m < spdrab:
        return "PRIORITY II"
    if spd_current < spdrab and pct_perf_current < 80.0:
        return "PRIORITY III"
    return "PRIORITY I" if spd_current < spdrab else "HEALTHY"


def compute_priority_from_history(history: list[dict]) -> str:
    """
    Aturan Priority berbasis histori bulan aktif (maks. 3 bulan terakhir, urut lama -> saat ini).
    Bulan sebelum toko buka diabaikan (tidak dimasukkan ke history).

    Tiap item dict minimal memiliki:
      - "cat": "OVER" | "UNDER" | None
      - "range": "A".."F" | None (dipakai saat cat == "UNDER")
    """
    active = [
        {
            "cat": str(item.get("cat") or "").strip().upper(),
            "range": str(item.get("range") or "").strip().upper(),
        }
        for item in history
        if item and str(item.get("cat") or "").strip().upper() in {"OVER", "UNDER"}
    ][-3:]

    if not active:
        return "-"

    curr = active[-1]
    if curr["cat"] == "UNDER":
        if curr["range"] in {"C", "D", "E", "F"}:
            return "Priority III"
        if curr["range"] in {"A", "B"}:
            return "Priority I"
        return "Priority I"

    # curr["cat"] == "OVER"
    if all(item["cat"] == "OVER" for item in active):
        return "Healthy"
    return "Priority II"


def build_nsa_csv_bytes(current_ym: str, rows: list[dict]) -> bytes:
    ym_curr = to_month_key(current_ym)
    ym_prev2 = shift_months_ym(ym_curr, -1)  # 2 periode sebelum (misal Nov -> Oct)
    ym_prev3 = shift_months_ym(ym_curr, -2)  # 3 periode sebelum (misal Nov -> Sep)
    periods = [ym_prev3, ym_prev2, ym_curr]

    headers = [
        "Cabang",
        "KDTK",
        "Nama Toko",
        "Tgl GO",
        "SPDRAB",
    ]
    for p in periods:
        headers.extend([
            f"SPD {p}",
            f"%Perf {p}",
            f"Range {p}",
            f"Cat {p}",
            f"PNL {p}",
        ])
    headers.extend([
        "Priority",
        "Kategori Under",
        "Penjelasan dan Action Plan",
        "Updated At",
    ])

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)

    for r in rows:
        spdrab = float(r.get("spdrab") or 0.0)
        p_map = r.get("periods") or {}

        spd_vals = []
        pct_vals = []
        period_cells = []

        for p in periods:
            pdata = p_map.get(p) or {}
            spd_v = float(pdata.get("spd") or 0.0)
            pct_v = float(pdata.get("pct_perf") or 0.0)
            rng_v = pdata.get("range") or "-"
            cat_v = pdata.get("cat") or "-"
            pnl_v = pdata.get("pnl")
            spd_vals.append(spd_v)
            pct_vals.append(pct_v)
            period_cells.extend([
                round(spd_v, 2),
                round(pct_v, 2),
                rng_v,
                cat_v,
                "" if pnl_v is None else round(float(pnl_v), 2),
            ])

        avg_l3m = sum(spd_vals) / 3.0 if spd_vals else 0.0
        priority = compute_priority(
            spd_current=spd_vals[-1],
            spdrab=spdrab,
            pct_perf_current=pct_vals[-1],
            avg_spd_l3m=avg_l3m,
        )

        writer.writerow([
            r.get("cabang", ""),
            r.get("kdtk", ""),
            r.get("nama_toko", ""),
            r.get("tgl_go", ""),
            round(spdrab, 2),
            *period_cells,
            priority,
            r.get("kategori_under", ""),
            r.get("action_plan", ""),
            r.get("updated_at", ""),
        ])

    return buf.getvalue().encode("utf-8-sig")
