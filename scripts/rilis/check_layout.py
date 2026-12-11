"""Compare a filled release document with its template in docs/laporan/Template Terbaru/.

    python scripts/rilis/check_layout.py FSD docs/rilis/out/FSD-Seisra-v1.0.docx

Passes when
- headings and numbered sub-headings (style, Word numbering, text) are identical and in order,
- every template table is still there, in order, with the same number of columns and the
  same header row (rows may be added),
- section settings (page size, margins) are unchanged,
- no placeholder or text from another project is left.
For the User Manual, the "3.1 Fitur Lain" block may repeat (that is how the template is meant
to be used); repeated blocks may only use the styles of that block.
Exit code 1 on any difference.
"""
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docxfill import TEMPLATES  # noqa: E402

LEFTOVERS = ["Lorem", "lorem", "[TOPIK]", "[NAMA SISTEM]", "Example", "Sistem Lintas", "ailogistik", "RIIM",
             "Google Maps", "Cakupan DC", "[Penjelasan Flow]", "…", "pt01-smoke-gpu03", "100 DO"]


def subhead_ids(path):
    """numIds of the numbered Normal paragraphs that act as sub-headings in the template
    (FSD "Deskripsi Sistem Aplikasi" ...). Numbered list items (BRD, PTD) are not among them."""
    d = docx.Document(str(path))
    ids = set()
    for p in d.paragraphs:
        num = p._element.find(f".//{qn('w:numId')}")
        if num is not None and p.style.name == "Normal" and p.text.strip() and "Lorem" not in p.text:
            ids.add(num.get(qn("w:val")))
    return ids


def outline(path, subheads):
    d = docx.Document(str(path))
    out = []
    for el in d.element.body.iterchildren():
        if el.tag == qn("w:p"):
            style_id = el.find(f"{qn('w:pPr')}/{qn('w:pStyle')}")
            style = style_id.get(qn("w:val")) if style_id is not None else "Normal"
            num = el.find(f".//{qn('w:numId')}")
            numbered = num is not None
            text = "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()
            if style.lower().startswith(("heading", "title")) or (numbered and style == "Normal" and num.get(qn("w:val")) in subheads):
                out.append(("H", style, numbered, text))
        elif el.tag == qn("w:tbl"):
            rows = el.findall(qn("w:tr"))
            first = rows[0] if rows else None
            cols = len(el.findall(f"{qn('w:tblGrid')}/{qn('w:gridCol')}"))
            header = []
            if first is not None:
                header = ["".join(t.text or "" for t in tc.iter(qn("w:t"))).strip() for tc in first.findall(qn("w:tc"))]
            out.append(("T", cols, tuple(header)))
    sect = [(s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin) for s in d.sections]
    text = "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(
        c.text for t in d.tables for r in t.rows for c in r.cells)
    return out, sect, text


def main():
    name, built = sys.argv[1], Path(sys.argv[2])
    template = TEMPLATES / f"Template {name}.docx"
    ids = subhead_ids(template)
    tpl, tpl_sect, _ = outline(template, ids)
    out, out_sect, text = outline(built, ids)
    problems = []
    # Header rows of data tables are compared; tables whose header row is itself data
    # (cover, Informasi Dokumen, Security checklist first rows) only by column count.
    data_header = lambda h: all(h) and not any(x.startswith(("Version", "Nama File", "1", "2", "3", "4", "5", "6", "7", "8")) for x in h)
    def compare(a_list, b_list):
        if len(a_list) != len(b_list):
            problems.append(f"jumlah heading+tabel berbeda: template {len(a_list)}, hasil {len(b_list)}")
        for i, (a, b) in enumerate(zip(a_list, b_list)):
            if a[0] != b[0]:
                problems.append(f"#{i}: {a} menjadi {b}")
            elif a[0] == "H" and a != b:
                problems.append(f"#{i} heading berubah: {a} -> {b}")
            elif a[0] == "T" and (a[1] != b[1] or (data_header(a[2]) and a[2] != b[2])):
                problems.append(f"#{i} tabel berubah: {a[1:]} -> {b[1:]}")

    if name == "User Manual":
        cut = next(i for i, x in enumerate(tpl) if x[0] == "H" and x[3].startswith("3.1"))
        compare(tpl[:cut], out[:cut])
        allowed = {("H", "Heading2")}
        for x in out[cut:]:
            if x[0] == "H" and (x[1], x[2]) not in {(t[1], t[2]) for t in tpl[cut - 1:] if t[0] == "H"}:
                problems.append(f"gaya heading tidak ada di blok berulang: {x}")
            if x[0] == "T" and (x[1], x[2]) != (2, ("Isian", "Keterangan")) and x not in tpl:
                problems.append(f"tabel di blok berulang bukan tabel Isian/Keterangan: {x}")
    elif name in ("Dokumen Pengujian Fungsional", "Dokumen Pengujian Performa"):
        # the "…" block (Heading 2 + its tables) repeats once per group, up to the UAM heading (FTD)
        # or the next Heading 1 (PTD)
        cut = next(i for i, x in enumerate(tpl) if x[0] == "H" and x[3] == "…")
        is_end = (lambda x: x[0] == "H" and x[3].startswith("UAM")) if "Fungsional" in name else \
                 (lambda x: x[0] == "H" and x[1] == "Heading1")
        end_t = next(i for i in range(cut + 1, len(tpl)) if is_end(tpl[i]))
        end_o = next((i for i in range(cut + 1, len(out)) if is_end(out[i])), None)
        if end_o is None:
            problems.append("akhir blok berulang tidak ditemukan")
        else:
            compare(tpl[:cut], out[:cut])
            block = tpl[cut:end_t]
            reps = out[cut:end_o]
            if not reps or len(reps) % len(block):
                problems.append(f"blok berulang tidak utuh ({len(reps)} elemen)")
            for i, x in enumerate(reps):
                a = block[i % len(block)]
                if a[0] != x[0] or (a[0] == "H" and a[1:3] != x[1:3]) or (a[0] == "T" and a != x):
                    problems.append(f"blok berulang #{i}: {a} menjadi {x}")
            compare(tpl[end_t:], out[end_o:])
    else:
        compare(tpl, out)
    if tpl_sect != out_sect:
        problems.append("ukuran halaman atau margin berubah")
    headers = {h for x in tpl if x[0] == "T" for h in x[2]}
    for word in LEFTOVERS:
        if word in headers:
            continue  # part of a template table header that must stay as it is
        if word in text:
            idx = text.index(word)
            problems.append(f"sisa placeholder {word!r}: ...{text[max(0, idx - 40):idx + 40]!r}")
    if problems:
        print(f"GAGAL {built.name}:")
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print(f"LULUS {built.name}: struktur sama dengan Template {name}.docx")


if __name__ == "__main__":
    main()
