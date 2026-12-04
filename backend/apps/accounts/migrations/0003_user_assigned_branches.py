from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_alter_user_nik"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="assigned_branches",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text="Daftar kode cabang khusus role HO. Jika kosong ([]), akses berlaku nasional.",
            ),
        ),
    ]
