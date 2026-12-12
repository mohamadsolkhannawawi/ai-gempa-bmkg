"""Fill the official release templates in place, without touching their layout.

The templates in docs/laporan/Template Terbaru/ are the contract: headings, numbering, styles,
tables and columns stay as they are. These helpers only
- replace the text of an existing paragraph (formatting of its first run is kept),
- add paragraphs under an existing heading by copying an existing body paragraph,
- fill table cells and add rows by copying an existing row,
- swap the picture of an existing picture paragraph,
- copy a block of the template that is meant to repeat (User Manual "3.1 Fitur Lain").
check_layout.py compares the result with the template afterwards.
"""
import copy
import re
from pathlib import Path

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "docs" / "laporan" / "Template Terbaru"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
BOLD = re.compile(r"(\*\*.+?\*\*)")


def open_template(name):
    path = TEMPLATES / f"Template {name}.docx"
    if not path.exists():
        raise SystemExit(f"template missing: {path}")
    return docx.Document(str(path))


class Body:
    """Ordered view of the body: paragraphs and tables as python-docx objects."""

    def __init__(self, document):
        self.doc = document

    def items(self):
        out = []
        for el in self.doc.element.body.iterchildren():
            if el.tag == qn("w:p"):
                out.append(Paragraph(el, self.doc))
            elif el.tag == qn("w:tbl"):
                out.append(Table(el, self.doc))
        return out

    def para(self, startswith, nth=0, style=None):
        """The nth paragraph whose stripped text starts with `startswith`."""
        hits = [p for p in self.items() if isinstance(p, Paragraph) and p.text.strip().startswith(startswith)
                and (style is None or p.style.name == style)]
        if len(hits) <= nth:
            raise KeyError(f"paragraph not found: {startswith!r} (#{nth})")
        return hits[nth]

    def after(self, anchor, kind, n=0):
        """The nth paragraph ('p'), table ('t') or picture paragraph ('img') after `anchor`."""
        items = self.items()
        start = next(i for i, x in enumerate(items) if x._element is anchor._element)
        seen = 0
        for x in items[start + 1:]:
            ok = (kind == "t" and isinstance(x, Table)) or (kind == "p" and isinstance(x, Paragraph)) or \
                 (kind == "img" and isinstance(x, Paragraph) and x._element.findall(f".//{A}blip"))
            if ok:
                if seen == n:
                    return x
                seen += 1
        raise KeyError(f"no {kind} #{n} after {anchor.text[:40]!r}")

    def table_after(self, heading_text, n=0, nth_heading=0):
        return self.after(self.para(heading_text, nth_heading), "t", n)


# ------------------------------------------------------------------ text


def _runs(p):
    return p._element.findall(qn("w:r"))


