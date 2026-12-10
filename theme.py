"""theme.py - Palet warna & CSS Burjo Asep POS (sama untuk kasir dan admin)."""
from __future__ import annotations

import base64
import random
from urllib.parse import quote

import streamlit as st

C_BUTTER = "#FFF2B2"   # Buttercup Sky
C_DEWY = "#A8C6E7"     # Dewy Blue
C_SUN = "#FFE08A"      # Sunwashed
C_CLOUD = "#FFF7D6"    # Cloud Puff
C_MORNING = "#7FA8D6"  # Morning Breeze
C_INK = "#2F4B6E"      # biru tua turunan Morning Breeze (agar teks terbaca)
C_DEEP = "#3F6B9E"
C_DANGER = "#C0392B"

FONT = "@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');"

ROOT = (f":root{{--butter:{C_BUTTER};--dewy:{C_DEWY};--sun:{C_SUN};--cloud:{C_CLOUD};"
        f"--morning:{C_MORNING};--ink:{C_INK};--deep:{C_DEEP};}}")

BASE_CSS = """
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-family: 'Poppins', sans-serif; }
.stApp { background: linear-gradient(180deg, var(--cloud) 0%, var(--butter) 100%); color: var(--ink); }
[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp label, .stApp li { color: var(--ink); }
.block-container { padding-top: 2rem; max-width: 1400px; }

/* Judul */
.brand { text-align:center; font-weight:800; font-size:64px; letter-spacing:2px; line-height:1.1;
  color: var(--sun); -webkit-text-stroke: 3px #fff; paint-order: stroke fill;
  text-shadow: 0 4px 8px rgba(127,168,214,.55); margin: 0 0 18px 0; }

/* Tombol */
[data-testid^="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { background: var(--morning); color:#fff; border:none;
  border-radius:12px; font-weight:600; box-shadow: 0 3px 8px rgba(127,168,214,.45); }
[data-testid^="stBaseButton-primary"]:hover { background:#6592c4; color:#fff; }
[data-testid^="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] { background: var(--sun); color: var(--ink); border:none;
  border-radius:12px; font-weight:600; }
[data-testid^="stBaseButton-secondary"]:hover { background: var(--butter); color: var(--ink); }
[data-testid^="stBaseButton-"]:disabled { opacity:.5; }
[data-testid="stDownloadButton"] button { background: var(--dewy); color: var(--ink); border:none; border-radius:12px; font-weight:600; }

/* Input */
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {
  background:#fff !important; border:1px solid var(--dewy) !important; border-radius:12px !important; }
div[data-baseweb="input"] input { color: var(--ink); }
[data-testid="stFileUploaderDropzone"] { background: rgba(255,255,255,.8); border:2px dashed var(--dewy); border-radius:14px; }
[data-testid="stFileUploaderDropzone"] button { background: var(--sun); color: var(--ink); border:none; }

/* Tab */
button[data-baseweb="tab"] { color: var(--ink); font-weight:600; }
button[data-baseweb="tab"][aria-selected="true"] { color: var(--deep); }
[data-baseweb="tab-highlight"] { background: var(--morning) !important; }
[data-baseweb="tab-border"] { background: var(--dewy) !important; }

/* Kartu & metrik */
div[data-testid="stVerticalBlockBorderWrapper"] { border-color: var(--dewy) !important; border-radius:16px; }
[class*="st-key-card_"], [class*="st-key-cartitem_"], [class*="st-key-sumbox"], [class*="st-key-prow_"], [class*="st-key-pform"] {
  background: rgba(255,255,255,.72); border-radius:16px; }
[class*="st-key-card_"] button { width:100%; }
[data-testid="stMetric"] { background: rgba(255,255,255,.78); border:1px solid var(--dewy);
  border-radius:14px; padding:12px 16px; }
[data-testid="stMetricValue"] { color: var(--deep); }
[data-testid="stExpander"] { background: rgba(255,255,255,.6); border:1px solid var(--dewy); border-radius:14px; }
[data-testid="stImage"] img { border-radius:12px; }
hr { border-color: var(--dewy) !important; }
.ph { aspect-ratio: 4/3; display:flex; align-items:center; justify-content:center; font-size:54px;
  border-radius:12px; background: linear-gradient(135deg, var(--butter), var(--dewy)); }
.ph-sm { width:64px; height:48px; display:flex; align-items:center; justify-content:center; font-size:26px;
  border-radius:10px; background: linear-gradient(135deg, var(--butter), var(--dewy)); }
.low { color:#C0392B; font-weight:700; }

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


def inject(extra: str = "") -> None:
    st.markdown(f"<style>{FONT}{ROOT}{BASE_CSS}{extra}</style>", unsafe_allow_html=True)


def skyline_uri() -> str:
    """Latar siluet gedung (SVG) untuk halaman login: dua lapis gedung + jendela bercahaya, warna mengikuti palet."""
    rnd = random.Random(7)
    parts = [f"<circle cx='1150' cy='170' r='110' fill='{C_SUN}' fill-opacity='0.55'/>"]
    for layer, (hmin, hmax, op, col) in enumerate([(160, 420, 0.35, C_DEWY), (110, 330, 0.55, C_SUN)]):
        x = -20 if layer == 0 else 10
        while x < 1440:
            w, h = rnd.randint(40, 95), rnd.randint(hmin, hmax)
            y = 500 - h
            parts.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{col}' fill-opacity='{op}'/>")
            if layer == 1:
                for wy in range(y + 14, 490, 26):
                    for wx in range(x + 8, x + w - 10, 16):
                        if rnd.random() < 0.35:
                            parts.append(f"<rect x='{wx}' y='{wy}' width='6' height='10' fill='#fff' fill-opacity='0.75'/>")
            x += w + rnd.randint(0, 10)
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 500' preserveAspectRatio='none'>"
           + "".join(parts) + "</svg>")
    return "data:image/svg+xml;utf8," + quote(svg)


def image_uri(data: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(data).decode()


def login_css(custom_bg: bytes | None) -> str:
    """Latar login: foto buatan admin (bila ada, diberi wash kuning) atau siluet gedung bawaan."""
    if custom_bg:
        bg = (f'linear-gradient(180deg, rgba(255,242,178,.62), rgba(255,247,214,.74)), '
              f'url("{image_uri(custom_bg)}") center / cover no-repeat')
    else:
        bg = (f'url("{skyline_uri()}") bottom center / 100% 45% no-repeat, '
              f'linear-gradient(180deg, {C_BUTTER} 0%, {C_CLOUD} 60%, {C_SUN} 100%)')
    return f"""
    [data-testid="stAppViewContainer"] {{ background: {bg}; }}
    [data-testid="stForm"] {{ border:none; background:transparent; padding:0; }}
    [data-testid="stForm"] label p {{ text-align:center; width:100%; text-transform:uppercase;
      font-weight:800; letter-spacing:1px; color:#fff !important;
      -webkit-text-stroke: 1px {C_MORNING}; paint-order: stroke fill;
      text-shadow: 0 2px 4px rgba(127,168,214,.6); }}
    [data-testid="stForm"] div[data-baseweb="input"] {{ border-radius:22px !important;
      box-shadow: 0 4px 10px rgba(127,168,214,.35); }}
    [data-testid="stFormSubmitButton"] {{ display:flex; justify-content:center; margin-top:8px; }}
    [data-testid="stFormSubmitButton"] button {{ padding: 8px 48px; }}
    """