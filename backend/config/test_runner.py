from django.db import connections
from django.test import SimpleTestCase
from django.test.runner import DiscoverRunner


UNMANAGED_TABLES_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS resume_performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        periode DATE NOT NULL UNIQUE,
        perf NUMERIC(7, 2) NOT NULL,
        updated_by_id BIGINT NULL,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS accounts_user (
        nik BIGINT PRIMARY KEY,
        password VARCHAR(128) NOT NULL,
        last_login TIMESTAMP NULL,
        is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
        username VARCHAR(150) NOT NULL UNIQUE,
        first_name VARCHAR(150) NOT NULL DEFAULT '',
        last_name VARCHAR(150) NOT NULL DEFAULT '',
        email VARCHAR(254) NOT NULL DEFAULT '',
        is_staff BOOLEAN NOT NULL DEFAULT FALSE,
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        date_joined TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        full_name VARCHAR(150) NOT NULL DEFAULT '',
        role VARCHAR(20) NOT NULL DEFAULT 'CABANG',
        manager_id BIGINT NULL REFERENCES accounts_user(nik) ON DELETE SET NULL,
        kode_cabang VARCHAR(20) NULL,
        assigned_branches TEXT NOT NULL DEFAULT '[]',
        abilities TEXT NOT NULL DEFAULT '{}'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS accounts_user_groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id BIGINT NOT NULL REFERENCES accounts_user(nik) ON DELETE CASCADE,
        group_id INTEGER NOT NULL,
        UNIQUE (user_id, group_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS accounts_user_user_permissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id BIGINT NOT NULL REFERENCES accounts_user(nik) ON DELETE CASCADE,
        permission_id INTEGER NOT NULL,
        UNIQUE (user_id, permission_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nsa_under_category (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name VARCHAR(120) NOT NULL UNIQUE,
        sort_order INTEGER NOT NULL DEFAULT 0,
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nsa_publish_session (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        published_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        published_by_nik BIGINT NOT NULL,
        bulan_go_list TEXT NOT NULL DEFAULT '[]',
        periode_evaluasi DATE NULL,
        periode_spd_monthly DATE NOT NULL,
        periode_spd_weekly DATE NULL,
        periode_spd_weekly_list TEXT NOT NULL DEFAULT '[]',
        periode_pnl DATE NOT NULL,
        artifact_status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
        pdf_storage_path VARCHAR(255) NULL,
        xlsx_storage_path VARCHAR(255) NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nsa_under_store (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id BIGINT NOT NULL REFERENCES nsa_publish_session(id) ON DELETE CASCADE,
        cabang VARCHAR(30) NOT NULL,
        kdtk VARCHAR(30) NOT NULL,
        nama_toko VARCHAR(200) NOT NULL,
        tgl_go DATE NULL,
        spdrab NUMERIC(18, 2) NOT NULL DEFAULT 0,
        spd NUMERIC(18, 2) NOT NULL DEFAULT 0,
        perf_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
        range_bucket VARCHAR(5) NOT NULL,
        cat VARCHAR(10) NOT NULL DEFAULT 'UNDER',
        pnl NUMERIC(18, 2) NULL,
        category_id BIGINT NULL REFERENCES nsa_under_category(id) ON DELETE SET NULL,
        penjelasan_action_plan TEXT NOT NULL DEFAULT '',
        updated_by_nik BIGINT NULL,
        updated_at TIMESTAMP NULL,
        UNIQUE (session_id, kdtk)
    )
    """,
    """
CREATE TABLE IF NOT EXISTS branch (
    branch_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    region VARCHAR(50) NULL
)
""",
"""
CREATE TABLE IF NOT EXISTS store_location (
    loc_id VARCHAR(30) PRIMARY KEY,
    branch_id VARCHAR(20) NOT NULL REFERENCES branch(branch_id),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    province VARCHAR(100) NULL,
    regency VARCHAR(100) NULL,
    district VARCHAR(100) NULL,
    village VARCHAR(100) NULL,
    alamat TEXT NULL,
    kelurahan VARCHAR(100) NULL,
    kecamatan VARCHAR(100) NULL,
    kota VARCHAR(100) NULL,
    provinsi VARCHAR(100) NULL,
    latitude DOUBLE PRECISION NULL,
    longitude DOUBLE PRECISION NULL,
    tglbuka DATE NULL,
    tgltutup DATE NULL,
    tokotutup VARCHAR(100) NULL,
    updated_by_id BIGINT NULL,
    updated_at TIMESTAMP NULL
)
""",
"""
CREATE TABLE IF NOT EXISTS store_profile (
    kdtk VARCHAR(20) PRIMARY KEY,
    loc_id VARCHAR(30) NOT NULL REFERENCES store_location(loc_id),
    predecessor VARCHAR(20) NULL,
    kdtk_old VARCHAR(20) NULL,
    branch_name VARCHAR(150) NULL,
    dc VARCHAR(50) NULL,
    store_name VARCHAR(200) NOT NULL,
    store_format VARCHAR(50) NULL,
    store_type VARCHAR(50) NULL,
    class VARCHAR(50) NULL,
    subclass VARCHAR(50) NULL,
    domain VARCHAR(100) NULL,
    subdomain VARCHAR(100) NULL,
    socioclass VARCHAR(50) NULL,
    spdrab NUMERIC(18, 2) NULL,
    spdrab_dry NUMERIC(18, 2) NULL,
    spdrab_coffee NUMERIC(18, 2) NULL,
    spdrab_noncoffee NUMERIC(18, 2) NULL,
    tglbuka DATE NULL,
    tglpkm DATE NULL,
    tgltutup DATE NULL,
    modis INTEGER NULL,
    cooler INTEGER NULL,
    updated_by_id BIGINT NULL,
    updated_at TIMESTAMP NULL,
    is_current BOOLEAN NOT NULL DEFAULT TRUE
)
""",
    """
    CREATE TABLE IF NOT EXISTS fact_lease (
        kdtk VARCHAR(20) NOT NULL,
        awal_periode_sewa DATE NOT NULL,
        estimasi_opsi DATE NULL,
        akhir_periode_sewa DATE NULL,
        ppn DOUBLE PRECISION NULL,
        total_investasi_pph DOUBLE PRECISION NULL,
        total_investasi_pph_ppn DOUBLE PRECISION NULL,
        nilai_sipil DOUBLE PRECISION NULL,
        ebitda_investasi DOUBLE PRECISION NULL,
        payback NUMERIC(10, 2) NULL,
        jenis_bangunan VARCHAR(100) NULL CHECK (jenis_bangunan IS NULL OR jenis_bangunan IN ('BOT/Tanah kosong', 'Ruang usaha', 'Ruko/Rukan', 'Rumah tinggal')),
        kepemilikan VARCHAR(50) NULL CHECK (kepemilikan IS NULL OR kepemilikan IN ('Landlord', 'Indomaret')),
        sewa_per_tahun DOUBLE PRECISION NULL,
        sewa_murah DOUBLE PRECISION NULL,
        sewa_wajar DOUBLE PRECISION NULL,
        sewa_mahal DOUBLE PRECISION NULL,
        sipil_murah DOUBLE PRECISION NULL,
        sipil_wajar DOUBLE PRECISION NULL,
        sipil_mahal DOUBLE PRECISION NULL,
        is_current BOOLEAN NOT NULL DEFAULT TRUE,
        PRIMARY KEY (kdtk, awal_periode_sewa)
    )
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_lease_kdtk_current
        ON fact_lease (kdtk)
        WHERE is_current = TRUE
    """,
    """
    CREATE TABLE IF NOT EXISTS store_edit_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kdtk VARCHAR(20) NOT NULL,
        loc_id VARCHAR(50) NULL,
        store_name VARCHAR(200) NULL,
        branch_id VARCHAR(20) NOT NULL,
        requester_role VARCHAR(20) NOT NULL,
        requested_by_nik BIGINT NOT NULL,
        requested_by_name VARCHAR(150) NULL,
        requested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(20) NOT NULL DEFAULT 'REQUESTED' CHECK (
            status IN ('REQUESTED', 'ALLOWED', 'EDITED', 'PUBLISHED', 'REJECTED', 'REVERTED')
        ),
        before_snapshot TEXT NULL,
        draft_payload TEXT NULL,
        changed_fields TEXT NULL,
        reviewed_by_nik BIGINT NULL,
        reviewed_by_name VARCHAR(150) NULL,
        reviewed_at TIMESTAMP NULL,
        submitted_at TIMESTAMP NULL,
        published_by_nik BIGINT NULL,
        published_by_name VARCHAR(150) NULL,
        published_at TIMESTAMP NULL,
        rejection_reason TEXT NULL,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_active_store_edit_request_per_kdtk
        ON store_edit_requests (kdtk)
        WHERE status IN ('REQUESTED', 'ALLOWED', 'EDITED')
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_store_edit_req_branch_status
        ON store_edit_requests (branch_id, status, requested_at DESC)
    """,
]


class HybridMultiDbTestRunner(DiscoverRunner):
    def build_suite(self, test_labels=None, **kwargs):
        suite = super().build_suite(test_labels=test_labels, **kwargs)
        for test in suite:
            cls = test.__class__
            if issubclass(cls, SimpleTestCase) and getattr(cls, "databases", None) != "__all__":
                cls.databases = "__all__"
        return suite

    def setup_databases(self, **kwargs):
        old_config = super().setup_databases(**kwargs)
        conn = connections["master_toko_db"]
        is_postgres = conn.vendor == "postgresql"
        with conn.cursor() as cur:
            for stmt in UNMANAGED_TABLES_STATEMENTS:
                ddl = stmt.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY") if is_postgres else stmt
                cur.execute(ddl)
        return old_config
