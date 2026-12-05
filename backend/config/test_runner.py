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
