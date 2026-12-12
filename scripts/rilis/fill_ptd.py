"""Dokumen Pengujian Performa: fill the template in place from a server perf run.

    python scripts/rilis/fill_ptd.py tests/results/<run> [out.docx]

Numbers come only from <run>/perf/api.json, ws.json and summary.md (tests/perf/run_perf.sh).
Chapter "Hasil Pengujian" repeats the template's "…" block (heading, metric table, source and
narrative paragraphs, endpoint table, picture, caption) once per scenario group.
"""
import re
import sys
import json
from pathlib import Path

from docx.table import Table
from docx.text.paragraph import Paragraph

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, front_matter, meta  # noqa: E402
from docxfill import italicize_foreign  # noqa: E402
from docxfill import (Body, add_after, copy_range, fill_paragraphs, fill_table, inline_tables, open_template,  # noqa: E402
                      set_cell, set_picture, set_text, update_fields_on_open, _unique_cells)

TARGET_MS = 1000
URL = "https://seisra.multihazard.site"
ENDPOINTS = [("web/index", "GET / (halaman web)"), ("user/me", "GET /api/v1/user/me"),
             ("event/getall", "GET /api/v1/event/getall"), ("station/org", "GET /api/v1/station/org"),
             ("billing/summary", "GET /api/v1/billing/summary"), ("pipeline/catalog", "GET /api/v1/pipeline/catalog")]
BLUE = "#257de0"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def ms(v):
    if v is None:
        return "-"
    return f"{v:,.0f} ms".replace(",", ".") if v >= 10 else f"{v:.1f} ms".replace(".", ",")


