# Location Intelligence Dashboard

Web dashboard analitik performa toko dan pemetaan lokasi berbasis Django dan PostgreSQL (Supabase).

## Prasyarat
- Python 3.10 atau lebih baru
- Git
- Kredensial akses database Supabase (minta file `.env` dari pemilik repositori)

## Struktur Project
```text
location_intelligence/
├── accounts/               # Manajemen autentikasi & role-based access (SM, RLM, LOCAM, LOCMAN, HO)
├── dashboard_master/       # Modul utama analitik performa toko, SPD, dan P&L
├── location_intelligence/  # Konfigurasi utama Django (settings, urls, wsgi)
├── templates/              # Template HTML antarmuka dashboard
├── manage.py               # Entry point CLI Django
├── requirements.txt        # Daftar dependensi Python
└── .env                    # Konfigurasi environment variables (tidak di-push ke GitHub)
```

## Cara Menjalankan Project (Local Setup)

1. **Clone repositori ini**
   ```bash
   git clone [https://github.com/LOCDEVHO/location-intelligence](https://github.com/LOCDEVHO/location-intelligence)
   cd location-intelligence
   ```

2. **Buat dan aktifkan Virtual Environment**
   - **Windows (Command Prompt / CMD):**
     ```cmd
     py -m venv venv
     venv\Scripts\activate
     ```
   - **Windows (Git Bash) / Linux / macOS:**
     ```bash
     python -m venv venv
     source venv/bin/activate
     ```
   *(Pastikan muncul tanda `(venv)` di awal baris terminal sebelum lanjut ke langkah berikutnya).*

3. **Install semua dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Konfigurasi Environment Variables (`.env`)**
   Buat file baru bernama `.env` di folder utama project (sejajar dengan file `manage.py`), lalu isi dengan kredensial database yang diberikan oleh pemilik repositori:
   ```env
   SECRET_KEY=isi_secret_key_django
   DEBUG=True
   DB_NAME=postgres
   DB_USER=postgres.xxxx
   DB_PASSWORD=password_supabase
   DB_HOST=aws-0-ap-southeast-1.pooler.supabase.com
   DB_PORT=6543
   ```
   *(Catatan: Jika `settings.py` menggunakan format `DATABASE_URL`, sesuaikan variabel di dalam `.env` mengikuti struktur yang ada di `location_intelligence/settings.py`).*

5. **Jalankan Development Server**
   Karena database menggunakan schema Supabase yang sudah ada (*managed = False*), tidak perlu menjalankan `migrate`. Langsung jalankan server:
   ```bash
   py manage.py runserver
   ```
   Buka browser dan akses `http://127.0.0.1:8000/`.

## Alur Kerja Kolaborasi (Git Workflow)
Agar tidak terjadi konflik kode saat mengerjakan project bersama atau berpindah perangkat:
1. Selalu jalankan `git pull origin main` sebelum mulai menulis kode baru.
2. Setelah selesai melakukan perubahan:
   ```bash
   git add .
   git commit -m "deskripsi singkat perubahan yang dilakukan"
   git push origin main
   ```
3. **Penting:** Jangan pernah meng-upload file `.env` atau folder `venv/` ke dalam repositori.