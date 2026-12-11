"""Shared front matter for the six release documents. Names of approvers and authors come from
docs/rilis/meta.json (filled in by the team); until then the approval table stays empty."""
import json
from pathlib import Path

from docxfill import Body, front, set_text

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "docs" / "rilis" / "img"
OUT = ROOT / "docs" / "rilis" / "out"
META = ROOT / "docs" / "rilis" / "meta.json"

DOC_NAMES = {
    "BRD": "Business Requirement Document",
    "FSD": "Functional Specification Document",
    "Security": "Security Requirement Checklist",
    "FTD": "Dokumen Pengujian Fungsional",
    "PTD": "Dokumen Pengujian Performa",
    "UM": "User Manual",
}


def meta():
    return json.loads(META.read_text(encoding="utf-8"))


def front_matter(doc, key, topic, title):
    m = meta()
    OUT.mkdir(parents=True, exist_ok=True)
    file_name = m.get('nama_file', {}).get(key) or m['files'][key]
    approvals = [[str(i + 1), a.get("tanggal", ""), a["nama"], a["jabatan"], ""] for i, a in enumerate(m.get("penyetuju", []))]
    history = [[str(i + 1), f"Versi {h['versi']}", h["tanggal"], h["deskripsi"].format(dokumen=title), h["penulis"]]
               for i, h in enumerate(m["histori"])]
    front(doc, title_topic=m.get('topik') or topic, system=m["sistem"], version=m["versi"], date=m["tanggal"], file_name=file_name,
          history=history, approvals=approvals or None,
          number=m.get("nomor_dokumen", {}).get(key))
    body = Body(doc)
    approval = body.para("Persetujuan Dokumen")
    if m.get("perbaiki_kalimat_persetujuan", True):
        set_text(approval, approval.text.replace("Dokumen Pengujian Performa", DOC_NAMES[key]))
