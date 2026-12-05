"""Build the release documents (docs/deliverables/*.md) into the official .docx templates.

    .venv/Scripts/python scripts/build_docs.py            # every docs/deliverables/*.md
    .venv/Scripts/python scripts/build_docs.py BRD        # only BRD.md

Needs python-docx (a writing tool, not an application dependency).

The template keeps its cover, approval table, table of contents, "Informasi Dokumen" and
"Histori Perubahan Dokumen". Everything after the history table is replaced by the Markdown
body, written with the template's own styles; tables copy the look of the history table.

Markdown subset: front matter (`key: value` between `---` lines), `#`/`##`/`###` headings,
paragraphs, `- ` bullets, `1. ` numbered items, `|` tables (first row = header), `**bold**`,
and `![Gambar N. caption](path)` (a missing image leaves a marked placeholder).
"""
import copy
import re
import sys
from pathlib import Path

import docx
from docx.image.image import Image
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

ROOT = Path(__file__).resolve().parents[1]
SOURCE, TEMPLATES, OUT = ROOT / "docs" / "deliverables", ROOT / "docs" / "laporan", ROOT / "docs" / "deliverables"


def parse(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        head, body = text[3:].split("\n---", 1)
        meta = dict(line.split(":", 1) for line in head.strip().splitlines() if ":" in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
    return meta, body.strip("\n").splitlines()


def set_text(paragraph, text):
    """Replace a paragraph's text and keep the formatting of its first run."""
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(text)
        return
    runs[0].text = text
    for run in runs[1:]:
        run._r.getparent().remove(run._r)


def add_inline(paragraph, text):
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text.replace("`", ""))):
        if part:
            paragraph.add_run(part).bold = bool(i % 2)


def fill_front(document, meta):
    for p in document.paragraphs[:30]:
        if "[TOPIK]" in p.text:
            set_text(p, meta["topik"])
        elif "[NAMA SISTEM]" in p.text:
            set_text(p, meta["sistem"])
        elif p.text.startswith("Persetujuan Dokumen"):
            set_text(p, re.sub(r"^Persetujuan Dokumen .+? menunjukkan", f"Persetujuan {meta['judul']} menunjukkan", p.text))
    version, date = meta["versi"], meta["tanggal"]
    page_header = {"Tanggal Terbit": f": {date}", "Klasifikasi": f": {meta.get('klasifikasi', 'Rahasia')}"}
    for section in document.sections:
        for header in (section.header, section.first_page_header, section.even_page_header):
            for table in header.tables:
                for row in table.rows:
                    for key, cell in zip(row.cells, row.cells[1:]):
                        if key.text.strip() in page_header:
                            set_text(cell.paragraphs[0], page_header[key.text.strip()])
    cover, _, info, history = document.tables[:4]
    set_text(cover.cell(0, 0).paragraphs[0], f"Version: Versi {version}")
    set_text(cover.cell(0, 1).paragraphs[0], f"Revision Date: {date}")
    values = {"Nama File": meta["file"], "Tanggal": date, "Versi": f"Versi {version}", "Klasifikasi": meta.get("klasifikasi", "Rahasia")}
    for row in info.rows:
        key = row.cells[0].text.strip()
        if key in values:
            set_text(row.cells[1].paragraphs[0], values[key])
    rows = [r.split("|") for r in meta.get("histori", f"{version}|{date}|Dokumen awal|{meta.get('penulis', 'Tim Seisra')}").split(";")]
    for i, row in enumerate(history.rows[1:]):
        cells = [str(i + 1), f"Versi {rows[i][0]}", rows[i][1], rows[i][2], rows[i][3]] if i < len(rows) else [str(i + 1), "", "", "", ""]
        for cell, value in zip(row.cells, cells):
            set_text(cell.paragraphs[0], value)
    return history


def clear_body_after(table):
    """Drop everything after the history table except the final section properties."""
    body = table._tbl.getparent()
    after = False
    for el in list(body):
        if el is table._tbl:
            after = True
        elif after and el.tag != qn("w:sectPr"):
            body.remove(el)


