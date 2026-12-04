from .settings import *  # noqa: F401,F403

# Pastikan Django Test Runner menyiapkan alias master_toko_db tanpa menjalankan migrasi app ke sana
DATABASES["master_toko_db"]["TEST"] = {
    "NAME": "test_test_master_toko",
    "MIGRATE": False,
}
