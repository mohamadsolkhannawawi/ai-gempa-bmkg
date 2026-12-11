"""User Manual: fill docs/laporan/Template Terbaru/Template User Manual.docx in place.
Chapter 3 repeats the template's "3.1 Fitur Lain" block once per feature.

    python scripts/rilis/fill_um.py [out.docx]
"""
import sys
from pathlib import Path

from docx.text.paragraph import Paragraph
from docx.table import Table

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import IMG, OUT, front_matter  # noqa: E402
from docxfill import (Body, copy_range, fill_paragraphs, fill_table, inline_tables, open_template, set_picture,  # noqa: E402
                      set_text, update_fields_on_open)
from mdsrc import Draft, plain  # noqa: E402

FEATURES = [
    dict(title="Gempa", img="events-light", cap="Katalog gempa",
         intro="Menu Gempa menampilkan katalog gempa yang terdeteksi pipeline live organisasi Anda, lengkap dengan peta dan chip tier tiap fase.",
         steps=["1. Klik menu **Gempa** di navbar.", "2. Pilih gempa pada daftar untuk membuka detail: waktu asal, koordinat, kedalaman, magnitudo, dan chip tier tiap fase.",
                "3. Baris ketidakpastian (galat horizontal dan elips galat) hanya tampil bila tier yang dipakai benar-benar menghitungnya."],
         table=[["Waktu asal", "Waktu terjadinya gempa (UTC)"], ["Lintang, Bujur", "Episenter hasil LocMag"], ["Kedalaman", "Kedalaman hiposenter (km); pada tier Low bernilai tetap 10 km"],
                ["Magnitudo", "Magnitudo hasil LocMag"], ["Chip tier", "Tier P-Pick, Phase Arrival, Association, dan LocMag yang menghasilkan gempa ini"]]),
    dict(title="Stasiun", img="stations-light", cap="Peta stasiun",
         intro="Menu Stasiun menampilkan peta stasiun organisasi beserta status koneksinya.",
         steps=["1. Klik menu **Stasiun** di navbar.", "2. Arahkan atau klik penanda di peta untuk melihat kode, jaringan, dan status stasiun.",
                "3. Gunakan panel daftar untuk mencari stasiun berdasarkan kode."],
         table=[["Online", "Waveform stasiun diterima dalam batas waktu normal"], ["Terlambat", "Data terakhir melewati batas waktu normal"],
                ["Mati", "Tidak ada data dari stasiun"], ["Ada pick", "Stasiun baru saja menghasilkan pick P"]]),
    dict(title="Trace", img="trace-light", cap="Trace waveform live",
         intro="Menu Trace menampilkan waveform live stasiun aktif organisasi. Header menampilkan chip tier pipeline organisasi.",
         steps=["1. Klik menu **Trace** di navbar.", "2. Pilih stasiun yang ingin dipantau.",
                "3. Garis P dan S tampil pada waveform; garis S hanya muncul bila Phase Arrival menghitung fase S."]),
    dict(title="Origin Locator", img="origin-locator-light", cap="Origin Locator",
         intro="Origin Locator menampilkan lokasi, magnitudo, dan pick per stasiun untuk setiap event, serta memungkinkan koreksi pick.",
         steps=["1. Klik menu **Locator** dan pilih event.", "2. Tab **Lokasi** dan **Magnitudo** menampilkan hasil LocMag; tab **Koreksi fase** menampilkan pick per stasiun.",
                "3. Operator dan admin dapat mengoreksi pick, klik **Simpan koreksi**, lalu konfirmasi penyimpanan ke event. Viewer hanya dapat melihat.",
                "4. Bila Phase Arrival dimatikan, halaman memberi catatan bahwa waktu P diambil dari P-Pick dan fase S tidak dihitung."]),
    dict(title="Kredit Habis (Fallback)", img="home-degraded-light", cap="Banner kredit habis",
         intro="Saat kredit organisasi habis, banner peringatan tampil di semua halaman dan pemantauan live tetap berjalan dalam mode fallback.",
         steps=["1. Pipeline live tetap berjalan di tier Low untuk maksimal 5 stasiun dan hasilnya diberi badge **Fallback Low**.",
                "2. Workbench menolak run baru selama kredit habis.",
                "3. Profil pipeline semula kembali otomatis setelah top-up lunas atau periode baru dimulai."]),
    dict(title="Workbench: Menjalankan Analisis", img="workbench-light", cap="Workbench",
         intro="Workbench dipakai operator dan admin untuk menganalisis data sendiri tanpa mencampurnya ke katalog live.",
         steps=["1. Klik menu **Workbench**.", "2. Pilih sumber data: **Upload**, **FDSN**, atau **Snapshot**, lalu lengkapi isian sesuai tabel di bawah.",
                "3. Periksa ringkasan data: stasiun, kanal, durasi, dan jam-stasiun.",
                "4. Pilih **Konfigurasi A** (preset atau Custom). Centang **Bandingkan dengan konfigurasi B** untuk menjalankan konfigurasi kedua pada data yang sama.",
                "5. Periksa estimasi kredit dan sisa saldo, isi label run, lalu klik **Jalankan analisis**.",
                "6. Status run berubah dari antre, berjalan, sampai selesai. Buka run dari **Riwayat run**."],
         table=[["Sumber data: Upload", "File miniSEED, SAC, atau zip, maksimal 200 MB, durasi 30 detik sampai 24 jam. Zip boleh berisi stations.csv serta picks.csv/clusters.csv"],
                ["Sumber data: FDSN", "Stasiun, server FDSN (arsip Seisra atau server FDSN tiap stasiun), Mulai (UTC), dan Selesai (UTC)"],
                ["Sumber data: Snapshot", "Stasiun live organisasi dan Menit terakhir (1 sampai 60 menit)"],
                ["Konfigurasi A / B", "Preset Hemat, Standard, Presisi, atau Custom (fase dan tier dipilih sendiri)"],
                ["Label run", "Nama run (opsional) untuk memudahkan pencarian di riwayat"]],
         after="Data contoh resmi tersedia di folder samples/, misalnya palu-2018-mseed.zip (gempa Palu 2018 dari 5 stasiun GEOFON). Tampilan Workbench juga menyesuaikan layar ponsel.",
         img2="workbench-phone", cap2="Workbench di layar ponsel"),
    dict(title="Workbench: Membaca Hasil Run", img="workbench-run-light", cap="Perbandingan hasil dua run",
         intro="Halaman run menampilkan hasil setiap fase dan, pada mode bandingkan, selisih metrik dua konfigurasi secara berdampingan.",
         steps=["1. Buka run dari **Riwayat run** di halaman Workbench.", "2. Baca kartu run dan tabel metrik sesuai keterangan di bawah.",
                "3. Pilih stasiun pada bagian waveform untuk melihat garis P dan S."],
         table="draft:4.2 Membaca Hasil Run",
         after="Hasil Workbench tidak pernah masuk ke katalog live. Badge **Preview** berarti model khusus tier itu belum lulus benchmark dan kreditnya dihitung seperti tier di bawahnya."),
    dict(title="Plan dan Kredit", img="config-plan-light", cap="Plan dan Kredit", draft="5.1 Plan dan Kredit",
         intro="Halaman Plan & Kredit menampilkan saldo, plan aktif, dan riwayat pemakaian kredit organisasi.",
         after="1 kredit = 1 jam-stasiun dengan 1 fase di tier Low. Bobot per fase: Low 1, Medium 2, High 4, Extra High 7."),
    dict(title="AI Pipeline", img="config-pipeline-light", cap="AI Pipeline", draft="5.2 AI Pipeline",
         intro="Halaman AI Pipeline mengatur fase dan tier pipeline live organisasi.",
         after="Peran operator dan viewer dapat membuka halaman ini dalam mode hanya lihat.",
         img2="config-pipeline-viewer-light", cap2="AI Pipeline untuk viewer (hanya lihat)"),
    dict(title="Stasiun Organisasi", img="config-station-light", cap="Pengaturan stasiun", draft="5.3 Stasiun",
         intro="Halaman Pengaturan → Stasiun dipakai org_admin untuk memilih, menambah, dan mengimpor stasiun organisasi.",
         table="draft:5.3 Stasiun"),
    dict(title="Anggota", img="config-user-light", cap="Anggota organisasi", draft="5.4 Anggota",
         intro="Halaman Anggota dipakai org_admin untuk mengundang dan mengelola anggota organisasi.",
         table=[["Email atau username", "Alamat email atau username calon anggota"], ["Role", "org_admin, operator, atau viewer"],
                ["Tautan undangan", "Link sekali pakai yang berlaku 72 jam; salin dan kirimkan ke calon anggota"],
                ["Password sementara", "Tampil sekali setelah reset password; wajib diganti saat login"]]),
    dict(title="Organisasi", img="config-organization-light", cap="Pengaturan organisasi",
         intro="Halaman Organisasi dipakai org_admin untuk mengubah pengaturan organisasi.",
         steps=["1. Buka **Pengaturan → Organisasi**.", "2. Ubah isian sesuai tabel di bawah, lalu klik **Simpan**."],
         table=[["Nama organisasi", "Nama yang tampil di seluruh aplikasi"], ["Batas kredit per run Workbench", "Kredit maksimum yang boleh dipakai satu run"],
                ["Stasiun prioritas fallback", "Urutan maksimal 5 stasiun yang tetap dipantau saat kredit habis; atur dengan Tambah stasiun prioritas, Naikkan, Turunkan, dan Hapus"]]),
    dict(title="Invoice", img="config-billing-light", cap="Daftar invoice",
         intro="Halaman Invoice menampilkan invoice top-up dan ganti plan beserta statusnya.",
         steps=["1. Buka **Pengaturan → Invoice**.", "2. Klik **Cetak** untuk membuka invoice siap cetak yang memuat label kerahasiaan serta waktu dan nama pencetak.",
                "3. superadmin klik **Tandai lunas** setelah pembayaran diterima, atau **Batalkan** untuk membatalkan invoice. Invoice tidak dapat ditandai oleh akun yang membuatnya."],
         img2="invoice-print-light", cap2="Invoice siap cetak"),
    dict(title="Akun", img="config-account-light", cap="Pengaturan akun",
         intro="Halaman Akun menampilkan profil pengguna dan formulir ganti password.",
         steps=["1. Buka **Pengaturan → Akun**.", "2. Isi password saat ini dan password baru dua kali, lalu klik **Simpan**.",
                "3. Pada mode SSO, klik **Kelola akun** untuk membuka halaman akun Keycloak."],
         table=[["Password saat ini", "Password yang sedang dipakai"], ["Password baru", "Minimal 8 karakter, berisi huruf dan angka, tidak memuat username, dan tidak sama dengan 3 password terakhir"],
                ["Ulangi password baru", "Harus sama dengan password baru"]]),
    dict(title="Log Audit", img="config-audit-light", cap="Log audit (tampilan superadmin)",
         intro="Log Audit mencatat login, perubahan password, anggota, stasiun, pipeline, invoice, run, dan setiap akses yang ditolak. org_admin melihat log organisasinya; superadmin melihat semua organisasi dan dapat memeriksa keutuhan log.",
         steps=["1. Buka **Pengaturan → Log Audit**.", "2. Pilih jenis aksi untuk menyaring, misalnya **Akses ditolak** atau **Masuk**.",
                "3. Klik **Muat lagi** untuk data yang lebih lama. Log tidak dapat diubah atau dihapus.",
                "4. Superadmin: klik **Periksa integritas** untuk menghitung ulang rantai hash. Status \"Rantai hash log audit utuh\" berarti tidak ada entri yang diubah."],
         table=[["Waktu", "Waktu kejadian"], ["Pengguna", "Akun yang melakukan aksi"], ["Aksi", "Jenis kejadian, misalnya Masuk, Ubah stasiun, atau Akses ditolak"],
                ["Objek", "Data atau endpoint yang terkena aksi"], ["IP", "Alamat IP asal permintaan"], ["Hasil", "Berhasil atau Gagal"],
                ["Label Rahasia", "Pihak yang boleh membaca laporan, periode data, dan waktu tampil"]]),
    dict(title="Katalog Platform (superadmin)", img="admin-catalog-light", cap="Katalog platform",
         intro="Katalog platform hanya tersedia untuk superadmin dan dipakai untuk mengelola organisasi, plan, dan tier.",
         steps=["1. Buka **Katalog platform**.", "2. Pilih tab sesuai tabel di bawah."],
         table=[["Organisasi", "Daftar organisasi, plan, dan status"], ["Plan", "Harga, kredit, kuota stasiun, dan tier maksimum setiap plan"],
                ["Bobot tier", "Bobot kredit dan status tier (Tersedia, Preview, Segera)"], ["Model card", "Metrik model per tier"], ["Alert", "Peringatan hasil audit sistem"]]),
    dict(title="Pendaftaran Organisasi Baru", img="signup-light", cap="Halaman daftar organisasi baru",
         intro="Organisasi baru dapat mendaftar sendiri lewat tautan Daftar di halaman login, bila administrator mengaktifkan pendaftaran mandiri.",
         steps=["1. Klik **Daftar** di halaman login.", "2. Lengkapi isian, lalu kirim formulir.", "3. Buka link verifikasi yang dikirim ke email sebelum login."],
         table=[["Nama organisasi", "Nama institusi yang didaftarkan"], ["Username", "Nama login admin organisasi"], ["Email", "Alamat email untuk verifikasi"],
                ["Password, Ulangi password", "Mengikuti aturan password Seisra"]]),
    dict(title="Pemecahan Masalah", intro="Tabel berikut merangkum masalah yang sering ditemui dan cara mengatasinya.",
         table="draft:7. Pemecahan Masalah"),
]


