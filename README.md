# Location Intelligence Platform

Sistem informasi geografis dan analitik operasional jaringan ritel berbasis **Django 5.2 LTS**, **Django REST Framework**, dan arsitektur **Hybrid Multi-Database (SQLite + Dual Supabase PostgreSQL)**.

---

## 1. Arsitektur Sistem (Hybrid 3-Database)

Aplikasi memisahkan penyimpanan data autentikasi/hierarki dari database operasional toko untuk menjaga isolasi performa, kemudahan *deployment*, dan keamanan data:

| Alias Database | Engine / Provider | Aplikasi / Tabel | Fungsi Utama |
| :--- | :--- | :--- | :--- |
| `default` | SQLite (`db.sqlite3`) | `accounts`, `admin`, `auth`, `sessions` | Manajemen akun (NIK 10-digit), autentikasi, sesi login, dan relasi hierarki organisasi. |
| `master_toko_db` | Supabase PostgreSQL 1 | `master_toko` | Data dimensi toko eksisting (`branch`, `store_location`, `store_profile`) & fact performa (`fact_pnl`, `fact_spd_monthly`). |
| `master_buka_toko_db` | Supabase PostgreSQL 2 | `master_buka_toko` | Pipeline calon lokasi toko baru & sinkronisasi dua arah (*two-way mirroring*) dengan Google Sheets. |

> **Catatan Lintas Database:** Karena `default`, `master_toko_db`, dan `master_buka_toko_db` berada pada mesin database terpisah, `HybridDatabaseRouter` mencegah *cross-database ForeignKey* dan memastikan setiap migrasi serta query berjalan tepat pada database targetnya. Audit trail (pembuat/pengubah data) dicatat menggunakan referensi nilai (`nik` / `kode_cabang`) tanpa relasi FK lintas server.

---

## 2. Struktur Direktori

    location-intelligence/
    ├── apps/
    │   ├── accounts/                     # Master Akun, Custom User, Hierarki, Seeder & Automated Tests
    │   │   ├── management/
    │   │   │   └── commands/
    │   │   │       └── seed_accounts.py  # Seeding 1 Superadmin + 15 Admin + 60 Cabang
    │   │   ├── migrations/
    │   │   ├── admin.py
    │   │   ├── apps.py
    │   │   ├── models.py                 # Model User (NIK 10-digit) & validasi siklus hidup jabatan
    │   │   ├── tests.py                  # 10 unit test otomatis (validasi, rotasi, promosi, router)
    │   │   └── views.py
    │   ├── dashboard/                    # Visualisasi peta & analitik lintas cabang
    │   ├── master_toko/                  # Dimensi & performa toko eksisting (Supabase 1)
    │   └── master_buka_toko/             # Pipeline pembukaan toko & Google Sheets sync (Supabase 2)
    ├── config/
    │   ├── asgi.py
    │   ├── db_router.py                  # HybridDatabaseRouter (isolasi query & migrasi lintas DB)
    │   ├── settings.py                   # Konfigurasi Multi-DB, DRF SessionAuth & Custom User
    │   ├── urls.py                       # URL Routing utama
    │   └── wsgi.py
    ├── static/                           # Aset statis (CSS, JS, ikon)
    ├── templates/
    │   ├── auth/                         # Halaman autentikasi (login.html)
    │   └── components/                   # Komponen UI global (header.html, sidebar.html)
    ├── .env                              # Kredensial environment lokal (tidak di-track Git)
    ├── .gitignore
    ├── manage.py
    └── requirements.txt

---

## 3. Desain Master Akun & Aturan Hierarki (`apps.accounts`)

- **Primary Key:** `nik` (`BigIntegerField`, validasi ketat tepat 10 digit: `1000000000`–`9999999999`).
- **Login Identifier:** `username` (kode inisial personel untuk struktural/HO atau `branch_id` untuk akun cabang).
- **Daftar Role:**
  - `SUPERADMIN`: Akses penuh seluruh modul & manajemen akun (termasuk pengaturan hierarki).
  - `ADMIN`: Akses CRUD operasional pada `master_toko` dan `master_buka_toko`.
  - `HO`, `SM`, `RLM`, `LOCAM`, `CABANG`: Akses *read-only* (Viewer) sesuai cakupan cabang dan bawahannya.
