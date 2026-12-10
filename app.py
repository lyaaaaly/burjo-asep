"""
Burjo Asep POS - Kasir + Admin (Streamlit)
Jalankan:  streamlit run app.py
Butuh   :  pip install -r requirements.txt   (Streamlit >= 1.40)

File lain: storage.py (data/JSON -> ganti ke database di sini), accounting.py (jurnal & laporan), theme.py (warna).
Login demo: admin / 123  dan  kasir / 123.  Admin bisa memakai layar Kasir juga.
"""
import html
from datetime import date, datetime

import pandas as pd
import streamlit as st

import accounting as acct
import storage
import theme

st.set_page_config(page_title="Burjo Asep POS", page_icon="🍜", layout="wide")

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
SUBS = ["1. Rekap Persediaan", "2. Jurnal", "3. Buku Besar", "4. Neraca Saldo",
        "5. Laporan Keuangan", "6. Jurnal Penutup"]
SUBS_KASIR = SUBS[:4]   # Rekap Persediaan, Jurnal, Buku Besar, Neraca Saldo

# ========== 1. UTILITAS ==========
def rp(n) -> str:
    n = round(n or 0)
    return ("-" if n < 0 else "") + "Rp" + f"{abs(n):,}".replace(",", ".")


def month_label(m: str) -> str:
    y, mo = m.split("-")
    return f"{BULAN[int(mo) - 1]} {y}"


def _try(fn, *a, **kw):
    """Lebar penuh yang kompatibel lintas versi Streamlit (width='stretch' / use_container_width)."""
    for extra in ({"width": "stretch"}, {"use_container_width": True}):
        try:
            return fn(*a, **extra, **kw)
        except Exception:
            continue
    return fn(*a, **kw)


def table(data, **kw):
    _try(st.dataframe, data, hide_index=True, **kw)


@st.cache_data(show_spinner=False, max_entries=256)
def cached_img(ref: str):
    return storage.image_bytes(ref)


def prod_img(p, thumb=False):
    data = cached_img(p["image"]) if p.get("image") else None
    if data:
        if thumb:
            st.image(data, width=64)
        else:
            _try(st.image, data)
    else:
        st.markdown(f"<div class='{'ph-sm' if thumb else 'ph'}'>{p.get('emoji') or '🍽️'}</div>",
                    unsafe_allow_html=True)


def categories(prods):
    out = list(storage.DEFAULT_CATEGORIES)
    for p in prods:
        if p["category"] not in out:
            out.append(p["category"])
    return out


def flash(msg: str):
    st.session_state.flash = msg


def init_state():
    defaults = {"user": None, "cart": {}, "cartver": 0, "tax": False, "disc": 0,
                "checkout": False, "receipt": None, "cat": "Semua", "flash": "",
                "edit_pid": None, "pf_ver": 0}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def reset_cart():
    st.session_state.cart = {}
    st.session_state.tax = False
    st.session_state.disc = 0
    st.session_state.cartver += 1


def ensure_data():
    """Buat data awal saat pertama kali jalan (produk, akun, jurnal modal & persediaan awal)."""
    first = not storage.exists("journals") and not storage.exists("archive")
    prods = storage.get_products()
    storage.get_users()
    storage.get_settings()
    if first:
        storage.save_journals(acct.opening_journals(prods))


# ========== 2. LOGIN ==========
def login_view():
    cfg = storage.get_settings()
    bg = cached_img(cfg["login_bg"]) if cfg.get("login_bg") else None
    theme.inject(theme.login_css(bg))
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown(f"<div style='height:60px'></div><div class='brand'>{html.escape(cfg['store_name'])}</div>",
                    unsafe_allow_html=True)
        with st.form("login"):
            uid = st.text_input("ID Pengguna")
            pw = st.text_input("Password", type="password")
            ok = st.form_submit_button("Masuk", type="primary")
        st.caption("Demo: admin / 123  •  kasir / 123")
        if ok:
            u = next((x for x in storage.get_users() if x["id"] == uid.strip() and x["password"] == pw), None)
            if u:
                st.session_state.user = {"id": u["id"], "role": u["role"]}
                st.rerun()
            else:
                st.error("ID pengguna atau password salah.")


# ========== 3. KASIR: KERANJANG ==========
def add_cart(pid: str):
    p = next((x for x in storage.get_products() if x["id"] == pid), None)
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
    P = {p["id"]: p for p in storage.get_products()}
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


def menu_view():
    prods = storage.get_products()
    cats = ["Semua"] + categories(prods)
    if st.session_state.cat not in cats:
        st.session_state.cat = "Semua"
    st.session_state.cat = st.radio("Kategori", cats, horizontal=True, index=cats.index(st.session_state.cat))
    q = st.text_input("Cari menu...", placeholder="🔍 Cari menu...", label_visibility="collapsed").lower()
    lst = [p for p in prods if (st.session_state.cat == "Semua" or p["category"] == st.session_state.cat)
           and q in p["name"].lower()]
    if not lst:
        st.info("Menu tidak ditemukan. Admin dapat menambah menu di tab Produk & Stok.")
        return
    for i in range(0, len(lst), 3):
        cols = st.columns(3)
        for col, p in zip(cols, lst[i:i + 3]):
            with col, st.container(border=True, key=f"card_{p['id']}"):
                prod_img(p)
                st.caption(p["category"].upper())
                st.markdown(f"**{p['name']}**")
                if p["stock"] <= 5:
                    st.markdown(f"<span class='low'>Sisa stok: {p['stock']}</span>", unsafe_allow_html=True)
                else:
                    st.caption(f"Sisa stok: {p['stock']}")
                a, b = st.columns([2, 1], vertical_alignment="center")
                a.markdown(f"**{rp(p['price'])}**")
                b.button("＋", key=f"add_{p['id']}", disabled=p["stock"] < 1,
                         on_click=add_cart, args=(p["id"],))


