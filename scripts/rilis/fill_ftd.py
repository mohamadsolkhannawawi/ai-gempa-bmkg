"""Dokumen Pengujian Fungsional: fill the template in place from docs/deliverables/FunctionalTest.md.
Chapter "Skenario dan Hasil Pengujian" repeats the template's "…" block (heading, Acuan, table) once per
feature group; the UAM block stays the template's own. The Lampiran repeats picture + caption.
The Ringkasan table and sentence are counted from the scenario tables, never typed by hand.

    python scripts/rilis/fill_ftd.py [out.docx]
"""
import copy
import re
import sys
from pathlib import Path

from docx.table import Table
from docx.text.paragraph import Paragraph

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import IMG, OUT, front_matter, meta  # noqa: E402
from docxfill import italicize_foreign  # noqa: E402
from docxfill import (Body, add_after, copy_range, fill_table, inline_tables, open_template, set_picture,  # noqa: E402
                      set_text, update_fields_on_open)
from mdsrc import Draft, plain  # noqa: E402

DRAFT = "--draft" in sys.argv
STATUSES = ("Lulus", "Gagal", "Tidak dapat diuji")


def wrap(el, doc):
    return Table(el, doc) if el.tag.endswith("}tbl") else Paragraph(el, doc)


def bullets_and_paras(lines):
    """Markdown lines -> [('p'|'b', text)]."""
    out, buf = [], []
    for line in lines + [""]:
        if line.startswith("- "):
            if buf:
                out.append(("p", " ".join(buf)))
                buf = []
            out.append(("b", line[2:].strip()))
        elif not line.strip() or line.startswith(("|", "#", "![")):
            if buf:
                out.append(("p", " ".join(buf)))
                buf = []
        else:
            buf.append(line.strip())
    return out


def write_flow(first, items, bullet_like):
    """first gets items[0] (a paragraph); the rest follow it, bullets as copies of bullet_like and
    text as copies of first."""
    if items[0][0] != "p":
        raise SystemExit("section must start with a paragraph")
    text_model = copy.deepcopy(first._element)
    bullet_model = copy.deepcopy(bullet_like._element)
    set_text(first, plain(items[0][1]))
    last = first
    for kind, text in items[1:]:
        el = copy.deepcopy(bullet_model if kind == "b" else text_model)
        last._element.addnext(el)
        last = Paragraph(el, first._parent)
        set_text(last, f"\u2022\t{plain(text)}" if kind == "b" else plain(text))
    return last


def pct(a, b):
    return f"{100 * a / b:.1f}".replace(".", ",") if b else "0"


