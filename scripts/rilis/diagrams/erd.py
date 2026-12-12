"""Gambar 2 FSD: ERD koleksi inti Seisra, garis siku tanpa persilangan, notasi crow's foot."""
import sys
from pathlib import Path

from svgkit import ACCENT, HEAD, INK, LINE, MUTED, Canvas, render

c = Canvas(1480, 1060)
HDR, ROW = 30, 21
boxes = {}


def entity(name, cx, top, fields, w=200):
    h = HDR + ROW * len(fields) + 6
    x = cx - w / 2
    c.add(f'<rect x="{x}" y="{top}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="{LINE}" stroke-width="1.5"/>')
    c.add(f'<path d="M{x},{top + HDR} L{x},{top + 6} Q{x},{top} {x + 6},{top} L{x + w - 6},{top} '
          f'Q{x + w},{top} {x + w},{top + 6} L{x + w},{top + HDR} Z" fill="{HEAD}" stroke="{LINE}" stroke-width="1.5"/>')
    c.text(cx, top + HDR / 2 + 1, name, 13.5, weight="700", color=ACCENT)
    for i, (key, field) in enumerate(fields):
        y = top + HDR + ROW * i + ROW / 2 + 3
        c.text(x + 10, y, field, 12, anchor="start", color=INK)
        if key:
            c.text(x + w - 10, y, key, 10.5, anchor="end", weight="700", color=MUTED)
    boxes[name] = (cx, top, w, h)
    return boxes[name]


def end_mark(p, q, kind):
    """Cardinality mark at point q of the segment p->q (q touches the entity)."""
    (x1, y1), (x2, y2) = p, q
    dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
    if kind == "1":
        bx, by = x2 - dx * 9, y2 - dy * 9
        c.path([(bx - dy * 7, by - dx * 7), (bx + dy * 7, by + dx * 7)])
        bx, by = x2 - dx * 14, y2 - dy * 14
        c.path([(bx - dy * 7, by - dx * 7), (bx + dy * 7, by + dx * 7)])
    else:  # many
        bx, by = x2 - dx * 13, y2 - dy * 13
        for s in (-1, 0, 1):
            c.path([(bx, by), (x2 + dy * 8 * s, y2 + dx * 8 * s)])
        bx2, by2 = x2 - dx * 18, y2 - dy * 18
        c.path([(bx2 - dy * 7, by2 - dx * 7), (bx2 + dy * 7, by2 + dx * 7)])


def rel(pts, a="1", b="N", label=None, at=None):
    c.path(pts)
    end_mark(pts[1], pts[0], a)
    end_mark(pts[-2], pts[-1], b)
    if label:
        lx, ly = at if at else ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
        if len(pts) == 2 and pts[0][1] == pts[1][1] and not at:
            c.text(lx, ly - 13, label, 11.5, color=MUTED, italic=True)
        else:
            c.label(lx, ly, label, 11.5)


def bottom(n): cx, t, w, h = boxes[n]; return t + h
def top(n): return boxes[n][1]
def left(n): return boxes[n][0] - boxes[n][2] / 2
def right(n): return boxes[n][0] + boxes[n][2] / 2


# row A
A = 40
entity("plans", 115, A, [("PK", "plan_id"), ("", "price_idr"), ("", "monthly_credits"), ("", "max_tier")])
entity("subscriptions", 425, A, [("FK", "org_id"), ("FK", "plan_id"), ("", "period_end"), ("", "status")])
entity("organizations", 740, A, [("PK", "_id"), ("UK", "slug"), ("", "status"), ("", "credits_exhausted")], w=230)
entity("user", 1055, A, [("PK", "_id"), ("FK", "org_id"), ("", "role"), ("", "is_active")])
entity("audit_log", 1365, A, [("UK", "seq"), ("FK", "actor_id"), ("", "action"), ("", "hash")])
# row B: what an organization owns
B = 330
kids = [("credit_ledger", 115, [("FK", "org_id"), ("", "type"), ("", "millicredits")]),
        ("invoices", 365, [("PK", "number"), ("FK", "org_id"), ("", "amount_idr"), ("", "status")]),
        ("invites", 615, [("FK", "org_id"), ("", "role"), ("", "expires_at")]),
        ("pipeline_profiles", 865, [("FK", "org_id"), ("", "mode"), ("", "spec"), ("", "version")]),
        ("org_stations", 1115, [("FK", "org_id"), ("FK", "station_id"), ("", "enabled")]),
        ("analysis_runs", 1365, [("PK", "run_id"), ("FK", "org_id"), ("", "status"), ("", "credits_reserved")])]
