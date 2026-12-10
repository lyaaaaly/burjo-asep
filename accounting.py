"""
accounting.py - LOGIKA AKUNTANSI Burjo Asep POS (murni Python, tanpa Streamlit)
Metode perpetual: setiap faktur terbit otomatis membuat jurnal penjualan + jurnal HPP.
"""
from __future__ import annotations

import time
from datetime import datetime

# (nama akun, saldo normal) D = debit, K = kredit
ACC = [
    ("Kas", "D"),
    ("Persediaan Barang Dagang", "D"),
    ("Utang Pajak", "K"),
    ("Modal Pemilik", "K"),
    ("Pendapatan Penjualan", "K"),
    ("Diskon Penjualan", "D"),
    ("Harga Pokok Penjualan", "D"),
]
CARRY_PREFIX = "SALDO-AWAL"


def parse_dt(s: str) -> datetime:
    """Baca tanggal ISO (juga yang berakhiran 'Z' dari versi HTML) menjadi waktu lokal tanpa zona."""
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def now_iso() -> str:
    return datetime.now().isoformat()


def _jid() -> int:
    return int(time.time() * 1000)


# ---------------------------------------------------------------- pembuat jurnal
def sale_journals(order: dict) -> list:
    """Dua jurnal untuk satu faktur: (1) penjualan, (2) HPP."""
    lines = [{"acc": "Kas", "d": order["total"], "c": 0}]
    if order["discount"]:
        lines.append({"acc": "Diskon Penjualan", "d": order["discount"], "c": 0})
    lines.append({"acc": "Pendapatan Penjualan", "d": 0, "c": order["subtotal"]})
    if order["tax"]:
        lines.append({"acc": "Utang Pajak", "d": 0, "c": order["tax"]})
    base, now = _jid(), order["timestamp"]
    common = {"date": now, "ref": order["invoiceNo"], "type": "sales", "cashierId": order["cashierId"]}
    return [
        {"id": f"j{base}", **common, "memo": f"Penjualan {order['paymentMethod']}", "lines": lines},
        {"id": f"j{base + 1}", **common, "memo": "HPP penjualan",
         "lines": [{"acc": "Harga Pokok Penjualan", "d": order["totalHpp"], "c": 0},
                   {"acc": "Persediaan Barang Dagang", "d": 0, "c": order["totalHpp"]}]},
    ]


def purchase_journal(p: dict, qty: int, memo: str = "Pembelian stok", cashier: str = "") -> dict:
    """Pembelian persediaan: Dr Persediaan, Cr Kas."""
    cost = qty * p["hpp"]
    n = _jid()
    return {"id": f"j{n}", "date": now_iso(), "ref": f"BELI-{n}", "type": "purchase",
            "cashierId": cashier, "memo": f"{memo} {p['name']}",
            "meta": [{"pid": p["id"], "qty": qty, "cost": cost}],
            "lines": [{"acc": "Persediaan Barang Dagang", "d": cost, "c": 0},
                      {"acc": "Kas", "d": 0, "c": cost}]}


def capital_journal(amount: int, memo: str = "Setoran modal") -> dict:
    n = _jid()
    return {"id": f"j{n}", "date": now_iso(), "ref": f"MODAL-{n}", "type": "general", "memo": memo,
            "lines": [{"acc": "Kas", "d": amount, "c": 0}, {"acc": "Modal Pemilik", "d": 0, "c": amount}]}


def opening_journals(products: list, capital: int = 5_000_000) -> list:
    inv = sum(p["stock"] * p["hpp"] for p in products)
    d, n = now_iso(), _jid()
    out = [{"id": f"j{n}", "date": d, "ref": "MODAL", "type": "opening", "memo": "Setoran modal awal",
            "lines": [{"acc": "Kas", "d": capital, "c": 0}, {"acc": "Modal Pemilik", "d": 0, "c": capital}]}]
    if inv:
        out.append({"id": f"j{n + 1}", "date": d, "ref": "PERSEDIAAN-AWAL", "type": "opening",
                    "memo": "Persediaan awal",
                    "meta": [{"pid": p["id"], "qty": p["stock"], "cost": p["stock"] * p["hpp"]} for p in products],
                    "lines": [{"acc": "Persediaan Barang Dagang", "d": inv, "c": 0},
                              {"acc": "Modal Pemilik", "d": 0, "c": inv}]})
    return out