def build(out):
    md = Draft("FunctionalTest.md")
    doc = open_template("Dokumen Pengujian Fungsional")
    body = Body(doc)
    front_matter(doc, "FTD", "Pengujian Fungsional Platform Pemantauan Gempa Berbasis Pipeline AI Modular",
                 "Dokumen Pengujian Fungsional")

    # 1. Pendahuluan
    set_text(body.after(body.para("Tujuan", style="Heading 2"), "p"), plain(md.paragraphs("1.1 Tujuan")[0]))
    scope = [x for k, x in bullets_and_paras(md.section("1.2 Ruang Lingkup")) if k == "b"]
    first_bullet = body.after(body.para("Ruang Lingkup", style="Heading 2"), "p")
    bullet_paras = [body.after(body.para("Ruang Lingkup", style="Heading 2"), "p", i) for i in range(4)]
    if len(scope) != 4:
        raise SystemExit(f"Ruang Lingkup: template has 4 bullets, draft has {len(scope)}")
    for p, text in zip(bullet_paras, scope):
        set_text(p, f"•\t{plain(text)}")
    rows = md.tables("1.3 Dokumen Acuan")[0][1:]
    fill_table(body.table_after("Dokumen Acuan"), [[plain(c) for c in r] for r in rows])

    # 2. Strategi dan Lingkungan
    approach = body.after(body.para("Pendekatan", style="Heading 2"), "p")
    write_flow(approach, bullets_and_paras(md.section("2.1 Pendekatan")), first_bullet)
    env = md.tables("2.2 Lingkungan Pengujian")[0][1:]
    fill_table(body.table_after("Lingkungan Pengujian"), [[plain(c) for c in r] for r in env])
    acc = md.tables("2.3 Akun dan Peran Uji")[0][1:]
    fill_table(body.table_after("Akun dan Peran Uji"), [[plain(c) for c in r] for r in acc])
    crit = md.tables("2.4 Kriteria Status")[0][1:]
    fill_table(body.table_after("Kriteria Status"), [[plain(c) for c in r] for r in crit])

    # 5. Skenario: groups from the draft
    groups = []
    for line in md.lines:
        m = re.match(r"^## (5\.\d+) (.+)$", line)
        if m:
            sec = m.group(1)
            title = m.group(2)
            acuan = next(l for l in md.section(f"{sec} {title}") if l.startswith("Acuan:"))
            table = md.tables(f"{sec} {title}")[0][1:]
            for r in table:
                if r[4] not in STATUSES:
                    raise SystemExit(f"{r[0]}: status {r[4]!r} is not one of {STATUSES}")
                if r[3] == "PENDING":
                    if not DRAFT:
                        raise SystemExit(f"{r[0]}: Hasil Aktual still PENDING (use --draft for a preview)")
                    r[3] = "Menunggu hasil e2e server"
            groups.append(dict(title=title, acuan=acuan, rows=table))
    uam = groups.pop()  # last group is the template's own UAM block
    if "UAM" not in uam["title"]:
        raise SystemExit("last scenario group must be UAM")

    head = body.para("…", style="Heading 2")
    acuan_p = body.after(head, "p")
    table = body.after(head, "t")
    blocks = [[head, acuan_p, table]]
    anchor = table
    for _ in groups[1:]:
        new = copy_range(head, table, anchor)
        blocks.append([wrap(e, doc) for e in new])
        anchor = blocks[-1][-1]
    for g, (h, a, t) in zip(groups, blocks):
        set_text(h, g["title"])
        set_text(a, plain(g["acuan"]))
        fill_table(t, [[plain(c) for c in r] for r in g["rows"]])
    uam_head = body.para("UAM User Access Matrix", style="Heading 2")
    set_text(body.after(uam_head, "p"), plain(uam["acuan"]))
    fill_table(body.after(uam_head, "t"), [[plain(c) for c in r] for r in uam["rows"]])

    # 3. Ringkasan (counted)
    summary, tot = [], [0, 0, 0, 0]
    for g in groups + [uam]:
        n = len(g["rows"])
        c = [sum(1 for r in g["rows"] if r[4] == s) for s in STATUSES]
        summary.append([plain(g["title"]), str(n)] + [str(x) for x in c])
        for i, v in enumerate([n] + c):
            tot[i] += v
    summary.append(["Total"] + [str(x) for x in tot])
    ring = body.para("Ringkasan Hasil Pengujian", style="Heading 1")
    set_text(body.after(ring, "p"),
             f"Sebanyak {tot[0]} test case dijalankan pada Seisra versi 1.0 di server riset-01 dan mode pratinjau "
             f"antarmuka. Hasil: {tot[1]} lulus ({pct(tot[1], tot[0])}%), {tot[2]} gagal, dan {tot[3]} tidak dapat diuji.")
    fill_table(body.after(ring, "t"), summary)
    extra = [l for l in md.paragraphs("3. Ringkasan") if not l.startswith("Sebanyak")]
    if extra:
        add_after(body.after(ring, "p"), [plain(x) for x in extra])

    # 4. Matriks
    trace = md.tables("4. Matriks Keterlacakan")[0][1:]
    fill_table(body.table_after("Matriks Keterlacakan Kebutuhan"), [[plain(c) for c in r] for r in trace])

    # 6. Catatan di luar cakupan
    nc = md.tables("6. Catatan di Luar Cakupan")[0][1:]
    fill_table(body.table_after("Catatan di Luar Cakupan FSD"), [[plain(c) for c in r] for r in nc])

    # Kesimpulan
    concl = md.paragraphs("Kesimpulan")
    p = body.after(body.para("Kesimpulan", style="Heading 1"), "p")
    set_text(p, plain(concl[0]))
    if len(concl) > 1:
        add_after(p, [plain(x) for x in concl[1:]])

    # Lampiran: intro + (picture, caption) per image
    lamp = body.para("Lampiran", style="Heading 1")
    intro = body.after(lamp, "p")
    texts = md.paragraphs("Lampiran")
    set_text(intro, plain(texts[0]))
    if len(texts) > 1:
        add_after(intro, [plain(x) for x in texts[1:]])
    pics = re.findall(r"!\[(.+?)\]\(img/(.+?)\)", "\n".join(md.section("Lampiran")))
    img = body.after(lamp, "img")
    cap = Paragraph(img._element.getnext(), doc)
    pairs = [(img, cap)]
    anchor = cap
    for _ in pics[1:]:
        new = copy_range(img, cap, anchor)
        pairs.append((wrap(new[0], doc), wrap(new[1], doc)))
        anchor = pairs[-1][1]
    for (pic, caption), (text, name) in zip(pairs, pics):
        path = IMG / Path(name).name
        if not path.exists():
            raise SystemExit(f"missing picture {path}")
        set_picture(pic, path, max_height_cm=10.0)
        set_text(caption, text)

    inline_tables(doc)
    italicize_foreign(doc)
    update_fields_on_open(doc)
    doc.save(out)
    print(f"saved {out}: {tot[0]} TC, {tot[1]} lulus, {tot[2]} gagal, {tot[3]} tidak dapat diuji")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    args = [a for a in sys.argv[1:] if a != "--draft"]
    build(Path(args[0]) if args else OUT / meta()["files"]["FTD"])