for name, cx, f in kids:
    entity(name, cx, B, f, w=170)
# rows C-E: stations and AI results
entity("station", 1115, 560, [("PK", "_id"), ("", "network"), ("", "code"), ("FK", "owner_org_id")], w=170)
entity("pick", 1365, 560, [("PK", "_id"), ("FK", "station_id"), ("FK", "run_id"), ("", "source")], w=170)
entity("arrival", 1115, 790, [("FK", "pick_source_id"), ("", "phase")], w=170)
entity("cluster", 1365, 790, [("PK", "_id"), ("", "pick_ids")], w=170)
entity("magnitude", 1115, 950, [("PK", "_id"), ("", "type"), ("", "value")], w=170)
entity("event", 1365, 950, [("PK", "_id"), ("FK", "cluster"), ("", "magnitude_ids")], w=170)

ya = A + 50
rel([(right("plans"), ya), (left("subscriptions"), ya)], "1", "N", "dipilih")
rel([(left("organizations"), ya), (right("subscriptions"), ya)], "1", "N", "berlangganan")
rel([(right("organizations"), ya), (left("user"), ya)], "1", "N", "anggota")
rel([(right("user"), ya), (left("audit_log"), ya)], "1", "N", "aktor")

# organizations -> row B: outer children turn first, so no two connectors cross
ob = bottom("organizations")
exits = [680, 705, 730, 750, 775, 800]
levels = [ob + 40, ob + 80, ob + 120, ob + 120, ob + 80, ob + 40]
for (name, cx, _), ex, lv in zip(kids, exits, levels):
    rel([(ex, ob), (ex, lv), (cx, lv), (cx, top(name))], "1", "N")

rel([(1115, bottom("org_stations")), (1115, top("station"))], "N", "1", "station_id", at=(1115, (bottom("org_stations") + top("station")) / 2))
rel([(1365, bottom("analysis_runs")), (1365, top("pick"))], "1", "N", "run_id (Workbench)", at=(1365, (bottom("analysis_runs") + top("pick")) / 2))
yc = 560 + 50
rel([(right("station"), yc), (left("pick"), yc)], "1", "N")
pb = bottom("pick")
rel([(1320, pb), (1320, pb + 45), (1115, pb + 45), (1115, top("arrival"))], "1", "N", "pick_source_id", at=(1230, pb + 45))
rel([(1410, pb), (1410, top("cluster"))], "N", "1", "pick_ids", at=(1410, (pb + top("cluster")) / 2))
rel([(1365, bottom("cluster")), (1365, top("event"))], "1", "1", "menghasilkan", at=(1365, (bottom("cluster") + top("event")) / 2))
ye = 950 + 50
rel([(left("event"), ye), (right("magnitude"), ye)], "1", "N")

# legend
c.text(40, 1010, "Notasi:", 12, anchor="start", weight="600")
c.path([(100, 1010), (150, 1010)]); end_mark((150, 1010), (100, 1010), "1"); end_mark((100, 1010), (150, 1010), "N")
c.text(160, 1010, "satu ke banyak", 12, anchor="start", color=MUTED)
c.text(40, 1036, "Koleksi pendukung (lane, katalog harga, model, unggahan, notifikasi) tidak digambar.", 12, anchor="start", color=MUTED)

render(c, Path(sys.argv[1]) if len(sys.argv) > 1 else Path("diagram-erd.png"))
