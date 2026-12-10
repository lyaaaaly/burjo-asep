"""
storage.py - LAPISAN DATA Burjo Asep POS
=========================================
Semua baca/tulis data lewat file ini. Saat ini datanya disimpan sebagai file JSON di folder ./data
(tidak hilang saat browser di-refresh, dipakai bersama oleh kasir & admin).

>>> Nanti saat disambungkan ke database (MySQL / PostgreSQL / SQLite / Firebase):
    cukup ganti ISI fungsi get_xxx / save_xxx di bawah. app.py & accounting.py tidak perlu diubah.

Struktur data (sama dengan versi HTML admin, jadi mudah digabung):
  product : {id, name, category, price, hpp, stock, emoji, image}
  order   : {id, invoiceNo, cashierId, customerName, orderType, tableNum, paymentMethod,
             cashReceived, change, items[{id,name,qty,price,hpp,note}], subtotal, tax,
             discount, total, totalHpp, timestamp}
  journal : {id, date, ref, type(sales|purchase|opening|general), cashierId?, memo,
             meta?, lines[{acc,d,c}]}
  user    : {id, password, role(admin|kasir)}
"""
from __future__ import annotations

import base64
import copy
import io
import json
import os
import tempfile
import threading
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent / "data"
IMG_DIR = BASE / "images"      # foto produk
ASSET_DIR = BASE / "assets"    # gambar pengaturan (mis. latar login)
for _d in (BASE, IMG_DIR, ASSET_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Dipakai agar dua kasir yang bayar bersamaan tidak saling menimpa data.
LOCK = threading.RLock()

_FILES = {
    "products": "products.json",
    "orders": "orders.json",
    "journals": "journals.json",
    "archive": "journal_archive.json",
    "users": "users.json",
    "settings": "settings.json",
}

DEFAULT_CATEGORIES = ["Makanan Utama", "Olahan Mie", "Bubur & Snack", "Minuman Segar"]

DEFAULT_PRODUCTS = [
    {"id": "p1", "name": "Nasi Telur Dadar", "category": "Makanan Utama", "price": 12000, "hpp": 7000, "stock": 50, "emoji": "🍳", "image": ""},
    {"id": "p2", "name": "Nasi Ayam Goreng", "category": "Makanan Utama", "price": 18000, "hpp": 11000, "stock": 40, "emoji": "🍗", "image": ""},
    {"id": "p3", "name": "Nasi Orek Tempe", "category": "Makanan Utama", "price": 10000, "hpp": 5500, "stock": 40, "emoji": "🍛", "image": ""},
    {"id": "p4", "name": "Indomie Rebus Telur", "category": "Olahan Mie", "price": 12000, "hpp": 7500, "stock": 60, "emoji": "🍜", "image": ""},
    {"id": "p5", "name": "Indomie Goreng Spesial", "category": "Olahan Mie", "price": 13000, "hpp": 8000, "stock": 60, "emoji": "🍝", "image": ""},
    {"id": "p6", "name": "Mie Kuah Pedas", "category": "Olahan Mie", "price": 11000, "hpp": 6500, "stock": 50, "emoji": "🌶️", "image": ""},
    {"id": "p7", "name": "Bubur Kacang Hijau", "category": "Bubur & Snack", "price": 8000, "hpp": 4000, "stock": 30, "emoji": "🥣", "image": ""},
    {"id": "p8", "name": "Bubur Ketan Hitam", "category": "Bubur & Snack", "price": 8000, "hpp": 4000, "stock": 30, "emoji": "🍚", "image": ""},
    {"id": "p9", "name": "Gorengan (3 pcs)", "category": "Bubur & Snack", "price": 5000, "hpp": 2500, "stock": 4, "emoji": "🍤", "image": ""},
    {"id": "p10", "name": "Es Teh Manis", "category": "Minuman Segar", "price": 4000, "hpp": 1500, "stock": 100, "emoji": "🧋", "image": ""},
    {"id": "p11", "name": "Es Jeruk", "category": "Minuman Segar", "price": 6000, "hpp": 2500, "stock": 80, "emoji": "🍊", "image": ""},
    {"id": "p12", "name": "Kopi Susu", "category": "Minuman Segar", "price": 8000, "hpp": 4000, "stock": 60, "emoji": "☕", "image": ""},
]
DEFAULT_USERS = [
    {"id": "admin", "password": "123", "role": "admin"},
    {"id": "kasir", "password": "123", "role": "kasir"},
]
DEFAULT_SETTINGS = {"store_name": "BURJO ASEP", "login_bg": ""}

_DEFAULTS = {
    "products": DEFAULT_PRODUCTS, "orders": [], "journals": [], "archive": [],
    "users": DEFAULT_USERS, "settings": DEFAULT_SETTINGS,
}

# ---------------------------------------------------------------- Supabase (PostgreSQL)
import psycopg2
from psycopg2.extras import Json

_conn = None


def _db_url() -> str:
    try:
        import streamlit as st
        return st.secrets["DATABASE_URL"]
    except Exception:
        url = os.environ.get("DATABASE_URL")
        if url:
            return url
        raise RuntimeError("DATABASE_URL belum diisi di .streamlit/secrets.toml")


def _connect():
    global _conn
    if _conn is None or _conn.closed:
        _conn = psycopg2.connect(_db_url(), connect_timeout=10)
        _conn.autocommit = True
    return _conn


def _run(sql: str, params=(), fetch: bool = False):
    """Jalankan SQL. Kalau koneksi putus (idle di pooler), sambung ulang sekali lalu coba lagi."""
    global _conn
    with LOCK:
        for attempt in (1, 2):
            try:
                cur = _connect().cursor()
                try:
                    cur.execute(sql, params)
                    return cur.fetchone() if fetch else None
                finally:
                    cur.close()
            except (psycopg2.OperationalError, psycopg2.InterfaceError):
                try:
                    _conn.close()
                except Exception:
                    pass
                _conn = None
                if attempt == 2:
                    raise


def exists(name: str) -> bool:
    return _run("select 1 from kv_store where key = %s", (name,), fetch=True) is not None


def _write(name: str, data) -> None:
    _run("""insert into kv_store(key, value) values (%s, %s)
            on conflict (key) do update set value = excluded.value, updated_at = now()""",
         (name, Json(data)))


def _read(name: str):
    row = _run("select value from kv_store where key = %s", (name,), fetch=True)
    if row is None:
        default = _DEFAULTS[name]
        _write(name, default)
        return copy.deepcopy(default)
    return row[0]

# ---------------------------------------------------------------- API data
def get_products() -> list:
    return _read("products")


def save_products(data: list) -> None:
    _write("products", data)


def get_orders() -> list:
    return _read("orders")


def save_orders(data: list) -> None:
    _write("orders", data)


def get_journals() -> list:
    return _read("journals")


def save_journals(data: list) -> None:
    _write("journals", data)


def get_archive() -> list:
    return _read("archive")


def save_archive(data: list) -> None:
    _write("archive", data)


def get_users() -> list:
    return _read("users")


def save_users(data: list) -> None:
    _write("users", data)


def get_settings() -> dict:
    return {**DEFAULT_SETTINGS, **_read("settings")}


def save_settings(data: dict) -> None:
    _write("settings", data)


# ---------------------------------------------------------------- gambar
def process_image(raw: bytes, size=(600, 450), quality=82) -> bytes:
    """Rapikan gambar upload: putar sesuai EXIF, potong tengah ke rasio `size`, kecilkan, simpan JPEG."""
    from PIL import Image, ImageOps

    im = Image.open(io.BytesIO(raw))
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
    im = ImageOps.fit(im, size, resample)
    out = io.BytesIO()
    im.save(out, "JPEG", quality=quality, optimize=True)
    return out.getvalue()


# ---------------------------------------------------------------- Supabase Storage (foto)
BUCKET = "product-images"
_sb = None
_img_cache: dict = {}   # path -> bytes, supaya foto tidak diunduh ulang setiap rerun


def _supabase():
    global _sb
    if _sb is None:
        try:
            import streamlit as st
            url, key = st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
        except Exception:
            url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY")
        if not url or not key:
            raise RuntimeError("SUPABASE_URL / SUPABASE_KEY belum diisi di .streamlit/secrets.toml")
        from supabase import create_client
        _sb = create_client(url, key)
    return _sb


def _safe_ref(ref: str) -> bool:
    return bool(ref) and not ref.startswith(("data:", "/")) and ".." not in ref


def save_image(raw: bytes, prefix: str, folder: Path = IMG_DIR, size=(600, 450), quality=82) -> str:
    """Olah gambar lalu unggah ke Supabase Storage. Mengembalikan path, mis. 'images/p1-1712.jpg'."""
    data = process_image(raw, size, quality)
    ref = f"{folder.name}/{prefix}-{int(time.time() * 1000)}.jpg"
    _supabase().storage.from_(BUCKET).upload(
        ref, data, {"content-type": "image/jpeg", "upsert": "true"})
    _img_cache[ref] = data
    return ref


def delete_image(ref: str) -> None:
    if not _safe_ref(ref):
        return
    try:
        _supabase().storage.from_(BUCKET).remove([ref])
    except Exception:
        pass
    _img_cache.pop(ref, None)


def image_bytes(ref: str):
    """Isi gambar dari cache, Supabase Storage, file lokal lama, atau data-URL."""
    if not ref:
        return None
    try:
        if ref.startswith("data:"):
            head, _, body = ref.partition(",")
            if "base64" in head and "svg" not in head:
                return base64.b64decode(body)
            return None
        if not _safe_ref(ref):
            return None
        if ref in _img_cache:
            return _img_cache[ref]
        try:
            data = _supabase().storage.from_(BUCKET).download(ref)
            if data:
                _img_cache[ref] = data
                return data
        except Exception:
            pass
        p = (BASE / ref).resolve()          # cadangan: file lokal lama
        if BASE.resolve() in p.parents and p.is_file():
            return p.read_bytes()
    except Exception:
        pass
    return None

def new_id(prefix: str) -> str:
    return f"{prefix}{int(time.time() * 1000)}"