# ---------------------------------------------------------------- buku besar & ringkasan
def ledger(journals: list) -> dict:
    L = {a: {"normal": n, "rows": [], "d": 0, "c": 0, "bal": 0} for a, n in ACC}
    for j in sorted(journals, key=lambda x: x["date"]):
        for l in j["lines"]:
            x = L.get(l["acc"])
            if not x:
                continue
            x["d"] += l["d"]
            x["c"] += l["c"]
            x["rows"].append({"date": j["date"], "ref": j["ref"], "d": l["d"], "c": l["c"]})
    for x in L.values():
        x["bal"] = x["d"] - x["c"] if x["normal"] == "D" else x["c"] - x["d"]
    return L


def summarize(journals: list) -> dict:
    """Ringkasan penjualan dari jurnal bertipe 'sales': omzet, diskon, pajak, HPP, kas masuk, transaksi, per hari."""
    out = {"omzet": 0, "diskon": 0, "pajak": 0, "hpp": 0, "kas": 0, "trx": 0, "daily": {}}
    refs, day_refs = set(), {}
    for j in journals:
        if j.get("type") != "sales":
            continue
        day = j["date"][:10]
        d = out["daily"].setdefault(day, {"omzet": 0, "diskon": 0, "pajak": 0, "hpp": 0, "trx": 0})
        refs.add(j["ref"])
        day_refs.setdefault(day, set()).add(j["ref"])
        for l in j["lines"]:
            a = l["acc"]
            if a == "Pendapatan Penjualan":
                out["omzet"] += l["c"]; d["omzet"] += l["c"]
            elif a == "Diskon Penjualan":
                out["diskon"] += l["d"]; d["diskon"] += l["d"]
            elif a == "Utang Pajak":
                out["pajak"] += l["c"]; d["pajak"] += l["c"]
            elif a == "Harga Pokok Penjualan":
                out["hpp"] += l["d"]; d["hpp"] += l["d"]
            elif a == "Kas":
                out["kas"] += l["d"]
    out["trx"] = len(refs)
    for day, r in day_refs.items():
        out["daily"][day]["trx"] = len(r)
    out["bersih"] = out["omzet"] - out["diskon"]
    out["laba"] = out["bersih"] - out["hpp"]
    return out


def purchases_total(journals: list) -> int:
    return sum(l["d"] for j in journals if j.get("type") == "purchase"
               for l in j["lines"] if l["acc"] == "Persediaan Barang Dagang")


def account_totals(journals: list) -> dict:
    t = {}
    for j in journals:
        for l in j["lines"]:
            x = t.setdefault(l["acc"], {"d": 0, "c": 0})
            x["d"] += l["d"]
            x["c"] += l["c"]
    return t


def inventory_recap(journals: list, orders: list, products: list) -> list:
    """Rekap per menu: stok awal, pembelian, terjual, HPP terjual (khusus periode jurnal aktif)."""
    opened, bought = {}, {}
    for j in journals:
        tgt = opened if j.get("type") == "opening" else bought if j.get("type") == "purchase" else None
        if tgt is None:
            continue
        for m in j.get("meta") or []:
            tgt[m["pid"]] = tgt.get(m["pid"], 0) + m["qty"]
    refs = {j["ref"] for j in journals if j.get("type") == "sales"}
    sold, cost = {}, {}
    for o in orders:
        if o["invoiceNo"] in refs:
            for i in o["items"]:
                sold[i["id"]] = sold.get(i["id"], 0) + i["qty"]
                cost[i["id"]] = cost.get(i["id"], 0) + i["qty"] * i.get("hpp", 0)
    return [{"id": p["id"], "name": p["name"], "open": opened.get(p["id"], 0), "buy": bought.get(p["id"], 0),
             "sold": sold.get(p["id"], 0), "cost": cost.get(p["id"], 0), "stock": p["stock"],
             "value": p["stock"] * p["hpp"]} for p in products]


def closing_entries(L: dict) -> list:
    """Jurnal penutup (hanya tampilan, tidak mengubah data)."""
    pend, dis, hpp = (L[a]["bal"] for a in ("Pendapatan Penjualan", "Diskon Penjualan", "Harga Pokok Penjualan"))
    laba, ik = pend - dis - hpp, "Ikhtisar Laba Rugi"
    modal_lines = ([{"acc": ik, "d": laba, "c": 0}, {"acc": "Modal Pemilik", "d": 0, "c": laba}] if laba >= 0
                   else [{"acc": "Modal Pemilik", "d": -laba, "c": 0}, {"acc": ik, "d": 0, "c": -laba}])
    return [
        {"memo": "Menutup akun pendapatan", "lines": [{"acc": "Pendapatan Penjualan", "d": pend, "c": 0}, {"acc": ik, "d": 0, "c": pend}]},
        {"memo": "Menutup akun diskon penjualan", "lines": [{"acc": ik, "d": dis, "c": 0}, {"acc": "Diskon Penjualan", "d": 0, "c": dis}]},
        {"memo": "Menutup akun HPP", "lines": [{"acc": ik, "d": hpp, "c": 0}, {"acc": "Harga Pokok Penjualan", "d": 0, "c": hpp}]},
        {"memo": "Menutup Ikhtisar Laba Rugi ke Modal", "lines": modal_lines},
    ]


