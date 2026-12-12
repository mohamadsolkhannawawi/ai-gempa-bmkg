"""Gambar 1 FSD: diagram use case Seisra (aktor kiri, sistem eksternal kanan, garis lurus)."""
import sys
from pathlib import Path

from svgkit import ACCENT, LINE, MUTED, Canvas, render

c = Canvas(1160, 930)
UC_X, UC_W, UC_H = 560, 390, 44
BUS_L, BUS_R = 235, 860
EXT_X, EXT_W = 1010, 210

bands = [
    ("Viewer", [("Masuk (login lokal atau SSO)", "kc"), ("Pantau gempa, stasiun, dan trace live", "sl"),
                ("Lihat Origin Locator, plan, dan pipeline", None)]),
    ("Operator", [("Koreksi fase dan commit event", None), ("Jalankan dan bandingkan run Workbench", "fdsn")]),
    ("Admin organisasi", [("Kelola stasiun organisasi", "fdsn"), ("Atur AI Pipeline live", None),
                          ("Kelola plan, kredit, dan invoice", None), ("Kelola anggota dan organisasi", None),
                          ("Lihat Log Audit organisasi", None)]),
    ("Superadmin", [("Kelola katalog platform", None), ("Tandai invoice lunas, audit semua organisasi", None)]),
]

c.text(UC_X, 26, "Seisra", 15, weight="700", color=ACCENT)
y, step, gap = 70, 58, 40
actor_pos, ext_hits = [], {"kc": [], "sl": [], "fdsn": []}
uc_rows = []
for name, ucs in bands:
    ys = [y + i * step for i in range(len(ucs))]
    uc_rows.append((name, ys, ucs))
    y = ys[-1] + step + gap
top, bottom = 44, y - step - gap + 40
c.rect(UC_X - UC_W / 2 - 40, top, UC_W + 80, bottom - top, fill="#f8fafc", stroke="#94a3b8", rx=10)

def actor(x, y, name):
    c.add(f'<circle cx="{x}" cy="{y - 26}" r="9" fill="#fff" stroke="{LINE}" stroke-width="1.6"/>')
    c.path([(x, y - 17), (x, y + 6)]); c.path([(x - 14, y - 8), (x + 14, y - 8)])
    c.path([(x, y + 6), (x - 11, y + 24)]); c.path([(x, y + 6), (x + 11, y + 24)])
    c.text(x, y + 40, name, 13, weight="600")

for name, ys, ucs in uc_rows:
    ay = (ys[0] + ys[-1]) / 2
    ax = 95
    actor(ax, ay, name)
    actor_pos.append((ax, ay))
    c.path([(ax + 22, ay), (BUS_L, ay)])
    if len(ys) > 1:
        c.path([(BUS_L, ys[0]), (BUS_L, ys[-1])])
    for uy, (label, ext) in zip(ys, ucs):
        c.path([(BUS_L, uy), (UC_X - UC_W / 2, uy)])
        c.add(f'<ellipse cx="{UC_X}" cy="{uy}" rx="{UC_W / 2}" ry="{UC_H / 2}" fill="#fff" stroke="{LINE}" stroke-width="1.5"/>')
        c.text(UC_X, uy, label, 13.5)
        if ext:
            ext_hits[ext].append(uy)

# generalization: higher role inherits the use cases of the role above it in the picture
for (x1, y1), (x2, y2) in zip(actor_pos, actor_pos[1:]):
    c.add(f'<path d="M{x2},{y2 - 37} L{x1},{y1 + 52}" fill="none" stroke="{LINE}" stroke-width="1.4" '
          f'stroke-dasharray="5 4" marker-end="url(#gen)"/>')
    c.label(x1, (y1 + 52 + y2 - 37) / 2, "mewarisi", 11.5)

# external systems
def ext_box(y, title, sub):
    c.rect(EXT_X - EXT_W / 2, y - 25, EXT_W, 50, fill="#f1f5f9")
    c.text(EXT_X, y - 8, f"«sistem» {title}", 13.5, weight="600")
    c.text(EXT_X, y + 11, sub, 11.5, color=MUTED)

for key, title, sub in (("kc", "Keycloak", "identitas & SSO"), ("sl", "Server SeedLink", "waveform live")):
    yy = ext_hits[key][0]
    c.path([(UC_X + UC_W / 2, yy), (EXT_X - EXT_W / 2, yy)])
    ext_box(yy, title, sub)
ys = ext_hits["fdsn"]
fy = (ys[0] + ys[-1]) / 2
for yy in ys:
    c.path([(UC_X + UC_W / 2, yy), (BUS_R, yy)])
c.path([(BUS_R, ys[0]), (BUS_R, ys[-1])]); c.path([(BUS_R, fy), (EXT_X - EXT_W / 2, fy)])
ext_box(fy, "Layanan FDSN", "data & metadata stasiun")

c.h = int(bottom + 20)
render(c, Path(sys.argv[1]) if len(sys.argv) > 1 else Path("diagram-usecase.png"))
