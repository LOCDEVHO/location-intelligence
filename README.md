# Indomaret Location Intelligence

Aplikasi analitik internal berbasis **Django REST Framework (Backend)** dan **React + TypeScript + Tailwind CSS v4 (Frontend)** untuk memantau pencapaian performa toko baru (New Store Reguler), tren SPD vs SPDRAB, direktori toko, serta operasional *Master Toko* & *Master Buka Toko*.

---

## 1. Arsitektur Monorepo & Hybrid 3-Database

```text
location-intelligence/
├── backend/                     # Django 5.2 LTS + DRF + SimpleJWT
│   ├── apps/
│   │   ├── accounts/            # Custom User (PK: nik), Auth JWT, & Hierarki RBAC
│   │   ├── dashboard/           # Endpoint API Analitik (Resume, Overview, Trend, Breakdown)
│   │   ├── master_toko/         # ORM Supabase master_toko_db, Analytics Service, & Admin Hub
│   │   └── master_buka_toko/    # Pipeline calon toko & sinkronisasi Google Sheets
│   ├── config/
│   │   ├── db_router.py         # HybridDatabaseRouter (SQLite + 2 Supabase PostgreSQL)
│   │   ├── settings.py
│   │   └── urls.py
│   ├── manage.py
│   └── requirements.txt
└── frontend/                    # React + Vite + TypeScript + Tailwind CSS v4
    ├── public/img/              # Aset korporat (Icon.jpeg, logo-indomaret.png)
    ├── src/
    │   ├── api/client.ts        # Axios client + JWT Bearer & auto-refresh token
    │   ├── components/layout/   # Header, Collapsible/Mobile Sidebar, MainLayout, LoadingModal
    │   └── pages/
    │       ├── accounts/        # Master Akun CRUD & Account Settings
    │       ├── auth/            # Halaman Login
    │       └── dashboard/       # Dashboard Resume, Overview, & Trend
    ├── package.json
    └── vite.config.ts
```

### Routing Database (`config/db_router.py`)
1. **`default` (SQLite `db.sqlite3`)**:
   - Menyimpan `accounts.User` (`nik` 10-digit sebagai Primary Key, `username` untuk login, `role`, `manager` hierarki `SM -> RLM -> LOCAM -> CABANG`, `kode_cabang`) dan `master_toko.ResumePerformance` (`periode`, `perf`, `updated_by_id`).
2. **`master_toko_db` (Supabase PostgreSQL 1 + PostGIS)**:
   - Model `managed = False` untuk `Branch`, `StoreLocation`, `StoreProfile`, `FactPnl`, dan `FactSpdMonthly` (Transaction Pooler port `6543`, `CONN_MAX_AGE: 0`).
3. **`master_buka_toko_db` (Supabase PostgreSQL 2)**:
   - Pipeline calon toko (`gm`, `bank_ulok`, `ebt`, `sync_batch_log`) dengan Automated Mirroring dari Google Sheets.

> **Aturan Lintas Database:** Tidak ada `ForeignKey` lintas database. Resolusi hierarki RBAC dievaluasi di SQLite (`accounts.User`), lalu daftar `allowed_branches` diteruskan ke PostgreSQL (`master_toko_db`) via parameter `TRIM(sl.branch_id) = ANY(%s)`.

---

## 2. Status Pengembangan (Progress Roadmap)

- [x] **Tahap 1 — Fondasi Monorepo & Konfigurasi:** Struktur `backend/` (Django + DRF + JWT) dan `frontend/` (Vite + React + TS + Tailwind v4).
- [x] **Tahap 2 — Hybrid 3-Database & RBAC:** `HybridDatabaseRouter`, model `accounts.User`, seeder 117 akun (`seed_accounts`), dan isolasi query lintas database.
- [x] **Tahap 3 — Auth, Master Akun, & Dashboard Resume:**
  - JWT Login/Refresh, Header, Collapsible Sidebar + Mobile Full-Screen Drawer, dan `LoadingModal`.
  - CRUD Master Akun (`/accounts/users`, multi-assign cabang `LOCAM`, reset password instan) & Account Settings (`/accounts/settings`).
  - **Dashboard — Resume (`/dashboard/resume`):** Line Chart tren pencapaian bulanan `ResumePerformance`, tabel pivot Jan–Dec, dan tabel performa toko baru usia 1–6 bulan (Nasional).
- [x] **Tahap 4 — Dashboard Overview & Dashboard Trend:**
  - **Dashboard — Overview (`/dashboard/overview` & `GET /api/v1/dashboard/overview/`):** Tabel cascading hierarki sesuai cakupan RBAC (`SM`, `RLM`, `LOCAM`, `CABANG`), filter **Bulan GO** (multi-select, 12 bulan terakhir, default 6 bulan terakhir), filter **Periode SPD** (single-select, default terbaru), tombol **Filter** eksplisit, distribusi bucket proporsional under (`A 1-10%` s/d `F >50%`), dan baris `TOTAL = 0` ditempatkan di bagian paling bawah.
  - **Dashboard — Trend (`/dashboard/trend` & `GET /api/v1/dashboard/trend/`):** Combo Clustered Bar (`KDTK-OVER`, `KDTK-UNDER`) + Line Chart (`% OVER`) untuk 6 periode SPD terakhir, filter hierarki multi-select sesuai role (`SM`, `RLM`, `LOCAM`, `CABANG`) + filter multi-select `Bulan GO`, serta tabel ringkasan lengkap termasuk kolom `NOT OPENED YET`.
- [ ] **Tahap 5 — Dashboard Breakdown & Store Overview:** Breakdown hierarki dinamis dan direktori pencarian + detail profil/koordinat toko.
- [ ] **Tahap 6 — Modul Admin Master Toko:** CRUD `ResumePerformance`, Edit `StoreLocation`/`StoreProfile` (dengan audit `updated_by_id`), dan Upload CSV SPD bulanan (`COPY` + `ON CONFLICT DO UPDATE`).
- [ ] **Tahap 7 — Modul Master Buka Toko:** Antarmuka monitoring pipeline calon toko & log sinkronisasi Google Sheets.

---

## 3. Cara Menjalankan Lokal (Development)

Jalankan **2 terminal terpisah** dari root folder `location-intelligence/`:

### Terminal 1 — Backend Django (Port `8000`)
```bash
cd backend
source venv/Scripts/activate   # Windows Git Bash (atau: venv\Scripts\activate di CMD/PowerShell)
python manage.py runserver
```

### Terminal 2 — Frontend React + Vite (Port `5173`)
```bash
cd frontend
npm install                    # Wajib saat pertama kali setup / pull dependensi baru
npm run dev
```

Akses aplikasi melalui browser di **`http://localhost:5173`**.
