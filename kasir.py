"""
Burjo Asep POS - Kasir (versi Streamlit)
Jalankan dengan:  streamlit run app.py
Data disimpan di folder ./data (file JSON), jadi tidak hilang saat browser di-refresh.

Butuh: pip install streamlit pandas   (disarankan Streamlit >= 1.40)
"""
import json
import random
from datetime import datetime, date
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Burjo Asep POS - Kasir", page_icon="🍜", layout="wide")

# ========== 0. TEMA WARNA ==========
C_BUTTER = "#FFF2B2"   # Buttercup Sky
C_DEWY = "#A8C6E7"     # Dewy Blue
C_SUN = "#FFE08A"      # Sunwashed
C_CLOUD = "#FFF7D6"    # Cloud Puff
C_MORNING = "#7FA8D6"  # Morning Breeze
C_INK = "#2F4B6E"      # biru tua (turunan Morning Breeze) agar teks mudah dibaca

BASE_CSS = f":root{{--butter:{C_BUTTER};--dewy:{C_DEWY};--sun:{C_SUN};--cloud:{C_CLOUD};--morning:{C_MORNING};--ink:{C_INK};}}" + """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-family: 'Poppins', sans-serif; }
.stApp { background: linear-gradient(180deg, var(--cloud) 0%, var(--butter) 100%); color: var(--ink); }
[data-testid="stHeader"] { background: transparent; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp label { color: var(--ink); }

/* Judul */
.brand { text-align:center; font-weight:800; font-size:64px; letter-spacing:2px; line-height:1.1;
  color: var(--sun); -webkit-text-stroke: 3px #fff; paint-order: stroke fill;
  text-shadow: 0 4px 8px rgba(127,168,214,.55); margin: 0 0 18px 0; }
.brand-sm { font-weight:800; font-size:34px; letter-spacing:1px; color: var(--morning);
  -webkit-text-stroke: 2px #fff; paint-order: stroke fill;
  text-shadow: 0 3px 6px rgba(168,198,231,.7); }

/* Tombol */
[data-testid^="stBaseButton-primary"] { background: var(--morning); color:#fff; border:none;
  border-radius:12px; font-weight:600; box-shadow: 0 3px 8px rgba(127,168,214,.45); }
[data-testid^="stBaseButton-primary"]:hover { background:#6592c4; color:#fff; }
[data-testid^="stBaseButton-secondary"] { background: var(--sun); color: var(--ink); border:none;
  border-radius:12px; font-weight:600; }
[data-testid^="stBaseButton-secondary"]:hover { background: var(--butter); color: var(--ink); }
[data-testid^="stBaseButton-"]:disabled { opacity:.5; }

/* Input */
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {
  background:#fff !important; border:1px solid var(--dewy) !important; border-radius:12px !important; }
div[data-baseweb="input"] input { color: var(--ink); }

/* Tab */
button[data-baseweb="tab"] { color: var(--ink); font-weight:600; }
button[data-baseweb="tab"][aria-selected="true"] { color:#3f6b9e; }
[data-baseweb="tab-highlight"] { background: var(--morning) !important; }
[data-baseweb="tab-border"] { background: var(--dewy) !important; }

/* Kartu & metrik */
div[data-testid="stVerticalBlockBorderWrapper"] { border-color: var(--dewy) !important; border-radius:16px; }
[class*="st-key-card_"], [class*="st-key-cartitem_"], [class*="st-key-sumbox"] {
  background: rgba(255,255,255,.72); border-radius:16px; }
[data-testid="stMetric"] { background: rgba(255,255,255,.78); border:1px solid var(--dewy);
  border-radius:14px; padding:12px 16px; }
[data-testid="stMetricValue"] { color:#3f6b9e; }
[data-testid="stExpander"] { background: rgba(255,255,255,.6); border:1px solid var(--dewy); border-radius:14px; }
hr { border-color: var(--dewy) !important; }

/* Header berjalan (marquee) & chip info */
.marq { overflow:hidden; width:100%; background: rgba(255,255,255,.65); border:2px solid var(--dewy);
  border-radius:999px; padding:6px 0; box-shadow: 0 4px 12px rgba(127,168,214,.3); }
.marq-track { display:flex; width:max-content; animation: marq-move 24s linear infinite; }
.marq:hover .marq-track { animation-play-state: paused; }
.marq-grp { display:flex; }
.marq-unit { white-space:nowrap; padding:0 28px; font-weight:800; font-size:30px; letter-spacing:2px;
  color: var(--morning); -webkit-text-stroke: 2px #fff; paint-order: stroke fill;
  text-shadow: 0 3px 6px rgba(168,198,231,.7); }
@keyframes marq-move { from { transform: translateX(0); } to { transform: translateX(-50%); } }
.sub-wrap { display:flex; flex-wrap:wrap; justify-content:center; gap:10px; margin:14px 0 6px; }
.chip { padding:6px 18px; border-radius:999px; font-weight:600; font-size:14px; color: var(--ink);
  box-shadow: 0 2px 6px rgba(127,168,214,.3); }
.chip-a { background: var(--sun); }
.chip-b { background: var(--dewy); }
.chip-c { background: var(--butter); border:1px solid var(--sun); }
"""


