# ROADMAP.md — Status & Pengembangan Location Intelligence

*Terakhir disinkronkan dari branch `feat/report` (`c297695`) dan `main` (`9bb2c27`).*

## 1. Modul Aktif / Sudah Live (`[x]`)
- **Auth & Akun (`/accounts/*`, `/login`):** Login JWT berbasis NIK, Settings, Master Akun (`UsersPage`).
- **Dashboard Toko Baru (`/dashboard/*`):**
  - `Home` (`/dashboard/resume`)
  - `Overview` (`/dashboard/overview`)
  - `Breakdown` (`/dashboard/breakdown`)
  - `Trend` (`/dashboard/trend`)
  - `Drilldown Store List` (`/dashboard/drilldown`, `/dashboard/drilldown-stores`)
- **Buka Toko — Menu (`/buka-toko/*`):**
  - `EBT` (`/buka-toko/ebt`)
  - `Pivot EBT` (`/buka-toko/pivot-ebt`)
  - `Grand Map` (`/buka-toko/grand-map`)
- **Store Analysis (`/store-analysis/*`):**
  - `Store Overview` (`/store-analysis/overview`)
  - `Store Detail` (`/store-analysis/overview/:kdtk`)
- **Administrator — Master Toko (`/master-toko/admin/*`):**
  - `Edit Master Toko`, `Upload Toko Baru`, `Upload Toko Tutup`, `Upload Mutasi KDTK`
  - `Approval Edit Toko` (`/master-toko/admin/approval`, `/:requestId`, `/store/:kdtk/edit`)
  - `Trend New Store` (`/master-toko/admin/trend-new-store`)
  - `Master SPD` (Monthly & Weekly), `Master PNL`
- **Administrator — Master Buka Toko (`/master-buka-toko/*`):**
  - `Grand Map` (`/master-buka-toko/gm`)
  - `Bank ULOK` (`/master-buka-toko/bank-ulok`)
  - `Estimasi Buka Toko` (`/master-buka-toko/ebt`)
  - Script sinkronisasi: `scripts/sync_master_buka_toko.py`
- **Report — War Room (`/reports/war-room/*`):** *(sudah merge ke `main`)*
  - `Control`, `Store List`, `Store Upload`, `Reports` (PDF/XLSX export)

## 2. Sedang Dikerjakan (`[~]`)
- **Report — New Store Achievement (`feat/report`, `/reports/new-store-achievement/*`):**
  - RBAC `IsAdminOrSuperadmin` pada investment endpoints (`c297695`).
  - Integrasi & penyempurnaan `Control`, `Under Stores`, `Report` (PDF/XLSX).

## 3. Backlog / Masih `UnderMaintenancePage` (`[ ]`)
Daftar rute yang saat ini masih menampilkan placeholder di `frontend/src/App.tsx`:
- **Buka Toko (Menu):** `/buka-toko/bank-ulok`
- **Store Analysis:**
  - `/store-analysis/ppac` (PPAC)
  - `/store-analysis/area-coverage` (Area Coverage & Catchment Analysis)
  - `/store-analysis/traffic-counter` (Traffic Counter & Footfall Analytics)
- **Administrator:**
  - `/master-buka-toko/budget` (Master Budget Buka Toko)
  - `/admin/perpanjangan-tutup` (Master Perpanjangan & Tutup Toko)
- **Report:**
  - `/reports/new-store-achievement/ppt-builder` (PPT Builder)
  - `/reports/kpi` (Report Key Performance Indicator)
