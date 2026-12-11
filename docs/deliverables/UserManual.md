---
template: Template User Manual.docx
file: User-Manual-Seisra-v1.0.docx
judul: User Manual
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 05 Desember 2026
---
# 1. Pendahuluan dan Gambaran Sistem

## 1.1 Tujuan User Manual

Panduan ini menjelaskan cara memakai Seisra untuk setiap peran pengguna: masuk ke sistem, memantau gempa secara langsung, mengolah data sendiri di Workbench, dan mengatur plan, pipeline AI, stasiun, serta anggota organisasi. Gambar dalam panduan ini diambil dari mode pratinjau dengan data contoh; tampilan di server rilis sama, dengan data organisasi Anda.

## 1.2 Ruang Lingkup Sistem

- Pemantauan gempa live: peta, katalog gempa, status stasiun, trace waveform, dan Origin Locator.
- Pipeline AI empat fase (P-Pick, Phase Arrival, Association, LocMag) dengan empat tier kualitas: Low, Medium, High, Extra High.
- Plan dan kredit: saldo, perkiraan habis, top-up, dan invoice.
- Workbench: analisis data unggahan, rentang waktu FDSN, atau snapshot live, termasuk perbandingan dua konfigurasi.
- Pengelolaan stasiun, anggota, dan organisasi.

## 1.3 Peran Pengguna

| Peran | Akses Utama | Catatan Operasional |
|---|---|---|
| superadmin | Semua organisasi, katalog plan, bobot tier, status model, pelunasan invoice | Pengelola platform Seisra |
| org_admin | Plan dan pipeline live organisasi, stasiun, anggota, organisasi, invoice | Satu atau lebih per organisasi |
| operator | Pemantauan, koreksi pick, Workbench | Tidak dapat mengubah plan dan pipeline live |
| viewer | Melihat peta, gempa, stasiun, trace, Locator, serta halaman Pengaturan Plan & Kredit, AI Pipeline, Stasiun, dan Akun (hanya lihat) | Tidak dapat mengubah data; menu Workbench tidak tampil |

## 1.4 Alur Kerja End-to-End

1. org_admin masuk; organisasi baru otomatis mendapat plan Gratis dan pipeline Standard.
2. Saat pertama masuk, jendela **Selamat datang di Seisra** memandu org_admin: klik **Aktifkan stasiun**, pilih stasiun (maksimal sesuai kuota plan), lalu **Buka dashboard**. Stasiun juga dapat diatur kapan saja di Pengaturan → Stasiun.
3. Waveform stasiun aktif diproses pipeline live; hasil (pick, arrival, event) tampil di Beranda, Gempa, dan Trace beserta tier yang dipakai.
4. org_admin mengundang operator dan viewer di Pengaturan → Anggota.
5. operator menganalisis data sendiri di Workbench dan membandingkan dua konfigurasi pipeline.
6. Saat kredit menipis, org_admin melakukan top-up atau upgrade plan; superadmin menandai invoice lunas.

# 2. Login dan Navigasi

## 2.1 Login

![Gambar 1. Halaman login](img/login-light.png)

1. Buka **https://seisra.multihazard.site/** di peramban.
2. Isi **Username** dan **Password**, lalu klik **Masuk**.
3. Jika Seisra dipasang dengan SSO (Keycloak), halaman login hanya menampilkan tombol **Masuk dengan SSO**; klik tombol itu dan masuk di halaman Keycloak.
4. Pesan kesalahan yang mungkin muncul: username/password salah, akun dinonaktifkan, atau email belum diverifikasi. Setelah 3 kali gagal, pesan menampilkan sisa percobaan; setelah 5 kali gagal akun dikunci sementara selama 15 menit.
5. Jika Anda masuk dengan password sementara (akun superadmin awal atau setelah reset oleh admin), sistem langsung membuka halaman **Akun** dan halaman lain baru dapat dibuka setelah password diganti.

Organisasi baru dapat mendaftar sendiri lewat tautan **Daftar** di halaman login. Tautan ini hanya tampil bila administrator mengaktifkan pendaftaran mandiri. Setelah mendaftar, buka link verifikasi yang dikirim ke email sebelum login.

![Gambar 2. Halaman daftar organisasi baru](img/signup-light.png)

## 2.2 Dashboard Administrator

![Gambar 3. Beranda](img/home-light.png)

Beranda menampilkan ringkasan gempa 24 jam, gempa terbesar 7 hari, jumlah stasiun aktif, kartu **Plan & Kredit** (plan, sisa kredit, perkiraan habis, tier pipeline aktif), gempa terbaru beserta peta dan chip tier, serta daftar gempa terkini. Tombol tema di kanan atas mengganti tampilan terang/gelap.

