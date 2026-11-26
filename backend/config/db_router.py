class HybridDatabaseRouter:
    """
    Routing database untuk arsitektur Hybrid 3-DB:
    - default (SQLite): accounts, admin, auth, contenttypes, sessions, serta master_toko.ResumePerformance
    - master_toko_db (Supabase 1): seluruh model master_toko lainnya (managed = False)
    - master_buka_toko_db (Supabase 2): master_buka_toko
    """

    default_apps = {"accounts", "admin", "auth", "contenttypes", "sessions"}
    default_master_toko_models = {"resumeperformance"}

    def _get_target_db(self, app_label: str, model_name: str | None = None) -> str:
        if app_label in self.default_apps:
            return "default"
        if app_label == "master_toko":
            if model_name and model_name.lower() in self.default_master_toko_models:
                return "default"
            return "master_toko_db"
        if app_label == "master_buka_toko":
            return "master_buka_toko_db"
        return "default"

    def db_for_read(self, model, **hints):
        return self._get_target_db(model._meta.app_label, model._meta.model_name)

    def db_for_write(self, model, **hints):
        return self._get_target_db(model._meta.app_label, model._meta.model_name)

    def allow_relation(self, obj1, obj2, **hints):
        db1 = self.db_for_read(obj1)
        db2 = self.db_for_read(obj2)
        if db1 and db2:
            return db1 == db2
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        target_db = self._get_target_db(app_label, model_name)
        return db == target_db