"""Read content from the Markdown drafts in docs/deliverables/ (source text only; the layout
always comes from the template)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / "docs" / "deliverables"


class Draft:
    def __init__(self, name):
        self.lines = (DRAFTS / name).read_text(encoding="utf-8").splitlines()

    def section(self, heading):
        """Lines under the first heading whose text contains `heading`, up to the next heading
        of the same or higher level."""
        for i, line in enumerate(self.lines):
            m = re.match(r"^(#+)\s+(.*)$", line)
            if m and heading in m.group(2):
                level = len(m.group(1))
                out = []
                for nxt in self.lines[i + 1:]:
                    m2 = re.match(r"^(#+)\s", nxt)
                    if m2 and len(m2.group(1)) <= level:
                        break
                    out.append(nxt)
                return out
        raise KeyError(heading)

    def tables(self, heading):
        return tables(self.section(heading))

    def paragraphs(self, heading):
        """Plain paragraphs (not tables, headings, images) under the heading."""
        out, buf = [], []
        for line in self.section(heading) + [""]:
            if not line.strip() or line.startswith(("|", "#", "![")):
                if buf:
                    out.append(" ".join(buf))
                    buf = []
                continue
            buf.append(line.strip())
        return out


def tables(lines):
    out, cur = [], []
    for line in lines + [""]:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                cur.append(cells)
        elif cur:
            out.append(cur)
            cur = []
    return out


def plain(text):
    """Markdown inline to document text: `code` loses its backticks; **bold** stays for set_text."""
    return re.sub(r"`([^`]*)`", r"\1", text).replace("✓", "").replace("…", " s.d. ").strip()