![Gambar 4. Beranda dalam tema gelap](img/home-dark.png)

![Gambar 5. Beranda di layar ponsel](img/home-phone.png)

## 2.3 Menu Utama

| Menu | Fungsi |
|---|---|
| Beranda | Ringkasan aktivitas gempa, kredit, dan gempa terbaru (di desktop dibuka lewat logo Seisra; di ponsel lewat menu bawah) |
| Gempa | Katalog gempa dengan detail, chip tier, dan elips galat bila dihitung |
| Stasiun | Peta dan status stasiun |
| Trace | Waveform live per stasiun beserta garis P dan S |
| Locator | Origin Locator: lokasi, magnitudo, dan picking per event |
| Workbench | Analisis data sendiri (tidak tampil untuk viewer) |
| Pengaturan → Plan & Kredit | Saldo, plan, top-up, riwayat pemakaian |
| Pengaturan → AI Pipeline | Mode Default/Custom, preset, fase, dan tier |
| Pengaturan → Stasiun | Katalog, stasiun organisasi, impor, tambah manual |
| Pengaturan → Anggota | Undang, ubah role, nonaktifkan, reset password (admin) |
| Pengaturan → Organisasi | Nama organisasi dan prioritas stasiun fallback (admin) |
| Pengaturan → Invoice | Daftar dan cetak invoice; superadmin menandai lunas (admin) |
| Pengaturan → Log Audit | Riwayat login dan perubahan penting (admin) |
| Pengaturan → Akun | Profil dan ganti password |
| Katalog platform | Organisasi, plan, bobot tier, model card (superadmin) |

Pill kredit di navbar (layar desktop dan tablet) menampilkan plan dan sisa kredit; warnanya kuning pada pemakaian ≥ 80% dan merah saat habis. Klik pill untuk membuka Plan & Kredit.

# 3. Beranda dan Pemantauan

## 3.1 Gempa

![Gambar 6. Katalog gempa](img/events-light.png)

1. Buka menu **Gempa**.
2. Pilih gempa di daftar untuk membuka detail: waktu asal, koordinat, kedalaman, magnitudo, dan chip tier tiap fase.
3. Baris ketidakpastian (galat horizontal, elips) hanya tampil bila tier yang dipakai benar-benar menghitungnya.

## 3.2 Stasiun

![Gambar 7. Peta stasiun](img/stations-light.png)

Peta dan panel stasiun menampilkan stasiun organisasi beserta status koneksinya: **Online**, **Terlambat**, atau **Mati**, serta penanda **Ada pick** bila stasiun baru menghasilkan pick.

## 3.3 Trace

![Gambar 8. Trace waveform live](img/trace-light.png)

Trace menampilkan waveform live stasiun. Header menampilkan chip tier pipeline organisasi. Garis P dan S tampil di waveform; garis S hanya muncul bila Phase Arrival menghitung fase S.

## 3.4 Origin Locator

![Gambar 9. Origin Locator](img/origin-locator-light.png)

1. Buka menu **Locator** dan pilih event.
2. Tab **Lokasi** dan **Magnitudo** menampilkan hasil LocMag; tab **Koreksi fase** menampilkan pick per stasiun.
3. operator dan admin dapat mengoreksi pick, klik **Simpan koreksi**, lalu konfirmasi penyimpanan ke event. Viewer hanya dapat melihat. Bila Phase Arrival dimatikan, halaman memberi catatan bahwa waktu P diambil dari P-Pick dan fase S tidak dihitung.

## 3.5 Kredit Habis (Fallback)

![Gambar 10. Banner kredit habis](img/home-degraded-light.png)

Saat kredit habis, banner peringatan tampil di semua halaman. Pipeline live tetap berjalan di tier Low untuk maksimal 5 stasiun dan hasilnya diberi badge **Fallback Low**. Workbench menolak run baru. Profil semula kembali otomatis setelah top-up lunas atau periode baru dimulai.

# 4. Workbench

## 4.1 Menjalankan Analisis

![Gambar 11. Workbench](img/workbench-light.png)

