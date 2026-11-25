class HybridDatabaseRouter:
    """
    Routing database untuk arsitektur Hybrid 3-DB:
    - default (SQLite): accounts, admin, auth, contenttypes, sessions
    - master_toko_db (Supabase 1): master_toko
    - master_buka_toko_db (Supabase 2): master_buka_toko
    """

    default_apps = {"accounts", "admin", "auth", "contenttypes", "sessions"}

    def db_for_read(self, model, **hints):
        app_label = model._meta.app_label
        if app_label in self.default_apps:
            return "default"
        if app_label == "master_toko":
            return "master_toko_db"
        if app_label == "master_buka_toko":
            return "master_buka_toko_db"
        return "default"

    def db_for_write(self, model, **hints):
        return self.db_for_read(model, **hints)

    def allow_relation(self, obj1, obj2, **hints):
        db1 = self.db_for_read(obj1)
        db2 = self.db_for_read(obj2)
        if db1 and db2:
            return db1 == db2
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label in self.default_apps:
            return db == "default"
        if app_label == "master_toko":
            return db == "master_toko_db"
        if app_label == "master_buka_toko":
            return db == "master_buka_toko_db"
        return db == "default"