def inject_css(extra: str = ""):
    st.markdown(f"<style>{BASE_CSS}{extra}</style>", unsafe_allow_html=True)


def skyline_uri() -> str:
    """Latar siluet gedung (SVG) untuk halaman login, warnanya mengikuti palet."""
    rnd = random.Random(7)
    parts, x = [], 0
    while x < 1440:
        w, h = rnd.randint(40, 90), rnd.randint(120, 400)
        parts.append(f"<rect x='{x}' y='{500 - h}' width='{w}' height='{h}' "
                     f"fill='{C_SUN}' fill-opacity='0.5'/>")
        x += w + rnd.randint(0, 8)
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 500' "
           "preserveAspectRatio='none'>" + "".join(parts) + "</svg>")
    return "data:image/svg+xml;utf8," + quote(svg)


# ========== 1. DATA & UTILITAS ==========
BASE = Path(__file__).parent / "data"
BASE.mkdir(exist_ok=True)
F_PROD, F_ORD, F_JUR, F_USER, F_REK = (BASE / n for n in
                                       ("products.json", "orders.json", "journals.json",
                                        "users.json", "recaps.json"))

CATS = ["Semua", "Makanan Utama", "Olahan Mie", "Bubur & Snack", "Minuman Segar"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]

DEFAULT_PRODUCTS = [
    {"id": "p1", "name": "Nasi Telur Dadar", "category": "Makanan Utama", "price": 12000, "hpp": 7000, "stock": 50, "emoji": "🍳"},
    {"id": "p2", "name": "Nasi Ayam Goreng", "category": "Makanan Utama", "price": 18000, "hpp": 11000, "stock": 40, "emoji": "🍗"},
    {"id": "p3", "name": "Nasi Orek Tempe", "category": "Makanan Utama", "price": 10000, "hpp": 5500, "stock": 40, "emoji": "🍛"},
    {"id": "p4", "name": "Indomie Rebus Telur", "category": "Olahan Mie", "price": 12000, "hpp": 7500, "stock": 60, "emoji": "🍜"},
    {"id": "p5", "name": "Indomie Goreng Spesial", "category": "Olahan Mie", "price": 13000, "hpp": 8000, "stock": 60, "emoji": "🍝"},
    {"id": "p6", "name": "Mie Kuah Pedas", "category": "Olahan Mie", "price": 11000, "hpp": 6500, "stock": 50, "emoji": "🌶️"},
    {"id": "p7", "name": "Bubur Kacang Hijau", "category": "Bubur & Snack", "price": 8000, "hpp": 4000, "stock": 30, "emoji": "🥣"},
    {"id": "p8", "name": "Bubur Ketan Hitam", "category": "Bubur & Snack", "price": 8000, "hpp": 4000, "stock": 30, "emoji": "🍚"},
    {"id": "p9", "name": "Gorengan (3 pcs)", "category": "Bubur & Snack", "price": 5000, "hpp": 2500, "stock": 4, "emoji": "🍤"},
    {"id": "p10", "name": "Es Teh Manis", "category": "Minuman Segar", "price": 4000, "hpp": 1500, "stock": 100, "emoji": "🧋"},
    {"id": "p11", "name": "Es Jeruk", "category": "Minuman Segar", "price": 6000, "hpp": 2500, "stock": 80, "emoji": "🍊"},
    {"id": "p12", "name": "Kopi Susu", "category": "Minuman Segar", "price": 8000, "hpp": 4000, "stock": 60, "emoji": "☕"},
]
DEFAULT_USERS = [
    {"id": "admin", "password": "123", "role": "admin"},
    {"id": "kasir", "password": "123", "role": "kasir"},
]


def load(path: Path, default):
    if not path.exists():
        save(path, default)
        return json.loads(json.dumps(default))
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def rp(n) -> str:
    return "Rp" + f"{round(n or 0):,}".replace(",", ".")


