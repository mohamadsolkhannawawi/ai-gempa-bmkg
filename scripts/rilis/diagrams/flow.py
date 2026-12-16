"""Gambar 3 FSD: alur proses Seisra (live dan Workbench), garis siku tanpa persilangan."""
import sys
from pathlib import Path

from svgkit import ACCENT, LINE, MUTED, Canvas, render

c = Canvas(1600, 760)
COL = [100, 340, 600, 830, 1060, 1290, 1490]
R1, R2, R3, R4 = 110, 290, 450, 640
W, H = 170, 58
AI = "#eef2ff"
STORE = "#f1f5f9"

# swimlane hints
c.rect(COL[2] - W / 2 - 12, R1 - 68, COL[5] - COL[2] + W + 24, 140, fill="#f8faff", stroke="#c7d2fe", rx=10, dash="6 4")
c.text(COL[2] - W / 2, R1 - 52, "Pipeline AI (tier mengikuti profil pipeline organisasi)", 12, anchor="start", color=ACCENT, weight="600")

c.box(COL[0], R1, W - 20, H, "Stasiun seismik", "jaringan SeedLink", fill=STORE)
c.box(COL[1], R1, W, H, "Ingest SeedLink", "waveform live")
c.box(COL[2], R1, W, H, "P-Pick", "deteksi gelombang P", fill=AI)
c.box(COL[3], R1, W, H, "Phase Arrival", "waktu tiba P dan S", fill=AI)
c.box(COL[4], R1, W, H, "Association", "kelompokkan pick", fill=AI)
c.box(COL[5], R1, W, H, "LocMag", "lokasi & magnitudo", fill=AI)

c.box(COL[1], R2, W, H, "Redis & arsip", "buffer trace, miniSEED", fill=STORE)
c.box(COL[2], R2, W, H, "Runner Workbench", "data unggahan / FDSN")
c.box(COL[5], R2, W, H, "MongoDB", "hasil + execution_meta", fill=STORE)

c.box(COL[1], R3, W, H, "WebSocket", "trace & notifikasi gempa")
c.box(COL[5], R3, W, H, "API REST", "auth, data, kredit")
c.box(COL[6], R3, W - 30, H, "Keycloak", "SSO (OIDC)", fill=STORE)

c.box((COL[1] + COL[5]) / 2, R4, 260, H, "Dashboard web", "pengguna (Vue)", fill="#e0f2fe", stroke=ACCENT)

hw = W / 2
# live chain on row 1
pairs = [(0, 1, "SeedLink"), (1, 2, "waveform"), (2, 3, "pick"), (3, 4, "arrival"), (4, 5, "cluster")]
for a, b, label in pairs:
    x1 = COL[a] + (hw - 10 if a == 0 else hw)
    x2 = COL[b] - hw
    c.path([(x1, R1), (x2, R1)], arrow_end=True)
    mid = (x1 + COL[2] - hw - 12) / 2 if b == 2 else (x1 + x2) / 2
    c.text(mid, R1 - 12, label, 11.5, color=MUTED)
# vertical links
def down(col, y1, y2, label=None, up=False):
    c.path([(col, y1 + H / 2), (col, y2 - H / 2)], arrow_end=not up, arrow_start=up)
    if label:
        c.label(col, (y1 + y2) / 2, label, 11.5)

down(COL[1], R1, R2)
down(COL[1], R2, R3, "trace live")
down(COL[2], R1, R2, "waveform sandbox", up=True)
down(COL[5], R1, R2, "event")
down(COL[5], R2, R3)
# API -> runner (Workbench run), along row 3 to column 2 then up
c.path([(COL[5] - hw, R3), (COL[2], R3), (COL[2], R2 + H / 2)], arrow_end=True)
c.label((COL[2] + COL[5]) / 2, R3, "jalankan run Workbench")
# API <-> Keycloak
c.path([(COL[5] + hw, R3), (COL[6] - (W - 30) / 2, R3)], arrow_end=True, arrow_start=True)
# WebSocket -> dashboard, API <-> dashboard
dx = (COL[1] + COL[5]) / 2
c.path([(COL[1], R3 + H / 2), (COL[1], R4), (dx - 130, R4)], arrow_end=True)
c.path([(COL[5], R3 + H / 2), (COL[5], R4), (dx + 130, R4)], arrow_end=True, arrow_start=True)
c.label(COL[5], (R3 + R4) / 2 + 10, "HTTPS (data, aksi)")
c.label(COL[1], (R3 + R4) / 2 + 10, "real-time")

# legend
ly = 720
c.text(40, ly, "Keterangan:", 12, anchor="start", weight="600")
for i, (fill, label) in enumerate([(AI, "tahap AI"), (STORE, "penyimpanan / sistem luar"), ("#fff", "layanan Seisra")]):
    x = 130 + i * 230
    c.rect(x, ly - 9, 26, 18, fill=fill, rx=4)
    c.text(x + 34, ly, label, 12, anchor="start", color=MUTED)
c.text(840, ly, "Setiap tahap AI juga menyimpan hasilnya ke MongoDB.", 12, anchor="start", color=MUTED)

render(c, Path(sys.argv[1]) if len(sys.argv) > 1 else Path("diagram-flow.png"))
