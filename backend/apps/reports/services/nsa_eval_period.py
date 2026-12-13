from datetime import date, datetime
from django.db import connections


def to_iso_date(val) -> str | None:
    if not val:
        return None
    if isinstance(val, datetime):
        return val.date().strftime("%Y-%m-%d")
    if isinstance(val, date):
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()[:10]
    return s or None


def get_merged_evaluation_periods() -> list[dict]:
    monthly_set: set[str] = set()
    weekly_set: set[str] = set()

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            "SELECT DISTINCT periode FROM fact_spd_monthly WHERE periode IS NOT NULL ORDER BY periode DESC"
        )
        for (p,) in cursor.fetchall():
            iso = to_iso_date(p)
            if iso:
                monthly_set.add(iso)

        cursor.execute(
            "SELECT DISTINCT periode FROM fact_spd_weekly WHERE periode IS NOT NULL ORDER BY periode DESC"
        )
        for (p,) in cursor.fetchall():
            iso = to_iso_date(p)
            if iso:
                weekly_set.add(iso)

    merged = []
    for d_iso in sorted(monthly_set | weekly_set, reverse=True):
        is_w = d_iso in weekly_set
        is_m = d_iso in monthly_set
        src = "weekly" if is_w and not is_m else ("monthly" if is_m else "weekly")
        tag = "Weekly" if is_w else "Monthly"
        merged.append({
            "value": d_iso,
            "label": f"{d_iso} ({tag})",
            "source": src,
            "is_weekly": is_w,
            "is_monthly": is_m,
        })
    return merged


def resolve_eval_source_table(periode_eval_iso: str, fallback_weekly_iso: str | None = None) -> str:
    target = to_iso_date(periode_eval_iso)
    if not target:
        return "fact_spd_monthly"

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM fact_spd_weekly WHERE periode = %s::date LIMIT 1",
            [target],
        )
        if cursor.fetchone() is not None:
            return "fact_spd_weekly"

        cursor.execute(
            "SELECT 1 FROM fact_spd_monthly WHERE periode = %s::date LIMIT 1",
            [target],
        )
        if cursor.fetchone() is not None:
            return "fact_spd_monthly"

    if fallback_weekly_iso and to_iso_date(fallback_weekly_iso) == target:
        return "fact_spd_weekly"
    return "fact_spd_monthly"
