"""FSD: fill docs/laporan/Template Terbaru/Template FSD.docx in place.

    python scripts/rilis/fill_fsd.py [out.docx]
"""
import sys
from pathlib import Path

from docx.text.paragraph import Paragraph

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import IMG, OUT, front_matter  # noqa: E402
from docxfill import italicize_foreign  # noqa: E402
from docxfill import Body, fill_paragraphs, inline_tables, fill_table, open_template, set_picture, set_text, update_fields_on_open  # noqa: E402
from mdsrc import Draft, plain  # noqa: E402

# Short sub-feature names for the hierarchical feature table (1.1, 1.2, ... as in the Synerra FSD)
FR_NAME = {
    "FR-A1": "Login lokal", "FR-A7": "Penguncian login", "FR-A8": "Kebijakan password",
    "FR-A9": "Wajib ganti password sementara", "FR-A10": "Logout otomatis saat idle", "FR-K1": "Login SSO Keycloak",
    "FR-K2": "Verifikasi token Keycloak", "FR-K4": "Akun lokal nonaktif pada mode SSO",
    "FR-A2": "Undangan anggota", "FR-A3": "Pendaftaran organisasi", "FR-A4": "Reset password oleh admin",
    "FR-A5": "Isolasi data organisasi", "FR-A6": "Onboarding", "FR-K3": "Kelola anggota via Keycloak",
    "FR-P1": "Ringkasan plan dan kredit", "FR-P6": "Indikator sisa kredit",
    "FR-P5": "Permintaan plan dan top-up", "FR-P7": "Penomoran dan pelunasan", "FR-P8": "Invoice siap cetak",
    "FR-P2": "Susunan pipeline", "FR-P3": "Validasi dan estimasi", "FR-P4": "Batas tier per plan",
    "FR-L1": "Data real-time per organisasi",
    "FR-S1": "Aktivasi dari katalog", "FR-S2": "Tambah stasiun manual", "FR-S3": "Impor stasiun", "FR-S4": "Status stasiun",
    "FR-W1": "Sumber data", "FR-W2": "Konfigurasi dan bandingkan", "FR-W3": "Estimasi kredit",
    "FR-W4": "Hasil per fase", "FR-W5": "Pemisahan dari data live", "FR-W6": "Validasi input",
    "FR-R1": "Badge tier dan Preview", "FR-R2": "Fase yang dimatikan", "FR-R3": "Field yang tidak dihitung",
    "FR-L2": "Fallback tier Low",
    "FR-ADM1": "Kelola organisasi", "FR-ADM2": "Plan, tier, dan model card", "FR-ADM3": "Alert audit",
    "FR-A11": "Log Audit berantai hash",
}

FEATURE_FR = {
    "Autentikasi": ["FR-A1", "FR-A7", "FR-A8", "FR-A9", "FR-A10", "FR-K1", "FR-K2", "FR-K4"],
    "Organisasi dan Anggota": ["FR-A2", "FR-A3", "FR-A4", "FR-A5", "FR-A6", "FR-K3"],
    "Plan dan Kredit": ["FR-P1", "FR-P6"],
    "Invoice": ["FR-P5", "FR-P7", "FR-P8"],
    "AI Pipeline": ["FR-P2", "FR-P3", "FR-P4"],
    "Pemantauan Live": ["FR-L1"],
    "Manajemen Stasiun": ["FR-S1", "FR-S2", "FR-S3", "FR-S4"],
    "Workbench": ["FR-W1", "FR-W2", "FR-W3", "FR-W4", "FR-W5", "FR-W6"],
    "Transparansi Hasil": ["FR-R1", "FR-R2", "FR-R3"],
    "Fallback Kredit": ["FR-L2"],
    "Katalog Platform": ["FR-ADM1", "FR-ADM2", "FR-ADM3"],
    "Log Audit": ["FR-A11"],
}


def next_paragraph(el, doc):
    nxt = el._element.getnext()
    return Paragraph(nxt, doc) if nxt is not None and nxt.tag.endswith("}p") else None