def els_between(first, last):
    out, on = [], False
    for el in first._element.getparent().iterchildren():
        if el is first._element:
            on = True
        if on:
            out.append(el)
        if el is last._element:
            break
    return out


def wrap(el, doc):
    return Table(el, doc) if el.tag.endswith("}tbl") else Paragraph(el, doc)


def steps_from(md, heading):
    return [plain(l) for l in md.section(heading) if l[:2].rstrip(".").isdigit()]


def build(out):
    md = Draft("UserManual.md")
    doc = open_template("User Manual")
    body = Body(doc)
    front_matter(doc, "UM", "Panduan Pengguna Platform Pemantauan Gempa Seisra", "User Manual")

    set_text(body.after(body.para("1.1 Tujuan User Manual"), "p"), plain(md.paragraphs("1.1 Tujuan")[0]))
    scope = [plain(l[2:]) for l in md.section("1.2 Ruang Lingkup") if l.startswith("- ")]
    first = body.after(body.para("1.2 Ruang Lingkup Sistem"), "p")
    items = [first, body.after(first, "p"), body.after(first, "p", 1)]
    for p, t in zip(items, scope):
        set_text(p, t)
    from docxfill import add_after
    add_after(items[-1], scope[3:], like=items[-1])
    roles = md.tables("1.3 Peran Pengguna")[0][1:]
    fill_table(body.table_after("1.3 Peran Pengguna"), [[plain(c) for c in r] for r in roles])
    flow = [plain(l[3:]) for l in md.section("1.4 Alur Kerja") if l[:2].rstrip(".").isdigit()]
    first = body.after(body.para("1.4 Alur Kerja"), "p")
    items = [first, body.after(first, "p"), body.after(first, "p", 1)]
    for p, t in zip(items, flow):
        set_text(p, t)
    add_after(items[-1], flow[3:], like=items[-1])

    # 2.1 Login
    login = body.para("2.1 Login")
    set_text(body.after(login, "p"), "Halaman login adalah pintu masuk Seisra. Setiap pengguna masuk dengan akun "
             "yang dibuat admin organisasi, melalui undangan, atau melalui SSO Keycloak bila diaktifkan.")
    set_picture(body.after(login, "img"), IMG / "login-light.png")
    set_text(body.para("Gambar 1."), "Gambar 1. Halaman login")
    login_steps = steps_from(md, "2.1 Login")
    fill_paragraphs(body.para("1. Lorem ipsum"), login_steps)

    # 2.2 Dashboard
    dash = body.para("2.2 Dashboard Administrator")
    set_text(body.after(dash, "p"), plain(md.paragraphs("2.2 Dashboard")[0]))
    set_picture(body.after(dash, "img"), IMG / "home-light.png")
    set_text(body.para("Gambar 2."), "Gambar 2. Beranda (dashboard)")

    menu = md.tables("2.3 Menu Utama")[0][1:]
    menu[0][1] += ". Pill kredit di navbar menampilkan plan dan sisa kredit; kuning pada pemakaian 80% atau lebih, merah saat habis"
    fill_table(body.table_after("2.3 Menu Utama"), [[plain(a), plain(b)] for a, b in menu])

    # 3. repeated feature blocks
    chap = body.para("3. Fitur Lain")
    set_text(chap, "3. Fitur Aplikasi")
    head = body.para("3.1 Fitur Lain")
    last_cap = body.para("Gambar 20.")
    model = [el for el in els_between(head, last_cap)]
    anchor = last_cap
    blocks = [model]
    for _ in FEATURES[1:]:
        new = copy_range(wrap(model[0], doc), wrap(model[-1], doc), anchor)
        blocks.append(new)
        anchor = wrap(new[-1], doc)
    fig = 3
    for n, (feat, els) in enumerate(zip(FEATURES, blocks), start=1):
        h, intro, img1, cap1, mid, table, blank1, after, blank2, img2, cap2 = [wrap(e, doc) for e in els]
        set_text(h, f"3.{n} {feat['title']}")
        set_text(intro, feat["intro"])
        if feat.get("img"):
            set_picture(img1, IMG / f"{feat['img']}.png")
            set_text(cap1, f"Gambar {fig}. {feat['cap']}")
            fig += 1
        else:
            for x in (img1, cap1):
                x._element.getparent().remove(x._element)
        steps = feat.get("steps") or (steps_from(md, feat["draft"]) if feat.get("draft") else None)
        if steps:
            fill_paragraphs(mid, steps)
        else:
            mid._element.getparent().remove(mid._element)
        rows = feat.get("table")
        if isinstance(rows, str):
            rows = [[plain(a), plain(b)] for a, b in md.tables(rows[6:])[0][1:]]
        if rows:
            fill_table(table, rows)
        else:
            table._element.getparent().remove(table._element)
        if feat.get("after"):
            set_text(after, feat["after"])
        else:
            after._element.getparent().remove(after._element)
            blank1._element.getparent().remove(blank1._element)
        if feat.get("img2"):
            set_picture(img2, IMG / f"{feat['img2']}.png")
            set_text(cap2, f"Gambar {fig}. {feat['cap2']}")
            fig += 1
        else:
            for x in (blank2, img2, cap2):
                x._element.getparent().remove(x._element)

    inline_tables(doc)
    update_fields_on_open(doc)
    doc.save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "User-Manual-Seisra-v1.0.docx"))
