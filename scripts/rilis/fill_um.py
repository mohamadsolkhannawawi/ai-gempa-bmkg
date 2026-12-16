"""User Manual: fill docs/laporan/Template Terbaru/Template User Manual.docx in place.
Chapter 3 repeats the template's "3.1 Fitur Lain" block once per feature.

    python scripts/rilis/fill_um.py [out.docx]
"""
import sys
from pathlib import Path

from docx.text.paragraph import Paragraph
from docx.table import Table

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import IMG, OUT, front_matter  # noqa: E402
from docxfill import italicize_foreign  # noqa: E402
from docxfill import (Body, copy_range, fill_paragraphs, fill_table, inline_tables, open_template, set_picture,  # noqa: E402
                      set_text, update_fields_on_open)
from mdsrc import Draft, plain  # noqa: E402

from um_features import FEATURES  # noqa: E402


def els_between(first, last):
    out, on = [], False
    for el in first._element.getparent().iterchildren():
        if el is first._element:
            on = True
        if on:
            out.append(el)
        if el is last._element:
            break
    return out


def wrap(el, doc):
    return Table(el, doc) if el.tag.endswith("}tbl") else Paragraph(el, doc)


def steps_from(md, heading):
    return [plain(l) for l in md.section(heading) if l[:2].rstrip(".").isdigit()]


def build(out):
    md = Draft("UserManual.md")
    doc = open_template("User Manual")
    body = Body(doc)
    front_matter(doc, "UM", "Panduan Pengguna Platform Pemantauan Gempa Seisra", "User Manual")

    set_text(body.after(body.para("1.1 Tujuan User Manual"), "p"), plain(md.paragraphs("1.1 Tujuan")[0]))
    scope = [plain(l[2:]) for l in md.section("1.2 Ruang Lingkup") if l.startswith("- ")]
    first = body.after(body.para("1.2 Ruang Lingkup Sistem"), "p")
    items = [first, body.after(first, "p"), body.after(first, "p", 1)]
    for p, t in zip(items, scope):
        set_text(p, t)
    from docxfill import add_after
    add_after(items[-1], scope[3:], like=items[-1])
    roles = md.tables("1.3 Peran Pengguna")[0][1:]
    fill_table(body.table_after("1.3 Peran Pengguna"), [[plain(c) for c in r] for r in roles])
    flow = [plain(l[3:]) for l in md.section("1.4 Alur Kerja") if l[:2].rstrip(".").isdigit()]
    first = body.after(body.para("1.4 Alur Kerja"), "p")
    items = [first, body.after(first, "p"), body.after(first, "p", 1)]
    for p, t in zip(items, flow):
        set_text(p, t)
    add_after(items[-1], flow[3:], like=items[-1])

    # 2.1 Login
    login = body.para("2.1 Login")
    set_text(body.after(login, "p"), "Seisra diakses melalui https://seisra.multihazard.site/. Setiap pengguna masuk dengan akun "
             "yang dibuat admin organisasi, melalui undangan, atau melalui SSO Keycloak.")
    set_picture(body.after(login, "img"), IMG / "login-light.png")
    set_text(body.para("Gambar 1."), "Gambar 1. Halaman login")
    login_steps = steps_from(md, "2.1 Login")
    fill_paragraphs(body.para("1. Lorem ipsum"), login_steps)

    # 2.2 Dashboard
    dash = body.para("2.2 Dashboard Administrator")
    set_text(body.after(dash, "p"), plain(md.paragraphs("2.2 Dashboard")[0]))
    set_picture(body.after(dash, "img"), IMG / "home-light.png")
    set_text(body.para("Gambar 2."), "Gambar 2. Beranda (dashboard)")

    menu = md.tables("2.3 Menu Utama")[0][1:]
    menu[0][1] += ". Pill kredit di navbar menampilkan plan dan sisa kredit; kuning pada pemakaian 80% atau lebih, merah saat habis"
    fill_table(body.table_after("2.3 Menu Utama"), [[plain(a), plain(b)] for a, b in menu])

    # 3. repeated feature blocks
    chap = body.para("3. Fitur Lain")
    set_text(chap, "3. Fitur Aplikasi")
    head = body.para("3.1 Fitur Lain")
    last_cap = body.para("Gambar 20.")
    model = [el for el in els_between(head, last_cap)]
    anchor = last_cap
    blocks = [model]
    for _ in FEATURES[1:]:
        new = copy_range(wrap(model[0], doc), wrap(model[-1], doc), anchor)
        blocks.append(new)
        anchor = wrap(new[-1], doc)
    fig = 3
    for n, (feat, els) in enumerate(zip(FEATURES, blocks), start=1):
        h, intro, img1, cap1, mid, table, blank1, after, blank2, img2, cap2 = [wrap(e, doc) for e in els]
        set_text(h, f"3.{n} {feat['title']}")
        set_text(intro, feat["intro"])
        if feat.get("img"):
            set_picture(img1, IMG / f"{feat['img']}.png")
            set_text(cap1, f"Gambar {fig}. {feat['cap']}")
            fig += 1
        else:
            for x in (img1, cap1):
                x._element.getparent().remove(x._element)
        steps = feat.get("steps") or (steps_from(md, feat["draft"]) if feat.get("draft") else None)
        if steps:
            fill_paragraphs(mid, steps)
        else:
            mid._element.getparent().remove(mid._element)
        rows = feat.get("table")
        if isinstance(rows, str):
            rows = [[plain(a), plain(b)] for a, b in md.tables(rows[6:])[0][1:]]
        if rows:
            fill_table(table, rows)
        else:
            table._element.getparent().remove(table._element)
        if feat.get("after"):
            set_text(after, feat["after"])
        else:
            after._element.getparent().remove(after._element)
            blank1._element.getparent().remove(blank1._element)
        if feat.get("img2"):
            set_picture(img2, IMG / f"{feat['img2']}.png")
            set_text(cap2, f"Gambar {fig}. {feat['cap2']}")
            fig += 1
        else:
            for x in (blank2, img2, cap2):
                x._element.getparent().remove(x._element)

    inline_tables(doc)
    italicize_foreign(doc)
    update_fields_on_open(doc)
    doc.save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "User-Manual-Seisra-v1.0.docx"))