def build(out):
    md = Draft("FSD.md")
    doc = open_template("FSD")
    body = Body(doc)
    front_matter(doc, "FSD", "Spesifikasi Fungsional Platform Pemantauan Gempa Berbasis Pipeline AI Modular",
                 "Functional Specification Document")

    # Daftar Istilah
    terms = md.tables("Daftar Istilah")[0][1:]
    fill_table(body.table_after("Daftar Istilah"), [[plain(a), plain(b)] for a, b in terms])

    # Pendahuluan
    intro = body.after(body.para("Pendahuluan", style="Heading 1"), "p")
    set_text(intro, "Dokumen ini menjabarkan spesifikasi fungsional Seisra versi 1.0: fitur yang tersedia, "
                    "hak akses setiap peran, model data, alur proses, serta kebutuhan konfigurasi aplikasi, "
                    "infrastruktur, dan keamanan. Dokumen ini menjadi acuan bagi Dokumen Pengujian Fungsional "
                    "dan User Manual, dan merupakan turunan dari Business Requirement Document (BRD) Seisra.")
    desc = body.after(body.para("Deskripsi Sistem Aplikasi"), "p")
    fill_paragraphs(desc, [
        "Seisra adalah aplikasi web untuk memantau gempa bumi di wilayah Indonesia. Seisra menerima waveform dari "
        "stasiun seismik melalui protokol SeedLink, memprosesnya dengan empat fase AI, yaitu P-Pick (deteksi "
        "gelombang P), Phase Arrival (waktu tiba P dan S), Association (pengelompokan pick lintas stasiun), dan "
        "LocMag (episenter, kedalaman, dan magnitudo), lalu menampilkan hasilnya di dashboard berupa peta, katalog "
        "gempa, trace waveform, dan Origin Locator.",
        "Rilis 1.0 menjadikan Seisra modular dan multi-organisasi. Setiap organisasi memilih fase yang aktif dan "
        "tier kualitas tiap fase, dengan pemakaian yang dihitung dalam kredit berbobot. Organisasi baru langsung "
        "memakai plan Gratis dan pipeline Standard tanpa konfigurasi tambahan. Data setiap organisasi terisolasi "
        "di REST API, WebSocket, dan Workbench. Pengguna dengan peran operator ke atas dapat mengolah data sendiri "
        "di Workbench tanpa mencampurnya ke katalog live.",
        "Setiap hasil AI membawa bukti eksekusi (execution_meta) berisi fase, tier, mesin, dan latensi. Field yang "
        "tidak dapat dihitung tidak diisi dan alasannya dicatat, sehingga tidak ada nilai simulasi yang ditampilkan. "
        "Autentikasi berjalan dalam mode lokal (username dan password) atau mode OIDC melalui Keycloak.",
        "Komponen utama Seisra adalah dashboard web (Vue 3), API REST (FastAPI), layanan WebSocket, layanan ingest "
        "SeedLink, worker AI per fase, runner Workbench, job kredit, serta Kafka, Redis, dan MongoDB. Seluruh layanan "
        "dijalankan dengan Docker Compose.",
    ])

    # Ruang Lingkup
    rows = []
    for fitur, rel in md.tables("2.2 Ruang Lingkup")[0][1:]:
        rel = rel.strip()
        if rel.startswith("✓"):
            note = plain(rel[1:])
            rows.append([plain(fitur), "Diimplementasi" + (f". {note}" if note else "")])
        else:
            rows.append([plain(fitur), "Tidak termasuk Release 1. " + plain(rel.lstrip("–- "))])
    fill_table(body.table_after("Ruang Lingkup"), rows)

    # Integrasi
    integ = md.tables("2.3 Deskripsi Integrasi")[0][1:]
    fill_table(body.table_after("Deskripsi Integrasi"), [[n, plain(s), plain(d)] for n, s, d in integ])

    # Fitur Sistem Aplikasi (+ rincian kebutuhan FR per fitur)
    fr = {}
    for t in md.tables("3.2 Kebutuhan Fungsional Rinci"):
        for row in t[1:]:
            fr[row[0]] = plain(row[1])
    feats = []
    for no, name, ket in md.tables("3.1 Fitur Sistem Aplikasi")[0][1:]:
        feats.append([no, name, plain(ket)])
        for k, i in enumerate(FEATURE_FR[name], 1):
            feats.append([f"{no}.{k}", FR_NAME[i], f"{fr[i]} ({i})"])
    fill_table(body.table_after("Fitur Sistem Aplikasi"), feats)

    # UAM
    uam = md.tables("3.3 User Access Matrix")[0]
    roles = uam[0][2:]
    rows = []
    for r in uam[1:]:
        rows.append([r[0], plain(r[1]), "\n".join(roles), "\n".join(f"{plain(v)}" for v in r[2:])])
    uam_table = body.table_after("User Access Matrix")
    fill_table(uam_table, rows)
    legend = next_paragraph(uam_table, doc)
    set_text(legend, "Keterangan: C = buat, R = lihat, U = ubah, D = hapus, tanda - = tidak ada akses. Hak akses diterapkan "
                     "di dua sisi: menu dan halaman di dashboard (meta.roles pada router) dan setiap endpoint API "
                     "(require_role). Peran viewer ditolak untuk semua permintaan yang mengubah data, kecuali ganti "
                     "password, compile, estimasi, dan tandai notifikasi dibaca.")

    # Use Case
    uc = body.para("Use Case")
    set_picture(body.after(uc, "img"), IMG / "diagram-usecase.png")
    set_text(body.para("Gambar 1."), "Gambar 1. Diagram Use Case Sistem Aplikasi Seisra")
    actors = md.tables("3.4 Use Case")[0][1:]
    fill_table(body.after(uc, "t"), [[plain(a), plain(b)] for a, b in actors])

    # ERD
    erd = body.para("Entity Relationship Diagram")
    set_picture(body.after(erd, "img"), IMG / "diagram-erd.png")
    set_text(body.para("Gambar 2."), "Gambar 2. Entity Relationship Diagram Sistem Aplikasi Seisra")
    erd_table = body.after(erd, "t")
    fill_table(erd_table, [[n, plain(c), plain(k)] for n, c, k in md.tables("3.5 Entity Relationship")[0][1:]])
    set_text(next_paragraph(erd_table, doc),
             "Basis data memakai MongoDB 4.4. Setiap baris pada tabel di atas adalah koleksi (setara tabel). "
             "Uang disimpan sebagai bilangan bulat Rupiah, kredit sebagai bilangan bulat mili-kredit, dan waktu dalam "
             "UTC. Diagram menggambarkan koleksi inti dan relasinya; koleksi pendukung nomor 16, 17, dan 19 serta "
             "quotes tidak digambar.")

    # Flow
    flow = body.para("Flow Process")
    set_picture(body.after(flow, "img"), IMG / "diagram-flow.png")
    set_text(body.para("Gambar 3."), "Gambar 3. Diagram Alur Proses Sistem Aplikasi Seisra")
    steps = []
    for line in md.section("3.6 Flow Process"):
        s = line.strip()
        if s.startswith("**") and s.endswith("**"):
            steps.append(s)
        elif s[:2].rstrip(".").isdigit() and ". " in s[:4]:
            steps.append(plain(s))
    fill_paragraphs(body.para("[Penjelasan Flow]"), steps, like=desc)

    # Kebutuhan Konfigurasi: Aplikasi
    app = body.para("Aplikasi")
    set_picture(body.after(app, "img"), IMG / "home-light.png")
    set_text(body.para("Gambar 3. User Interface"), "Gambar 4. User Interface Sistem Aplikasi Seisra (Beranda)")
    t41 = md.tables("4.1 Aplikasi")
    rows = [[plain(m), plain(s)] for _, m, s in t41[0][1:]]
    rows += [["Pengaturan › " + plain(m), plain(s)] for _, m, s in t41[1][1:]]
    rows += [[plain(m), plain(s)] for _, m, s in t41[2][1:]]
    tiers = md.tables("3.7 Spesifikasi Tier")
    rows.append(["Bobot kredit tier", "Per fase per jam-stasiun: low 1, medium 2, high 4, extra_high 7. "
                 "Parameter tier hanya berasal dari shared/tier-profiles.json."])
    for stage, t in zip(("P-Pick", "Phase Arrival", "Association", "LocMag"), tiers[1:5]):
        rows.append([f"Tier {stage}", "\n".join(f"{r[0]}: {plain(r[1])}; field: {plain(r[2])}; status awal {r[3]}" for r in t[1:])])
    rows.append(["Preset dan fallback", "\n".join(f"{plain(r[0])}: tier {plain(r[1])}, bobot {plain(r[2])}" for r in tiers[5][1:])])
    fill_table(body.after(app, "t"), [[str(i + 1)] + r for i, r in enumerate(rows)])

    # Infrastruktur
    infra_rows = [["Kebutuhan Server/ Database/ Jaringan",
                   "Satu server Linux x86_64 dengan Docker Engine dan Docker Compose v2, akses internet keluar ke "
                   "server SeedLink dan FDSN, serta satu port web (WEB_PORT) yang dibuka ke pengguna. Seluruh layanan "
                   "berjalan dari satu compose.yaml dan satu file .env; nilai rahasia tidak ditulis di dokumen."]]
    for t in md.tables("4.2 Infrastruktur"):
        infra_rows += [[plain(a), plain(b)] for _, a, b in t[1:]]
    infra_rows.append(["Batas ukuran request", "nginx di container web membatasi body request 20 MB, kecuali unggahan "
                       "Workbench (POST /api/v1/runs/upload) 210 MB agar batas API 200 MB dapat dipakai."])
    fill_table(body.table_after("Infrastruktur"), [[str(i + 1)] + r for i, r in enumerate(infra_rows)])

    # Security
    sec = md.tables("4.3 Security")[0][1:]
    fill_table(body.table_after("Security"), [[n, plain(f), plain(a), plain(k)] for n, f, a, k in sec])

    inline_tables(doc)
    italicize_foreign(doc)
    update_fields_on_open(doc)
    doc.save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "FSD-Seisra-v1.0.docx"))
