---
template: Template BRD.docx
file: BRD-Seisra-v1.0.docx
judul: Business Requirement Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 06 Desember 2026
---
# Ringkasan Sistem

Seisra adalah platform pemantauan gempa bumi berbasis web. Seisra menerima waveform dari stasiun seismik secara langsung (SeedLink) dan memprosesnya dengan empat fase AI: **P-Pick** (deteksi gelombang P), **Phase Arrival** (waktu tiba P dan S), **Association** (pengelompokan pick lintas stasiun) dan **LocMag** (episenter, kedalaman, dan magnitudo). Hasilnya tampil di dashboard: peta, katalog event, trace waveform, dan Origin Locator.

Rilis ini menjadikan Seisra **modular dan multi-organisasi**. Setiap organisasi memilih fase yang aktif dan tingkat kualitas (tier) tiap fase, memakai kredit berbobot sesuai pilihan itu, dan datanya terisolasi dari organisasi lain. Pengguna juga dapat mengolah data sendiri di **Workbench** (unggah file, rentang waktu FDSN, atau snapshot live) tanpa mencampurnya dengan katalog live.

# A. Pendahuluan

## 1. Dasar Penyusunan Business Requirement

Dokumen ini disusun dari:

- Product Requirement Document (PRD) Seisra yang disetujui pemilik produk pada 4 Desember 2026, beserta keputusan produk D1 sampai D12.
- Rencana Rilis F7 (5 Desember 2026): rilis tanpa simulasi, siap integrasi Keycloak, data contoh resmi, dan dokumen rilis.
- Temuan audit kondisi sistem sebelumnya (pipeline satu jalur, tiga dari empat fase AI berupa stub atau rusak, belum ada organisasi dan isolasi data).

## 2. Latar Belakang

Sebelum rilis ini Seisra menjalankan satu pipeline yang sama untuk semua pengguna. Masalah yang dihadapi:

1. **Satu pipeline untuk semua.** Pengguna yang hanya butuh deteksi pick tetap menjalankan seluruh alur, sedangkan pengguna yang butuh presisi tinggi tidak punya pilihan.
2. **Belum ada model bisnis.** Tidak ada paket, kuota, ataupun cara memulai secara gratis.
3. **Belum multi-pengguna.** Hanya ada role `user` dan `superadmin`; belum ada organisasi, undangan, maupun isolasi data.
4. **Tidak ada cara mengolah data sendiri.** Pengguna tidak dapat mengunggah rekaman atau memproses ulang rentang waktu tertentu.
5. **Pipeline belum stabil.** Phase Arrival masih stub, Association tidak mengelompokkan, dan LocMag tidak menghasilkan event karena salah membaca data cluster.

## 3. Definisi Kebutuhan Bisnis

| No | Definisi Kebutuhan Bisnis |
|---|---|
| 1 | Organisasi baru dapat langsung memakai Seisra tanpa membayar dan tanpa konfigurasi: plan Gratis dan pipeline Standard aktif otomatis. |
| 2 | Organisasi dapat memilih fase AI yang aktif dan tier tiap fase (low, medium, high, extra_high) sesuai kebutuhan dan anggaran. |
| 3 | Pemakaian dihitung dengan kredit berbobot: jam-stasiun × jumlah bobot tier fase yang aktif, untuk live dan Workbench. |
| 4 | Tier yang lebih tinggi memberi hasil yang berbeda secara terukur dan lebih lengkap; tidak ada tier yang hanya berupa label. |
| 5 | Sistem menjalankan persis konfigurasi yang dipilih dan setiap hasil membuktikannya melalui `execution_meta`. |
| 6 | Field yang tidak dapat dihitung tidak diisi angka karangan; alasannya dicatat (`execution_meta.unavailable`). |
| 7 | Pemantauan live tidak berhenti saat kredit habis: sistem turun ke tier low dengan tanda `degraded`. |
| 8 | Beberapa organisasi memakai satu instalasi dengan data yang terisolasi (REST, WebSocket, Workbench). |
| 9 | Empat peran pengguna: `superadmin`, `org_admin`, `operator`, `viewer`, dengan hak akses berbeda. |
| 10 | `org_admin` mengundang anggota, menentukan role, menonaktifkan anggota, dan mengatur stasiun organisasi. |
| 11 | Stasiun dapat diaktifkan dari katalog bersama, ditambah manual dengan uji koneksi, atau diimpor dari CSV/StationXML. |
| 12 | Pengguna dapat mengolah data sendiri di Workbench (unggah miniSEED/SAC/zip, FDSN, snapshot live) dan membandingkan dua konfigurasi. |
| 13 | Ganti plan dan top-up dibuat sebagai invoice oleh `org_admin`; tahap ini pelunasan ditandai manual oleh superadmin yang bukan pembuat invoice. |
| 14 | Autentikasi siap diintegrasikan dengan Keycloak (OIDC) milik divisi lain tanpa mengubah aplikasi. |
| 15 | Paket data contoh resmi tersedia untuk uji, dokumen pengujian, dan user manual. |
| 16 | Antarmuka berbahasa Indonesia, konsisten tema terang/gelap, dan responsif hingga lebar ponsel. |
| 17 | Perubahan konfigurasi pipeline berlaku tanpa restart layanan. |