def set_text(p, text):
    """Replace the paragraph's text; keeps the first run's formatting. **bold** parts are bold."""
    runs = _runs(p)
    if runs:
        first = runs[0]
        for r in runs[1:]:
            p._element.remove(r)
        for child in list(first):
            if child.tag != qn("w:rPr"):
                first.remove(child)
    else:
        first = OxmlElement("w:r")
        p._element.append(first)
    parts = [x for x in BOLD.split(text) if x]
    template = copy.deepcopy(first)
    p._element.remove(first)
    for part in parts or [""]:
        run = copy.deepcopy(template)
        bold = part.startswith("**") and part.endswith("**")
        value = part[2:-2] if bold else part
        if bold:
            rpr = run.find(qn("w:rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr")
                run.insert(0, rpr)
            if rpr.find(qn("w:b")) is None:
                rpr.append(OxmlElement("w:b"))
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = value
        run.append(t)
        p._element.append(run)
    return p


def add_after(p, texts, like=None):
    """Insert paragraphs after p, each a copy of `like` (default p) with new text. Returns the last."""
    model = (like or p)._element
    last = p._element
    for text in texts:
        el = copy.deepcopy(model)
        for d in el.findall(f".//{qn('w:drawing')}"):
            d.getparent().remove(d)
        last.addnext(el)
        set_text(Paragraph(el, p._parent), text)
        last = el
    return Paragraph(last, p._parent)


def fill_paragraphs(p, texts, like=None):
    """p gets texts[0]; the rest go after it as copies of `like` (or p)."""
    set_text(p, texts[0])
    if len(texts) > 1:
        add_after(p, texts[1:], like=like or p)
    return p


def remove(p):
    p._element.getparent().remove(p._element)


# ------------------------------------------------------------------ tables


def set_cell(cell, text):
    """Cell text; extra paragraphs of the cell are removed, the first keeps its style.
    Lines separated by '\n' become paragraphs copied from the first."""
    paras = cell.paragraphs
    for extra in paras[1:]:
        extra._element.getparent().remove(extra._element)
    lines = str(text).split("\n")
    set_text(paras[0], lines[0])
    if len(lines) > 1:
        add_after(paras[0], lines[1:])


def fill_table(table, rows, start=1, model_row=None, keep_extra=False):
    """Write rows (lists of cell texts) from row `start`. Missing rows are copies of `model_row`
    (default: the last row). Extra template rows that stay empty are removed unless keep_extra."""
    needed = start + len(rows)
    model = table.rows[model_row if model_row is not None else -1]._tr
    while len(table.rows) < needed:
        model.getparent().append(copy.deepcopy(model))
    for i, values in enumerate(rows):
        row = table.rows[start + i]
        cells = _unique_cells(row)
        for c, value in enumerate(values):
            if value is not None:
                set_cell(cells[c], value)
    if not keep_extra:
        for row in list(table.rows)[needed:]:
            row._tr.getparent().remove(row._tr)


def _unique_cells(row):
    out, seen = [], set()
    for c in row.cells:
        if id(c._tc) not in seen:
            seen.add(id(c._tc))
            out.append(c)
    return out


# ------------------------------------------------------------------ pictures


def set_picture(p, path, max_width_cm=None, max_height_cm=22.0):
    """Swap the picture of picture paragraph p for the file at path. The width of the template
    picture (or max_width_cm) is the upper bound; the aspect ratio of the new picture is kept."""
    from docx.shared import Cm

    blip = p._element.find(f".//{A}blip")
    if blip is None:
        raise ValueError("paragraph has no picture")
    rid, image = p.part.get_or_add_image(str(path))
    blip.set(f"{R}embed", rid)
    extent = p._element.find(f".//{WP}extent")
    ext = p._element.find(f".//{A}xfrm/{A}ext")
    old_cx = int(extent.get("cx"))
    max_cx = int(Cm(max_width_cm)) if max_width_cm else old_cx
    px_w, px_h = image.px_width, image.px_height
    cx = max_cx
    cy = int(cx * px_h / px_w)
    if cy > int(Cm(max_height_cm)):
        cy = int(Cm(max_height_cm))
        cx = int(cy * px_w / px_h)
    for el in (extent, ext):
        if el is not None:
            el.set("cx", str(cx))
            el.set("cy", str(cy))
    for pr in p._element.iter(f"{WP}docPr"):
        pr.set("descr", Path(path).stem)


# ------------------------------------------------------------------ repeating blocks


def copy_range(first, last, after):
    """Copy body elements first..last (inclusive) and insert them after `after`.
    Returns the copied elements in order."""
    body = first._element.getparent()
    els, on = [], False
    for el in body.iterchildren():
        if el is first._element:
            on = True
        if on:
            els.append(el)
        if el is last._element:
            break
    anchor = after._element
    out = []
    for el in els:
        clone = copy.deepcopy(el)
        anchor.addnext(clone)
        anchor = clone
        out.append(clone)
    return out


# ------------------------------------------------------------------ front matter


def header_fields(document, *, date, classification="Rahasia", number=None):
    """Page header table: Tanggal Terbit, Klasifikasi and (when known) No. Dokumen."""
    for section in document.sections:
        for table in section.header.tables:
            for row in table.rows:
                cells = _unique_cells(row)
                for i, cell in enumerate(cells[:-1]):
                    label = cell.text.strip()
                    value = {"Tanggal Terbit": date, "Klasifikasi": classification, "No. Dokumen": number}.get(label)
                    if value:
                        set_cell(cells[i + 1], f": {value}")


def inline_tables(document):
    """Tables that float beside the text (w:tblpPr) make the following heading wrap into a narrow
    column once the table grows; they are placed in the text flow instead."""
    for el in document.element.body.iter(qn("w:tblpPr")):
        el.getparent().remove(el)


def front(document, *, title_topic, system, version, date, file_name, history, approvals=None, number=None):
    """Cover ([TOPIK], [NAMA SISTEM], Version/Revision Date), Informasi Dokumen and Histori."""
    header_fields(document, date=date, number=number)
    body = Body(document)
    set_text(body.para("[TOPIK]"), title_topic)
    set_text(body.para("[NAMA SISTEM]"), system)
    cover = document.tables[0]
    set_cell(cover.rows[0].cells[0], f"Version: Versi {version}")
    set_cell(_unique_cells(cover.rows[0])[1], f"Revision Date: {date}")
    if approvals:
        fill_table(document.tables[1], approvals, keep_extra=True)
    info = body.table_after("Informasi Dokumen", nth_heading=0)
    for row, value in zip(info.rows, (file_name, date, f"Versi {version}", None)):
        if value:
            set_cell(_unique_cells(row)[1], value)
    hist = body.table_after("Histori Perubahan Dokumen")
    fill_table(hist, history, keep_extra=True)


def update_fields_on_open(document):
    """Word refreshes the table of contents (and page numbers) when the file is opened."""
    settings = document.settings.element
    el = settings.find(qn("w:updateFields"))
    if el is None:
        el = OxmlElement("w:updateFields")
        settings.append(el)
    el.set(qn("w:val"), "true")


# ------------------------------------------------------------------ foreign terms (PUEBI: italic)

# Lowercase English terms used in running text. Product, menu and proper names (capitalised),
# code identifiers (next to _ / . or -) and bold UI labels are left as they are.
FOREIGN_TERMS = sorted({
    "dashboard", "real-time", "realtime", "live", "login", "logout", "password", "username", "upload",
    "download", "trace", "pick", "picks", "picking", "preview", "tier", "deploy", "deployment", "backup",
    "offsite", "fallback", "workflow", "pipeline", "run", "snapshot", "endpoint", "throughput", "timeout",
    "idle", "session", "token", "browser", "website", "online", "offline", "server", "client", "database",
    "query", "cache", "buffer", "frontend", "backend", "user", "role", "invoice", "top-up", "checkout",
    "quote", "event", "cluster", "waveform", "load", "stress", "error", "request", "response", "bandpass",
    "test case", "black-box", "screenshot", "link", "default", "custom", "draft", "preset", "badge",
    "drawer", "layout", "update", "single sign-on", "rate limit", "lockout", "hash", "audit trail",
    "load balancer", "worker", "consumer", "topic", "partition", "replica", "monitoring", "streaming",
    "scope out", "approval", "approver", "owner", "stakeholder", "go-live", "release", "sandbox",
    "onboarding", "signup", "sign-up", "reset", "seed", "lane", "ledger", "quota", "catalog", "plan",
    "credit", "billing", "usage", "alert", "notification", "export", "import", "bucket", "retention",
    "uptime", "downtime", "bottleneck", "latency", "benchmark", "ground truth", "dataset", "model card",
    "feature", "requirement", "use case", "flow", "header", "footer", "field", "form", "button", "tab",
    "toggle", "slider", "chart", "marker", "tooltip", "popup", "modal", "theme", "light", "dark",
    "mobile", "desktop", "responsive", "scroll", "zoom", "range", "restart", "navbar", "banner", "pill",
    "log off", "webhook", "service account", "cron", "socket", "pop-up", "landing page", "sign in", "sign out", "commit", "push", "pull",
    "web", "file", "email", "chip", "origin", "arrival", "upgrade", "downgrade", "degraded", "job", "container", "pending",
    "rate", "average", "ingest", "confidence", "end-to-end", "sign-on", "logon", "stage", "available", "planned", "gateway",
    "payment gateway", "stream", "access", "history", "trail", "memory", "highlight", "value", "key fields", "fields", "result",
    "before", "after", "commands", "recovery", "nowcast", "timing", "local", "proxy", "build", "feed", "stub", "native", "router",
    "grid search", "payload", "frozen", "provider", "exception", "typecheck", "branch", "handler", "threadpool", "broker",
    "core", "transport", "realm", "host", "path", "card", "slug", "image", "mount", "burst", "traversal", "stack", "project",
    "disabled", "exhausted", "action", "posting", "copy", "salt", "spike", "delay", "gap", "move-out", "queued", "done",
    "failed", "running", "storage", "volume", "healthcheck", "rollback", "patch", "release notes", "smoke test", "load test",
    "virtual user", "virtual users", "think time", "ramp-up", "status code", "headless", "breadcrumb", "placeholder",
}, key=len, reverse=True)
# an Indonesian affix joins a foreign word with a hyphen (di-commit, invoice-nya): only the foreign part is italic
_FOREIGN = re.compile(r"(?:(?<![\w/._\-`'])|(?<=\bdi-)|(?<=\bme-)|(?<=\bter-))(" + "|".join(re.escape(t) for t in FOREIGN_TERMS)
                      + r")(?![\w/_`']|\.\w|-(?!nya\b))", re.I)
# names of products, features and labels: never italicised even when a word in them is foreign
PROTECTED = re.compile(r"Origin Locator|Phase Arrival|P-Pick|LocMag|Workbench|Keycloak|Synerra|SeedLink|Seisra|"
                       r"User Manual|Fallback Low|Event ID|Plan & Kredit|AI Pipeline|GitHub|Docker|Playwright|MongoDB|Kafka|Redis|FastAPI|Vue")


def _italic_runs(run, matches):
    """Split run around matches; matched pieces get <w:i/>."""
    text = run.text
    pieces, pos = [], 0
    for m in matches:
        if m.start() > pos:
            pieces.append((text[pos:m.start()], False))
        pieces.append((m.group(0), True))
        pos = m.end()
    if pos < len(text):
        pieces.append((text[pos:], False))
    el = run._element
    for value, ital in pieces:
        new = copy.deepcopy(el)
        for child in list(new):
            if child.tag != qn("w:rPr"):
                new.remove(child)
        if ital:
            rpr = new.find(qn("w:rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr")
                new.insert(0, rpr)
            if rpr.find(qn("w:i")) is None:
                rpr.append(OxmlElement("w:i"))
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = value
        new.append(t)
        el.addprevious(new)
    el.getparent().remove(el)


def italicize_foreign(document):
    """Italicise foreign (English) terms in body text and table cells; headings, bold labels and
    paragraphs that look like code or settings lists are skipped. Returns the number of terms."""
    from docx.text.run import Run
    count = 0
    paras = list(document.paragraphs) + [p for t in document.tables for row in t.rows
                                         for cell in row.cells for p in cell.paragraphs]
    seen = set()
    for p in paras:
        if id(p._element) in seen:
            continue
        seen.add(id(p._element))
        style = (p.style.name or "") if p.style is not None else ""
        if style.startswith(("Heading", "Title", "TOC")):
            continue
        for r_el in list(p._element.findall(qn("w:r"))):
            run = Run(r_el, p)
            if not run.text or run.bold or run.italic:
                continue
            shield = [m.span() for m in PROTECTED.finditer(run.text)]
            matches = [m for m in _FOREIGN.finditer(run.text)
                       if not m.group(0).isupper() and not any(a < m.end() and m.start() < b for a, b in shield)]
            if matches:
                count += len(matches)
                _italic_runs(run, matches)
    return count
