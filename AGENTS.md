# AGENTS.md — Location Intelligence (Single Source of Truth)

Dokumen ini adalah panduan wajib bagi AI coding agent (Neon / Helium / Copilot / Antigravity) sebelum merancang, memodifikasi, atau melakukan review kode di repositori `location-intelligence`.

## 1. Ringkasan Proyek & Stack
- **Monorepo:** `location-intelligence/` (Backend Django + DRF, Frontend React + Vite + TypeScript + Tailwind CSS).
- **Branch Workflow:** `main` (production/CI-CD Railway), feature branches aktif (`feat/report`, `feat/war-room`, `feat/new-store-achievement`).
- **Deployment:** Docker multi-stage build di Railway (*stateless container*, tanpa persistent volume lokal). Semua export file PDF/XLSX diproses *in-memory* menggunakan `BytesIO`.

## 2. Arsitektur Hybrid 3-Database (`backend/config/db_router.py`)
Seluruh routing diatur oleh `HybridDatabaseRouter`:
1. **`default` (SQLite lokal ephemeral):** Hanya untuk tabel sistem internal Django (`admin`, `auth`, `contenttypes`, `sessions`).
2. **`master_toko_db` (Supabase 1 — PostgreSQL + PostGIS):**
   - `accounts`: `User` (auth JWT berbasis `nik` 10-digit)
   - `master_toko`: `Branch`, `StoreLocation`, `StoreProfile`, `FactPnl`, `FactSpdMonthly`, `FactSpdWeekly`, `ResumePerformance`, `FactLease`, `StoreEditRequest`
   - `reports`: `NsaUnderCategory`, `NsaPublishSession`, `NsaUnderStore`, `NsaInvestmentSession`
   - `war_room`: `WarRoomPublishSession`, `WarRoomBranchSession`, `WarRoomStore`
3. **`master_buka_toko_db` (Supabase 2 — PostgreSQL):**
   - `master_buka_toko`: `GrandMap`, `BankUlok`, `Ebt`, `SyncBatchLog`, `MasterBudget`

## 3. Aturan Keras (*Hard Constraints*)
- **Dilarang `ForeignKey` lintas database.** `allow_relation()` hanya mengizinkan relasi dalam DB yang sama.
- **RBAC Hierarki:** Resolusi akses data cabang (`SM -> RLM -> LOCAM -> CABANG`, plus `HO` dengan `assigned_branches`) wajib melalui service RBAC resmi (`resolve_hierarchy_rows(user)`). Endpoint admin/control wajib memakai permission `IsAdminOrSuperadmin`.
- **Stateless I/O:** Jangan menulis file export permanen ke disk container. Gunakan `BytesIO` untuk PDF/XLSX/CSV.
- **Keamanan:** Jangan pernah commit `.env`, `service-account.json`, atau kredensial Supabase/Google Sheets.
- **Standar Kode:** Clean Code, KISS, DRY, YAGNI, SOLID. Selalu terapkan *Inspect Before Write*.

## 4. Peta Routing Backend (`backend/config/urls.py`)
- `/api/v1/health/` — Health check
- `/api/v1/` — `apps.accounts`, `apps.dashboard`, `apps.master_toko`, `apps.master_buka_toko`
- `/api/v1/reports/` — `apps.reports` (New Store Achievement)
- `/api/v1/war-room/` — `apps.war_room` (War Room Executive)
- SPA fallback: `frontend/dist/index.html` untuk semua rute non-`api/`, `static/`, `assets/`.

## 5. CI/CD Quality Gate (`.github/workflows/ci-cd.yml`)
Setiap perubahan wajib lolos verifikasi yang setara dengan 3 gate CI:
1. **Backend:** `cd backend && python manage.py check` dan `python manage.py test apps.accounts apps.dashboard apps.master_toko -v 2` (di CI menggunakan PostgreSQL 16 service).
2. **Frontend:** `cd frontend && npm run build` (TypeScript check + Vite production bundle).
3. **Docker:** Multi-stage `Dockerfile` build berhasil.