def fmt_dt(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M:%S")


def month_label(m: str) -> str:
    y, mo = m.split("-")
    return f"{BULAN[int(mo) - 1]} {y}"


# ========== 2. STATE ==========
def init_state():
    defaults = {"user": None, "cart": {}, "cartver": 0, "tax": False, "disc": 0,
                "checkout": False, "receipt": None, "cat": "Semua", "flash": ""}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def reset_cart():
    st.session_state.cart = {}
    st.session_state.tax = False
    st.session_state.disc = 0
    st.session_state.cartver += 1


# ========== 3. LOGIN ==========
def login_view():
    sky = skyline_uri()
    inject_css(f"""
    [data-testid="stAppViewContainer"] {{
      background: url("{sky}") bottom center / 100% 45% no-repeat,
                  linear-gradient(180deg, {C_BUTTER} 0%, {C_CLOUD} 60%, {C_SUN} 100%);
    }}
    [data-testid="stForm"] {{ border:none; background:transparent; padding:0; }}
    [data-testid="stForm"] label p {{ text-align:center; width:100%; text-transform:uppercase;
      font-weight:800; letter-spacing:1px; color:#fff !important;
      -webkit-text-stroke: 1px {C_MORNING}; paint-order: stroke fill;
      text-shadow: 0 2px 4px rgba(127,168,214,.6); }}
    [data-testid="stForm"] div[data-baseweb="input"] {{ border-radius:22px !important;
      box-shadow: 0 4px 10px rgba(127,168,214,.35); }}
    [data-testid="stFormSubmitButton"] {{ display:flex; justify-content:center; margin-top:8px; }}
    [data-testid="stFormSubmitButton"] button {{ padding: 8px 48px; }}
    """)
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown("<div style='height:60px'></div><div class='brand'>BURJO ASEP</div>",
                    unsafe_allow_html=True)
        with st.form("login"):
            uid = st.text_input("ID Pengguna")
            pw = st.text_input("Password", type="password")
            ok = st.form_submit_button("Masuk", type="primary")
        st.caption("Demo: kasir / 123")
        if ok:
            users = load(F_USER, DEFAULT_USERS)
            u = next((x for x in users if x["id"] == uid.strip() and x["password"] == pw), None)
            if u:
                st.session_state.user = {"id": u["id"], "role": u["role"]}
                st.rerun()
            else:
                st.error("ID pengguna atau password salah.")


# ========== 4. KERANJANG ==========
def products():
    return load(F_PROD, DEFAULT_PRODUCTS)


def add_cart(pid: str):
    p = next((x for x in products() if x["id"] == pid), None)
    if not p:
        return
    cart = st.session_state.cart
    if pid in cart:
        if cart[pid]["qty"] >= p["stock"]:
            st.toast(f"Stok {p['name']} hanya {p['stock']}", icon="⚠️")
            return
        cart[pid]["qty"] += 1
    else:
        cart[pid] = {"qty": 1, "note": ""}
    st.session_state.cartver += 1


def del_item(pid: str):
    st.session_state.cart.pop(pid, None)
    st.session_state.cartver += 1


def set_qty(pid: str, key: str):
    st.session_state.cart[pid]["qty"] = int(st.session_state[key])


def set_note(pid: str, key: str):
    st.session_state.cart[pid]["note"] = st.session_state[key].strip()


def calc():
    P = {p["id"]: p for p in products()}
    sub = sum(P[i]["price"] * it["qty"] for i, it in st.session_state.cart.items() if i in P)
    tax = round(sub * 0.1) if st.session_state.tax else 0
    disc = round(sub * st.session_state.disc / 100)
    return {"sub": sub, "tax": tax, "disc": disc, "total": sub + tax - disc}


def line(label: str, value: str, bold=False):
    a, b = st.columns([1, 1])
    a.markdown(f"**{label}**" if bold else label)
    b.markdown(f"<div style='text-align:right'>{'<b>' if bold else ''}{value}{'</b>' if bold else ''}</div>",
               unsafe_allow_html=True)


def summary(c):
    line("Subtotal", rp(c["sub"]))
    line("Pajak", rp(c["tax"]))
    line("Diskon", "-" + rp(c["disc"]))
    st.divider()
    line("Total", rp(c["total"]), bold=True)


# ========== 5. TAMPILAN KASIR ==========
def menu_view():
    st.session_state.cat = st.radio("Kategori", CATS, horizontal=True,
                                    index=CATS.index(st.session_state.cat))
    q = st.text_input("Cari menu...", placeholder="Cari menu...", label_visibility="collapsed").lower()
    lst = [p for p in products()
           if (st.session_state.cat == "Semua" or p["category"] == st.session_state.cat)
           and q in p["name"].lower()]
    if not lst:
        st.info("Menu tidak ditemukan. Jika katalog kosong, isi produk lewat tab Kelola Menu (login admin).")
        return
    for i in range(0, len(lst), 2):
        cols = st.columns(2)
        for col, p in zip(cols, lst[i:i + 2]):
            with col, st.container(border=True, key=f"card_{p['id']}"):
                st.markdown(f"<div style='font-size:46px;text-align:center'>{p.get('emoji') or '🍽️'}</div>",
                            unsafe_allow_html=True)
                st.caption(p["category"].upper())
                st.markdown(f"**{p['name']}**")
                if p["stock"] <= 5:
                    st.markdown(f":red[Sisa stok: {p['stock']}]")
                else:
                    st.caption(f"Sisa stok: {p['stock']}")
                a, b = st.columns([2, 1])
                a.markdown(f"**{rp(p['price'])}**")
                b.button("＋", key=f"add_{p['id']}", disabled=p["stock"] < 1,
                         on_click=add_cart, args=(p["id"],))


def cart_view():
    cart = st.session_state.cart
    P = {p["id"]: p for p in products()}
    ver = st.session_state.cartver
    h1, h2 = st.columns([2, 1])
    h1.subheader("Detail Pesanan")
    h2.caption(f"{len(cart)} jenis")

    if not cart:
        st.caption("Keranjang kosong. Tekan ＋ pada menu untuk menambah pesanan.")
    for pid, it in list(cart.items()):
        p = P.get(pid)
        if not p:
            continue
        with st.container(border=True, key=f"cartitem_{pid}_{ver}"):
            a, b = st.columns([3, 1])
            a.markdown(f"{p.get('emoji', '')} **{p['name']}**  \n{rp(p['price'])}")
            b.button("Hapus", key=f"del_{pid}_{ver}", on_click=del_item, args=(pid,))
            qk, nk = f"qty_{pid}_{ver}", f"note_{pid}_{ver}"
            st.number_input("Qty", min_value=1, max_value=max(1, p["stock"]),
                            value=min(it["qty"], max(1, p["stock"])), step=1,
                            key=qk, on_change=set_qty, args=(pid, qk))
            st.text_input("Catatan pesanan", value=it["note"], key=nk,
                          placeholder="Catatan pesanan", label_visibility="collapsed",
                          on_change=set_note, args=(pid, nk))
    st.divider()
    st.session_state.tax = st.checkbox("Pajak simulasi 10%", value=st.session_state.tax)
    opts = [0, 5, 10, 15]
    st.session_state.disc = st.selectbox("Diskon (%)", opts, index=opts.index(st.session_state.disc))
    st.divider()
    c = calc()
    summary(c)
    if st.button("Proses Pembayaran", type="primary"):
        if not cart:
            st.warning("Keranjang masih kosong.")
        else:
            st.session_state.checkout = True
            st.rerun()
    if st.button("Kosongkan Keranjang"):
        reset_cart()
        st.rerun()


# ========== 6. CHECKOUT ==========
def checkout_view():
    c = calc()
    st.subheader("Pembayaran")
    st.markdown(f"Total tagihan: **{rp(c['total'])}**")
    name = st.text_input("Nama pelanggan (opsional)")
    otype = st.selectbox("Jenis pesanan", ["Makan di tempat", "Bungkus"])
    table = st.text_input("Nomor meja (jika makan di tempat)", value="1") if otype == "Makan di tempat" else ""
    method = st.selectbox("Metode pembayaran", ["Tunai", "QRIS"])
    cash = c["total"]
    if method == "Tunai":
        cash = st.number_input("Uang diterima (Rp)", min_value=0, step=1000, value=0)
        st.markdown(f"Kembalian: **{rp(max(0, cash - c['total']))}**")
    with st.container(border=True, key="sumbox"):
        summary(c)

    a, b = st.columns(2)
    if a.button("Konfirmasi Pembayaran", type="primary"):
        if cash < c["total"]:
            st.error("Uang diterima kurang dari total tagihan.")
        elif otype == "Makan di tempat" and not table.strip():
            st.error("Isi nomor meja.")
        else:
            order = confirm_pay(c, name, otype, table, method, cash)
            if order:
                st.session_state.receipt = order
                st.session_state.checkout = False
                reset_cart()
                st.rerun()
    if b.button("Kembali ke kasir"):
        st.session_state.checkout = False
        st.rerun()


def confirm_pay(c, name, otype, table, method, cash):
    """Simpan order, kurangi stok, buat jurnal penjualan + HPP (metode perpetual)."""
    prods = products()
    P = {p["id"]: p for p in prods}
    cart = st.session_state.cart
    for pid, it in cart.items():
        p = P.get(pid)
        if not p or p["stock"] < it["qty"]:
            st.error(f"Stok {p['name'] if p else 'produk'} tidak cukup.")
            return None

    items = []
    for pid, it in cart.items():
        p = P[pid]
        p["stock"] -= it["qty"]
        items.append({"id": p["id"], "name": p["name"], "qty": it["qty"], "price": p["price"],
                      "hpp": p.get("hpp", 0), "note": it["note"]})
    total_hpp = sum(i["hpp"] * i["qty"] for i in items)
    now = datetime.now().isoformat()

    orders = load(F_ORD, [])
    order = {
        "id": max([o["id"] for o in orders], default=0) + 1,
        "invoiceNo": "INV" + str(int(datetime.now().timestamp() * 1000)),
        "cashierId": st.session_state.user["id"],
        "customerName": name.strip() or "Umum",
        "orderType": otype,
        "tableNum": table.strip() if otype == "Makan di tempat" else "",
        "paymentMethod": method, "cashReceived": cash, "change": cash - c["total"],
        "items": items, "subtotal": c["sub"], "tax": c["tax"], "discount": c["disc"],
        "total": c["total"], "totalHpp": total_hpp, "timestamp": now,
    }
    orders.append(order)
    save(F_ORD, orders)
    save(F_PROD, prods)

    lines = [{"acc": "Kas", "d": c["total"], "c": 0}]
    if c["disc"]:
        lines.append({"acc": "Diskon Penjualan", "d": c["disc"], "c": 0})
    lines.append({"acc": "Pendapatan Penjualan", "d": 0, "c": c["sub"]})
    if c["tax"]:
        lines.append({"acc": "Utang Pajak", "d": 0, "c": c["tax"]})
    journals = load(F_JUR, [])
    base = int(datetime.now().timestamp() * 1000)
    journals.append({"id": f"j{base}", "date": now, "ref": order["invoiceNo"], "type": "sales",
                     "cashierId": order["cashierId"], "memo": f"Penjualan {method}", "lines": lines})
    journals.append({"id": f"j{base + 1}", "date": now, "ref": order["invoiceNo"], "type": "sales",
                     "cashierId": order["cashierId"], "memo": "HPP penjualan",
                     "lines": [{"acc": "Harga Pokok Penjualan", "d": total_hpp, "c": 0},
                               {"acc": "Persediaan Barang Dagang", "d": 0, "c": total_hpp}]})
    save(F_JUR, journals)
    return order


# ========== 7. STRUK ==========
def receipt_text(o, w=36) -> str:
    def lr(a, b):
        return a + " " * max(1, w - len(a) - len(b)) + b
    ln = "-" * w
    out = ["BURJO ASEP".center(w), "Faktur Penjualan".center(w), ln,
           lr("No", o["invoiceNo"]), lr("Tanggal", fmt_dt(o["timestamp"])),
           lr("Kasir", o["cashierId"]), lr("Pelanggan", o["customerName"]),
           lr(o["orderType"], f"Meja {o['tableNum']}" if o["tableNum"] else ""), ln]
    for i in o["items"]:
        out += [i["name"], lr(f"{i['qty']} x {rp(i['price'])}", rp(i["qty"] * i["price"]))]
        if i["note"]:
            out.append(f"* {i['note']}")
    out += [ln, lr("Subtotal", rp(o["subtotal"])), lr("Pajak", rp(o["tax"])),
            lr("Diskon", "-" + rp(o["discount"])), lr("TOTAL", rp(o["total"])), ln,
            lr(f"Bayar ({o['paymentMethod']})", rp(o["cashReceived"])),
            lr("Kembalian", rp(o["change"])), ln, "Terima kasih 🙏".center(w)]
    return "\n".join(out)


def show_receipt(o, key, closable=False):
    st.code(receipt_text(o), language=None)
    a, b = st.columns(2)
    a.download_button("Unduh Faktur (.txt)", receipt_text(o),
                      file_name=f"{o['invoiceNo']}.txt",
                      key=f"dl_{key}_{o['invoiceNo']}")
    if closable and b.button("Transaksi Baru", type="primary"):
        st.session_state.receipt = None
        st.rerun()
    st.caption("Untuk mencetak: tekan Ctrl+P di browser.")


# ========== 8. REKAP HARI INI ==========
def my_orders():
    u = st.session_state.user
    return [o for o in load(F_ORD, [])
            if datetime.fromisoformat(o["timestamp"]).date() == date.today()
            and (u["role"] == "admin" or o["cashierId"] == u["id"])]


def rekap_view():
    O = my_orders()
    tot = lambda f: sum(o["total"] for o in O if f(o))
    st.subheader("Rekap Penjualan Hari Ini")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total omzet shift", rp(tot(lambda o: True)))
    c2.metric("Jumlah transaksi", len(O))
    c3.metric("Tunai", rp(tot(lambda o: o["paymentMethod"] == "Tunai")))
    c4.metric("QRIS", rp(tot(lambda o: o["paymentMethod"] == "QRIS")))
    if not O:
        st.info("Belum ada transaksi hari ini.")
        return
    df = pd.DataFrame([{"Faktur": o["invoiceNo"],
                        "Jam": datetime.fromisoformat(o["timestamp"]).strftime("%H:%M:%S"),
                        "Pelanggan": o["customerName"], "Bayar": o["paymentMethod"],
                        "Total": rp(o["total"])} for o in reversed(O)])
    st.dataframe(df, hide_index=True)
    pick = st.selectbox("Lihat faktur", [o["invoiceNo"] for o in reversed(O)])
    show_receipt(next(o for o in O if o["invoiceNo"] == pick), "rekap")


# ========== 9. JURNAL PENJUALAN + REKAP BULANAN + RESET ==========
def agg_journals(J):
    """Ringkas daftar jurnal menjadi total per akun, per hari, dan jumlah transaksi."""
    a = {"accounts": {}, "daily": {}, "trx": 0}
    refs = set()
    for j in J:
        day = j["date"][:10]
        d = a["daily"].setdefault(day, {"omzet": 0, "diskon": 0, "pajak": 0, "hpp": 0})
        for l in j["lines"]:
            acc = a["accounts"].setdefault(l["acc"], {"d": 0, "c": 0})
            acc["d"] += l["d"]
            acc["c"] += l["c"]
            if l["acc"] == "Pendapatan Penjualan":
                d["omzet"] += l["c"]
            elif l["acc"] == "Diskon Penjualan":
                d["diskon"] += l["d"]
            elif l["acc"] == "Utang Pajak":
                d["pajak"] += l["c"]
            elif l["acc"] == "Harga Pokok Penjualan":
                d["hpp"] += l["d"]
        refs.add(j["ref"])
    a["trx"] = len(refs)
    return a


def merge_agg(a, b):
    out = {"accounts": {}, "daily": {}, "trx": a["trx"] + b["trx"]}
    for src in (a, b):
        for k, v in src["accounts"].items():
            t = out["accounts"].setdefault(k, {"d": 0, "c": 0})
            t["d"] += v["d"]
            t["c"] += v["c"]
        for k, v in src["daily"].items():
            t = out["daily"].setdefault(k, {"omzet": 0, "diskon": 0, "pajak": 0, "hpp": 0})
            for f in t:
                t[f] += v.get(f, 0)
    return out


def metrics(a):
    g = lambda n, k: a["accounts"].get(n, {}).get(k, 0)
    omzet, diskon = g("Pendapatan Penjualan", "c"), g("Diskon Penjualan", "d")
    pajak, hpp = g("Utang Pajak", "c"), g("Harga Pokok Penjualan", "d")
    return {"omzet": omzet, "diskon": diskon, "pajak": pajak, "hpp": hpp,
            "bersih": omzet - diskon, "laba": omzet - diskon - hpp,
            "kas": g("Kas", "d"), "trx": a["trx"]}


def journal_rows(J):
    rows = []
    for j in reversed(J):
        for l in j["lines"]:
            rows.append({"Tanggal": fmt_dt(j["date"]), "Ref": j["ref"], "Keterangan": j["memo"],
                         "Akun": ("      " if l["c"] else "") + l["acc"],
                         "Debit": rp(l["d"]) if l["d"] else "",
                         "Kredit": rp(l["c"]) if l["c"] else ""})
    return rows


def close_month_cb(month: str):
    """Arsipkan rekap bulan tsb ke recaps.json, lalu hapus jurnal aktif bulan itu (reset)."""
    allj = load(F_JUR, [])
    target = [j for j in allj if j["type"] == "sales" and j["date"][:7] == month]
    keep = [j for j in allj if not (j["type"] == "sales" and j["date"][:7] == month)]
    if not target:
        st.session_state.flash = "Tidak ada jurnal pada bulan tersebut."
        return
    new = agg_journals(target)
    rek = load(F_REK, [])
    snap = next((r for r in rek if r["month"] == month), None)
    if snap:  # bulan yang sama pernah ditutup -> gabungkan
        snap["agg"] = merge_agg(snap["agg"], new)
        snap["closed_at"] = datetime.now().isoformat()
    else:
        rek.append({"month": month, "closed_at": datetime.now().isoformat(), "agg": new})
    save(F_REK, rek)   # simpan arsip dulu, baru hapus jurnal
    save(F_JUR, keep)
    st.session_state.flash = f"Rekap {month_label(month)} diarsipkan dan jurnal bulan tersebut sudah di-reset."
    st.session_state["reset_ok"] = False


def jurnal_view():
    u = st.session_state.user
    admin = u["role"] == "admin"
    allj = [j for j in load(F_JUR, []) if j["type"] == "sales"]
    J = allj if admin else [j for j in allj if j["cashierId"] == u["id"]]
    rek = load(F_REK, []) if admin else []
    now_m = date.today().strftime("%Y-%m")

    st.subheader("Jurnal Penjualan")
    st.caption("Terisi otomatis setiap faktur terbit (metode perpetual).")
    if st.session_state.flash:
        st.success(st.session_state.flash)
        st.session_state.flash = ""

    live_months = {j["date"][:7] for j in J}
    if admin:
        stale = sorted(m for m in live_months if m < now_m)
        if stale:
            st.warning("Sudah masuk bulan baru. Jurnal yang belum ditutup: "
                       + ", ".join(month_label(m) for m in stale)
                       + ". Buka bagian **Tutup Buku & Reset Bulanan** di bawah.")

    # ---- Rekap bulanan ----
    st.markdown("### 📅 Rekap Bulanan")
    months = sorted(live_months | {r["month"] for r in rek} | {now_m}, reverse=True)
    sel = st.selectbox("Pilih bulan", months, format_func=month_label)

    live = agg_journals([j for j in J if j["date"][:7] == sel])
    arch = next((r["agg"] for r in rek if r["month"] == sel), None)
    total = merge_agg(live, arch) if arch else live
    m = metrics(total)
    if arch:
        st.caption("Angka sudah termasuk data bulan ini yang telah diarsipkan lewat Tutup Buku.")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Omzet (kotor)", rp(m["omzet"]))
    c2.metric("Diskon", rp(m["diskon"]))
    c3.metric("HPP", rp(m["hpp"]))
    c4.metric("Laba kotor", rp(m["laba"]))
    c5.metric("Transaksi", m["trx"])
    c6, c7, _ = st.columns([1, 1, 3])
    c6.metric("Pajak dipungut", rp(m["pajak"]))
    c7.metric("Kas masuk", rp(m["kas"]))

    if not total["accounts"]:
        st.info("Belum ada data pada bulan ini.")
    else:
        t1, t2 = st.tabs(["Per Akun", "Per Hari"])
        with t1:
            st.dataframe(pd.DataFrame([{"Akun": k, "Debit": rp(v["d"]), "Kredit": rp(v["c"])}
                                       for k, v in total["accounts"].items()]), hide_index=True)
        with t2:
            days = sorted(total["daily"])
            st.dataframe(pd.DataFrame([{
                "Tanggal": datetime.fromisoformat(d).strftime("%d/%m/%Y"),
                "Omzet": rp(total["daily"][d]["omzet"]),
                "Diskon": rp(total["daily"][d]["diskon"]),
                "HPP": rp(total["daily"][d]["hpp"]),
                "Laba kotor": rp(total["daily"][d]["omzet"] - total["daily"][d]["diskon"]
                                 - total["daily"][d]["hpp"])} for d in days]), hide_index=True)
            st.bar_chart(pd.DataFrame({"Omzet": [total["daily"][d]["omzet"] for d in days]},
                                      index=days), color=C_MORNING)

    if admin:
        with st.expander("Ringkasan semua bulan"):
            allm = sorted({j["date"][:7] for j in allj} | {r["month"] for r in rek}, reverse=True)
            rows = []
            for mo in allm:
                a = agg_journals([j for j in allj if j["date"][:7] == mo])
                ar = next((r["agg"] for r in rek if r["month"] == mo), None)
                mm = metrics(merge_agg(a, ar) if ar else a)
                rows.append({"Bulan": month_label(mo), "Transaksi": mm["trx"],
                             "Omzet": rp(mm["omzet"]), "Diskon": rp(mm["diskon"]),
                             "HPP": rp(mm["hpp"]), "Laba kotor": rp(mm["laba"]),
                             "Status": "Sebagian diarsipkan" if ar else "Aktif"})
            if rows:
                st.dataframe(pd.DataFrame(rows), hide_index=True)
            else:
                st.caption("Belum ada data.")

    # ---- Detail jurnal ----
    st.markdown("### 📒 Detail Jurnal")
    Jm = [j for j in J if j["date"][:7] == sel]
    if not Jm:
        st.info("Belum ada jurnal aktif pada bulan ini.")
    else:
        rows = journal_rows(Jm)
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        st.download_button("Unduh jurnal bulan ini (.csv)",
                           pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"jurnal_{sel}.csv", mime="text/csv", key=f"dlj_{sel}")

    # ---- Reset bulanan (admin) ----
    if admin:
        st.markdown("### 🔄 Tutup Buku & Reset Bulanan")
        with st.expander("Buka bagian reset", expanded=bool(sorted(m for m in live_months if m < now_m))):
            st.caption("Dilakukan di awal bulan: rekap bulan yang dipilih disimpan permanen ke arsip, "
                       "lalu jurnal aktif bulan itu dikosongkan. Data faktur, stok, dan Rekap Hari Ini "
                       "tidak berubah. Disarankan unduh CSV dulu.")
            if not live_months:
                st.info("Tidak ada jurnal aktif untuk direset.")
            else:
                opts = sorted(live_months, reverse=True)
                rm = st.selectbox("Bulan yang ditutup", opts, format_func=month_label, key="reset_month")
                n = sum(1 for j in allj if j["date"][:7] == rm)
                st.write(f"Akan diarsipkan & dihapus dari jurnal aktif: **{n} entri jurnal** "
                         f"({month_label(rm)}).")
                ok = st.checkbox("Saya paham, jurnal aktif bulan ini akan dikosongkan "
                                 "(rekapnya tetap tersimpan di arsip).", key="reset_ok")
                st.button("Arsipkan & Reset Jurnal", type="primary", disabled=not ok,
                          on_click=close_month_cb, args=(rm,))


# ========== 10. KELOLA MENU (ADMIN) ==========
def admin_view():
    st.subheader("Kelola Menu & Stok")
    st.caption("Edit langsung di tabel, tambah baris di paling bawah, lalu klik Simpan.")
    df = pd.DataFrame(products(), columns=["id", "name", "category", "price", "hpp", "stock", "emoji"])
    edited = st.data_editor(
        df, num_rows="dynamic", hide_index=True,
        column_config={
            "id": st.column_config.TextColumn("ID", disabled=True, help="Dibuat otomatis"),
            "name": "Nama",
            "category": st.column_config.SelectboxColumn("Kategori", options=CATS[1:]),
            "price": st.column_config.NumberColumn("Harga", min_value=0, step=500),
            "hpp": st.column_config.NumberColumn("HPP", min_value=0, step=500),
            "stock": st.column_config.NumberColumn("Stok", min_value=0, step=1),
            "emoji": "Emoji",
        })
    if st.button("Simpan perubahan", type="primary"):
        out, used = [], {str(i) for i in edited["id"].dropna()}
        n = 1
        for _, r in edited.iterrows():
            if not str(r["name"]).strip() or str(r["name"]) == "nan":
                continue
            pid = r["id"] if isinstance(r["id"], str) and r["id"] else None
            if not pid:
                while f"p{n}" in used:
                    n += 1
                pid = f"p{n}"
                used.add(pid)
            out.append({"id": pid, "name": str(r["name"]).strip(),
                        "category": r["category"] if isinstance(r["category"], str) else CATS[1],
                        "price": int(r["price"] or 0), "hpp": int(r["hpp"] or 0),
                        "stock": int(r["stock"] or 0),
                        "emoji": r["emoji"] if isinstance(r["emoji"], str) else ""})
        save(F_PROD, out)
        st.success("Menu berhasil disimpan.")
        st.rerun()


HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def header_view(u):
    """Judul berjalan di tengah + chip info sistem, pengguna, dan tanggal."""
    unit = "<span class='marq-unit'>🍜 BURJO ASEP ✦</span>"
    grp = "<div class='marq-grp'>" + unit * 8 + "</div>"
    t = date.today()
    tgl = f"{HARI[t.weekday()]}, {t.day:02d} {BULAN[t.month - 1]} {t.year}"
    html = ("<div class='marq'><div class='marq-track'>" + grp + grp + "</div></div>"
            "<div class='sub-wrap'>"
            "<span class='chip chip-a'>🧾 Sistem Kasir Point of Sale</span>"
            f"<span class='chip chip-b'>👤 Masuk sebagai <b>{u['id']}</b></span>"
            f"<span class='chip chip-c'>🔑 Peran: {u['role'].capitalize()}</span>"
            f"<span class='chip chip-c'>📅 {tgl}</span>"
            "</div>")
    st.markdown(html, unsafe_allow_html=True)


# ========== 11. MAIN ==========
def main():
    init_state()
    load(F_USER, DEFAULT_USERS)
    load(F_PROD, DEFAULT_PRODUCTS)
    if not st.session_state.user:
        login_view()
        return

    inject_css()
    u = st.session_state.user
    _, mid, right = st.columns([1, 6, 1], vertical_alignment="center")
    with mid:
        header_view(u)
    if right.button("Keluar"):
        for k in ("user", "cart", "checkout", "receipt"):
            st.session_state.pop(k, None)
        st.rerun()

    names = ["Kasir", "Rekap Penjualan", "Jurnal Penjualan"] + (["Kelola Menu"] if u["role"] == "admin" else [])
    tabs = st.tabs(names)

    with tabs[0]:
        if st.session_state.receipt:
            st.success("Pembayaran berhasil.")
            show_receipt(st.session_state.receipt, "kasir", closable=True)
        elif st.session_state.checkout:
            checkout_view()
        else:
            left, right = st.columns([1.5, 1])
            with left:
                menu_view()
            with right:
                cart_view()
    with tabs[1]:
        rekap_view()
    with tabs[2]:
        jurnal_view()
    if u["role"] == "admin":
        with tabs[3]:
            admin_view()


main()