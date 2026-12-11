"""Finish a release test run (tests/server/run_release_tests.sh): hide secrets, write summary.md.

    python3 tests/server/finish_results.py tests/results/<time> .env

1. Every file in the folder: values of secret keys in .env (PASSWORD, SECRET, KEY, TOKEN, ...)
   and any Bearer/JWT token are replaced by [DISENSOR], so the folder can be committed.
2. summary.md: steps with exit code and duration, pytest totals from the JUnit files, every
   PASS/FAIL/INFO line of the checks, and the failures listed first.
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SECRET_KEY = re.compile(r"(PASS|SECRET|KEY|TOKEN|CREDENTIAL|PRIVATE)", re.I)
TOKENS = [re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{8,}"), re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")]
MASK = "[DISENSOR]"


def secrets(env_path):
    values = set()
    for line in Path(env_path).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip("'\"")
        # booleans, numbers and short words are settings, not secrets; masking them corrupts JSON results
        trivial = value.lower() in ("true", "false", "none", "null", "yes", "no") or value.replace(".", "").isdigit()
        if SECRET_KEY.search(key) and len(value) >= 6 and not trivial:
            values.add(value)
    return sorted(values, key=len, reverse=True)


def redact(folder, values):
    changed = 0
    for path in folder.rglob("*"):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        new = text
        for value in values:
            new = new.replace(value, MASK)
        for pattern in TOKENS:
            new = pattern.sub(MASK, new)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def junit(folder):
    rows = []
    for path in sorted(folder.glob("junit-*.xml")):
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError:
            rows.append((path.name, "-", "-", "-", "-", "tidak terbaca"))
            continue
        suites = [root] if root.tag == "testsuite" else list(root)
        total = sum(int(s.get("tests", 0)) for s in suites)
        failed = sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suites)
        skipped = sum(int(s.get("skipped", 0)) for s in suites)
        names = [f"{c.get('classname')}::{c.get('name')}" for s in suites for c in s.iter("testcase")
                 if c.find("failure") is not None or c.find("error") is not None]
        rows.append((path.name[6:-4], total, total - failed - skipped, failed, skipped, "; ".join(names[:20])))
    return rows


def main():
    folder, env_path = Path(sys.argv[1]), sys.argv[2]
    changed = redact(folder, secrets(env_path))
    steps = []
    steps_file = folder / "steps.txt"
    if steps_file.exists():
        steps = [line.split() for line in steps_file.read_text().splitlines() if line.strip()]
    checks = []
    for path in sorted(folder.glob("*.txt")):
        if path.name in ("steps.txt",):
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            # run_perf.sh reports a crossed k6 threshold as "FAILED: <test>"
            line = re.sub(r"^FAILED: ", "FAIL ", line.strip())
            match = re.match(r"^(PASS|FAIL|INFO) (.+)$", line)
            if match:
                checks.append((path.stem, match.group(1), match.group(2)))
    tests = junit(folder)
    passed = sum(1 for c in checks if c[1] == "PASS")
    failed = [c for c in checks if c[1] == "FAIL"]
    out = [f"# Hasil uji rilis {folder.name}", ""]
    info = folder / "info.txt"
    if info.exists():
        out += ["```"] + info.read_text().splitlines()[:4] + ["```", ""]
    out += ["## Langkah", "", "| Langkah | Kode keluar | Durasi (detik) | Hasil |", "|---|---|---|---|"]
    out += [f"| {s[0]} | {s[1]} | {s[2]} | {'LULUS' if s[1] == '0' else 'GAGAL'} |" for s in steps if len(s) >= 3]
    if tests:
        out += ["", "## Unit test (JUnit)", "", "| Suite | Total | Lulus | Gagal | Dilewati | Yang gagal |", "|---|---|---|---|---|---|"]
        out += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} |" for r in tests]
    out += ["", "## Pemeriksaan", "", f"{passed} lulus, {len(failed)} gagal.", ""]
    if failed:
        out += ["### Gagal", ""] + [f"- [{c[0]}] {c[2]}" for c in failed] + [""]
    out += ["| Langkah | Hasil | Pemeriksaan |", "|---|---|---|"]
    out += [f"| {c[0]} | {c[1]} | {c[2].replace('|', '/')} |" for c in checks]
    perf = folder / "perf" / "summary.md"
    if perf.exists():
        out += ["", "## Performa", "", f"Lihat `perf/summary.md`."]
    out += ["", f"Rahasia disensor di {changed} file."]
    (folder / "summary.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"summary: {folder / 'summary.md'} ({passed} PASS, {len(failed)} FAIL); secrets hidden in {changed} file(s)")


if __name__ == "__main__":
    main()