## 4. Pemangku Kepentingan

| No | Pemangku Kepentingan | Kepentingan |
|---|---|---|
| 1 | Pemilik produk Seisra | Model bisnis, prioritas fitur, persetujuan rilis |
| 2 | Pengelola platform (`superadmin`) | Mengelola organisasi, plan, bobot tier, status model, pelunasan invoice |
| 3 | Admin institusi (`org_admin`), misalnya stasiun geofisika atau kampus | Mengatur plan, pipeline live, stasiun, dan anggota organisasi |
| 4 | Analis seismik (`operator`) | Memantau, mengoreksi pick, menjalankan analisis Workbench |
| 5 | Pimpinan, mahasiswa, publik internal (`viewer`) | Melihat peta, event, dan trace tanpa mengubah data |
| 6 | Tim divisi pengelola Keycloak | Menyediakan identitas, role, dan keanggotaan organisasi (SSO) |
| 7 | Tim riset model AI | Melatih dan mendaftarkan model per tier (F6) |

## 5. Identifikasi Tujuan Bisnis dan Kriteria Keberhasilan

| No | Tujuan Bisnis | Kriteria Keberhasilan |
|---|---|---|
| 1 | Pengguna langsung memakai Seisra tanpa membayar dan tanpa mengatur apa pun (G1) | Organisasi baru melihat data live di dashboard ≤ 5 menit setelah login pertama, dengan plan Gratis + pipeline Standard |
| 2 | Pengguna memilih fase dan kualitas sesuai kebutuhan (G2) | Setiap kombinasi fase/tier yang valid dapat diterapkan, dan suite uji end-to-end (`tests/server/e2e_check.py`) lulus untuk pemeriksaan perbedaan hasil per tier: jumlah pick, field per tier, dan `execution_meta` sesuai pilihan |
| 3 | Harga sepadan dengan kualitas (G3) | Tier lebih tinggi memakan kredit lebih banyak; tier Preview hanya naik ke Tersedia setelah model card yang lulus benchmark didaftarkan. Tier algoritma bawaan berstatus Tersedia sejak awal sesuai `shared/tier-profiles.json` |
| 4 | Sistem menjalankan persis pilihan pengguna (G4) | 0 selisih antara profil aktif dan `execution_meta` hasil |
| 5 | Pemantauan tidak putus karena kuota (G5) | Saat kredit habis, live tetap menghasilkan event di tier low bertanda `degraded`; top-up mengembalikan profil semula |
| 6 | Data organisasi terisolasi (G6) | Uji isolasi REST dan WebSocket lulus; organisasi lain tidak dapat membuka hasil |

## 6. Aturan Bisnis

| No | Aturan |
|---|---|
| BR1 | Organisasi baru otomatis mendapat plan Gratis + pipeline Default (Standard). |
| BR2 | Hanya `org_admin` dan `superadmin` yang boleh mengubah plan dan pipeline live. |
| BR3 | `operator` bebas memilih tier di Workbench selama ≤ `max_tier` plan dan saldo cukup. |
| BR4 | Perubahan pipeline berlaku segera dan tercatat dalam riwayat. |
| BR5 | Jumlah stasiun aktif tidak boleh melebihi kuota plan. |
| BR6 | Kredit 80%: peringatan. Kredit 100%: live pindah ke fallback tier low (maks. 5 stasiun, tanpa memakan kredit) dan Workbench ditolak. Profil semula kembali saat periode baru atau setelah top-up. |
| BR7 | Ganti plan atau top-up yang dibeli organisasi berlaku setelah invoice lunas; pembuat invoice tidak boleh menandai invoice-nya sendiri. Upgrade memulai periode 30 hari baru dengan kredit penuh, dipotong nilai sisa plan berbayar sebelumnya. Plan yang dibeli berlaku satu periode; tanpa perpanjangan lunas organisasi kembali ke Gratis. Plan kontrak (Institusi) ditetapkan langsung oleh superadmin. |
| BR8 | Satu organisasi Gratis per email terverifikasi. |
| BR9 | Status tier Preview naik ke Tersedia hanya setelah model card yang lulus benchmark (lebih baik dari tier di bawahnya) didaftarkan; sistem menolak promosi tanpa model card. Tier algoritma bawaan yang ditetapkan Tersedia di `shared/tier-profiles.json` tidak memerlukan model card. |

