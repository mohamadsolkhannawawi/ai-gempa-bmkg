"""Tiny SVG helpers for the release diagrams: boxes and orthogonal connectors placed by hand,
so no two lines cross. Rendered to PNG with Playwright (Chromium)."""
from html import escape

FONT = "Inter, 'Segoe UI', Arial, sans-serif"
INK, MUTED, LINE, FILL, HEAD, ACCENT = "#1f2937", "#6b7280", "#475569", "#ffffff", "#e2e8f0", "#1e3a5f"


class Canvas:
    def __init__(self, width, height):
        self.w, self.h, self.parts = width, height, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, anchor="middle", weight="normal", color=INK, italic=False):
        style = "font-style:italic;" if italic else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
                 f'fill="{color}" style="{style}" dominant-baseline="middle">{escape(s)}</text>')

    def label(self, x, y, s, size=12):
        """Text on a white pad so it stays readable on top of a line."""
        w = len(s) * size * 0.56 + 8
        self.add(f'<rect x="{x - w / 2}" y="{y - size * 0.75}" width="{w}" height="{size * 1.5}" fill="#fff"/>')
        self.text(x, y, s, size, color=MUTED, italic=True)

    def rect(self, x, y, w, h, fill=FILL, stroke=LINE, rx=6, dash=None, sw=1.5):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def box(self, cx, cy, w, h, title, sub=None, fill=FILL, stroke=LINE, bold=True, size=14):
        self.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, stroke=stroke)
        if sub:
            self.text(cx, cy - 9, title, size, weight="600" if bold else "normal")
            self.text(cx, cy + 11, sub, 11.5, color=MUTED)
        else:
            self.text(cx, cy, title, size, weight="600" if bold else "normal")

    def path(self, pts, arrow_end=False, arrow_start=False, dash=None, color=LINE, sw=1.6):
        d = " ".join(("M" if i == 0 else "L") + f"{x},{y}" for i, (x, y) in enumerate(pts))
        ms = ' marker-end="url(#arrow)"' if arrow_end else ""
        ms += ' marker-start="url(#arrowStart)"' if arrow_start else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{ms}{da}/>')

    def svg(self):
        defs = f'''<defs>
<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker>
<marker id="arrowStart" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M10,0 L0,5 L10,10 z" fill="{LINE}"/></marker>
<marker id="gen" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="14" markerHeight="14" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#fff" stroke="{LINE}" stroke-width="1.2"/></marker>
</defs>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" font-family="{FONT}"><rect width="100%" height="100%" fill="#fff"/>'
                + defs + "".join(self.parts) + "</svg>")


def render(canvas, out_png, scale=2):
    """Screenshot the SVG with Node Playwright (Chromium)."""
    import json, subprocess, tempfile
    from pathlib import Path
    tmp = Path(tempfile.mkdtemp())
    (tmp / "d.html").write_text(f"<html><body style='margin:0'>{canvas.svg()}</body></html>", encoding="utf-8")
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
        f"const p=await b.newPage({{viewport:{{width:{canvas.w},height:{canvas.h}}},deviceScaleFactor:{scale}}});"
        f"await p.goto('file://'+{json.dumps(str(tmp / 'd.html'))});"
        f"await p.locator('svg').screenshot({{path:{json.dumps(str(out_png))}}});await b.close();}})();"
    )
    (tmp / "r.cjs").write_text(js)
    subprocess.run(["node", str(tmp / "r.cjs")], check=True)
