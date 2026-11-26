# Location Intelligence Platform

Sistem informasi geografis dan analitik operasional jaringan ritel berbasis **Django 5.2 LTS**, **Django REST Framework**, **Tailwind CSS v4 (Standalone)**, dan arsitektur **Hybrid Multi-Database (SQLite + Dual Supabase PostgreSQL)**.

---

## 1. Arsitektur Sistem (Hybrid 3-Database)

Aplikasi memisahkan penyimpanan data autentikasi/hierarki/konfigurasi dari database operasional toko untuk menjaga isolasi performa, kemudahan *deployment*, dan keamanan data:

| Alias Database | Engine / Provider | Aplikasi / Model | Fungsi Utama |
| :--- | :--- | :--- | :--- |
| `default` | SQLite (`db.sqlite3`) | `accounts`, `ResumePerformance`, `admin`, `auth`, `sessions` | Manajemen akun (NIK 10-digit), autentikasi, hierarki organisasi, dan data agregat `resume_performance`. |
| `master_toko_db` | Supabase PostgreSQL 1 | `Branch`, `StoreLocation`, `StoreProfile`, `FactPnl`, `FactSpdMonthly` | Data dimensi toko eksisting & tabel fact performa bulanan (`managed = False`). |
| `master_buka_toko_db` | Supabase PostgreSQL 2 | `master_buka_toko` | Pipeline calon lokasi toko baru & sinkronisasi dua arah (*two-way mirroring*) dengan Google Sheets. |

> **Catatan Lintas Database:** Karena `default`, `master_toko_db`, dan `master_buka_toko_db` berada pada mesin database terpisah, `HybridDatabaseRouter` mencegah *cross-database ForeignKey* dan memastikan setiap migrasi serta query berjalan tepat pada database targetnya (dengan pengecualian eksplisit untuk `ResumePerformance` agar tetap bermigrasi ke `default` SQLite). Audit trail dicatat menggunakan referensi nilai `nik` (`created_by_id`, `updated_by_id`).

---

## 2. Struktur Direktori

    location-intelligence/
    ├── apps/
    │   ├── accounts/                     # Autentikasi, RBAC, Account Settings, Master Akun & 23 Automated Tests
    │   │   ├── management/commands/
    │   │   │   └── seed_accounts.py      # Seeding 1 Superadmin + 15 Admin + 60 Cabang
    │   │   ├── forms.py                  # UserAccountForm (CRUD Superadmin) & AccountSettingsForm
    │   │   ├── mixins.py                 # SuperadminRequiredMixin & AdminOrSuperadminRequiredMixin
    │   │   ├── models.py                 # Model User (NIK 10-digit) & validasi siklus hidup jabatan
    │   │   ├── permissions.py            # DRF Permissions (IsSuperadmin, IsAdminOrSuperadmin)
    │   │   ├── tests.py                  # 23 automated tests (Model, Auth, RBAC, Settings, CRUD)
    │   │   ├── urls.py
    │   │   └── views.py
    │   ├── dashboard/                    # Sub-modul analitik: Resume, Overview, Breakdown, Trend
    │   ├── master_toko/                  # Store Overview & Admin Hub (Resume, Edit Store, Upload CSV SPD)
    │   │   ├── services/
    │   │   │   └── spd_csv_updater.py    # Bulk upsert fact_spd_monthly via PostgreSQL COPY + Temp Table
    │   │   ├── forms.py                  # ResumePerformanceForm, StoreUpdateForm, SpdCsvUploadForm
    │   │   ├── models.py                 # 5 Unmanaged Supabase Models + 1 Managed SQLite Model
    │   │   ├── urls.py
    │   │   └── views.py
    │   └── master_buka_toko/             # Pipeline pembukaan toko (Edit Calon Toko & Update/Sync)
    ├── assets/css/input.css              # Entry point Tailwind CSS v4
    ├── config/
    │   ├── db_router.py                  # HybridDatabaseRouter (isolasi query & migrasi lintas DB)
    │   ├── settings.py                   # Konfigurasi Multi-DB, WhiteNoise, DRF & Custom User
    │   └── urls.py
    ├── static/
    │   ├── css/output.css                # Hasil kompilasi Tailwind CSS v4 (tanpa CDN)
    │   ├── icons/                        # Aset ikon SVG lokal mandiri untuk navigasi sidebar
    │   └── img/logo-indomaret.png
    ├── templates/
    │   ├── accounts/                     # user_list.html, user_form.html, settings.html
    │   ├── auth/login.html               # Halaman autentikasi standalone
    │   ├── components/                   # header.html, sidebar.html (collapsible rail), loading_modal.html
    │   ├── dashboard/index.html
    │   ├── master_toko/                  # index.html, admin_resume.html, admin_store.html, admin_spd.html
    │   ├── master_buka_toko/index.html
    │   └── base.html
    ├── .env                              # Kredensial lokal (tidak di-track Git)
    ├── .gitignore                        # Mengecualikan .env, db.sqlite3, venv/, bin/, staticfiles/
    ├── manage.py
    └── requirements.txt