def cart_view():
    cart = st.session_state.cart
    P = {p["id"]: p for p in storage.get_products()}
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
            st.text_input("Catatan pesanan", value=it["note"], key=nk, placeholder="Catatan pesanan",
                          label_visibility="collapsed", on_change=set_note, args=(pid, nk))
    st.divider()
    st.session_state.tax = st.checkbox("Pajak simulasi 10%", value=st.session_state.tax)
    opts = [0, 5, 10, 15]
    st.session_state.disc = st.selectbox("Diskon (%)", opts, index=opts.index(st.session_state.disc))
    st.divider()
    summary(calc())
    if st.button("Proses Pembayaran", type="primary"):
        if not cart:
            st.warning("Keranjang masih kosong.")
        else:
            st.session_state.checkout = True
            st.rerun()
    if st.button("Kosongkan Keranjang"):
        reset_cart()
        st.rerun()


# ========== 4. KASIR: CHECKOUT & STRUK ==========
def checkout_view():
    c = calc()
    st.subheader("Pembayaran")
    st.markdown(f"Total tagihan: **{rp(c['total'])}**")
    name = st.text_input("Nama pelanggan (opsional)")
    otype = st.selectbox("Jenis pesanan", ["Makan di tempat", "Bungkus"])
    table_no = st.text_input("Nomor meja (jika makan di tempat)", value="1") if otype == "Makan di tempat" else ""
    method = st.selectbox("Metode pembayaran", ["Tunai", "QRIS"])
    cash = c["total"]
    if method == "Tunai":
        if st.checkbox("Uang pas"):
            cash = c["total"]
        else:
            cash = st.number_input("Uang diterima (Rp)", min_value=0, step=1000, value=0)
        st.markdown(f"Kembalian: **{rp(max(0, cash - c['total']))}**")
    with st.container(border=True, key="sumbox"):
        summary(c)
    a, b = st.columns(2)
    if a.button("Konfirmasi Pembayaran", type="primary"):
        if cash < c["total"]:
            st.error("Uang diterima kurang dari total tagihan.")
        elif otype == "Makan di tempat" and not table_no.strip():
            st.error("Isi nomor meja.")
        else:
            order = confirm_pay(c, name, otype, table_no, method, cash)
            if order:
                st.session_state.receipt = order
                st.session_state.checkout = False
                reset_cart()
                st.rerun()
    if b.button("Kembali ke kasir"):
        st.session_state.checkout = False
        st.rerun()


def confirm_pay(c, name, otype, table_no, method, cash):
    """Simpan order, kurangi stok, buat jurnal penjualan + HPP. Dikunci agar aman bila 2 kasir bayar bersamaan."""
    with storage.LOCK:
        prods = storage.get_products()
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
        orders = storage.get_orders()
        now = acct.now_iso()
        order = {
            "id": max([o["id"] for o in orders], default=0) + 1,
            "invoiceNo": "INV" + str(int(datetime.now().timestamp() * 1000)),
            "cashierId": st.session_state.user["id"],
            "customerName": name.strip() or "Umum", "orderType": otype,
            "tableNum": table_no.strip() if otype == "Makan di tempat" else "",
            "paymentMethod": method, "cashReceived": cash, "change": cash - c["total"],
            "items": items, "subtotal": c["sub"], "tax": c["tax"], "discount": c["disc"],
            "total": c["total"], "totalHpp": sum(i["hpp"] * i["qty"] for i in items), "timestamp": now,
        }
        orders.append(order)
        storage.save_orders(orders)
        storage.save_products(prods)
        journals = storage.get_journals()
        journals.extend(acct.sale_journals(order))
        storage.save_journals(journals)
    return order