def bullet_format(document):
    """Paragraph properties of the template's first bulleted paragraph, or None."""
    try:
        numbering = document.part.numbering_part.element
    except NotImplementedError:  # template without numbering definitions
        return None
    abstract = {a.get(qn("w:abstractNumId")): a for a in numbering.findall(qn("w:abstractNum"))}
    bullets = set()
    for num in numbering.findall(qn("w:num")):
        lvl = abstract[num.find(qn("w:abstractNumId")).get(qn("w:val"))].find(qn("w:lvl"))
        if lvl.find(qn("w:numFmt")).get(qn("w:val")) == "bullet":
            bullets.add(num.get(qn("w:numId")))
    for p in document.paragraphs:
        num_id = p._p.find(f"{qn('w:pPr')}/{qn('w:numPr')}/{qn('w:numId')}")
        if num_id is not None and num_id.get(qn("w:val")) in bullets and not p.style.name.startswith("Heading"):
            return copy.deepcopy(p._p.pPr)
    return None


class Writer:
    def __init__(self, document, proto_table, bullet_ppr=None):
        self.bullet_ppr = bullet_ppr
        self.d = document
        self.body = document.element.body
        self.sect = self.body.find(qn("w:sectPr"))
        self.proto = proto_table._tbl
        names = {s.name for s in document.styles}
        self.style = lambda *options: next((o for o in options if o in names), "Normal")

    def _append(self, el):
        self.sect.addprevious(el)
        return el

    def paragraph(self, text="", style="Normal"):
        p = self.d.add_paragraph(style=style)  # python-docx appends before sectPr
        add_inline(p, text)
        return p

    def bullet(self, text):
        if self.bullet_ppr is None:
            return self.paragraph(f"• {text}", self.style("List Paragraph"))
        p = self.paragraph(text)
        if p._p.pPr is not None:
            p._p.remove(p._p.pPr)
        p._p.insert(0, copy.deepcopy(self.bullet_ppr))
        return p

    def page_break(self):
        p = self.d.add_paragraph()
        br = OxmlElement("w:br")
        br.set(qn("w:type"), "page")
        p.add_run()._r.append(br)

    def image(self, caption, path):
        file = (SOURCE / path) if path else None
        if file and file.is_file():
            size = Image.from_file(str(file))
            # 15 cm wide, unless that makes it taller than 20 cm (tall diagrams must fit a page)
            width = min(15.0, 20.0 * size.px_width / size.px_height)
            self.d.add_picture(str(file), width=Cm(width))
            self.d.paragraphs[-1].alignment = 1
        else:
            self.paragraph(f"[Tempel gambar: {caption}]", self.style("Caption"))
        self.paragraph(caption, self.style("Caption"))

    def table(self, rows):
        n = len(rows[0])
        tbl = copy.deepcopy(self.proto)
        proto_rows = tbl.findall(qn("w:tr"))
        head_proto, data_proto = proto_rows[0], proto_rows[1] if len(proto_rows) > 1 else proto_rows[0]
        for tr in proto_rows:
            tbl.remove(tr)
        grid = tbl.find(qn("w:tblGrid"))
        total = sum(int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol")))
        widths = self._widths(rows, total)
        for g in list(grid):
            grid.remove(g)
        for w in widths:
            col = OxmlElement("w:gridCol")
            col.set(qn("w:w"), str(w))
            grid.append(col)
        for i, values in enumerate(rows):
            tr = copy.deepcopy(head_proto if i == 0 else data_proto)
            cells = tr.findall(qn("w:tc"))
            proto_cell = cells[1] if len(cells) > 1 else cells[0]
            for tc in cells:
                tr.remove(tc)
            for value, w in zip(values + [""] * (n - len(values)), widths):
                tc = copy.deepcopy(cells[0] if i == 0 else proto_cell)
                self._cell(tc, value.strip(), w)
                tr.append(tc)
            tbl.append(tr)
        self._append(tbl)
        self.paragraph("")

    @staticmethod
    def _widths(rows, total):
        longest = [max(len(r[c]) if c < len(r) else 0 for r in rows) for c in range(len(rows[0]))]
        weights = [min(max(x, 10), 60) for x in longest]  # 10: room for a bold "No" header
        return [int(total * w / sum(weights)) for w in weights]

    @staticmethod
    def _cell(tc, text, width):
        tcpr = tc.find(qn("w:tcPr"))
        if tcpr is not None:
            for tag in ("w:tcW", "w:gridSpan", "w:vMerge"):
                for el in tcpr.findall(qn(tag)):
                    tcpr.remove(el)
            tcw = OxmlElement("w:tcW")
            tcw.set(qn("w:w"), str(width))
            tcw.set(qn("w:type"), "dxa")
            tcpr.insert(0, tcw)
        paragraphs = tc.findall(qn("w:p"))
        for p in paragraphs[1:]:
            tc.remove(p)
        p = paragraphs[0]
        runs = p.findall(qn("w:r"))
        rpr = runs[0].find(qn("w:rPr")) if runs else None
        for r in runs:
            p.remove(r)
        for el in p.findall(qn("w:hyperlink")):
            p.remove(el)
        for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text.replace("`", ""))):
            if not part:
                continue
            r = OxmlElement("w:r")
            if rpr is not None:
                r.append(copy.deepcopy(rpr))
            if i % 2:
                r_pr = r.find(qn("w:rPr"))
                if r_pr is None:
                    r_pr = OxmlElement("w:rPr")
                    r.insert(0, r_pr)
                r_pr.append(OxmlElement("w:b"))
            t = OxmlElement("w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = part
            r.append(t)
            p.append(r)


def render(writer, lines):
    paragraph, table = [], []

    def flush():
        if paragraph:
            writer.paragraph(" ".join(paragraph))
            paragraph.clear()
        if table:
            writer.table(table[:])
            table.clear()

    first_h1 = True
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|"):
            if paragraph:
                flush()
            cells = [c for c in stripped.strip("|").split("|")]
            if not all(re.fullmatch(r"\s*:?-+:?\s*", c) for c in cells):
                table.append(cells)
            continue
        if table:
            flush()
        heading = re.match(r"^(#{1,3}) (.+)", stripped)
        image = re.match(r"^!\[(.+?)\]\((.*?)\)", stripped)
        bullet = re.match(r"^[-*] (.+)", stripped)
        number = re.match(r"^\d+\. (.+)", stripped)
        if heading:
            flush()
            level = len(heading.group(1))
            if level == 1 and not first_h1:
                writer.page_break()
            first_h1 = first_h1 and level != 1
            writer.paragraph(heading.group(2), writer.style(f"Heading {level}"))
        elif image:
            flush()
            writer.image(image.group(1), image.group(2))
        elif bullet:
            flush()
            writer.bullet(bullet.group(1))
        elif number:
            flush()
            writer.paragraph(stripped, writer.style("List Paragraph"))
        elif not stripped:
            flush()
        else:
            paragraph.append(stripped)
    flush()


def update_fields_on_open(document):
    settings = document.settings.element
    if settings.find(qn("w:updateFields")) is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)


def build(md):
    meta, lines = parse(md)
    document = docx.Document(TEMPLATES / meta["template"])
    history = fill_front(document, meta)
    bullet_ppr = bullet_format(document)  # read before the template body is cleared
    clear_body_after(history)
    writer = Writer(document, history, bullet_ppr)
    writer.page_break()
    render(writer, lines)
    update_fields_on_open(document)  # Word refreshes the table of contents when the file opens
    out = OUT / meta["file"]
    document.save(out)
    print(f"{md.name} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    for md in sorted(SOURCE.glob("*.md")):
        if not wanted or md.stem in wanted:
            try:
                build(md)
            except PermissionError as err:  # the .docx is open in Word
                print(f"{md.name}: SKIPPED, close {Path(err.filename).name} in Word and run again")
