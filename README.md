# Indomaret Location Intelligence

Aplikasi analitik dan manajemen jaringan ritel internal berbasis **Django 5.2 LTS + Django REST Framework (Backend)**, **React + TypeScript + Tailwind CSS v4 (Frontend)**, dan **Automated Python ETL Mirroring (`scripts/`)** untuk memantau pencapaian performa toko baru (New Store Reguler), tren SPD vs SPDRAB, direktori & profil toko eksisting, administrasi Master Toko, serta pipeline ekspansi **Master Buka Toko**.

---

## 1. Arsitektur Monorepo & Hybrid 3-Database

```text
location-intelligence/
├── backend/                     # Django 5.2 LTS + DRF + SimpleJWT
│   ├── apps/
│   │   ├── accounts/            # Custom User (PK: nik), JWT Auth, RBAC, Master Akun & Settings
│   │   ├── dashboard/           # API Analitik (Resume, Overview, Breakdown, Trend)
│   │   ├── master_toko/         # ORM Supabase 1, Store Directory/Detail, & Admin Hub (Bulk CSV COPY)
│   │   └── master_buka_toko/    # ORM Supabase 2, API GM/Bank ULOK/EBT, Sync Trigger & Audit Log
│   ├── config/
│   │   ├── db_router.py         # HybridDatabaseRouter (SQLite + 2 Supabase PostgreSQL)
│   │   ├── settings.py
│   │   └── urls.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/                    # React + Vite + TypeScript + Tailwind CSS v4 + Chart.js
│   ├── public/img/              # Aset korporat (Icon.jpeg, logo-indomaret.png)
│   ├── src/
│   │   ├── api/client.ts        # Axios client + JWT Bearer & auto-refresh token + 500 interceptor
│   │   ├── components/
│   │   │   ├── common/          # Global ErrorBoundary
│   │   │   └── layout/          # Header, Collapsible/Mobile Sidebar, MainLayout, LoadingModal
│   │   ├── context/             # AuthContext (session & role state)
│   │   └── pages/
│   │       ├── accounts/        # Master Akun CRUD (/accounts/users) & Settings (/accounts/settings)
│   │       ├── auth/            # Standalone Login Page (/login)
│   │       ├── dashboard/       # Dashboard Resume, Overview, Breakdown, & Trend
│   │       ├── errors/          # Halaman Error Terpadu (403, 404, 500)
│   │       ├── master_toko/     # Store Overview, Store Detail 5-Section, & Admin Master Toko 4-Tab
│   │       └── master_buka_toko/# Grand Map (GM), Bank ULOK, Evaluasi Buka Toko (EBT) & Sync Panel
│   ├── package.json
│   └── vite.config.ts
└── scripts/
    └── sync_master_buka_toko.py # One-Way Automated Mirroring Google Sheets -> Supabase 2
```

### Routing Database (`backend/config/db_router.py`)
1. **`default` (SQLite `db.sqlite3`)**:
   - Menyimpan `accounts.User` (`nik` 10-digit sebagai Primary Key, `username` untuk login, `role`, hierarki `SM -> RLM -> LOCAM -> CABANG` & `SUPERADMIN -> ADMIN`, `kode_cabang`) serta `master_toko.ResumePerformance` (`managed = True`).
2. **`master_toko_db` (Supabase PostgreSQL 1 — Transaction Pooler port `6543`)**:
   - Model `managed = False` untuk `Branch`, `StoreLocation`, `StoreProfile`, `FactPnl`, dan `FactSpdMonthly`.
3. **`master_buka_toko_db` (Supabase PostgreSQL 2 — Transaction Pooler port `6543`)**:
   - Model `managed = False` untuk `GrandMap` (`public.gm`), `BankUlok` (`public.bank_ulok`), `Ebt` (`public.ebt`), dan `SyncBatchLog` (`public.sync_batch_log`).

> **Aturan Kritis Lintas Database:** Dilarang membuat `ForeignKey` Django lintas database. Resolusi hierarki RBAC dievaluasi di SQLite (`accounts.User`), lalu daftar cabang diteruskan ke PostgreSQL via parameter `ANY(%s)`. Audit trail dicatat menggunakan referensi nilai `nik` (`created_by_id`, `updated_by_id`) atau identitas pemicu (`triggered_by`).

---

## 2. Role-Based Access Control (RBAC)

- **`SUPERADMIN`**: Akses penuh ke seluruh modul analitik, direktori toko, Admin Master Toko, **Master Akun** (`/accounts/users`), serta **Master Buka Toko** (`/master-buka-toko/gm`, `/bank-ulok`, `/ebt` & pemicu sinkronisasi manual).
- **`ADMIN`**: Akses ke seluruh dashboard analitik, direktori toko, dan **Admin Master Toko** (Resume Performance, Edit Master Toko, Upload CSV SPD, Upload CSV P&L).
- **`HO`, `SM`, `RLM`, `LOCAM`, `CABANG`**: Akses *read-only* (Viewer) pada Dashboard (*Resume*, *Overview*, *Breakdown*, *Trend*) dan *Store Overview / Detail* sesuai cakupan hierarki & cabang masing-masing.

