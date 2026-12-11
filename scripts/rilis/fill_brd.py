"""BRD: fill docs/laporan/Template Terbaru/Template BRD.docx in place.

    python scripts/rilis/fill_brd.py [out.docx]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, front_matter  # noqa: E402
from docx.oxml.ns import qn
from docxfill import Body, add_after, fill_paragraphs, fill_table, inline_tables, open_template, set_cell, set_text, update_fields_on_open  # noqa: E402
from mdsrc import Draft, plain  # noqa: E402


def build(out):
    md = Draft("BRD.md")
    doc = open_template("BRD")
    body = Body(doc)
    front_matter(doc, "BRD", "Platform Pemantauan Gempa Berbasis Pipeline AI Modular", "Business Requirement Document")

    lorem = body.para("Lorem ipsum")
    fill_paragraphs(lorem, [
        "Seisra adalah platform pemantauan gempa bumi berbasis web. Seisra menerima waveform dari stasiun seismik "
        "secara langsung melalui SeedLink dan memprosesnya dengan empat fase AI: P-Pick (deteksi gelombang P), "
        "Phase Arrival (waktu tiba P dan S), Association (pengelompokan pick lintas stasiun), dan LocMag (episenter, "
        "kedalaman, dan magnitudo). Hasilnya tampil di dashboard berupa peta, katalog gempa, trace waveform, dan "
        "Origin Locator.",
        "Rilis 1.0 menjadikan Seisra modular dan multi-organisasi. Setiap organisasi memilih fase yang aktif dan "
        "tingkat kualitas (tier) tiap fase, memakai kredit berbobot sesuai pilihan itu, dan datanya terisolasi dari "
        "organisasi lain. Pengguna juga dapat mengolah data sendiri di Workbench (unggah file, rentang waktu FDSN, "
        "atau snapshot live) tanpa mencampurnya dengan katalog live.",
        "Dokumen ini berfokus pada kebutuhan bisnis yang dilayani antarmuka (dashboard) Seisra rilis 1.0. Validasi "
        "akurasi deteksi terhadap data acuan resmi belum termasuk rilis ini karena memerlukan data waveform dan "
        "katalog yang tervalidasi dari BMKG atau penyedia FDSN; hal ini dicatat pada bagian Batasan, Dependensi, "
        "dan Ruang Lingkup Solusi.",
    ])

    fill_paragraphs(body.after(body.para("Dasar Penyusunan Business Requirement"), "p"), [
        "Dokumen ini disusun berdasarkan Product Requirement Document (PRD) Seisra yang disetujui pemilik produk pada "
        "4 Desember 2026 beserta keputusan produk D1 sampai D12, Rencana Rilis F7 (rilis tanpa simulasi, siap "
        "integrasi Keycloak, data contoh resmi, dan dokumen rilis), serta temuan audit kondisi sistem sebelum rilis.",
        "Pemangku kepentingan yang dilayani: pemilik produk Seisra; pengelola platform (superadmin) yang mengelola "
        "organisasi, plan, dan status tier; admin institusi (org_admin) seperti stasiun geofisika atau kampus; analis "
        "seismik (operator) yang memantau dan menjalankan analisis; pimpinan, mahasiswa, dan publik internal (viewer); "
        "tim pengelola Keycloak; serta tim riset model AI.",
    ])
    fill_paragraphs(body.after(body.para("Latar Belakang"), "p"), [
        "Sebelum rilis ini Seisra menjalankan satu pipeline yang sama untuk semua pengguna. Masalah yang dihadapi:",
    ] + [f"{i}. " + plain(x[3:]) for i, x in enumerate(
        [l for l in md.section("2. Latar Belakang") if l[:2].rstrip(".").isdigit()], start=1)])

    defs = md.tables("3. Definisi Kebutuhan Bisnis")[0][1:]
    defs_table = body.table_after("Definisi Kebutuhan Bisnis")
    fill_table(defs_table, [[n, plain(t)] for n, t in defs])
    for el in defs_table._element.iter(qn("w:numPr")):
        el.getparent().remove(el)

    table = body.table_after("Identifikasi Tujuan Bisnis")
    goals = [plain(r[1]) for r in md.tables("5. Identifikasi Tujuan Bisnis")[0][1:]]
    criteria = [
        "Jangka pendek (rilis 1.0): organisasi baru melihat data live di dashboard paling lama 5 menit setelah login "
        "pertama dengan plan Gratis dan pipeline Standard; tidak ada selisih antara profil aktif dan execution_meta "
        "hasil; uji isolasi REST dan WebSocket lulus.",
        "Jangka menengah: setiap kombinasi fase dan tier yang valid dapat diterapkan dan menghasilkan perbedaan terukur "
        "(jumlah pick, field per tier); saat kredit habis, live tetap berjalan di tier low bertanda degraded dan pulih "
        "setelah top-up.",
        "Jangka panjang: tier Preview naik ke Tersedia hanya setelah model card yang lulus benchmark didaftarkan; akurasi "
        "lokasi dan magnitudo dibandingkan dengan katalog BMKG/FDSN setelah akses data tervalidasi tersedia.",
    ]
    cells = table.rows[1].cells
    set_cell(cells[0], "1")
    set_cell(cells[1], "\n".join(f"{i}. {g}" for i, g in enumerate(goals, start=1)))
    for row, text in zip(table.rows[1:], criteria):
        set_cell(row.cells[2], text)

    asis = body.table_after("Proses Bisnis Saat ini")
    asis_rows = md.tables("8. Proses Bisnis Saat ini")[0][1:]
    set_cell(asis.rows[0].cells[1], "Pemantauan gempa dan pengolahan waveform sebelum Seisra rilis 1.0")
    set_cell(asis.rows[1].cells[1], "\n".join(f"{plain(a)}: {plain(b)}" for a, b in asis_rows))
    set_cell(asis.rows[2].cells[1], "\n".join([
        "1. Waveform semua stasiun diterima satu layanan ingest dan diproses oleh satu pipeline yang sama.",
        "2. Hasil pick ditampilkan ke semua pengguna tanpa pemisahan organisasi.",
        "3. Analis yang ingin memproses rekaman tertentu harus mengolahnya di luar aplikasi.",
        "4. Tidak ada pencatatan pemakaian, kuota, atau tagihan.",
    ]))

    constraints = [
        "Tahap ini tanpa pembayaran online; invoice ditandai lunas manual oleh superadmin yang bukan pembuat invoice.",
        "Model AI khusus per tier belum seluruhnya tersedia. Tier tanpa model tervalidasi berjalan dengan algoritma "
        "nyata dan badge Preview, dan ditagih seperti tier di bawahnya.",
        "Akurasi deteksi dan lokasi gempa belum dapat divalidasi untuk tingkat produksi karena data waveform dan katalog "
        "acuan yang tervalidasi (BMKG, FDSN, atau sumber lain) belum tersedia bagi tim. Hasil AI ditampilkan apa adanya "
        "dengan bukti eksekusi, tanpa klaim akurasi.",
        "Akses ke stasiun jaringan BMKG terbatas; pemantauan live dan penelusuran lokasi stasiun memakai stasiun publik "
        "yang dapat diakses (antara lain GEOFON dan EarthScope).",
        "Tidak ada nilai simulasi ataupun hasil skenario; field yang tidak dihitung dihilangkan dan alasannya dicatat.",
        "Satu server kampus bersama (riset-01); seluruh layanan berjalan dengan Docker Compose. MongoDB versi 4.4, "
        "Kafka dan Redis berjalan satu node.",
        "Antarmuka hanya berbahasa Indonesia.",
        "Aturan bisnis yang wajib dipatuhi sistem: " + "; ".join(
            f"{r[0]} {plain(r[1]).rstrip('.')}" for r in md.tables("6. Aturan Bisnis")[0][1:]),
    ]
    item = body.after(body.para("Batasan (Constraints)"), "p", 1)
    fill_paragraphs(item, constraints)

    deps = body.table_after("Dependensi")
    rows = [
        ["1", "Regulasi", "Pemakaian data seismik mengikuti ketentuan lisensi penyedia data (GEOFON, EarthScope, "
                          "AusPass); akses data jaringan BMKG memerlukan izin resmi. Data pribadi pengguna (nama, "
                          "username, email) dikelola sesuai UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi."],
        ["2", "Proses Bisnis", "Pelunasan invoice bergantung pada konfirmasi pembayaran manual oleh superadmin. "
                               "Undangan anggota dan verifikasi email bergantung pada server SMTP; tanpa SMTP, link "
                               "disalin manual oleh admin."],
        ["3", "Project", "Model AI per tier bergantung pada tim riset model (F6). Identitas dan SSO bergantung pada "
                         "Keycloak milik divisi lain saat mode oidc dipakai (docs/keycloak-integration.md)."],
        ["4", "Data seismik", "Waveform live bergantung pada server SeedLink publik (GEOFON, EarthScope/IRIS, AusPass) "
                              "di luar kendali Seisra. Peningkatan akurasi deteksi dan penelusuran lokasi stasiun "
                              "bergantung pada ketersediaan data waveform dan katalog yang valid dari BMKG, server "
                              "FDSN, atau sumber lain."],
        ["5", "Infrastruktur", "Server kampus riset-01 (Docker Engine dan Docker Compose) dan akses internet keluar "
                               "ke server SeedLink dan FDSN."],
    ]
    fill_table(deps, rows)

    vision = [plain(l[2:]) for l in md.section("1. Visi Solusi") if l.startswith("- ")]
    fill_paragraphs(body.after(body.para("Aplikasi yang dibuat diharapkan dapat"), "p"), vision)

    feats = md.tables("2. High Level Features")[0][1:]
    fill_table(body.table_after("High Level Features"), [[n, plain(f), plain(p)] for n, f, p in feats])

    scope = [plain(l[2:]) for l in md.section("3. Ruang Lingkup") if l.startswith("- ")][:6]
    scope[0] = "Dashboard web (Vue 3) sebagai antarmuka utama: Beranda, Gempa, Stasiun, Trace, Origin Locator, " \
               "Workbench, dan Pengaturan, beserta API backend (FastAPI) dengan autentikasi, RBAC, dan isolasi organisasi."
    first = body.para("Lorem Ipsum")
    second = body.para("Lorem Ipsum", 1)
    set_text(first, scope[0])
    fill_paragraphs(second, scope[1:], like=second)

    bounds = [plain(l[2:]) for l in md.section("a. Batasan Sistem") if l.startswith("- ")]
    bounds.append("Seisra menampilkan hasil AI beserta bukti eksekusinya, tetapi tidak menerbitkan informasi gempa "
                  "resmi; informasi resmi tetap menjadi kewenangan BMKG.")
    p = body.after(body.para("Batasan Sistem (Boundaries)"), "p")
    fill_paragraphs(p, [f"• {b}" for b in bounds])

    sol = body.table_after("Ruang Lingkup Solusi")
    content = {
        1: ("Pemantauan gempa live multi-organisasi; pengolahan data sendiri (Workbench); pengelolaan plan, kredit, "
            "dan invoice manual; pengelolaan anggota dan stasiun organisasi.",
            "Penerbitan informasi gempa resmi; pembayaran online dan faktur pajak resmi; pengelolaan perangkat stasiun."),
        2: ("Login lokal dan siap SSO Keycloak; empat role dan UAM; AI Pipeline Default/Custom; Beranda, Gempa, Stasiun, "
            "Trace, Origin Locator; Workbench (unggah, FDSN, snapshot, bandingkan); fallback kredit habis; log audit; "
            "katalog platform superadmin.",
            "Pipeline live per pengguna; pelatihan model AI di dalam aplikasi; notifikasi WhatsApp/SMS; validasi akurasi "
            "deteksi tingkat produksi terhadap katalog resmi; penelusuran lokasi seluruh stasiun BMKG."),
        3: ("Antarmuka Bahasa Indonesia, tema terang/gelap, responsif hingga lebar ponsel; isolasi data; kebijakan "
            "password, penguncian login, logout idle; backup harian; hasil tanpa simulasi dengan execution_meta.",
            "Multi-bahasa UI; ketersediaan tinggi multi-server; jaminan akurasi deteksi."),
        4: ("Vue 3 + TypeScript (web), FastAPI (API), Kafka 3.7, Redis 7.2, MongoDB 4.4, Docker Compose di server "
            "riset-01; peramban desktop dan ponsel.",
            "Aplikasi mobile native; migrasi MongoDB ke versi baru."),
    }
    plain_cell = deps.rows[1].cells[2].paragraphs[0]
    for r, (a, b) in content.items():
        for cell, text in zip(sol.rows[r].cells, (a, b)):
            label = cell.paragraphs[0]
            for extra in cell.paragraphs[1:]:
                extra._element.getparent().remove(extra._element)
            add_after(label, [text], like=plain_cell)

    inline_tables(doc)
    update_fields_on_open(doc)
    doc.save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "BRD-Seisra-v1.0.docx"))