def num(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(rate):
    return f"{100 * (rate or 0):.2f}%".replace(".", ",")


class Run:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.api = json.loads((self.dir / "perf" / "api.json").read_text())["metrics"]
        self.ws = json.loads((self.dir / "perf" / "ws.json").read_text())["metrics"]
        self.summary = (self.dir / "perf" / "summary.md").read_text(encoding="utf-8")
        self.time = re.search(r"performance run (\S+)", self.summary).group(1)

    def dur(self, tag):
        return self.api.get(f"http_req_duration{{{tag}}}")

    def failed(self, tag):
        m = self.api.get(f"http_req_failed{{{tag}}}") or {}
        total = m.get("passes", 0) + m.get("fails", 0)
        return (m.get("passes", 0) / total) if total else 0.0

    def count(self, tag):
        m = self.api.get(f"http_reqs{{{tag}}}")
        return m["count"] if m else None

    def host(self):
        cores = re.search(r"CPU cores: (\d+)", self.summary).group(1)
        mem = re.search(r"Mem:\s+(\S+)", self.summary).group(1).replace("Gi", " GiB")
        return cores, mem

    def pipeline(self):
        rows = {}
        for line in self.summary.splitlines():
            m = re.match(r"\| (p_pick|phase_arrival|association|locmag|end-to-end[^|]*|baseline[^|]*|durasi run Workbench) \| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
            if m:
                rows[m.group(1).strip()] = [x.strip().replace("–", "-") for x in m.groups()[1:]]
        return rows

    def samples(self):
        out = []
        for block in re.split(r"### Sampel: ", self.summary)[1:]:
            name = block.splitlines()[0]
            lag = re.search(r"lag total: (\d+)", block)
            load = re.search(r"loadavg: (\S+)", block)
            seisra = []
            for m in re.finditer(r"^(seisra-\S+) cpu=([\d.]+)% mem=(\S+)", block, re.M):
                seisra.append((float(m.group(2)), m.group(1).replace("seisra-", ""), m.group(3)))
            seisra.sort(reverse=True)
            out.append((name, int(lag.group(1)) if lag else None, load.group(1) if load else "-", seisra[:3]))
        return out

    def picks_per_hour(self):
        m = re.search(r"Pick live per jam: ([\d.]+)", self.summary)
        return float(m.group(1)) if m else None


def bar_chart(path, labels, values, title, target=None, unit="ms"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=200)
    y = list(range(len(labels)))[::-1]
    ax.barh(y, values, height=0.5, color=BLUE)
    for yi, v in zip(y, values):
        ax.text(v, yi, f"  {num(v, 0)} {unit}", va="center", ha="left", fontsize=8, color=INK)
    if target:
        ax.axvline(target, color=INK2, lw=1, ls="--")
        ax.text(target, len(labels) - 0.4, f" target {num(target, 0)} {unit}", fontsize=8, color=INK2, va="bottom")
    ax.set_yticks(y, labels, fontsize=8, color=INK)
    ax.tick_params(axis="x", labelsize=8, colors=INK2)
    ax.set_xlim(0, max(values + [target or 0]) * 1.3)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title(title, fontsize=9, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def wrap(el, doc):
    return Table(el, doc) if el.tag.endswith("}tbl") else Paragraph(el, doc)


def build(run_dir, out):
    run = Run(run_dir)
    rel = run.dir.resolve().relative_to(Path(__file__).resolve().parents[2]).as_posix()
    cores, mem = run.host()
    doc = open_template("Dokumen Pengujian Performa")
    body = Body(doc)
    front_matter(doc, "PTD", "Pengujian Performa", "Dokumen Pengujian Performa")

    # Pendahuluan
    set_text(body.after(body.para("Tujuan", style="Heading 2"), "p"),
             "Dokumen ini mencatat pengujian performa Seisra: waktu respons halaman dan API dasbor, kapasitas koneksi "
             "WebSocket, latensi pipeline AI, durasi run Workbench, dan pemakaian sumber daya server pada beban uji.")
    scope = [
        "Layanan sistem di server riset-01: web (nginx), api, ws-general, pipeline AI (P-Pick, Phase Arrival, "
        "Association, LocMag), runner Workbench, Kafka, Redis, dan MongoDB.",
        "Endpoint yang diuji: halaman web, GET /api/v1/user/me, /event/getall, /station/org, /billing/summary, "
        "/pipeline/catalog, dan WebSocket /wsevent.",
        "Di luar cakupan: uji ketahanan multi-hari, beban unggahan massal, jaringan internet pengguna, dan akurasi "
        "model AI (pengembangan lanjutan).",
    ]
    lst = body.after(body.para("Ruang Lingkup", style="Heading 2"), "p")
    for i, text in enumerate(scope):
        set_text(body.after(body.para("Ruang Lingkup", style="Heading 2"), "p", i), text)

    # Target
    tgt = body.para("Target Performa", style="Heading 1")
    set_text(body.after(tgt, "p"), "Target berikut disepakati untuk rilis 1.0 dan diselaraskan dengan target divisi Synerra.")
    fill_table(body.after(tgt, "t"), [
        ["Halaman web dan API dasbor, 50 pengguna", "p95 di bawah 1.000 ms", "Disepakati; sama dengan Synerra"],
        ["Koneksi WebSocket live, 100 klien", "p95 waktu koneksi di bawah 1 detik; semua klien tersambung", "Disepakati"],
        ["Kesalahan", "Error rate di bawah 1%", "Disepakati; sama dengan Synerra"],
        ["Run Workbench", "Selesai dalam batas tunggu runner (900 detik setelah data terkirim)", "Konfigurasi runner"],
    ])

    # Lingkungan
    env = body.table_after("Lingkungan Sistem")
    fill_table(env, [
        ["Server", f"riset-01 (server kampus): {cores} core CPU, RAM {mem}; dipakai bersama aplikasi lain "
                   "(Kubernetes dan layanan riset lain)"],
        ["Arsitektur", "Docker Compose satu node: web (nginx) sebagai pintu masuk; api uvicorn 8 proses; ws-general; "
                       "P-Pick 4 replika di belakang load balancer dan 4 consumer; Phase Arrival, Association, LocMag; "
                       "Kafka satu broker (topik waveform 4 partisi); Redis; MongoDB 4.4"],
        ["Batas waktu aplikasi", "nginx /api 60 detik, unggahan Workbench 300 detik, WebSocket 1 jam; tugas P-Pick 300 detik"],
        ["Alamat aplikasi", f"{URL} (nginx container web)"],
        ["Jalur uji", "k6 berjalan di server riset-01 (jaringan host) ke nginx web di localhost, tanpa jalur internet"],
    ])
    tools = body.table_after("Alat Uji dan Metode Pengukuran")
    fill_table(tools, [
        ["Grafana k6 0.54.0", "Membangkitkan beban HTTP dan WebSocket, mengukur waktu respons dan error "
                              "(tests/perf/api_read.js, ws_clients.js); container sementara yang dihapus setelah uji"],
        ["Python (pipeline_stats.py)", "Menghitung latensi tiap tahap pipeline dari execution_meta hasil live dan durasi run Workbench"],
        ["docker stats, /proc/loadavg, kafka-consumer-groups", "Mencatat CPU dan memori container, beban server, dan antrean "
                                                               "pesan P-Pick pada tiga titik sampel (hanya membaca)"],
    ])
    set_text(body.after(tools, "p"),
             "Setiap pengguna virtual (VU) meminta keenam endpoint sekaligus lalu jeda 1 detik; permintaan dihitung "
             "berhasil bila menjawab HTTP 200. Klien WebSocket dihitung tersambung bila pesan pertama server berstatus "
             "connected. Semua uji dijalankan dengan satu perintah (sh tests/perf/run_perf.sh) dan hasilnya disimpan di "
             f"repositori ({rel}/perf).")
    set_text(body.after(body.para("Data Uji", style="Heading 2"), "p"),
             "Akun superadmin (melihat semua organisasi, kasus terberat untuk query baca), data live stasiun publik "
             "selama 24 jam terakhir, dan run Workbench dari samples/palu-2018-mseed.zip yang dibuat uji end-to-end.")

    # Skenario
    fill_table(body.table_after("Skenario Pengujian"), [
        ["PT-01", "Smoke", "Baseline beberapa pengguna", "5 VU, 1 menit, 6 endpoint per iterasi"],
        ["PT-02", "Load", "Beban normal dasbor", "Naik ke 50 VU (1 menit), tahan 3 menit, turun 1 menit"],
        ["PT-03", "WebSocket", "Kapasitas klien live", "100 klien /wsevent serentak, masing-masing 60 detik"],
        ["PT-04", "Pipeline", "Latensi tiap tahap AI pada data live", "Hasil live 24 jam terakhir"],
        ["PT-05", "Workbench", "Durasi run dari mulai sampai selesai", "Run selesai 24 jam terakhir"],
        ["PT-06", "Ingest dan sumber daya", "Kestabilan antrean dan pemakaian sumber daya", "3 titik sampel selama uji"],
    ])

    # Hasil: blocks
    res = body.para("Hasil Pengujian", style="Heading 1")
    head = body.after(res, "p")
    block = [head]
    el = head._element.getnext()
    while el is not None:
        w = wrap(el, doc)
        block.append(w)
        if isinstance(w, Paragraph) and w.text.strip().startswith("Gambar"):
            break
        el = el.getnext()
    blocks = [block]
    anchor = block[-1]
    for _ in range(3):
        new = [wrap(e, doc) for e in copy_range(block[0], block[-1], anchor)]
        blocks.append(new)
        anchor = new[-1]
    img_dir = OUT / "ptd-img"
    img_dir.mkdir(parents=True, exist_ok=True)

    def parts(b):
        tables = [x for x in b if isinstance(x, Table)]
        paras = [x for x in b if isinstance(x, Paragraph)]
        pic = next(x for x in paras if x._element.xpath(".//a:blip"))
        texts = [x for x in paras if x is not b[0] and x is not pic and x.text.strip()]
        cap = texts[-1]
        return b[0], tables[0], texts[0], texts[1], tables[1], pic, cap

    def metric_rows(d, count, rate, vus, err):
        return [["Total permintaan", num(count, 0) if count is not None else "-"],
                ["Throughput", f"{num(rate)} permintaan/detik" if rate else "-"],
                ["Rata-rata", ms(d["avg"])], ["p90", ms(d["p(90)"])], ["p95", ms(d["p(95)"])],
                ["Maksimum", ms(d["max"])], ["Error rate", pct(err)], ["VU maksimum", str(vus)]]

    def endpoint_rows():
        rows = []
        its = run.api["iterations"]["count"]
        for key, label in ENDPOINTS:
            d = run.dur(f"name:{key}")
            rows.append([label, num(its, 0), ms(d["avg"]), ms(d["p(95)"]), ms(d["max"]), pct(run.failed(f"name:{key}"))])
        return rows

    fig = 1
    met = lambda v: "memenuhi" if v < TARGET_MS else "belum memenuhi"
    # PT-01
    h, mt, src, narr, et, pic, cap = parts(blocks[0])
    d1 = run.dur("test:PT-01")
    set_text(h, "PT-01 Smoke")
    if d1:
        fill_table(mt, metric_rows(d1, run.count("test:PT-01"), (run.count("test:PT-01") or 0) / 60, 5, run.failed("test:PT-01")))
        set_text(narr, f"Baseline lima pengguna: p95 {ms(d1['p(95)'])} dan rata-rata {ms(d1['avg'])}, tanpa galat.")
    else:
        fill_table(mt, [["Total permintaan", "-"], ["Throughput", "-"], ["Rata-rata", "-"], ["p90", "-"], ["p95", "-"],
                        ["Maksimum", "-"], ["Error rate", "-"], ["VU maksimum", "5"]])
        set_text(narr, "Run ini belum memisahkan metrik PT-01; metrik per endpoint pada tabel berikut mencakup PT-01 dan PT-02.")
    set_text(src, f"Sumber data: {rel}/perf/api.json ({run.time})")
    fill_table(et, endpoint_rows())
    names = [l for _, l in ENDPOINTS]
    bar_chart(img_dir / "pt02-p95.png", [n.replace("GET ", "") for n in names],
              [run.dur(f"name:{k}")["p(95)"] for k, _ in ENDPOINTS], "p95 per endpoint, PT-01 dan PT-02 (ms)", TARGET_MS)
    set_picture(pic, img_dir / "pt02-p95.png", max_height_cm=8)
    set_text(cap, f"Gambar {fig}. p95 waktu respons per endpoint dibanding target 1.000 ms")
    fig += 1

    # PT-02
    h, mt, src, narr, et, pic, cap = parts(blocks[1])
    d2 = run.dur("test:PT-02")
    c2 = run.count("test:PT-02")
    total = run.api["http_reqs"]["count"]
    set_text(h, "PT-02 Load")
    fill_table(mt, metric_rows(d2, c2 if c2 is not None else total, (c2 or total) / 300, run.api["vus_max"]["max"],
                               run.failed("test:PT-02")))
    set_text(src, f"Sumber data: {rel}/perf/api.json ({run.time})")
    set_text(narr, f"Pada 50 pengguna bersamaan p95 {ms(d2['p(95)'])} ({met(d2['p(95)'])} target 1.000 ms), median "
                   f"{ms(d2['med'])}, dan error rate {pct(run.failed('test:PT-02'))}.")
    fill_table(et, endpoint_rows())
    bar_chart(img_dir / "pt02-avg.png", [n.replace("GET ", "") for n in names],
              [run.dur(f"name:{k}")["avg"] for k, _ in ENDPOINTS], "Rata-rata waktu respons per endpoint (ms)")
    set_picture(pic, img_dir / "pt02-avg.png", max_height_cm=8)
    set_text(cap, f"Gambar {fig}. Rata-rata waktu respons per endpoint selama PT-01 dan PT-02")
    fig += 1

    # PT-03 WebSocket
    h, mt, src, narr, et, pic, cap = parts(blocks[2])
    wc = run.ws["ws_connecting"]
    conn = run.ws["ws_connected"]
    closes = (run.ws.get("ws_closes{code:4401}") or {}).get("count", 0)
    set_text(h, "PT-03 WebSocket")
    fill_table(mt, [["Total koneksi", num(conn["passes"] + conn["fails"], 0)], ["Klien tersambung", f"{conn['passes']} dari {conn['passes'] + conn['fails']}"],
                    ["Rata-rata waktu koneksi", ms(wc["avg"])], ["p90", ms(wc["p(90)"])], ["p95", ms(wc["p(95)"])],
                    ["Maksimum", ms(wc["max"])], ["Ditutup karena token ditolak (4401)", str(closes)],
                    ["VU maksimum", str(run.ws["vus_max"]["max"])]])
    set_text(src, f"Sumber data: {rel}/perf/ws.json ({run.time})")
    ok = wc["p(95)"] < 1000 and conn["fails"] == 0
    set_text(narr, f"{conn['passes']} dari {conn['passes'] + conn['fails']} klien tersambung dan menerima pesan pertama; "
                   f"p95 waktu koneksi {ms(wc['p(95)'])} ({'memenuhi' if ok else 'belum memenuhi'} target 1 detik).")
    fill_table(et, [["WebSocket /wsevent", num(conn["passes"] + conn["fails"], 0), ms(wc["avg"]), ms(wc["p(95)"]), ms(wc["max"]),
                     pct(conn["fails"] / max(1, conn["passes"] + conn["fails"]))]])
    bar_chart(img_dir / "pt03.png", ["rata-rata", "p90", "p95", "maksimum"], [wc["avg"], wc["p(90)"], wc["p(95)"], wc["max"]],
              "Waktu koneksi WebSocket, 100 klien (ms)", 1000)
    set_picture(pic, img_dir / "pt03.png", max_height_cm=8)
    set_text(cap, f"Gambar {fig}. Waktu koneksi WebSocket dibanding target 1 detik")
    fig += 1

    # PT-04 s.d. PT-06
    h, mt, src, narr, et, pic, cap = parts(blocks[3])
    pipe = run.pipeline()
    smp = run.samples()
    set_text(h, "PT-04 s.d. PT-06 Pipeline, Workbench, dan Ingest")
    rows = [["Latensi P-Pick p95", pipe.get("p_pick", ["", "", "-"])[2]],
            ["Latensi Phase Arrival p95", pipe.get("phase_arrival", ["", "", "-"])[2]],
            ["Durasi run Workbench (p50 / p95)", " / ".join(pipe.get("durasi run Workbench", ["", "-", "-"])[1:3])],
            ["Pick live per jam", num(run.picks_per_hour() or 0)]]
    for name, lag, load, _ in smp:
        rows.append([f"Antrean P-Pick dan load average ({name.split(' (')[0]})", f"{lag} pesan; {load}"])
    fill_table(mt, rows[:8])
    set_text(src, f"Sumber data: {rel}/perf/summary.md ({run.time})")
    top = smp[-1][3] if smp else []
    set_text(narr, "Latensi tahap dihitung dari execution_meta hasil live 24 jam terakhir; nilai p50 dan p95 per tahap ada "
                   "pada tabel. Antrean P-Pick pada setiap titik sampel tercatat " +
             ", ".join(f"{lag} pesan" for _, lag, _, _ in smp) + ". Container tersibuk pada akhir uji: " +
             ", ".join(f"{n} {num(c)}% CPU" for c, n, _ in top) + ".")
    stage_rows = []
    for key, label in [("p_pick", "P-Pick"), ("phase_arrival", "Phase Arrival"), ("association", "Association"),
                       ("locmag", "LocMag"), ("durasi run Workbench", "Run Workbench")]:
        n, p50, p95, mx = pipe.get(key, ["0", "-", "-", "-"])
        stage_rows.append([label, n, f"p50 {p50}" if p50 != "-" else "-", p95, mx, "-"])
    fill_table(et, stage_rows)
    vals = [(l, pipe[k][2]) for k, l in [("p_pick", "P-Pick"), ("phase_arrival", "Phase Arrival")] if k in pipe and pipe[k][2] != "-"]
    bar_chart(img_dir / "pt04.png", [l for l, _ in vals], [float(v.split()[0]) for _, v in vals], "p95 latensi tahap pipeline live (ms)")
    set_picture(pic, img_dir / "pt04.png", max_height_cm=6)
    set_text(cap, f"Gambar {fig}. p95 latensi tahap pipeline pada data live")

    # Analisis, kesimpulan, rekomendasi, batasan: text from the analysis file next to the run
    analysis = json.loads((Path(__file__).resolve().parent / "ptd_analysis.json").read_text(encoding="utf-8"))
    fill_table(body.table_after("Analisis Bottleneck"), [[str(i + 1)] + r for i, r in enumerate(analysis["bottleneck"])])
    k = body.after(body.para("Kesimpulan", style="Heading 2"), "p")
    fill_paragraphs(k, analysis["kesimpulan"])
    fill_table(body.table_after("Rekomendasi"), analysis["rekomendasi"])
    bat = body.para("Batasan Pengujian", style="Heading 1")
    add_after(bat, analysis["batasan"], like=k)

    # template bullet lists end with an empty bullet; drop the empty ones so no lone dot remains
    for para in list(doc.paragraphs):
        if para.style.name == "List Paragraph" and not para.text.strip() and not para._element.xpath(".//a:blip"):
            para._element.getparent().remove(para._element)
    inline_tables(doc)
    italicize_foreign(doc)
    update_fields_on_open(doc)
    doc.save(out)
    print(f"saved {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    build(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else OUT / meta()["files"]["PTD"])