## 7. Model Bisnis

**1 kredit = memproses 1 jam-stasiun dengan 1 fase di tier low.** Bobot per fase per jam-stasiun: low 1, medium 2, high 4, extra_high 7. Tier Preview memakai bobot tier Tersedia di bawahnya. Fase yang dimatikan tidak memakan kredit.

| Plan | Harga / bulan | Kredit / bulan | Stasiun | Tier tertinggi |
|---|---|---|---|---|
| Gratis (default) | Rp 0 | 30.000 | 5 | medium |
| Basic | Rp 599.000 | 120.000 | 15 | high |
| Pro | Rp 1.499.000 | 500.000 | 40 | extra_high |
| Institusi | Negosiasi | Kontrak | Kontrak | extra_high |
| Top-up | Rp 75.000 / 10.000 kredit | - | - | - |

Angka plan bersifat ilustrasi dan diatur superadmin. Kredit plan tidak diakumulasi ke bulan berikutnya; kredit top-up berlaku 12 bulan.

| Preset | P-Pick | Phase Arrival | Association | LocMag | Bobot / jam-stasiun |
|---|---|---|---|---|---|
| Hemat | low | low | low | low | 4 |
| Standard (default) | medium | medium | medium | medium | 8 |
| Presisi | high | high | high | high | 16 |
| Custom | bebas / off | bebas / off | bebas / off | bebas / off | Jumlah bobot fase aktif |

## 8. Proses Bisnis Saat ini (As-Is)

| Proses Bisnis | Kondisi Saat Ini |
|---|---|
| Ingest dan pemrosesan | Waveform semua stasiun diproses oleh satu pipeline yang sama; tidak ada pilihan fase atau kualitas. Phase Arrival berupa stub dan LocMag tidak menghasilkan event. |
| Pengguna dan akses | Hanya role `user` dan `superadmin`; tanpa organisasi, undangan, maupun isolasi data. Beberapa endpoint dan WebSocket dapat diakses tanpa token. |
| Analisis data sendiri | Tidak tersedia; analis harus memproses rekaman di luar Seisra. |
| Biaya dan kuota | Tidak ada paket, kuota, ataupun pencatatan pemakaian. |

## 9. Batasan (Contraints) dan Dependensi

### a. Batasan (Constraints)

- Tahap ini tanpa pembayaran online; invoice ditandai lunas manual oleh superadmin (D2).
- Model AI khusus per tier belum seluruhnya tersedia. Tier tanpa model tervalidasi berjalan dengan algoritma nyata dan badge **Preview**, ditagih seperti tier di bawahnya (D3, D8).
- Tidak ada nilai simulasi ataupun hasil skenario; field yang tidak dihitung dihilangkan dan alasannya dicatat (D10).
- Satu server kampus (`riset-01`) bersama; seluruh layanan berjalan dengan Docker Compose.
- MongoDB tetap versi 4.4; Kafka dan Redis berjalan satu node.
- Antarmuka hanya berbahasa Indonesia.

### b. Dependensi

| No | Dependency | Catatan |
|---|---|---|
| 1 | Jaringan stasiun seismik publik (SeedLink: GEOFON, EarthScope/IRIS, AusPass, dan lainnya) | Sumber waveform live; ketersediaan di luar kendali Seisra |
| 2 | Layanan FDSN (GEOFON, EarthScope, USGS) | Sumber data Workbench rentang waktu dan katalog gempa |
| 3 | Keycloak milik divisi lain | Sumber identitas dan SSO saat `AUTH_PROVIDER=oidc`; kontrak di `docs/keycloak-integration.md` |
| 4 | Server SMTP | Email undangan dan verifikasi email; tanpa SMTP, link undangan disalin manual |
| 5 | Tim riset model AI | Model per tier didaftarkan lewat registry agar status naik dari Preview ke Tersedia (F6) |

