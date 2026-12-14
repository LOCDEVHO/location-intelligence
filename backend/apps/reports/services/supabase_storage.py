import requests
from django.conf import settings


class SupabaseStorageError(RuntimeError):
    pass


def _get_storage_config() -> tuple[str, str, str]:
    base_url = getattr(settings, "SUPABASE_URL", "").rstrip("/")
    service_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = getattr(settings, "SUPABASE_NSA_BUCKET", "nsa-reports-artifacts")
    if not base_url or not service_key:
        raise SupabaseStorageError(
            "SUPABASE_URL atau SUPABASE_SERVICE_ROLE_KEY belum dikonfigurasi."
        )
    return base_url, service_key, bucket


def _auth_headers(service_key: str, extra: dict | None = None) -> dict:
    headers = {
        "Authorization": f"Bearer {service_key}",
        "apikey": service_key,
    }
    if extra:
        headers.update(extra)
    return headers


def upload_nsa_artifact(path: str, data: bytes, content_type: str) -> str:
    base_url, service_key, bucket = _get_storage_config()
    clean_path = path.lstrip("/")
    url = f"{base_url}/storage/v1/object/{bucket}/{clean_path}"
    headers = _auth_headers(
        service_key,
        {
            "Content-Type": content_type,
            "x-upsert": "true",
        },
    )
    resp = requests.post(url, headers=headers, data=data, timeout=60)
    if resp.status_code not in (200, 201):
        raise SupabaseStorageError(
            f"Gagal upload ke Supabase Storage ({resp.status_code}): {resp.text[:300]}"
        )
    return clean_path


def download_nsa_artifact(path: str) -> bytes:
    base_url, service_key, bucket = _get_storage_config()
    clean_path = path.lstrip("/")
    url = f"{base_url}/storage/v1/object/{bucket}/{clean_path}"
    resp = requests.get(url, headers=_auth_headers(service_key), timeout=60)
    if resp.status_code != 200:
        raise SupabaseStorageError(
            f"Gagal download dari Supabase Storage ({resp.status_code}): {resp.text[:300]}"
        )
    return resp.content


def delete_nsa_artifacts(paths: list[str]) -> None:
    clean_paths = [p.lstrip("/") for p in paths if p]
    if not clean_paths:
        return
    try:
        base_url, service_key, bucket = _get_storage_config()
        url = f"{base_url}/storage/v1/object/{bucket}"
        requests.delete(
            url,
            headers=_auth_headers(service_key, {"Content-Type": "application/json"}),
            json={"prefixes": clean_paths},
            timeout=30,
        )
    except Exception:
        pass
