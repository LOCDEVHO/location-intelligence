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

## 3. Aturan Keras (*Hard Constraints*) & Pre-Flight Guardrail
Sebelum lanjut ke fase eksekusi berikutnya, wajib lolos 4 guardrail ini:
- **Isolasi 3-DB:** Dilarang membuat `ForeignKey` lintas database (`allow_relation()` hanya mengizinkan relasi dalam DB yang sama).
- **RBAC Hierarki:** Resolusi akses data cabang (`SM -> RLM -> LOCAM -> CABANG`, plus `HO` dengan `assigned_branches`) wajib melalui service resmi (`resolve_hierarchy_rows(user)`). Endpoint admin/control wajib memakai permission `IsAdminOrSuperadmin`.
- **Stateless I/O:** Jangan menulis file export permanen ke disk container. Gunakan `BytesIO` untuk PDF/XLSX/CSV.
- **Keamanan Secret:** Pastikan `.env`, `service-account.json`, atau kredensial Supabase/Google Sheets tidak pernah ikut tersentuh atau di-commit.
- **Standar Kode:** Clean Code, KISS, DRY, YAGNI, SOLID. Selalu terapkan *Inspect Before Write*.

## 4. Peta Routing Backend (`backend/config/urls.py`)
- `/api/v1/health/` — Health check
- `/api/v1/` — `apps.accounts`, `apps.dashboard`, `apps.master_toko`, `apps.master_buka_toko`
- `/api/v1/reports/` — `apps.reports` (New Store Achievement)
- `/api/v1/war-room/` — `apps.war_room` (War Room Executive)
- SPA fallback: `frontend/dist/index.html` untuk semua rute non-`api/`, `static/`, `assets/`.

## 5. Alur Revisi Wajib (SOP Eksekusi)
Setiap siklus fitur/revisi wajib mengikuti 5 tahap berurutan:
1. **Analisis & Inventaris Awal:** Petakan kebutuhan, daftar file terdampak, dan kontrak perubahan singkat.
2. **Inspeksi & Finalisasi Inventaris:** Baca file target (dan dependensi langsungnya), koreksi/tambah inventaris, tandai blocker 3-DB/RBAC.
   - **Format Inventaris Wajib:** Setiap item minimal memuat:
     `path | layer (backend/frontend/scripts) | DB target (jika ada) | jenis ubahan (edit/add/verify) | risiko/dampak`
3. **Rencana Fase & Eksekusi Berurutan:** Pecah ke fase kecil (mis. kontrak/model → service/API/RBAC → UI/integrasi), eksekusi satu per satu sambil menjalankan **Pre-Flight Guardrail**.
4. **Verifikasi Tanpa Bypass:** Tulis/perbarui test skenario + jalankan check/test backend & build frontend (0 silent error, 0 skip/xfail tersembunyi).
5. **UAT Lokal (User):** Uji alur utama + kasus gagal sesuai checklist Handoff UAT → laporkan temuan untuk siklus revisi berikutnya.

## 6. Strategi Verifikasi & CI/CD Quality Gate (`.github/workflows/ci-cd.yml`)
Pisahkan dengan tegas antara:
- **Unit / Regression Tests (Django Test Suite):** Terstruktur & terfokus sesuai skenario revisi (normal + negative/edge cases), **tanpa `skip`/`xfail` diam-diam**.
  - Perintah: `cd backend && python manage.py test apps.accounts apps.dashboard apps.master_toko -v 2` (plus app terkait revisi seperti `apps.reports` / `apps.war_room`).
- **Smoke / Integration Check:**
  1. **Backend:** `cd backend && python manage.py check`
  2. **Frontend:** `cd frontend && npm run build` (TypeScript check + Vite production bundle).
  3. **Docker (bila relevan):** Multi-stage `Dockerfile` build berhasil.

## 7. Format Handoff UAT Lokal (Wajib di Akhir Siklus)
Setiap kali selesai verifikasi teknis, sertakan checklist singkat berikut untuk pengujian lokal user:
- **Env / DB yang dipakai:** (mis. lokal SQLite test / staging `master_toko_db`)
- **Akun / Role uji RBAC:** (mis. `SUPERADMIN`, `ADMIN`, `SM`/`RLM`/`LOCAM`/`CABANG`)
- **Skenario negatif:** Uji respons `401` (unauthenticated), `403` (unauthorized role/branch), dan `400` (payload/filter invalid)
- **Expected output export (bila ada):** Pastikan file PDF/XLSX/CSV terunduh valid via `BytesIO` dan isi angka/format sesuai aturan