def receipt_text(o, w=36) -> str:
    store = storage.get_settings()["store_name"]

    def lr(a, b):
        return a + " " * max(1, w - len(a) - len(b)) + b
    ln = "-" * w
    out = [store.center(w), "Faktur Penjualan".center(w), ln,
           lr("No", o["invoiceNo"]), lr("Tanggal", acct.fmt_dt(o["timestamp"])),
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
    a.download_button("Unduh Faktur (.txt)", receipt_text(o), file_name=f"{o['invoiceNo']}.txt",
                      key=f"dl_{key}_{o['invoiceNo']}")
    if closable and b.button("Transaksi Baru", type="primary"):
        st.session_state.receipt = None
        st.rerun()
    st.caption("Untuk mencetak: tekan Ctrl+P di browser.")


# ========== 5. REKAP HARI INI ==========
def rekap_view():
    u = st.session_state.user
    admin = u["role"] == "admin"
    O = [o for o in storage.get_orders()
         if acct.parse_dt(o["timestamp"]).date() == date.today() and (admin or o["cashierId"] == u["id"])]
    tot = lambda f: sum(o["total"] for o in O if f(o))
    st.subheader("Rekap Penjualan Hari Ini" + (" (semua kasir)" if admin else ""))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total omzet shift", rp(tot(lambda o: True)))
    c2.metric("Jumlah transaksi", len(O))
    c3.metric("Tunai", rp(tot(lambda o: o["paymentMethod"] == "Tunai")))
    c4.metric("QRIS", rp(tot(lambda o: o["paymentMethod"] == "QRIS")))
    if not O:
        st.info("Belum ada transaksi hari ini.")
        return
    table(pd.DataFrame([{"Faktur": o["invoiceNo"], "Jam": acct.parse_dt(o["timestamp"]).strftime("%H:%M:%S"),
                         "Kasir": o["cashierId"], "Pelanggan": o["customerName"],
                         "Bayar": o["paymentMethod"], "Total": rp(o["total"])} for o in reversed(O)]))
    pick = st.selectbox("Lihat faktur", [o["invoiceNo"] for o in reversed(O)], key="rekap_pick")
    show_receipt(next(o for o in O if o["invoiceNo"] == pick), "rekap")


# ========== 6. ADMIN: PRODUK & STOK ==========
def start_edit(pid):
    st.session_state.edit_pid = pid
    st.session_state.pf_ver += 1


def cancel_edit():
    st.session_state.edit_pid = None
    st.session_state.pf_ver += 1


def add_stock_cb(pid):
    qty = int(st.session_state.get(f"addq_{pid}", 0))
    if qty <= 0:
        return
    with storage.LOCK:
        prods = storage.get_products()
        p = next((x for x in prods if x["id"] == pid), None)
        if not p:
            return
        p["stock"] += qty
        storage.save_products(prods)
        j = storage.get_journals()
        j.append(acct.purchase_journal(p, qty, cashier=st.session_state.user["id"]))
        storage.save_journals(j)
    flash(f"Stok {p['name']} bertambah {qty} (jurnal pembelian persediaan dicatat).")


def photo_cb(pid):
    f = st.session_state.get(f"ph_{pid}")
    if f is None:
        flash("Pilih file foto dulu.")
        return
    try:
        with storage.LOCK:
            prods = storage.get_products()
            p = next((x for x in prods if x["id"] == pid), None)
            if not p:
                return
            ref = storage.save_image(f.getvalue(), p["id"])
            storage.delete_image(p.get("image", ""))
            p["image"] = ref
            storage.save_products(prods)
        flash(f"Foto {p['name']} diperbarui.")
    except Exception:
        flash("File gambar tidak dapat dibaca. Coba foto JPG / PNG lain.")


def del_product_cb(pid):
    with storage.LOCK:
        prods = storage.get_products()
        p = next((x for x in prods if x["id"] == pid), None)
        if p:
            storage.delete_image(p.get("image", ""))
        storage.save_products([x for x in prods if x["id"] != pid])
    if st.session_state.edit_pid == pid:
        st.session_state.edit_pid = None
    flash("Produk dihapus dari katalog. Jurnal lama tetap tersimpan.")


def products_view():
    st.subheader("Kelola Produk & Persediaan")
    prods = storage.get_products()
    P = {p["id"]: p for p in prods}
    edit = P.get(st.session_state.edit_pid)
    ver = st.session_state.pf_ver
    cats = categories(prods)

    with st.container(border=True, key="pform"):
        st.markdown("#### ✏️ Edit Produk" if edit else "#### ➕ Tambah Produk / Menu Baru")
        if edit:
            c0, c1 = st.columns([1, 4], vertical_alignment="center")
            with c0:
                prod_img(edit)
            c1.caption("Foto saat ini. Unggah foto baru di bawah untuk menggantinya.")
        with st.form(f"pform_{ver}"):
            a, b = st.columns(2)
            name = a.text_input("Nama produk", value=edit["name"] if edit else "", key=f"pf_name_{ver}")
            cat = b.selectbox("Kategori", cats, index=cats.index(edit["category"]) if edit else 0,
                              key=f"pf_cat_{ver}")
            newcat = b.text_input("…atau kategori baru (opsional)", key=f"pf_newcat_{ver}")
            c, d, e = st.columns(3)
            price = c.number_input("Harga jual (Rp)", min_value=0, step=500,
                                   value=int(edit["price"]) if edit else 0, key=f"pf_price_{ver}")
            hpp = d.number_input("Harga modal / HPP (Rp)", min_value=0, step=500,
                                 value=int(edit["hpp"]) if edit else 0, key=f"pf_hpp_{ver}")
            qty = e.number_input("Tambah stok (opsional)" if edit else "Stok awal", min_value=0, step=1,
                                 value=0, key=f"pf_qty_{ver}")
            f, g = st.columns([1, 2])
            emoji = f.text_input("Emoji (cadangan bila tanpa foto)", value=(edit or {}).get("emoji", "🍽️"),
                                 max_chars=4, key=f"pf_emoji_{ver}")
            photo = g.file_uploader("Foto produk (JPG / PNG / WEBP)", type=["jpg", "jpeg", "png", "webp"],
                                    key=f"pf_photo_{ver}")
            rm = st.checkbox("Hapus foto saat ini", key=f"pf_rm_{ver}") if edit and edit.get("image") else False
            s1, s2 = st.columns([1, 1])
            saved = s1.form_submit_button("Simpan Produk", type="primary")
            cancelled = s2.form_submit_button("Batal") if edit else False
        if cancelled:
            cancel_edit()
            st.rerun()
        if saved:
            if not name.strip():
                st.error("Nama produk wajib diisi.")
            else:
                try:
                    msg = save_product(edit, name, (newcat.strip() or cat), price, hpp, qty, emoji, photo, rm)
                except Exception:
                    st.error("File gambar tidak dapat dibaca. Coba foto JPG / PNG lain.")
                else:
                    flash(msg)
                    cancel_edit()
                    st.rerun()

    st.markdown("#### 📋 Daftar Produk")
    if not prods:
        st.info("Belum ada produk.")
    for p in prods:
        with st.container(border=True, key=f"prow_{p['id']}"):
            c = st.columns([1, 3, 1.6, 1.6, 1, 1.2], vertical_alignment="center")
            with c[0]:
                prod_img(p, thumb=True)
            c[1].markdown(f"**{p['name']}**  \n{p['category']}")
            c[2].markdown(f"Harga  \n**{rp(p['price'])}**")
            c[3].markdown(f"HPP  \n{rp(p['hpp'])}")
            c[4].markdown(f"Stok  \n<b class='{'low' if p['stock'] <= 5 else ''}'>{p['stock']}</b>",
                          unsafe_allow_html=True)
            c[5].markdown(f"Margin  \n{rp(p['price'] - p['hpp'])}")
            b0, b1, b2, b3, _ = st.columns([1, 1, 1, 1, 3])
            with b0.popover("📷 Foto"):
                st.file_uploader("Pilih foto (JPG / PNG / WEBP)", type=["jpg", "jpeg", "png", "webp"],
                                 key=f"ph_{p['id']}")
                st.button("Simpan foto", key=f"phb_{p['id']}", type="primary", on_click=photo_cb, args=(p["id"],))
            b1.button("Edit", key=f"edit_{p['id']}", on_click=start_edit, args=(p["id"],))
            with b2.popover("＋ Stok"):
                st.number_input("Jumlah masuk", min_value=1, step=1, value=10, key=f"addq_{p['id']}")
                st.button("Tambah stok", key=f"addb_{p['id']}", type="primary",
                          on_click=add_stock_cb, args=(p["id"],))
            with b3.popover("Hapus"):
                st.caption("Hapus dari katalog? Jurnal lama tetap tersimpan.")
                st.button("Ya, hapus", key=f"delb_{p['id']}", on_click=del_product_cb, args=(p["id"],))


def save_product(edit, name, cat, price, hpp, qty, emoji, photo, remove_photo) -> str:
    raw = photo.getvalue() if photo is not None else None
    with storage.LOCK:
        prods = storage.get_products()
        if edit:
            p = next(x for x in prods if x["id"] == edit["id"])
        else:
            p = {"id": storage.new_id("p"), "stock": 0, "image": ""}
            prods.append(p)
        if raw:
            ref = storage.save_image(raw, p["id"])      # error di sini -> produk belum tersimpan
            storage.delete_image(p.get("image", ""))
            p["image"] = ref
        elif remove_photo:
            storage.delete_image(p.get("image", ""))
            p["image"] = ""
        p.update({"name": name.strip(), "category": cat, "price": int(price), "hpp": int(hpp),
                  "emoji": emoji.strip() or "🍽️"})
        if qty:
            p["stock"] += int(qty)
        storage.save_products(prods)
        if qty:
            j = storage.get_journals()
            j.append(acct.purchase_journal(p, int(qty), "Stok awal" if not edit else "Pembelian stok",
                                           st.session_state.user["id"]))
            storage.save_journals(j)
    return f"Produk “{p['name']}” berhasil disimpan."


# ========== 7. ADMIN: RIWAYAT & REKAP (info dari semua kasir) ==========
def history_view():
    st.subheader("Riwayat & Rekap Penjualan (semua kasir)")
    live = st.toggle("🔄 Pantau langsung — segarkan otomatis tiap 10 detik", key="live")
    st.fragment(run_every=10 if live else None)(history_body)()


def history_body():
    O = storage.get_orders()
    if not O:
        st.info("Belum ada transaksi.")
        return
    f1, f2, f3 = st.columns([2, 1, 1])
    dmin = min(acct.parse_dt(o["timestamp"]).date() for o in O)
    rng = f1.date_input("Rentang tanggal", value=(dmin, date.today()), key="h_rng")
    d1, d2 = (rng[0], rng[-1]) if isinstance(rng, (tuple, list)) and len(rng) else (dmin, date.today())
    kas = f2.selectbox("Kasir", ["Semua"] + sorted({o["cashierId"] for o in O}), key="h_kas")
    pay = f3.selectbox("Pembayaran", ["Semua", "Tunai", "QRIS"], key="h_pay")
    F = [o for o in O if d1 <= acct.parse_dt(o["timestamp"]).date() <= d2
         and (kas == "Semua" or o["cashierId"] == kas) and (pay == "Semua" or o["paymentMethod"] == pay)]
    omz = sum(o["total"] for o in F)
    cnt = {}
    for o in F:
        for i in o["items"]:
            cnt[i["name"]] = cnt.get(i["name"], 0) + i["qty"]
    top = max(cnt.items(), key=lambda x: x[1]) if cnt else None
    qr = round(sum(1 for o in F if o["paymentMethod"] == "QRIS") / len(F) * 100) if F else 0
    m = st.columns(5)
    m[0].metric("Omzet", rp(omz))
    m[1].metric("Transaksi", len(F))
    m[2].metric("Rata-rata / transaksi", rp(omz / len(F)) if F else rp(0))
    m[3].metric("Menu terlaris", top[0] if top else "-")
    m[4].metric("QRIS", f"{qr}%")
    if not F:
        st.info("Tidak ada transaksi pada filter ini.")
        return
    st.markdown("**Per kasir**")
    per = {}
    for o in F:
        x = per.setdefault(o["cashierId"], {"Kasir": o["cashierId"], "Transaksi": 0, "Omzet": 0})
        x["Transaksi"] += 1
        x["Omzet"] += o["total"]
    table(pd.DataFrame([{**v, "Omzet": rp(v["Omzet"])} for v in per.values()]))
    st.markdown("**Daftar faktur**")
    table(pd.DataFrame([{"No": f"#{o['id']}", "Faktur": o["invoiceNo"], "Tanggal": acct.fmt_dt(o["timestamp"]),
                         "Kasir": o["cashierId"], "Pelanggan": o["customerName"],
                         "Bayar": o["paymentMethod"], "Total": rp(o["total"])} for o in reversed(F)]))
    pick = st.selectbox("Lihat faktur", [o["invoiceNo"] for o in reversed(F)], key="h_pick")
    show_receipt(next(o for o in F if o["invoiceNo"] == pick), "hist")


# ========== 8. ADMIN: SIKLUS AKUNTANSI ==========
def accounting_view(key="acc", admin=True, only=None):
    J = storage.get_journals()
    arch = storage.get_archive()
    if only is None:
        st.subheader("Siklus Akuntansi Otomatis")
        st.caption("Periode aktif = sejak tutup buku terakhir. Jurnal lama ada di arsip (tab Rekap & Reset Jurnal)."
                   if arch else "Dihitung real-time dari semua jurnal aktif.")
        sub = st.radio("Bagian", SUBS, horizontal=True, key=f"{key}_sub", label_visibility="collapsed")
    else:
        sub = only
    L = acct.ledger(J)
    pend, dis, hpp = (L[a]["bal"] for a in ("Pendapatan Penjualan", "Diskon Penjualan", "Harga Pokok Penjualan"))
    net, laba, modal = pend - dis, pend - dis - hpp, L["Modal Pemilik"]["bal"]

    if sub == SUBS[0]:
        R = acct.inventory_recap(J, storage.get_orders(), storage.get_products())
        table(pd.DataFrame([{"Menu": r["name"], "Stok awal": r["open"], "Pembelian": r["buy"], "Terjual": r["sold"],
                             "HPP terjual": rp(r["cost"]), "Stok akhir": r["stock"],
                             "Nilai persediaan": rp(r["value"])} for r in R]))
        st.caption(f"Total HPP terjual {rp(sum(r['cost'] for r in R))} • Nilai persediaan {rp(sum(r['value'] for r in R))}")
    elif sub == SUBS[1]:
        st.markdown("**Jurnal Khusus Penjualan**")
        rows = acct.journal_rows([j for j in J if j["type"] == "sales"], rp)
        if rows:
            table(pd.DataFrame(rows))
        else:
            st.info("Belum ada jurnal penjualan.")
        st.markdown("**Jurnal Umum** (modal, persediaan awal, pembelian stok)")
        rows = acct.journal_rows([j for j in J if j["type"] != "sales"], rp)
        if rows:
            table(pd.DataFrame(rows))
        else:
            st.info("Belum ada jurnal umum.")
        if admin:
            with st.expander("Catat setoran modal tambahan"):
                amt = st.number_input("Jumlah (Rp)", min_value=0, step=100000, value=0, key="cap_amt")
                if st.button("Simpan setoran modal", key="cap_btn"):
                    if amt > 0:
                        with storage.LOCK:
                            j = storage.get_journals()
                            j.append(acct.capital_journal(int(amt)))
                            storage.save_journals(j)
                        flash("Setoran modal dicatat (Dr Kas, Cr Modal Pemilik).")
                        st.rerun()
    elif sub == SUBS[2]:
        for a, n in acct.ACC:
            x = L[a]
            with st.expander(f"{a}  —  saldo {rp(x['bal'])}  (normal {'debit' if n == 'D' else 'kredit'})"):
                run, rows = 0, []
                for r in x["rows"]:
                    run += r["d"] - r["c"] if n == "D" else r["c"] - r["d"]
                    rows.append({"Tanggal": acct.fmt_dt(r["date"]), "Ref": r["ref"],
                                 "Debit": rp(r["d"]) if r["d"] else "", "Kredit": rp(r["c"]) if r["c"] else "",
                                 "Saldo": rp(run)})
                if rows:
                    table(pd.DataFrame(rows))
                else:
                    st.caption("Belum ada mutasi.")
    elif sub == SUBS[3]:
        D = C = 0
        rows = []
        for a, n in acct.ACC:
            d, c = (L[a]["bal"], 0) if n == "D" else (0, L[a]["bal"])
            D, C = D + d, C + c
            rows.append({"Akun": a, "Debit": rp(d) if d else "", "Kredit": rp(c) if c else ""})
        rows.append({"Akun": "TOTAL", "Debit": rp(D), "Kredit": rp(C)})
        table(pd.DataFrame(rows))
        if D == C:
            st.success("✅ Seimbang (balance)")
        else:
            st.error("⚠️ Tidak seimbang")
    elif sub == SUBS[4]:
        kas, inv, pajak = L["Kas"]["bal"], L["Persediaan Barang Dagang"]["bal"], L["Utang Pajak"]["bal"]
        aset, pas = kas + inv, pajak + modal + laba
        t = lambda rows: table(pd.DataFrame(rows, columns=["Keterangan", "Jumlah"]))
        st.markdown("**Laporan Laba Rugi**")
        t([("Pendapatan Penjualan", rp(pend)), ("Diskon Penjualan", rp(-dis)), ("Penjualan Bersih", rp(net)),
           ("Harga Pokok Penjualan", rp(-hpp)), ("Laba Kotor", rp(laba)), ("Beban Operasional", rp(0)),
           ("LABA BERSIH", rp(laba))])
        st.markdown("**Laporan Perubahan Ekuitas**")
        t([("Modal Pemilik awal", rp(modal)), ("Laba bersih periode", rp(laba)), ("Prive", rp(0)),
           ("Modal Pemilik akhir", rp(modal + laba))])
        st.markdown("**Neraca**")
        t([("Kas", rp(kas)), ("Persediaan Barang Dagang", rp(inv)), ("TOTAL ASET", rp(aset)),
           ("Utang Pajak", rp(pajak)), ("Modal Pemilik akhir", rp(modal + laba)),
           ("TOTAL KEWAJIBAN + EKUITAS", rp(pas))])
        if aset == pas:
            st.success("✅ Neraca seimbang")
        else:
            st.error("⚠️ Neraca tidak seimbang")
    else:
        st.caption("Dihitung otomatis dari saldo akun nominal saat ini; tidak mengubah data jurnal.")
        rows = []
        for e in acct.closing_entries(L):
            for l in e["lines"]:
                rows.append({"Keterangan": e["memo"], "Akun": ("      " if l["c"] else "") + l["acc"],
                             "Debit": rp(l["d"]) if l["d"] else "", "Kredit": rp(l["c"]) if l["c"] else ""})
        table(pd.DataFrame(rows))


# ========== 9. ADMIN: REKAP & RESET JURNAL (BULANAN / MINGGUAN) ==========
def period_label(key: str, mode: str) -> str:
    if mode == "week":
        y, w = key.split("-W")
        a, b = date.fromisocalendar(int(y), int(w), 1), date.fromisocalendar(int(y), int(w), 7)
        return f"Minggu ke-{int(w)} ({a.day} {BULAN[a.month - 1][:3]} – {b.day} {BULAN[b.month - 1][:3]} {b.year})"
    return month_label(key)


def close_period_cb(key: str, mode: str):
    """Arsipkan jurnal s/d periode itu, buat jurnal saldo awal, lalu kosongkan jurnal aktif."""
    with storage.LOCK:
        res = acct.close_book(storage.get_journals(), key, storage.get_products(), storage.get_orders(), mode)
        if not res:
            flash("Tidak ada jurnal untuk ditutup pada periode tersebut.")
            return
        keep, archived, carry = res
        stamp = acct.now_iso()
        arch = storage.get_archive()
        arch.extend({**j, "archived_at": stamp, "closed_period": key, "closed_mode": mode} for j in archived)
        storage.save_archive(arch)                      # arsip disimpan dulu, baru jurnal aktif diganti
        storage.save_journals(keep + ([carry] if carry else []))
    flash(f"Tutup buku {period_label(key, mode)} selesai: {len(archived)} entri jurnal diarsipkan, "
          "jurnal aktif di-reset, saldo awal dibuat otomatis.")
    st.session_state["reset_ok"] = False


def monthly_view():
    st.subheader("Rekap & Reset Jurnal")
    pick = st.radio("Periode", ["Bulanan", "Mingguan"], horizontal=True, key="per_mode")
    mode = "week" if pick == "Mingguan" else "month"
    pk = lambda j: acct.period_key(j["date"], mode)
    lbl = lambda k: period_label(k, mode)
    unit = "minggu" if mode == "week" else "bulan"
    active, arch = storage.get_journals(), storage.get_archive()
    now_k = acct.period_key(date.today().isoformat(), mode)
    stale = sorted({pk(j) for j in active if j["type"] == "sales" and pk(j) < now_k})
    if stale:
        st.warning(f"Sudah masuk {unit} baru. Jurnal belum ditutup: " + ", ".join(lbl(k) for k in stale)
                   + ". Buka bagian **Tutup Buku & Reset** di bawah.")

    sales_all = [j for j in active + arch if j["type"] == "sales"]
    keys = sorted({pk(j) for j in sales_all} | {now_k}, reverse=True)
    sel = st.selectbox(f"Pilih {unit}", keys, format_func=lbl, key=f"per_sel_{mode}")
    Jm = [j for j in sales_all if pk(j) == sel]
    S = acct.summarize(Jm)
    n_arch = len({j["id"] for j in arch if j["type"] == "sales" and pk(j) == sel})
    if n_arch:
        st.caption(f"Angka sudah termasuk {n_arch} entri jurnal {unit} ini yang telah diarsipkan lewat Tutup Buku.")
    buy = acct.purchases_total([j for j in active + arch if j["type"] == "purchase" and pk(j) == sel])

    c = st.columns(5)
    c[0].metric("Omzet (kotor)", rp(S["omzet"]))
    c[1].metric("Diskon", rp(S["diskon"]))
    c[2].metric("HPP", rp(S["hpp"]))
    c[3].metric("Laba kotor", rp(S["laba"]))
    c[4].metric("Transaksi", S["trx"])
    d = st.columns(3)
    d[0].metric("Pajak dipungut", rp(S["pajak"]))
    d[1].metric("Kas masuk", rp(S["kas"]))
    d[2].metric("Pembelian stok", rp(buy))

    if not Jm:
        st.info(f"Belum ada data penjualan pada {unit} ini.")
    else:
        t1, t2 = st.tabs(["Per Hari", "Per Akun"])
        with t1:
            days = sorted(S["daily"])
            table(pd.DataFrame([{"Tanggal": datetime.fromisoformat(x).strftime("%d/%m/%Y"),
                                 "Transaksi": S["daily"][x]["trx"], "Omzet": rp(S["daily"][x]["omzet"]),
                                 "Diskon": rp(S["daily"][x]["diskon"]), "HPP": rp(S["daily"][x]["hpp"]),
                                 "Laba kotor": rp(S["daily"][x]["omzet"] - S["daily"][x]["diskon"] - S["daily"][x]["hpp"])}
                                for x in days]))
            st.bar_chart(pd.DataFrame({"Omzet": [S["daily"][x]["omzet"] for x in days]}, index=days),
                         color=theme.C_MORNING)
        with t2:
            table(pd.DataFrame([{"Akun": k, "Debit": rp(v["d"]), "Kredit": rp(v["c"])}
                                for k, v in acct.account_totals(Jm).items()]))

    with st.expander(f"Ringkasan semua {unit}"):
        rows = []
        for k in sorted({pk(j) for j in sales_all}, reverse=True):
            s = acct.summarize([j for j in sales_all if pk(j) == k])
            done = any(pk(j) == k for j in arch)
            rows.append({"Periode": lbl(k), "Transaksi": s["trx"], "Omzet": rp(s["omzet"]),
                         "Diskon": rp(s["diskon"]), "HPP": rp(s["hpp"]), "Laba kotor": rp(s["laba"]),
                         "Status": "Sebagian/seluruhnya diarsipkan" if done else "Aktif"})
        if rows:
            table(pd.DataFrame(rows))
        else:
            st.caption("Belum ada data.")

    st.markdown("### 📒 Detail Jurnal Aktif")
    Ja = [j for j in active if pk(j) == sel]
    if not Ja:
        st.info(f"Tidak ada jurnal aktif pada {unit} ini.")
    else:
        rows = acct.journal_rows(Ja, rp)
        table(pd.DataFrame(rows))
        st.download_button(f"Unduh jurnal {unit} ini (.csv)", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"jurnal_{sel}.csv", mime="text/csv", key=f"dlj_{mode}_{sel}")

    st.markdown("### 🔄 Tutup Buku & Reset")
    with st.expander("Buka bagian reset", expanded=bool(stale)):
        st.caption(f"Semua jurnal s/d {unit} yang dipilih DIPINDAH ke arsip (tidak hilang), jurnal aktif dikosongkan, "
                   "dan 1 jurnal Saldo Awal dibuat otomatis agar neraca periode berikutnya tetap benar. "
                   "Data faktur, stok, dan Rekap Hari Ini tidak berubah. Disarankan unduh CSV dulu.")
        live = sorted({pk(j) for j in active if not acct.is_carry(j)}, reverse=True)
        if not live:
            st.info("Tidak ada jurnal aktif untuk direset.")
        else:
            rm = st.selectbox(f"Tutup buku s/d {unit}", live, format_func=lbl, key=f"reset_per_{mode}")
            n = sum(1 for j in active if pk(j) <= rm)
            st.write(f"Akan diarsipkan: **{n} entri jurnal** (sampai {lbl(rm)}).")
            ok = st.checkbox("Saya paham, jurnal aktif akan dikosongkan (data tetap tersimpan di arsip).",
                             key="reset_ok")
            st.button(f"Arsipkan & Reset Jurnal ({unit})", type="primary", disabled=not ok,
                      on_click=close_period_cb, args=(rm, mode))
    if arch:
        with st.expander("Arsip tutup buku"):
            g = {}
            for j in arch:
                m_ = j.get("closed_mode", "month")
                k = (j.get("closed_period") or j.get("closed_month"), m_, j["archived_at"])
                g[k] = g.get(k, 0) + 1
            table(pd.DataFrame([{"Ditutup s/d": period_label(k[0], k[1]), "Jenis": "Mingguan" if k[1] == "week" else "Bulanan",
                                 "Waktu": acct.fmt_dt(k[2]), "Entri": v}
                                for k, v in sorted(g.items(), key=lambda x: x[0][2], reverse=True)]))
            rows = acct.journal_rows(arch, rp)
            st.download_button("Unduh seluruh arsip (.csv)", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                               file_name="arsip_jurnal.csv", mime="text/csv", key="dl_arch")


# ========== 10. ADMIN: AKUN & PENGATURAN ==========
def users_view():
    st.subheader("Manajemen Akun")
    me = st.session_state.user["id"]
    U = storage.get_users()
    table(pd.DataFrame([{"ID": u["id"], "Password": "•" * len(u["password"]), "Role": u["role"].capitalize()}
                        for u in U]))
    with st.form("userform", clear_on_submit=True):
        a, b, c = st.columns(3)
        uid = a.text_input("ID Pengguna (ID yang sudah ada = ubah)")
        pw = b.text_input("Password")
        role = c.selectbox("Role", ["kasir", "admin"])
        if st.form_submit_button("Simpan Akun", type="primary"):
            uid = uid.strip()
            if not uid or not pw:
                st.error("ID dan password wajib diisi.")
            else:
                ex = next((u for u in U if u["id"] == uid), None)
                if ex and ex["role"] == "admin" and role != "admin" and sum(u["role"] == "admin" for u in U) == 1:
                    st.error("Minimal harus ada satu admin.")
                else:
                    if ex:
                        ex.update({"password": pw, "role": role})
                    else:
                        U.append({"id": uid, "password": pw, "role": role})
                    storage.save_users(U)
                    flash(f"Akun {uid} disimpan.")
                    st.rerun()
    d1, d2 = st.columns([2, 1], vertical_alignment="bottom")
    target = d1.selectbox("Hapus akun", [u["id"] for u in U], key="del_user")
    if d2.button("Hapus akun"):
        t = next(u for u in U if u["id"] == target)
        if target == me:
            st.error("Akun yang sedang dipakai tidak bisa dihapus.")
        elif t["role"] == "admin" and sum(u["role"] == "admin" for u in U) == 1:
            st.error("Minimal harus ada satu admin.")
        else:
            storage.save_users([u for u in U if u["id"] != target])
            flash(f"Akun {target} dihapus.")
            st.rerun()

    st.divider()
    st.subheader("Pengaturan Tampilan")
    cfg = storage.get_settings()
    with st.form("settings"):
        name = st.text_input("Nama toko", value=cfg["store_name"])
        bg = st.file_uploader("Gambar latar halaman login (JPG / PNG)", type=["jpg", "jpeg", "png", "webp"],
                              key="bg_up")
        rm = st.checkbox("Kembalikan latar login ke bawaan") if cfg.get("login_bg") else False
        if st.form_submit_button("Simpan Pengaturan", type="primary"):
            try:
                if bg is not None:
                    ref = storage.save_image(bg.getvalue(), "login_bg", storage.ASSET_DIR, (1600, 1000), 75)
                    storage.delete_image(cfg.get("login_bg", ""))
                    cfg["login_bg"] = ref
                elif rm:
                    storage.delete_image(cfg.get("login_bg", ""))
                    cfg["login_bg"] = ""
                cfg["store_name"] = name.strip() or "BURJO ASEP"
                storage.save_settings(cfg)
                flash("Pengaturan disimpan.")
                st.rerun()
            except Exception:
                st.error("File gambar tidak dapat dibaca.")


# ========== 11. HEADER & MAIN ==========
def header_view(u):
    store = html.escape(storage.get_settings()["store_name"])
    unit = f"<span class='marq-unit'>🍜 {store} ✦</span>"
    grp = "<div class='marq-grp'>" + unit * 8 + "</div>"
    t = date.today()
    tgl = f"{HARI[t.weekday()]}, {t.day:02d} {BULAN[t.month - 1]} {t.year}"
    st.markdown("<div class='marq'><div class='marq-track'>" + grp + grp + "</div></div>"
                "<div class='sub-wrap'>"
                "<span class='chip chip-a'>🧾 Sistem Kasir Point of Sale</span>"
                f"<span class='chip chip-b'>👤 Masuk sebagai <b>{html.escape(u['id'])}</b></span>"
                f"<span class='chip chip-c'>🔑 Peran: {u['role'].capitalize()}</span>"
                f"<span class='chip chip-c'>📅 {tgl}</span></div>", unsafe_allow_html=True)


def main():
    init_state()
    ensure_data()
    if not st.session_state.user:
        login_view()
        return
    theme.inject()
    u = st.session_state.user
    mid, right = st.columns([8, 1], vertical_alignment="center")
    with mid:
        header_view(u)
    if right.button("Keluar"):
        for k in ("user", "cart", "checkout", "receipt", "edit_pid"):
            st.session_state.pop(k, None)
        st.rerun()
    if st.session_state.flash:
        st.success(st.session_state.flash)
        st.session_state.flash = ""

    admin = u["role"] == "admin"
    names = ["🍜 Kasir", "📊 Rekap Hari Ini"]
    if admin:
        names += ["📦 Produk & Foto", "🧾 Riwayat & Rekap", "📚 Siklus Akuntansi", "🗓️ Rekap & Reset Jurnal", "⚙️ Akun & Pengaturan"]
    tabs = st.tabs(names)
    with tabs[0]:
        menu = st.radio("Menu kasir", ["🛒 Transaksi"] + SUBS_KASIR, horizontal=True,
                        key="kasir_menu", label_visibility="collapsed")
        if menu != "🛒 Transaksi":
            accounting_view("kasir", admin=False, only=menu)
        elif st.session_state.receipt:
            st.success("Pembayaran berhasil.")
            show_receipt(st.session_state.receipt, "kasir", closable=True)
        elif st.session_state.checkout:
            checkout_view()
        else:
            left, right_col = st.columns([1.6, 1])
            with left:
                menu_view()
            with right_col:
                cart_view()
    with tabs[1]:
        rekap_view()
    if admin:
        with tabs[2]:
            products_view()
        with tabs[3]:
            history_view()
        with tabs[4]:
            accounting_view()
        with tabs[5]:
            monthly_view()
        with tabs[6]:
            users_view()


main()