---

## 3. Status Pengembangan (Tahap 1–5D Selesai)

- [x] **Tahap 1 & 2 — Fondasi Monorepo, Hybrid 3-DB & Seeder Akun:** Struktur `backend/`, `frontend/`, `scripts/`, `HybridDatabaseRouter`, validasi hierarki `accounts.User`, serta seeder akun awal (`seed_accounts`).
- [x] **Tahap 3 — Autentikasi JWT, Master Akun & Dashboard Resume:** Login/Refresh JWT, Header & Collapsible/Mobile Sidebar, CRUD Master Akun, Account Settings, serta Dashboard Resume (`/dashboard/resume`).
- [x] **Tahap 4 — Dashboard Overview & Dashboard Trend:** Cascading table hierarki dengan filter Bulan GO & Periode SPD (`/dashboard/overview`), serta combo clustered bar + line chart 6 periode terakhir (`/dashboard/trend`).
- [x] **Tahap 5 — Dashboard Breakdown, Store Overview/Detail & Admin Master Toko:**
  - Breakdown hierarki dinamis (`/dashboard/breakdown`).
  - Direktori & pencarian toko (`/stores`) serta profil detail 5-seksi (`/stores/:kdtk`).
  - Admin Master Toko 4-Tab (`/master-toko/admin`: Resume Performance, Edit Master Toko dengan audit `updated_by_id`, Upload CSV SPD & Upload CSV P&L via PostgreSQL `TEMP TABLE` + `COPY FROM STDIN` + `ON CONFLICT DO UPDATE` dengan `COALESCE`).
- [x] **Tahap 5A–5D — Pipeline & UI Master Buka Toko (Khusus `SUPERADMIN`):**
  - Model unmanaged (`GrandMap`, `BankUlok`, `Ebt`, `SyncBatchLog`) dan skrip ETL satu arah `scripts/sync_master_buka_toko.py` (Google Sheets -> Supabase 2).
  - Endpoint DRF terproteksi `IsSuperadmin` (`/api/v1/master-buka-toko/gm/`, `bank-ulok/`, `ebt/`, `sync-logs/`, `trigger-sync/`).
  - UI monitoring tabel sticky-column, pencarian & filter, panel kontrol sinkronisasi manual, audit log `sync_batch_log`, serta *graceful empty state* untuk **Bank ULOK** selama `SPREADSHEET_BANK_ULOK_ID` belum ditautkan.

---

## 4. Panduan Setup & Menjalankan Lokal (Development)

### A. Konfigurasi Environment
Siapkan file `.env` di `backend/.env` (dan root `.env` untuk skrip ETL) dengan variabel berikut:

```env
SECRET_KEY=ganti-dengan-random-secret-key-panjang
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

# Supabase 1: master_toko_db (Transaction Pooler Port 6543)
MASTER_TOKO_DB_NAME=postgres
MASTER_TOKO_DB_USER=postgres.<project_ref_1>
MASTER_TOKO_DB_PASS=<password_supabase_1>
MASTER_TOKO_DB_HOST=aws-1-ap-southeast-1.pooler.supabase.com
MASTER_TOKO_DB_PORT=6543

# Supabase 2: master_buka_toko_db (Transaction Pooler Port 6543)
BUKA_TOKO_DB_NAME=postgres
BUKA_TOKO_DB_USER=postgres.<project_ref_2>
BUKA_TOKO_DB_PASS=<password_supabase_2>
BUKA_TOKO_DB_HOST=aws-1-ap-southeast-1.pooler.supabase.com
BUKA_TOKO_DB_PORT=6543

# Google Sheets Mirroring (Master Buka Toko)
GOOGLE_SERVICE_ACCOUNT_FILE=service-account.json
SPREADSHEET_GM_ID=1KHbowtM36sqtaWmmFlSA_fB6pqfoV3s0Wb_qozDbGyQ
SPREADSHEET_EBT_ID=1j4BGym4f1Ai3JNKCe183zLkWeATBB06MbiCOHBXMOlw
SPREADSHEET_BANK_ULOK_ID=
```

### B. Menjalankan Backend & Frontend (2 Terminal)

**Terminal 1 — Backend Django (Port `8000`)**
```bash
cd backend
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash (atau: source venv/bin/activate di Mac/Linux)
pip install -r requirements.txt
python manage.py migrate --database=default
python manage.py runserver
```

**Terminal 2 — Frontend React + Vite (Port `5173`)**
```bash
cd frontend
npm install
npm run dev
```

Akses aplikasi di **`http://localhost:5173`**.

### C. Menjalankan Sinkronisasi Manual via CLI (Opsional)
```bash
python scripts/sync_master_buka_toko.py --target all --triggered-by cli_manual
```