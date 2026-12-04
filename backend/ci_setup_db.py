import os
import psycopg

db_name = os.environ["MASTER_TOKO_DB_NAME"]
db_user = os.environ["MASTER_TOKO_DB_USER"]
db_pass = os.environ["MASTER_TOKO_DB_PASS"]
db_host = os.environ["MASTER_TOKO_DB_HOST"]
db_port = os.environ["MASTER_TOKO_DB_PORT"]

# Buat database test_test_master_toko (prefix test_ otomatis dari Django Test Runner)
admin_conn = psycopg.connect(
    dbname=db_name,
    user=db_user,
    password=db_pass,
    host=db_host,
    port=db_port,
    autocommit=True,
)
with admin_conn.cursor() as cur:
    cur.execute("DROP DATABASE IF EXISTS test_test_master_toko;")
    cur.execute("CREATE DATABASE test_test_master_toko;")
admin_conn.close()

# Skema produksi-identik Supabase 1 (tanpa tabel sistem auth/contenttypes)
ddl = """
CREATE TABLE IF NOT EXISTS public.resume_performance (
    id BIGSERIAL PRIMARY KEY,
    periode DATE NOT NULL UNIQUE,
    perf NUMERIC(7, 2) NOT NULL,
    updated_by_id BIGINT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.accounts_user (
    nik BIGINT PRIMARY KEY,
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMPTZ NULL,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    username VARCHAR(150) NOT NULL UNIQUE,
    first_name VARCHAR(150) NOT NULL DEFAULT '',
    last_name VARCHAR(150) NOT NULL DEFAULT '',
    email VARCHAR(254) NOT NULL DEFAULT '',
    is_staff BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    date_joined TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    full_name VARCHAR(150) NOT NULL DEFAULT '',
    role VARCHAR(20) NOT NULL DEFAULT 'CABANG',
    manager_id BIGINT NULL REFERENCES public.accounts_user(nik) ON DELETE SET NULL,
    kode_cabang VARCHAR(20) NULL,
    abilities JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS public.accounts_user_groups (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES public.accounts_user(nik) ON DELETE CASCADE,
    group_id INTEGER NOT NULL,
    UNIQUE (user_id, group_id)
);

CREATE TABLE IF NOT EXISTS public.accounts_user_user_permissions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES public.accounts_user(nik) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL,
    UNIQUE (user_id, permission_id)
);
"""

for target_db in (db_name, "test_test_master_toko"):
    conn = psycopg.connect(
        dbname=target_db,
        user=db_user,
        password=db_pass,
        host=db_host,
        port=db_port,
    )
    with conn.cursor() as cur:
        cur.execute(ddl)
    conn.commit()
    conn.close()

print("CI PostgreSQL production-identical schema ready on", db_name, "and test_test_master_toko.")