# B. Solusi yang Diharapkan

## 1. Visi Solusi

Aplikasi yang dibuat diharapkan dapat:

- Menjadi platform pemantauan gempa yang langsung bisa dipakai organisasi mana pun secara gratis, lalu ditingkatkan sesuai kebutuhan.
- Memberi kebebasan memilih fase dan kualitas AI dengan biaya yang transparan dan sepadan.
- Menjamin hasil yang jujur: setiap angka benar-benar dihitung, dan setiap hasil menunjukkan konfigurasi yang menghasilkannya.
- Menjaga pemantauan live tetap berjalan dalam kondisi apa pun.
- Mudah diintegrasikan dengan infrastruktur identitas institusi (Keycloak).

## 2. High Level Features

| No | High Level Features | Penjelasan |
|---|---|---|
| 1 | Organisasi dan Anggota | Multi-organisasi dengan empat role, undangan anggota, isolasi data per organisasi |
| 2 | Plan dan Kredit | Plan Gratis/Basic/Pro/Institusi, saldo kredit, estimasi, riwayat pemakaian, invoice manual, top-up |
| 3 | AI Pipeline Modular | Mode Default/Custom, preset Hemat/Standard/Presisi, toggle fase, pilihan tier, validasi dan estimasi sebelum diterapkan |
| 4 | Pemantauan Live | Peta, katalog event, trace waveform, Origin Locator, status stasiun, dengan badge tier di setiap hasil |
| 5 | Manajemen Stasiun | Katalog bersama, tambah manual dengan uji koneksi SeedLink/FDSN, impor CSV/StationXML |
| 6 | Workbench | Olah data sendiri (unggah, FDSN, snapshot live), mode bandingkan, hasil per fase, tidak tercampur ke live |
| 7 | Fallback Kredit | Live turun otomatis ke tier low bertanda `degraded` saat kredit habis, kembali setelah top-up |
| 8 | Autentikasi Siap Keycloak | Mode `local` atau `oidc`; role dan organisasi dari token Keycloak; pengelolaan akun lewat Keycloak |
| 9 | Data Contoh Resmi | Paket `samples/` (Palu 2018, gempa regional, file uji validasi) untuk uji dan pelatihan pengguna |
| 10 | Keamanan Akun dan Jejak Audit | Aturan dan riwayat password, penguncian login berulang, logout otomatis saat idle, log audit berantai hash untuk `org_admin` dan superadmin, invoice cetak berlabel kerahasiaan |

## 3. Ruang Lingkup

Ruang lingkup dari pengembangan aplikasi antara lain:

- Dashboard web (Vue 3) dan API backend (FastAPI) dengan autentikasi, RBAC, dan isolasi organisasi.
- Empat fase AI dengan empat tier yang perilakunya berbeda nyata, dikendalikan dari satu sumber parameter (`shared/tier-profiles.json`).
- Ingest SeedLink dari stasiun aktif semua organisasi dan arsip miniSEED.
- Plan, kredit berbobot, invoice manual, dan fallback kredit habis.
- Workbench untuk data unggahan, FDSN, dan snapshot live.
- Integrasi Keycloak (OIDC) beserta panduan untuk tim pengelola.

### a. Batasan Sistem (Boundaries)

- Seisra menerima waveform dari server SeedLink/FDSN eksternal dan tidak mengelola perangkat stasiun.
- Identitas pengguna dalam mode `oidc` dikelola Keycloak; Seisra hanya menyimpan cermin user dan data organisasi.
- Model AI dilatih di luar aplikasi lalu didaftarkan ke registry; aplikasi tidak melatih model.
- Pembayaran diproses di luar sistem; Seisra hanya mencatat invoice dan statusnya.

### b. Ruang Lingkup Solusi

| Scope in | Scope out |
|---|---|
| Multi-organisasi, empat role, undangan, isolasi data | Aplikasi mobile native |
| Plan, kredit berbobot, invoice manual, top-up, fallback | Payment gateway online, proration otomatis, pajak/faktur resmi |
| Pipeline live per organisasi (Default/Custom) | Pipeline live per pengguna |
| Workbench (unggah, FDSN, snapshot, bandingkan) | Pelatihan model AI di dalam aplikasi |
| Registry model per tier dan badge Preview | Multi-bahasa UI |
| Integrasi Keycloak (OIDC) | Notifikasi WhatsApp/SMS (email hanya bila SMTP diatur) |
| Paket data contoh resmi dan dokumen rilis | Migrasi MongoDB ke versi baru |
