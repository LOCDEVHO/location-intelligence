from io import BytesIO
import requests
from django.conf import settings
from PIL import Image


class WarRoomStorageError(RuntimeError):
    pass


def _get_storage_config() -> tuple[str, str, str]:
    base_url = getattr(settings, "SUPABASE_URL", "").rstrip("/")
    service_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = getattr(settings, "SUPABASE_WAR_ROOM_PHOTOS_BUCKET", "war-room-photos")
    if not base_url or not service_key:
        raise WarRoomStorageError(
            "SUPABASE_URL atau SUPABASE_SERVICE_ROLE_KEY belum dikonfigurasi di settings.py."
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


def compress_image_to_jpeg(uploaded_file, max_width: int = 1280, quality: int = 80) -> bytes:
    """Kompresi foto ke JPEG di memori (~150-250 KB) agar hemat storage & cepat dirender ke PDF."""
    uploaded_file.seek(0)
    with Image.open(uploaded_file) as img:
        if img.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            rgba = img.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            img = bg
        else:
            img = img.convert("RGB")

        if img.width > max_width:
            ratio = max_width / float(img.width)
            new_height = max(1, int(round(img.height * ratio)))
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue()


def upload_war_room_photo(
    publish_date_str: str,
    region: str,
    kdtk: str,
    kind: str,
    uploaded_file,
) -> str:
    """Upload foto ke path yyyy-mm-dd/reg/<kdtk>_<kind>.jpg dengan x-upsert: true."""
    base_url, service_key, bucket = _get_storage_config()
    safe_region = (region or "ALL").strip().replace(" ", "_").upper()
    safe_kdtk = (kdtk or "").strip().upper()
    object_path = f"{publish_date_str}/{safe_region}/{safe_kdtk}_{kind}.jpg"

    jpeg_bytes = compress_image_to_jpeg(uploaded_file)
    url = f"{base_url}/storage/v1/object/{bucket}/{object_path}"
    headers = _auth_headers(
        service_key,
        {
            "Content-Type": "image/jpeg",
            "x-upsert": "true",
        },
    )
    resp = requests.post(url, headers=headers, data=jpeg_bytes, timeout=60)
    if resp.status_code not in (200, 201):
        raise WarRoomStorageError(
            f"Gagal upload foto ke Supabase Storage ({resp.status_code}): {resp.text[:300]}"
        )
    return object_path


def create_signed_photo_url(object_path: str, expires_in: int = 3600) -> str | None:
    """Buat Signed URL sementara untuk preview foto di halaman Upload II.A."""
    if not object_path:
        return None
    try:
        base_url, service_key, bucket = _get_storage_config()
        clean_path = object_path.lstrip("/")
        url = f"{base_url}/storage/v1/object/sign/{bucket}/{clean_path}"
        resp = requests.post(
            url,
            headers=_auth_headers(service_key, {"Content-Type": "application/json"}),
            json={"expiresIn": expires_in},
            timeout=15,
        )
        if resp.status_code == 200:
            signed_rel = resp.json().get("signedURL") or ""
            if signed_rel:
                return f"{base_url}/storage/v1{signed_rel}"
    except Exception:
        return None
    return None

def download_war_room_photo(path: str | None) -> bytes | None:
    """Download bytes foto dari bucket war-room-photos. Return None jika kosong/gagal."""
    clean_path = (path or "").strip().lstrip("/")
    if not clean_path:
        return None
    try:
        base_url, service_key, bucket = _get_storage_config()
        url = f"{base_url}/storage/v1/object/{bucket}/{clean_path}"
        resp = requests.get(url, headers=_auth_headers(service_key), timeout=15)
        if resp.status_code == 200 and resp.content:
            return resp.content
        return None
    except Exception:
        return None
