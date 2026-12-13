from django.db import migrations


DEFAULT_CATEGORIES = [
    (1, "Kompetitor"),
    (2, "Lokasi / Akses"),
    (3, "Operasional / SDM"),
    (4, "Assortment / Ketersediaan Produk"),
    (5, "Promo / Marketing"),
    (6, "Lainnya"),
]


def seed_categories(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    NsaUnderCategory = apps.get_model("reports", "NsaUnderCategory")
    for sort_order, name in DEFAULT_CATEGORIES:
        NsaUnderCategory.objects.using(db_alias).get_or_create(
            name=name,
            defaults={"sort_order": sort_order, "is_active": True},
        )


def unseed_categories(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    NsaUnderCategory = apps.get_model("reports", "NsaUnderCategory")
    names = [name for _, name in DEFAULT_CATEGORIES]
    NsaUnderCategory.objects.using(db_alias).filter(name__in=names).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("reports", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_categories, reverse_code=unseed_categories),
    ]