---

## 3. Desain Master Akun, RBAC & Navigasi UI

- **Primary Key & Auth (`apps.accounts`):** `nik` (`BigIntegerField`, validasi ketat 10 digit: `1000000000`–`9999999999`), login via `username`.
- **Role-Based Access Control (RBAC):**
  - `SUPERADMIN`: Akses penuh seluruh modul, halaman admin operasional, dan CRUD **Master Akun**.
  - `ADMIN`: Akses CRUD operasional pada **Master Toko** (*Resume Performance*, *Edit Master Toko*, *Upload CSV SPD*) dan **Master Buka Toko** (*Edit Calon Toko*, *Update & Sync*).
  - `HO`, `SM`, `RLM`, `LOCAM`, `CABANG`: Akses *read-only* (Viewer) pada **Dashboard** (*Resume*, *Overview*, *Breakdown*, *Trend*) dan **Store Overview** sesuai cakupan hierarki & cabang.
- **Navigasi Sidebar & Desain UI:**
  - Menggunakan *collapsible/minimized rail* (`w-64` ↔ `w-[72px]`) dengan tombol kontrol langsung di dalam sidebar (state tersimpan di `localStorage`), ikon `.svg` lokal di `static/icons/`, dan menu dropdown berpanah interaktif.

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

3. **Migrasi Database SQLite & Seeding Akun Awal:**

       python manage.py migrate --database=default
       python manage.py seed_accounts

   Perintah `seed_accounts` bersifat idempoten dan menghasilkan **76 akun awal** dengan password default `LocIntel@2026`:
   - **1 Superadmin:** `superadmin` (`NIK: 9999000000`)
   - **15 Admin:** `admin01` s/d `admin15` (`NIK: 9999000001`–`9999000015`)
   - **60 Cabang:** Ditarik langsung dari tabel `public.branch` di `master_toko_db` (`NIK: 6666000001`–`6666000060`)

4. **Compile Tailwind CSS Standalone (Opsional jika Mengubah Template HTML):**
   Unduh binary `tailwindcss-windows-x64.exe` dari GitHub Releases `tailwindlabs/tailwindcss` ke folder `bin/tailwindcss.exe` (folder `bin/` diabaikan `.gitignore`), lalu jalankan:

       ./bin/tailwindcss.exe -i assets/css/input.css -o static/css/output.css --minify
       python manage.py collectstatic --noinput

5. **Menjalankan Server & Automated Tests:**

       python manage.py test apps.accounts -v 2
       python manage.py runserver

---

## 5. Status & Roadmap Pengembangan

- [x] **Phase 1:** Backup repo lama ke branch `archive` dan inisialisasi struktur modular Django 5.2 LTS + DRF.
- [x] **Phase 2:** Konfigurasi Hybrid 3-DB (`HybridDatabaseRouter`), model `accounts.User` + validasi hierarki & siklus hidup jabatan, dan command `seed_accounts` (1 Superadmin + 15 Admin + 60 Cabang).
- [x] **Phase 3:** Template HTML Global, Login/Logout standalone, RBAC Mixins & DRF Permissions, Self-Service Account Settings, CRUD Master Akun, Tailwind Standalone + WhiteNoise, dan 23 automated tests (`OK`).
- [x] **Sub-Phase 4A:** Data Engineering, EDA, pembersihan & upsert data operasional di Google Colab, serta prototipe analitik Resume.
- [x] **Sub-Phase 4B:** Fondasi ORM `master_toko` (5 model Supabase + `ResumePerformance` SQLite), 3 halaman Admin terpisah (*Resume Performance*, *Edit Master Toko*, *Upload CSV SPD* via PostgreSQL `COPY`), serta perombakan navigasi *Sidebar Expandable/Minimized Rail* dengan ikon SVG lokal.
- [ ] **Sub-Phase 4C:** Halaman analitik interaktif & visualisasi chart/tabel (*Dashboard*: Resume, Overview, Breakdown, Trend & *Store Overview*) dengan filter RBAC sesuai hierarki user.
- [ ] **Sub-Phase 4D:** Halaman detail toko (`Store Detail` + koordinat peta + tren historis) & automated tests untuk `apps.master_toko`.
- [ ] **Phase 5:** Modul `master_buka_toko` & *Two-Way Mirroring* Google Sheets.