- **Rantai Hierarki & Integritas Data (`clean()` & `save()`):**
  - Struktur komando: `SM` -> `RLM` -> `LOCAM` -> `CABANG`, serta `SUPERADMIN` -> `ADMIN`.
  - Menggunakan `on_delete=models.SET_NULL` pada relasi `manager` agar penghapusan atau mutasi pejabat tidak menghapus akun cabang (`6666xxxxxx`) maupun bawahan di bawahnya.
  - Mencegah *self-referencing* dan *circular reference*.
  - Memvalidasi kesesuaian pasangan role atasan–bawahan saat pembuatan maupun mutasi/rotasi cabang.
  - Memblokir perubahan role (promosi/demosi) apabila akun masih memiliki bawahan aktif yang tidak sesuai dengan role barunya (bawahan lama wajib dialihkan terlebih dahulu).
  - Akun ber-role `CABANG` wajib memiliki `kode_cabang` (otomatis diformat *uppercase*).

---

## 4. Panduan Setup & Instalasi Lokal

1. **Clone Repository & Aktifkan Virtual Environment:**

       git clone https://github.com/LOCDEVHO/location-intelligence.git
       cd location-intelligence
       python -m venv venv
       source venv/Scripts/activate  # Windows Git Bash (atau: source venv/bin/activate di Mac/Linux)
       pip install --upgrade pip
       pip install -r requirements.txt

2. **Konfigurasi Environment (`.env`):**
   Buat file `.env` di root folder (sejajar `manage.py`) dan isi kredensial database:

       SECRET_KEY=ganti-dengan-random-secret-key-panjang
       DEBUG=True
       ALLOWED_HOSTS=127.0.0.1,localhost

       # Supabase 1: loc-intel-master-toko
       MASTER_TOKO_DB_NAME=postgres
       MASTER_TOKO_DB_USER=postgres.<project_ref_master_toko>
       MASTER_TOKO_DB_PASS=<password_supabase_1>
       MASTER_TOKO_DB_HOST=aws-1-ap-southeast-1.pooler.supabase.com
       MASTER_TOKO_DB_PORT=5432

       # Supabase 2: loc-intel-buka-toko
       BUKA_TOKO_DB_NAME=postgres
       BUKA_TOKO_DB_USER=postgres.<project_ref_buka_toko>
       BUKA_TOKO_DB_PASS=<password_supabase_2>
       BUKA_TOKO_DB_HOST=aws-1-ap-southeast-1.pooler.supabase.com
       BUKA_TOKO_DB_PORT=5432

3. **Migrasi Database & Seeding Akun Awal:**

       mkdir -p static
       python manage.py migrate --database=default
       python manage.py seed_accounts

   Perintah `seed_accounts` bersifat idempoten dan menghasilkan **76 akun awal** dengan password default `LocIntel@2026` (dapat dikustomisasi via `--default-password`):
   - **1 Superadmin:** `superadmin` (`NIK: 9999000000`)
   - **15 Admin:** `admin01` s/d `admin15` (`NIK: 9999000001`–`9999000015`)
   - **60 Cabang:** Ditarik langsung dari tabel `public.branch` di `master_toko_db` (`NIK: 6666000001`–`6666000060`)

4. **Menjalankan Automated Tests:**

       python manage.py test apps.accounts -v 2

---

## 5. Status & Roadmap Pengembangan

- [x] **Phase 1:** Backup repo lama ke branch `archive` dan inisialisasi struktur modular Django 5.2 LTS + DRF.
- [x] **Phase 2:** Konfigurasi Hybrid 3-DB (`HybridDatabaseRouter`), model `accounts.User` + validasi hierarki & siklus hidup jabatan, command `seed_accounts` (1 Superadmin + 15 Admin + 60 Cabang), dan 10 unit test otomatis.
- [ ] **Phase 3:** Template HTML Global (`base.html`, `header.html`, `sidebar.html`), halaman Login/Logout, RBAC Mixins, dan Form Satuan Master Akun (khusus Superadmin).
- [ ] **Phase 4:** Modul `master_toko` (integrasi model & tampilan read/CRUD dimensi dan performa toko).
- [ ] **Phase 5:** Modul `master_buka_toko` & *Two-Way Mirroring* Google Sheets.
- [ ] **Phase 6:** Modul `dashboard` (visualisasi peta interaktif & analitik kinerja).