1. Buka menu **Workbench** (peran operator atau admin).
2. Pilih sumber data:
- **Upload**: file miniSEED, SAC, atau zip (maksimal 200 MB, durasi 30 detik sampai 24 jam). Zip boleh berisi stations.csv berisi koordinat stasiun, serta picks.csv/clusters.csv untuk analisis lanjutan.
- **FDSN**: pilih stasiun, server FDSN, dan rentang waktu.
- **Snapshot**: data stasiun live organisasi selama **Menit terakhir** (1–60 menit).
3. Periksa ringkasan file: stasiun, kanal, durasi, dan jam-stasiun.
4. Pilih **Konfigurasi A** (preset atau Custom). Centang **Bandingkan dengan konfigurasi B** untuk menjalankan konfigurasi kedua pada data yang sama.
5. Periksa estimasi kredit dan sisa saldo, isi label, lalu klik **Jalankan analisis**.
6. Status run berubah dari antre, berjalan, sampai selesai. Buka run dari riwayat.

Data contoh resmi tersedia di folder samples/ (misalnya palu-2018-mseed.zip, gempa Palu 2018 dari 5 stasiun).

![Gambar 12. Workbench di layar ponsel](img/workbench-phone.png)

## 4.2 Membaca Hasil Run

![Gambar 13. Perbandingan hasil dua run](img/workbench-run-light.png)

| Bagian | Isi |
|---|---|
| Kartu run | Tier per fase, jam-stasiun, kredit terpakai, mesin (algoritma atau model) per fase |
| Tabel metrik A dan B | Jumlah pick, confidence rata-rata, latensi tiap fase, arrival P/S, cluster, event, magnitudo, galat |
| Catatan | Field yang tidak dihitung beserta alasannya, dan alasan bila suatu fase tidak menghasilkan data |
| Waveform | Pilih stasiun; garis P dan S, run B dengan garis putus-putus |
| Tabel event, pick, dan arrival | Hasil per stasiun; tabel event menampilkan kolom tier |

Hasil Workbench tidak pernah masuk ke katalog live. Badge **Preview** berarti model khusus tier itu belum lulus benchmark dan kreditnya dihitung seperti tier di bawahnya.

# 5. Konfigurasi

## 5.1 Plan dan Kredit

![Gambar 14. Plan dan Kredit](img/config-plan-light.png)

1. Buka **Pengaturan → Plan & Kredit**.
2. Lihat saldo, persentase terpakai, laju pemakaian, dan perkiraan tanggal habis.
3. Untuk menambah kredit, klik **Top-up kredit**, pilih jumlah, klik **Lihat harga**, lalu **Buat invoice**. Untuk ganti plan, klik **Upgrade** atau **Pindah** pada kartu plan. Hanya org_admin yang dapat membuat invoice.
4. Invoice berstatus Menunggu sampai superadmin menandainya lunas; kredit bertambah setelah lunas.

1 kredit = 1 jam-stasiun dengan 1 fase di tier Low. Bobot per fase: Low 1, Medium 2, High 4, Extra High 7.

## 5.2 AI Pipeline

![Gambar 15. AI Pipeline](img/config-pipeline-light.png)

1. Buka **Pengaturan → AI Pipeline** (hanya org_admin dan superadmin yang dapat mengubah).
2. Mode **Default**: klik **Gunakan** pada preset **Hemat**, **Standard**, atau **Presisi**. Bobot kredit per jam-stasiun tampil di kartu.
3. Mode **Custom**: nyalakan/matikan fase dan pilih tier tiap fase. Tier di atas batas plan terkunci.
4. Sistem memvalidasi dan menghitung ulang estimasi kredit setiap perubahan. Contoh aturan: P-Pick wajib di live; LocMag membutuhkan Association; Phase Arrival mati berarti LocMag memakai waktu P saja.
5. Pada mode Custom, klik **Validasi & terapkan**. Perubahan berlaku segera dan tercatat dalam riwayat.

![Gambar 16. AI Pipeline untuk viewer (hanya lihat)](img/config-pipeline-viewer-light.png)

## 5.3 Stasiun

![Gambar 17. Pengaturan stasiun](img/config-station-light.png)

1. Buka **Pengaturan → Stasiun**. Indikator kuota menunjukkan jumlah stasiun aktif terhadap batas plan.
2. Tab **Katalog**: pilih stasiun dari peta atau tabel, lalu aktifkan.
3. Tab **Stasiun org**: lihat status dan nyalakan/matikan stasiun.
4. Tab **Import**: unggah CSV atau StationXML, periksa pratinjau (valid, duplikat, error), lalu klik **Simpan {n} stasiun**.
5. Klik **+ Tambah stasiun**, isi formulir (tabel di bawah), klik **Tes koneksi** untuk memeriksa SeedLink/FDSN, lalu **Simpan**.

