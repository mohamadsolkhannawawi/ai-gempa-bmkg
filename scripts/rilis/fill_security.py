"""Security Requirement Checklist: fill the R and Remarks columns of the eight template tables.

    python scripts/rilis/fill_security.py [out.docx]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, front_matter  # noqa: E402
from docxfill import Body, add_after, inline_tables, open_template, set_cell, update_fields_on_open, _unique_cells  # noqa: E402
from mdsrc import Draft, plain  # noqa: E402

SECTIONS = ["1. Persyaratan User Authentication", "2. Persyaratan Kerahasiaan Informasi", "3. Persyaratan Access Control",
            "4. Persyaratan Application Control", "5. Persyaratan Audit Trail", "6. Persyaratan Documentation",
            "7. Persyaratan Report/Laporan", "8. Persyaratan Backup dan Recovery"]
LEGEND = ("Kolom R berisi hasil penilaian setiap butir: Y = terpenuhi, dengan bukti pada kolom Remarks; S = sebagian "
          "terpenuhi, kekurangannya disebut pada Remarks; T = tidak terpenuhi; N/A = tidak berlaku. Penilaian dilakukan "
          "terhadap kode rilis Seisra versi 1.0 dan hasil uji pada Dokumen Pengujian Fungsional.")


def norm(text):
    return " ".join(text.replace(" :", ":").split()).lower()[:40]


def build(out):
    md = Draft("Security.md")
    doc = open_template("Security Requirement")
    front_matter(doc, "Security", "Checklist Persyaratan Keamanan Platform Pemantauan Gempa Seisra",
                 "Security Requirement Checklist")
    body = Body(doc)
    heading = body.para("Requirement Chcklist")
    add_after(heading, [LEGEND], like=body.after(body.para("Histori Perubahan Dokumen"), "p"))
    tables = [t for t in doc.tables if t.rows[0].cells[-1].text.strip() == "Remarks"]
    assert len(tables) == 8, len(tables)
    for table, name in zip(tables, SECTIONS):
        rows = md.tables(name)[0][1:]
        trows = table.rows[1:]
        assert len(rows) == len(trows), (name, len(rows), len(trows))
        for trow, (no, req, r, remarks) in zip(trows, rows):
            cells = _unique_cells(trow)
            if norm(cells[1].text) != norm(plain(req)):
                raise SystemExit(f"{name}: template row {cells[1].text[:50]!r} != draft {req[:50]!r}")
            set_cell(cells[2], r)
            set_cell(cells[3], plain(remarks))
    inline_tables(doc)
    update_fields_on_open(doc)
    doc.save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "Security-Requirement-Seisra-v1.0.docx"))