# ---------------------------------------------------------------- tutup buku / reset bulanan
def is_carry(j: dict) -> bool:
    return str(j.get("ref", "")).startswith(CARRY_PREFIX)


def period_key(date_str: str, mode: str = "month") -> str:
    """Kunci periode sebuah tanggal: 'YYYY-MM' (bulanan) atau 'YYYY-Www' (mingguan, minggu ISO Senin-Minggu)."""
    if mode == "week":
        y, w, _ = datetime.fromisoformat(date_str[:10]).isocalendar()
        return f"{y}-W{w:02d}"
    return date_str[:7]


def close_book(active: list, month: str, products: list, orders: list, mode: str = "month"):
    """
    Tutup buku s/d periode `month` (bulanan 'YYYY-MM' atau mingguan 'YYYY-Www', sesuai `mode`).
    Hasil: (jurnal_yang_tetap_aktif, jurnal_yang_diarsipkan, jurnal_saldo_awal) atau None bila tak ada isi.
    - Semua jurnal bulan <= month dipindah ke arsip (tidak dihapus permanen).
    - Dibuat 1 jurnal 'Saldo Awal' (Kas, Persediaan, Utang Pajak, Modal + laba) agar neraca periode
      berikutnya tetap benar, dan stok awal per menu dicatat untuk rekap persediaan.
    """
    target = [j for j in active if period_key(j["date"], mode) <= month]
    keep = [j for j in active if period_key(j["date"], mode) > month]
    if not any(not is_carry(j) for j in target):
        return None

    L = ledger(target)
    laba = L["Pendapatan Penjualan"]["bal"] - L["Diskon Penjualan"]["bal"] - L["Harga Pokok Penjualan"]["bal"]
    bals = [("Kas", "D", L["Kas"]["bal"]),
            ("Persediaan Barang Dagang", "D", L["Persediaan Barang Dagang"]["bal"]),
            ("Utang Pajak", "K", L["Utang Pajak"]["bal"]),
            ("Modal Pemilik", "K", L["Modal Pemilik"]["bal"] + laba)]
    lines = []
    for acc, normal, bal in bals:
        if not bal:
            continue
        debit = (bal > 0) == (normal == "D")
        lines.append({"acc": acc, "d": abs(bal) if debit else 0, "c": 0 if debit else abs(bal)})

    # stok per menu pada akhir bulan yang ditutup = stok sekarang dibalik oleh transaksi sesudahnya
    stock = {p["id"]: p["stock"] for p in products}
    keep_refs = {j["ref"] for j in keep if j.get("type") == "sales"}
    for o in orders:
        if o["invoiceNo"] in keep_refs:
            for i in o["items"]:
                if i["id"] in stock:
                    stock[i["id"]] += i["qty"]
    for j in keep:
        if j.get("type") == "purchase":
            for m in j.get("meta") or []:
                if m["pid"] in stock:
                    stock[m["pid"]] -= m["qty"]
    hpp_of = {p["id"]: p["hpp"] for p in products}
    meta = [{"pid": pid, "qty": max(0, q), "cost": max(0, q) * hpp_of[pid]} for pid, q in stock.items()]

    carry = None
    if lines:
        n = _jid()
        carry = {"id": f"j{n}", "date": now_iso(), "ref": f"{CARRY_PREFIX}-{month}", "type": "opening",
                 "memo": f"Saldo awal hasil tutup buku {month}", "meta": meta, "lines": lines}
    return keep, target, carry


# ---------------------------------------------------------------- tabel jurnal (untuk tampilan / CSV)
def fmt_dt(iso: str) -> str:
    return parse_dt(iso).strftime("%d/%m/%Y %H:%M:%S")


def journal_rows(journals: list, rp) -> list:
    rows = []
    for j in sorted(journals, key=lambda x: x["date"], reverse=True):
        for l in j["lines"]:
            rows.append({"Tanggal": fmt_dt(j["date"]), "Ref": j["ref"], "Keterangan": j["memo"],
                         "Akun": ("      " if l["c"] else "") + l["acc"],
                         "Debit": rp(l["d"]) if l["d"] else "", "Kredit": rp(l["c"]) if l["c"] else ""})
    return rows