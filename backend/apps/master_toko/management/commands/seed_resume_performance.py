from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.master_toko.models import ResumePerformance


RAW_RESUME_DATA = {
    "Tahun": [2024, 2025, 2026],
    "Jan": ["19%", "40%", "44%"],
    "Feb": ["33%", "41%", "67%"],
    "Mar": ["42%", "39%", "73%"],
    "Apr": ["62%", "49%", "43%"],
    "May": ["32%", "29%", "50%"],
    "Jun": ["41%", "35%", "45%"],
    "Jul": ["43%", "46%", "36%"],
    "Aug": ["49%", "36%", "39%"],
    "Sep": ["39%", "41%", "48%"],
    "Oct": ["50%", "44%", "49%"],
    "Nov": ["48%", "58%", "44%"],
    "Dec": ["46%", "69%", None],
}

MONTH_COLUMNS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class Command(BaseCommand):
    help = "Seeding awal data ResumePerformance (2024-2026) ke database default (SQLite)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--updated-by",
            type=int,
            default=9999000000,
            help="NIK Superadmin/Admin pencatat (default: 9999000000)",
        )

    def handle(self, *args, **options):
        updated_by_id = options["updated_by"]
        upserted_count = 0

        with transaction.atomic(using="default"):
            for idx, year in enumerate(RAW_RESUME_DATA["Tahun"]):
                for month_num, month_name in enumerate(MONTH_COLUMNS, start=1):
                    val_str = RAW_RESUME_DATA[month_name][idx]
                    if val_str:
                        perf_val = Decimal(val_str.replace("%", "").strip())
                        ResumePerformance.objects.update_or_create(
                            periode=date(year, month_num, 1),
                            defaults={
                                "perf": perf_val,
                                "updated_by_id": updated_by_id,
                            },
                        )
                        upserted_count += 1

        total_rows = ResumePerformance.objects.using("default").count()
        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Berhasil upsert {upserted_count} periode ResumePerformance (Total di SQLite: {total_rows} baris)."
            )
        )