| Isian | Keterangan |
|---|---|
| Nama | Nama stasiun |
| Kode | Kode stasiun, misalnya TOLI2 |
| Jaringan | Kode jaringan, misalnya GE |
| Lokasi (opsional) | Kode lokasi kanal, boleh kosong |
| Kanal (pisahkan dengan koma) | Misalnya BHZ, BHN, BHE |
| Lintang, Bujur | Koordinat stasiun dalam derajat desimal |
| Elevasi (m) | Ketinggian stasiun |
| Server SeedLink | Alamat server SeedLink untuk data live |
| Server FDSN | Alamat layanan FDSN untuk data arsip |

## 5.4 Anggota

![Gambar 18. Anggota organisasi](img/config-user-light.png)

1. Buka **Pengaturan → Anggota** (org_admin).
2. Klik **+ Undang**, isi email atau username dan role, klik **Buat undangan**, lalu **Salin** link undangan (berlaku 72 jam). Penerima membuka link dan membuat password.
3. Ubah role, nonaktifkan anggota, atau reset password. Password sementara tampil sekali dan wajib diganti saat login.
4. Pada mode SSO (Keycloak), undangan dan reset password dikirim lewat email Keycloak.

## 5.5 Organisasi

![Gambar 19. Pengaturan organisasi](img/config-organization-light.png)

Ubah nama organisasi, batas kredit per run Workbench, dan urutan stasiun prioritas untuk mode fallback (maksimal 5).

## 5.6 Invoice

![Gambar 20. Daftar invoice](img/config-billing-light.png)

Daftar invoice top-up dan ganti plan beserta statusnya. Klik **Cetak** untuk membuka invoice siap cetak yang memuat label kerahasiaan serta waktu dan nama pencetak. superadmin klik **Tandai lunas** setelah pembayaran diterima, atau **Batalkan** untuk membatalkan invoice. Invoice tidak dapat ditandai oleh akun yang membuatnya.

![Gambar 21. Invoice siap cetak](img/invoice-print-light.png)

## 5.7 Akun

![Gambar 22. Pengaturan akun](img/config-account-light.png)

Lihat profil dan ganti password. Password baru minimal 8 karakter, berisi huruf dan angka, tidak memuat username, dan tidak sama dengan 3 password terakhir. Pada mode SSO, klik **Kelola akun** untuk membuka halaman akun Keycloak.

## 5.8 Log Audit

Buka **Pengaturan → Log Audit** (org_admin dan superadmin). Tabel menampilkan waktu, pengguna, aksi, objek, alamat IP, dan hasil untuk login, perubahan password, anggota, stasiun, pipeline, invoice, dan run. org_admin melihat log organisasinya; superadmin melihat semua organisasi. Pilih jenis aksi untuk menyaring, dan klik **Muat lagi** untuk data yang lebih lama. Log tidak dapat diubah atau dihapus.

![Gambar 23. Log audit](img/config-audit-light.png)

# 6. Platform (superadmin)

![Gambar 24. Katalog platform](img/admin-catalog-light.png)

1. Buka **Katalog platform**.
2. Tab **Organisasi**: daftar organisasi, plan, dan status.
3. Tab **Plan**: harga, kredit, kuota stasiun, dan tier maksimum setiap plan.
4. Tab **Bobot tier**: bobot kredit dan status tier (Tersedia, Preview, Segera).
5. Tab **Model card** dan **Alert**: metrik model per tier dan peringatan sistem.

# 7. Pemecahan Masalah

| Gejala | Penyebab dan tindakan |
|---|---|
| Tidak dapat login | Periksa username/password; akun mungkin dinonaktifkan admin, email belum diverifikasi, atau dikunci 15 menit setelah 5 kali gagal |
| Keluar sendiri dari sistem | Sesi berakhir otomatis setelah 30 menit tanpa aktivitas; login kembali |
| Menu Workbench tidak ada | Peran viewer tidak memiliki akses Workbench |
| Tombol ubah pipeline tidak aktif | Hanya org_admin dan superadmin yang dapat mengubah pipeline live |
| Tier tertentu terkunci | Tier di atas batas plan; upgrade plan |
| Banner kredit habis | Lakukan top-up; live tetap berjalan di tier Low sampai invoice lunas |
| Run Workbench ditolak | Saldo kredit tidak cukup atau kredit habis |
| Beranda/Gempa kosong | Belum ada gempa terdeteksi dari stasiun aktif, atau belum ada stasiun yang diaktifkan |
| Unggahan ditolak | Format bukan miniSEED/SAC/zip, file rusak, ukuran > 200 MB, atau nama file di dalam zip tidak aman |
