# Indomaret Location Intelligence

Aplikasi analitik dan manajemen jaringan ritel internal berbasis **Django 5.2 LTS + Django REST Framework (Backend)**, **React 19 + TypeScript + Tailwind CSS v4 (Frontend)**, **Automated Python ETL Mirroring (`scripts/`)**, dan **Containerized Multi-Stage Deployment (Docker + Railway + GitHub Actions CI)**.

---

## 1. Arsitektur Monorepo & Hybrid 3-Database

```text
location-intelligence/
├── .github/
│   └── workflows/
│       ├── ci-cd.yml            # 3-Gate Quality Pipeline (Backend Tests, Frontend Build, Docker Build)
│       └── mirror_buka_toko.yml # Automated Cron Mirroring Google Sheets -> Supabase 2
├── backend/                     # Django 5.2.19 LTS + DRF + SimpleJWT + WhiteNoise + Gunicorn
│   ├── apps/
│   │   ├── accounts/            # Custom User (PK: nik), JWT Auth, RBAC, Master Akun & Settings
│   │   ├── dashboard/           # API Analitik (Resume, Overview, Breakdown, Trend)
│   │   ├── master_toko/         # ORM Supabase 1, Store Directory/Detail, & Admin Hub (Bulk CSV COPY)
│   │   └── master_buka_toko/    # ORM Supabase 2, API GM/Bank ULOK/EBT, Sync Trigger & Audit Log
│   ├── config/
│   │   ├── db_router.py         # HybridDatabaseRouter (SQLite + 2 Supabase PostgreSQL)
│   │   ├── settings.py          # Konfigurasi Multi-DB, WhiteNoise SPA, & Security Headers
│   │   └── urls.py              # API Routing (/api/v1/*) + SPA Fallback
│   ├── manage.py
│   └── requirements.txt
├── frontend/                    # React 19 + Vite + TypeScript + Tailwind CSS v4 + Chart.js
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
├── scripts/
│   └── sync_master_buka_toko.py # One-Way Automated Mirroring Google Sheets -> Supabase 2
├── Dockerfile                   # Multi-stage build (Node 22 Alpine -> Python 3.13 Slim + Gunicorn)
└── railway.toml                 # Konfigurasi builder DOCKERFILE & healthcheck /api/v1/health/
```

### Routing Database (`backend/config/db_router.py`)
1. **`master_toko_db` (Supabase PostgreSQL 1 + PostGIS):**
   - Menyimpan tabel autentikasi & hierarki `accounts_user` (`nik` 10-digit sebagai Primary Key, `username` untuk login, `role`, `manager` hierarki `SM -> RLM -> LOCAM -> CABANG`, `kode_cabang`, `abilities`), data agregat `resume_performance`, serta dimensi & fact toko (`branch`, `store_location`, `store_profile`, `fact_pnl`, `fact_spd_monthly`).
2. **`master_buka_toko_db` (Supabase PostgreSQL 2):**
   - Menyimpan pipeline calon lokasi toko baru (`gm`, `bank_ulok`, `ebt`, `master_budget`, `sync_batch_log`) dengan Automated Mirroring dari Google Sheets.
3. **`default` (SQLite ephemeral lokal):**
   - Hanya digunakan untuk tabel internal sistem Django (`auth`, `contenttypes`, `sessions`), sehingga container produksi 100% *stateless* tanpa memerlukan volume persisten.

> **Aturan Lintas Database:** Tidak ada `ForeignKey` lintas database (`django.contrib.admin` juga telah dinonaktifkan untuk mencegah *cross-database cascade* pada `django_admin_log`). Audit trail dicatat menggunakan nilai `nik` (`created_by_id`, `updated_by_id`).

---

## 2. Status Pengembangan & Deployment Roadmap

- [x] **Tahap 1 — Fondasi Monorepo & Konfigurasi:** Struktur `backend/` (Django 5.2 LTS + DRF + SimpleJWT) dan `frontend/` (Vite + React 19 + TS + Tailwind v4).
- [x] **Tahap 2 — Hybrid 3-Database & RBAC:** `HybridDatabaseRouter`, model `accounts.User`, seeder 117 akun (`seed_accounts`), dan isolasi query lintas database.
- [x] **Tahap 3 — Auth, Master Akun, & Dashboard Resume:** JWT Login/Refresh, Header, Collapsible/Mobile Sidebar, CRUD Master Akun, Account Settings, dan Dashboard Resume.
- [x] **Tahap 4 — Dashboard Overview & Dashboard Trend:** Cascading tabel hierarki RBAC (`SM`, `RLM`, `LOCAM`, `CABANG`), filter multi-select `Bulan GO`, filter `Periode SPD`, serta Combo Chart tren 6 periode terakhir.
- [x] **Tahap 5 — Dashboard Breakdown, Store Directory/Detail, Admin Master Toko, & Master Buka Toko:**
  - Breakdown performa dinamis & direktori toko dengan halaman detail 5-seksi.
  - Admin Hub Master Toko (CRUD `ResumePerformance`, Bulk CSV Lifecycle Toko Baru/Tutup/Mutasi, dan Bulk CSV Upsert SPD/P&L via PostgreSQL `COPY`).
  - Modul Master Buka Toko (`GM`, `Bank ULOK`, `EBT`, `Master Budget`) terintegrasi dengan pipeline mirroring Google Sheets.
- [x] **Deployment Fase 1 — Hardening Backend & WhiteNoise SPA:** Konfigurasi produksi `backend/config/settings.py`, endpoint `GET /api/v1/health/`, dan penyajian bundle React via WhiteNoise.
- [x] **Deployment Fase 2 — Multi-Stage Dockerfile & Railway Config:** `Dockerfile` (Node 22 + Python 3.13 Slim + Gunicorn) dan `railway.toml`.
- [x] **Deployment Fase 3 — Continuous Integration (`.github/workflows/ci-cd.yml`):** 3-Gate Quality Pipeline otomatis pada setiap `push`/`pull_request` ke `main` (Backend Check & Unit Tests di PostgreSQL terisolasi, Frontend Type-Check & Build, serta Verifikasi Multi-Stage Docker Build).
- [ ] **Deployment Fase 4 — Railway Provisioning, Environment Variables, & Go-Live Verification:** Menghubungkan repository GitHub ke Railway, mengisi variabel produksi, dan verifikasi end-to-end.

---

## 3. Cara Menjalankan Lokal (Development)

Jalankan **2 terminal terpisah** dari root folder `location-intelligence/`:

### Terminal 1 — Backend Django (Port `8000`)
```bash
cd backend
source ../venv/Scripts/activate   # Windows Git Bash (atau: source ../venv/bin/activate di Mac/Linux)
python manage.py runserver
```

### Terminal 2 — Frontend React + Vite (Port `5173`)
```bash
cd frontend
npm install                       # Wajib saat pertama kali setup / pull dependensi baru
npm run dev
```

Akses aplikasi melalui browser di **`http://localhost:5173`**.
