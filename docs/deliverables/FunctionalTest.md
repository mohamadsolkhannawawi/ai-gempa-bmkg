---
template: Template Dokumen Pengujian Fungsional.docx
file: Functional-Test-Seisra-v1.0.docx
judul: Functional Testing Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 11 Desember 2026
---
# 1. Pendahuluan

## 1.1 Tujuan

Dokumen ini mendokumentasikan rencana, pelaksanaan, dan hasil pengujian fungsional Seisra versi 1.0 sebagai bukti kesesuaian implementasi dengan Functional Specification Document (FSD), Business Requirement Document (BRD), dan User Manual Seisra versi 1.0. Setiap test case memuat skenario, hasil yang diharapkan, hasil aktual, dan status.

## 1.2 Ruang Lingkup

- Seluruh fitur pada FSD: autentikasi, organisasi dan anggota, plan dan kredit, invoice, AI Pipeline, pemantauan live, manajemen stasiun, Workbench, transparansi hasil, fallback kredit, katalog platform, dan log audit.
- User Access Matrix (UAM) dan aturan Konfigurasi Sistem (FSD bab Kebutuhan Konfigurasi Sistem, bagian Security).
- Butir Security Requirement Checklist dicatat pada bab tersendiri dan tidak dihitung dalam persentase kelulusan FSD.
- Di luar cakupan: akurasi deteksi dan lokasi gempa tingkat produksi serta penelusuran lokasi seluruh stasiun (pengembangan lanjutan), pembayaran online, dan performa (Dokumen Pengujian Performa).

## 1.3 Dokumen Acuan

| No | Dokumen | Versi / Tanggal |
|---|---|---|
| 1 | Business Requirement Document (BRD) Seisra | Versi 1.0 / 11 Desember 2026 |
| 2 | Functional Specification Document (FSD) Seisra | Versi 1.0 / 11 Desember 2026 |
| 3 | Security Requirement Checklist Seisra | Versi 1.0 / 11 Desember 2026 |
| 4 | User Manual Seisra | Versi 1.0 / 11 Desember 2026 |
| 5 | Paket data uji `samples/` (palu-2018-mseed.zip, invalid.zip, traversal.zip, stations-import.csv, stations.xml) | Repositori Seisra, 11 Desember 2026 |

# 2. Strategi dan Lingkungan Pengujian

## 2.1 Pendekatan

Pengujian dilakukan dengan metode black-box berbasis skenario. Setiap kebutuhan pada FSD diturunkan menjadi satu atau lebih test case positif dan negatif. Test case dijalankan otomatis sehingga dapat diulang dengan hasil yang konsisten, dalam empat lapis:

- **Uji otomatis unit dan integrasi (pytest):** API, public-api, runner Workbench, dan worker AI. Nama tes yang lulus dicantumkan pada kolom Hasil Aktual.
- **Uji end-to-end di server (`tests/server/e2e_check.py`):** stack lengkap di server riset-01 dengan data contoh `samples/palu-2018-mseed.zip`, lima konfigurasi pipeline, FDSN GEOFON, snapshot live, kredit dan fallback, isolasi organisasi, dan RBAC.
- **Pemeriksaan HTTP melalui nginx (`tests/server/http_checks.sh`):** header keamanan, rate limit, penguncian login, perlindungan arsip waveform, dan batas unggah.
- **Uji antarmuka (`tests/ui/ui_check.py`, Playwright/Chromium):** pengalihan wajib ganti password, logout otomatis, dan pembatasan menu per peran, dengan tangkapan layar sebagai bukti.

Seluruh uji server dijalankan dengan satu perintah `sh tests/server/run_release_tests.sh`. Hasilnya disimpan di `tests/results/<waktu UTC>/` (ringkasan, keluaran setiap langkah, laporan JUnit, dan log worker) lalu di-commit ke repositori sebagai bukti.

## 2.2 Lingkungan Pengujian

| Komponen | Keterangan |
|---|---|
| Sistem yang diuji | Seisra versi 1.0, branch `main` (commit pada `tests/results/*/info.txt`) |
| Lingkungan | Server riset-01 (Ubuntu, Docker Compose, project `seisra`): web (nginx), api (8 proses), ws-waveform, ws-general, kafka, redis, mongodb 4.4, seedlink, archiver, p-pick (4 replika) dan p-pick-consumer (4), phase-arrival, association, locmag, runner, jobs. Uji antarmuka: mode pratinjau `vite --mode preview` dengan data contoh |
| Peramban | Chromium (Playwright), 1440×900 dan 390×844 |
| Alat uji | pytest, Playwright (Python), `tests/server/e2e_check.py`, `tests/server/http_checks.sh` (curl), `tests/server/run_release_tests.sh` |
| Waktu pelaksanaan | 11 Desember 2026: pemeriksaan HTTP (run 20261211-080518), unit dan integrasi (run 20261211-093355), e2e (run 20261211-102120), uji antarmuka (20261211-ui-preview) |
| Data uji | `samples/palu-2018-mseed.zip` (Mw 7,5 Palu 2018; GE.BKB, LUWI, SANI, TNTI, TOLI2), `invalid.zip`, `traversal.zip`, `stations-import.csv`, `stations.xml`; waveform FDSN GEOFON; stasiun live SeedLink |

## 2.3 Akun dan Peran Uji

| Akun | Peran | Cakupan Org | Digunakan untuk |
|---|---|---|---|
| admin (akun superadmin awal) | superadmin | Semua organisasi | Pembuatan organisasi uji, katalog platform, pelunasan invoice |
| e2eorgadmin (dibuat otomatis oleh e2e) | org_admin | Organisasi uji A | Unggah, run, pipeline, stasiun, kredit |
| e2eviewer (dibuat otomatis oleh e2e) | viewer | Organisasi uji B | RBAC dan isolasi antar-organisasi |
| preview-admin (mode pratinjau) | org_admin, operator, viewer, superadmin | Organisasi pratinjau | Uji antarmuka dan pembatasan menu per peran |

## 2.4 Kriteria Status

| Status | Kriteria |
|---|---|
| Lulus | Hasil aktual sesuai hasil yang diharapkan, dengan bukti tes otomatis yang lulus, keluaran e2e atau pemeriksaan HTTP yang tercatat, atau tangkapan layar. |
| Gagal | Hasil aktual tidak sesuai, termasuk fitur pada FSD yang belum diimplementasikan. |
| Tidak dapat diuji | Dependensi tidak tersedia pada lingkungan uji. Alasannya dicantumkan pada kolom Hasil Aktual. |

# 3. Ringkasan Hasil Pengujian

Sebanyak 63 test case disusun untuk Seisra versi 1.0 (commit `efbd145`). Hasil: 53 lulus (84,1%), 0 gagal, dan 10 tidak dapat diuji.

| Kelompok Fitur | Jumlah TC | Lulus | Gagal | Tidak dapat diuji |
|---|---|---|---|---|
| AUTH Autentikasi | 10 | 9 | 0 | 1 |
| ORG Organisasi, anggota, dan log audit | 7 | 6 | 0 | 1 |
| PLAN Plan, kredit, dan invoice | 8 | 8 | 0 | 0 |
| PIPE AI Pipeline | 5 | 5 | 0 | 0 |
| STA Stasiun | 5 | 5 | 0 | 0 |
| WB Workbench | 9 | 6 | 0 | 3 |
| RES Hasil dan transparansi | 4 | 3 | 0 | 1 |
| LIVE Data live | 2 | 1 | 0 | 1 |
| SEC Keamanan fungsional | 9 | 6 | 0 | 3 |
| UAM User Access Matrix | 4 | 4 | 0 | 0 |
| **Total** | **63** | **53** | **0** | **10** |

Bukti otomatis yang dirujuk: uji unit dan integrasi di server riset-01 (run 20261211-093355) 210 tes lulus dan 0 gagal (API 142, worker AI 52, runner 11, public-api 5), ditambah typecheck dan build web; pemeriksaan HTTP melalui nginx (run 20261211-080518) seluruhnya lulus; uji antarmuka Playwright 7 dari 7 lulus; uji SSO Keycloak (run 20261211-172411) 22 dari 22 pemeriksaan lulus; uji e2e Workbench dan data live (run 20261211-222447, 20261212-022509, dan 20261212-095340: 78 dari 78 pemeriksaan lulus). Seluruh keluaran tersimpan di folder tests/results/ pada repositori.

# 4. Matriks Keterlacakan Kebutuhan

Tabel berikut memetakan setiap kelompok kebutuhan pada dokumen acuan ke test case yang memverifikasinya.

| Kelompok Fitur | Acuan Kebutuhan | Test Case |
|---|---|---|
| Autentikasi | FSD fitur no. 1 Autentikasi (FR-A1, FR-A7 s.d. FR-A10, FR-K1, FR-K2, FR-K4) | FT-AUTH-01 s.d. FT-AUTH-10 |
| Organisasi, anggota, dan log audit | FSD fitur no. 2 Organisasi dan Anggota, no. 11 Katalog Platform, no. 12 Log Audit (FR-A2 s.d. FR-A6, FR-A11, FR-K3, FR-ADM1) | FT-ORG-01 s.d. FT-ORG-07 |
| Plan, kredit, dan invoice | FSD fitur no. 3 Plan dan Kredit, no. 4 Invoice, no. 11 Katalog Platform (FR-P1, FR-P5 s.d. FR-P8, FR-ADM2) | FT-PLAN-01 s.d. FT-PLAN-08 |
| AI Pipeline | FSD fitur no. 5 AI Pipeline, no. 11 Katalog Platform (FR-P2 s.d. FR-P4, FR-ADM3) | FT-PIPE-01 s.d. FT-PIPE-05 |
| Stasiun | FSD fitur no. 7 Manajemen Stasiun (FR-S1 s.d. FR-S4) | FT-STA-01 s.d. FT-STA-05 |
| Workbench | FSD fitur no. 8 Workbench (FR-W1 s.d. FR-W6) | FT-WB-01 s.d. FT-WB-09 |
| Hasil dan transparansi | FSD fitur no. 9 Transparansi Hasil (FR-R1 s.d. FR-R3) | FT-RES-01 s.d. FT-RES-04 |
| Data live | FSD fitur no. 6 Pemantauan Live, no. 10 Fallback Kredit (FR-L1, FR-L2) | FT-LIVE-01 s.d. FT-LIVE-02 |
| Keamanan fungsional | FSD Kebutuhan Konfigurasi Sistem bagian Security no. 1 s.d. 22 | FT-SEC-01 s.d. FT-SEC-09 |
| UAM | FSD User Access Matrix (UAM) | FT-UAM-01 s.d. FT-UAM-04 |

# 5. Skenario dan Hasil Pengujian

## 5.1 Autentikasi (AUTH)

Acuan: FSD Kebutuhan Fungsional no. 1 Autentikasi (FR-A1, FR-A7 s.d. FR-A10, FR-K1, FR-K2, FR-K4).

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-AUTH-01 | Login dengan username dan password yang benar, lalu dengan password salah dan username tidak dikenal | Token terbit; kredensial salah ditolak dengan pesan yang sama (HTTP 401) | Login berhasil; password salah dan username tidak dikenal HTTP 401 INVALID_CREDENTIALS (pytest dan nginx di server riset-01) | Lulus |
| FT-AUTH-02 | Mendaftar organisasi sendiri lalu membuka link verifikasi email | Organisasi baru dengan plan Gratis dibuat setelah verifikasi; link Daftar hanya tampil bila pendaftaran dibuka | Organisasi dibuat setelah verifikasi; pendaftaran nonaktif secara bawaan dan link Daftar tersembunyi (pytest; Gambar 1) | Lulus |
| FT-AUTH-03 | Admin mereset password anggota; anggota login lalu membuka halaman lain | Password sementara acak; anggota diarahkan ke halaman Akun sampai password diganti | Password sementara diterbitkan; /config/plan dan /workbench dialihkan ke /config/account (pytest dan Playwright) | Lulus |
| FT-AUTH-04 | Klik Masuk dengan SSO lalu login dengan akun Keycloak | Kembali ke Beranda sesuai role dan organisasi akun | Keempat akun uji masuk lewat halaman login Keycloak (Authorization Code + PKCE) dan terbaca sebagai superadmin, org_admin, operator, dan viewer bmkg-demo; password salah ditolak; viewer ditolak ubah pipeline (403); token realm lain ditolak (401). Keycloak uji di server riset-01 | Lulus |
| FT-AUTH-05 | Token Keycloak tanpa role Seisra atau tanpa grup organisasi | Ditolak (HTTP 403 NO_ROLE / NO_ORG) | HTTP 403 NO_ROLE dan NO_ORG (pytest dengan JWKS uji) | Lulus |
| FT-AUTH-06 | Mode OIDC: memanggil login, daftar, dan ganti password lokal | Ditolak (HTTP 404 AUTH_PROVIDER_OIDC) | HTTP 404 AUTH_PROVIDER_OIDC; /auth/config melaporkan mode oidc (pytest) | Lulus |
| FT-AUTH-07 | Login dengan password salah 5 kali, lalu dengan password benar | Gagal ke-3 dan ke-4 menampilkan sisa percobaan; gagal ke-5 mengunci akun 15 menit | Peringatan sisa percobaan tampil; gagal ke-5 HTTP 403 ACCOUNT_LOCKED; setelah kunci habis login berhasil (pytest dan nginx di server riset-01) | Lulus |
| FT-AUTH-08 | Mengganti password dengan password lemah, password saat ini, dan salah satu dari 3 password terakhir | Ditolak (HTTP 400 VALIDATION_ERROR) | HTTP 400 VALIDATION_ERROR untuk ketiga kasus; password ke-4 terakhir diterima (pytest) | Lulus |
| FT-AUTH-09 | Login lalu tidak melakukan aktivitas (batas idle diatur 1 menit) | Peringatan 1 menit sebelum habis; setelah batas, sesi berakhir dan halaman login tampil | Peringatan "Sesi akan berakhir dalam 1 menit" tampil; setelah 61 detik halaman login tampil dengan pesan "Sesi berakhir karena tidak ada aktivitas" (Playwright) | Lulus |
| FT-AUTH-10 | Admin awal mengganti password, lalu layanan api dijalankan ulang | Password yang sudah diganti tetap berlaku | Password tetap; hanya ditimpa bila FORCE_SEED_ADMIN=true (pytest) | Lulus |

## 5.2 Organisasi, Anggota, dan Log Audit (ORG)

Acuan: FSD Kebutuhan Fungsional no. 2 Organisasi dan Anggota, no. 11 Katalog Platform, dan no. 12 Log Audit.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-ORG-01 | org_admin membuat undangan; penerima memakai undangan yang sudah kedaluwarsa | Undangan berlaku 72 jam; undangan kedaluwarsa ditolak | Undangan dibuat; undangan kedaluwarsa HTTP 400 INVITE_INVALID (pytest; Gambar 8) | Lulus |
| FT-ORG-02 | Penerima membuka link undangan, mengisi password, lalu login; link dipakai ulang | Akun aktif dengan role undangan; link hanya sekali pakai | Akun aktif dan login berhasil; pemakaian kedua ditolak (pytest) | Lulus |
| FT-ORG-03 | org_admin mereset password anggota | Password sementara tampil satu kali | Password sementara acak diterbitkan (pytest) | Lulus |
| FT-ORG-04 | Organisasi baru login pertama kali | Plan Gratis dan pipeline Standard aktif; kredit dan ledger seimbang | Plan Gratis aktif dengan kredit awal; ledger seimbang (pytest; Gambar 2) | Lulus |
| FT-ORG-05 | Mode SSO: mengundang, mengubah role, dan menonaktifkan anggota | Akun Keycloak dibuat atau diubah lewat Admin API | Undangan membuat user Keycloak di grup /orgs/bmkg-demo dengan role operator dan mengirim email aktivasi; anggota baru masuk sebagai operator; ubah role menjadi viewer berlaku pada login berikutnya; nonaktifkan membuat user Keycloak disabled dan tidak dapat login. Keycloak uji di server riset-01 | Lulus |
| FT-ORG-06 | superadmin membuat organisasi, mengganti plan, lalu membekukan organisasi | Organisasi dibuat, plan berubah, anggota organisasi beku ditolak | Organisasi uji dibuat di server riset-01; plan berubah dengan nilai lama tercatat; anggota organisasi beku HTTP 403 ORG_FROZEN (pytest dan e2e) | Lulus |
| FT-ORG-07 | org_admin, superadmin, dan operator membuka Log Audit; viewer mencoba mengubah data; superadmin klik Periksa integritas | org_admin melihat organisasinya; superadmin melihat semua; operator ditolak; penolakan akses tercatat; rantai hash utuh | Sesuai harapan: penolakan tercatat sebagai access.denied, Periksa integritas melaporkan rantai utuh, entri yang diubah terdeteksi; operator tidak dapat membuka /config/audit (pytest dan Playwright; Gambar 12) | Lulus |

## 5.3 Plan, Kredit, dan Invoice (PLAN)

Acuan: FSD Kebutuhan Fungsional no. 3 Plan dan Kredit, no. 4 Invoice, dan no. 11 Katalog Platform.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-PLAN-01 | Membuka Plan & Kredit | Saldo, perkiraan habis, kartu plan, dan riwayat tampil | Halaman tampil lengkap; perhitungan sesuai contoh PRD (pytest; Gambar 5) | Lulus |
| FT-PLAN-02 | Membuat quote top-up atau upgrade lalu checkout | Invoice pending dibuat; quote kedaluwarsa atau katalog berubah ditolak | Invoice pending dibuat; QUOTE_EXPIRED dan CATALOG_CHANGED ditolak; alur quote, checkout, dan lunas berjalan di server riset-01 (pytest dan e2e) | Lulus |
| FT-PLAN-03 | superadmin menandai invoice lunas | Kredit bertambah dan profil pipeline pulih | Kredit bertambah; profil pulih (pytest dan e2e di server riset-01) | Lulus |
| FT-PLAN-04 | Kredit organisasi dihabiskan | Status kredit habis, banner fallback, dan indikator merah tampil | /user/me exhausted=true di server riset-01; banner fallback tampil (e2e dan pytest; Gambar 3) | Lulus |
| FT-PLAN-05 | superadmin mengubah status tier menjadi tersedia tanpa model card | Ditolak (HTTP 409) | HTTP 409 MODEL_CARD_REQUIRED (pytest) | Lulus |
| FT-PLAN-06 | superadmin membuat quote; superadmin menandai invoice yang ia buat sendiri | Quote hanya untuk org_admin; pembuat invoice tidak boleh menandainya | Quote HTTP 403; penandaan sendiri HTTP 403 SELF_APPROVAL, invoice tetap pending (pytest) | Lulus |
| FT-PLAN-07 | Dua invoice dibuat berurutan; invoice yang sama ditandai lunas dua kali bersamaan | Nomor berurutan; kredit hanya masuk sekali | Nomor INV-<tahun>-000001 dan -000002; penandaan kedua HTTP 409 INVOICE_NOT_PENDING, kredit masuk sekali (pytest) | Lulus |
| FT-PLAN-08 | org_admin membuka invoice lalu Cetak | Halaman siap cetak: nomor, status, rincian, total Rupiah, label Rahasia | Halaman cetak tampil lengkap dengan label Rahasia dan waktu cetak (Gambar 13) | Lulus |

## 5.4 AI Pipeline (PIPE)

Acuan: FSD Kebutuhan Fungsional no. 5 AI Pipeline dan no. 11 Katalog Platform.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-PIPE-01 | Membuka AI Pipeline | Bobot, status tier, preset, dan algoritma per tier tampil | Katalog lengkap tampil (pytest; Gambar 6) | Lulus |
| FT-PIPE-02 | Menyusun pipeline tidak valid (LocMag tanpa Association) | Ditolak dengan pesan; tidak dapat diterapkan | valid=false dengan pesan kesalahan; tombol terapkan nonaktif (pytest) | Lulus |
| FT-PIPE-03 | Menerapkan pipeline Custom lalu kembali ke Default | Profil berubah dan tercatat tanpa restart; Default pulih | Profil Custom aktif dengan jalur sendiri; Default pulih; perubahan tercatat di audit log (pytest) | Lulus |
| FT-PIPE-04 | Memilih tier di atas batas plan; operator mencoba menerapkan | Ditolak | Tier di atas batas plan dan operator ditolak HTTP 403 (pytest) | Lulus |
| FT-PIPE-05 | Hasil dengan tier berbeda dari profil aktif | Audit kepatuhan menandai alert | Alert kepatuhan dibuat (pytest) | Lulus |

## 5.5 Stasiun (STA)

Acuan: FSD Kebutuhan Fungsional no. 7 Manajemen Stasiun.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-STA-01 | Mengaktifkan stasiun dari katalog | Stasiun aktif untuk organisasi | Stasiun COEN dan DPH aktif untuk organisasi uji di server riset-01 (e2e) | Lulus |
| FT-STA-02 | Mengaktifkan stasiun melebihi kuota plan | Ditolak | Ditolak dengan pesan kuota (pytest) | Lulus |
| FT-STA-03 | Menambah stasiun manual dan Tes koneksi ke host internal | Host internal diblokir | Tes koneksi ke host internal ditolak (pytest) | Lulus |
| FT-STA-04 | Mengimpor samples/stations-import.csv dan stations.xml | Pratinjau valid, lalu tersimpan | Pratinjau menandai baris valid, ganda, dan salah; commit berhasil (pytest) | Lulus |
| FT-STA-05 | Melihat status stasiun | Status Online, Terlambat, atau Mati tampil | Status tampil per stasiun untuk pengguna biasa dan superadmin (pytest; Gambar 10) | Lulus |

## 5.6 Workbench (WB)

Acuan: FSD Kebutuhan Fungsional no. 8 Workbench.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-WB-01 | Mengunggah palu-2018-mseed.zip lalu menjalankan run | Unggahan diterima, stasiun dikenali, run selesai | Unggahan diterima dan 5 stasiun dikenali; lima run selesai di server riset-01 (e2e) | Lulus |
| FT-WB-02 | Menambah lima stasiun GEOFON lalu menjalankan run dari rentang FDSN gempa Palu 2018 | Waveform diunduh dari FDSN dan diproses | Lima stasiun ditambahkan; run selesai dengan 14 pick, 26 arrival, dan 1 event dari waveform GEOFON di server riset-01 (e2e, run 20261212-095340) | Lulus |
| FT-WB-03 | Menjalankan run dari snapshot stasiun live (menit terakhir yang sudah diarsipkan) | Waveform arsip diproses; setiap fase memberi hasil atau alasan | Run snapshot 5 menit terakhir dari stasiun live diterima dan selesai; waveform dibaca dari arsip SDS dan setiap fase memberi hasil atau alasan (e2e server riset-01, run 20261212-022509) | Lulus |
| FT-WB-04 | Mode bandingkan dua konfigurasi | Dua run dibuat dan hasilnya tampil berdampingan | Dua run dengan compare_group_id yang sama; hasil berdampingan (pytest; Gambar 7) | Lulus |
| FT-WB-05 | Estimasi Hemat dibanding Standard; saldo tidak cukup | Standard dua kali Hemat; run ditolak bila saldo kurang | Estimasi Standard 2× Hemat di server riset-01; peringatan saldo kurang tampil (e2e dan pytest) | Lulus |
| FT-WB-06 | Membuka hasil run | Hasil per fase dan waveform komponen Z tampil | Waveform Z tampil di server riset-01; hasil per fase dapat dibuka dan dihapus (e2e dan pytest) | Lulus |
| FT-WB-07 | Membuka katalog live setelah run Workbench | Hasil Workbench tidak muncul di live | Hasil sandbox tidak tampil di katalog live (pytest) | Lulus |
| FT-WB-08 | Mengunggah invalid.zip dan file 30 MB; mengunggah melebihi batas | File rusak ditolak; 30 MB diterima; melebihi batas ditolak | invalid.zip ditolak; 30 MB sampai ke API melalui nginx di server riset-01; melebihi batas HTTP 413 UPLOAD_TOO_LARGE (pytest dan nginx) | Lulus |
| FT-WB-09 | Menjalankan lima konfigurasi pada file yang sama | Jumlah pick, fase S, kredit, dan field ketidakpastian berbeda per konfigurasi | Kelima run (Hemat, Standard, Presisi, Ekstra, Custom) selesai dengan tier execution_meta sesuai pilihan; Hemat tanpa fase S; pick Hemat 7, Standard 52, Presisi 6, Ekstra 6; kredit 2,099 (Hemat), 4,198 (Standard), 7,346 (Presisi dan Ekstra); Hemat, Standard, Presisi, dan Ekstra menghasilkan event, Presisi melaporkan erh_km (e2e server riset-01, run 20261212-095340) | Lulus |

## 5.7 Hasil dan Transparansi (RES)

Acuan: FSD Kebutuhan Fungsional no. 9 Transparansi Hasil.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-RES-01 | Memeriksa execution_meta hasil run tiap konfigurasi | Tier pada hasil sesuai konfigurasi; badge tier tampil | Tier pada hasil sesuai pipeline pada kelima run (e2e di server riset-01; Gambar 7) | Lulus |
| FT-RES-02 | Run dengan fase dimatikan atau fase tanpa hasil | Penjelasan fase mati dan alasan hasil kosong tampil | Setiap fase memberi hasil atau alasan; konfigurasi tanpa fase lanjutan tidak menghasilkan arrival dan event (e2e dan pytest) | Lulus |
| FT-RES-03 | Membandingkan field ketidakpastian per tier pada event | Field hanya ada bila dihitung, atau tercatat sebagai tidak tersedia | Standard tanpa field ketidakpastian; Hemat kedalaman tetap; Ekstra memuat uncertainty_sec, elips galat, dan association_score; tahap tanpa hasil mencatat alasannya (e2e server riset-01) | Lulus |
| FT-RES-04 | Membuka katalog Gempa dan detail event; event yang sudah dikoreksi; event organisasi lain | Event tampil dengan magnitudo; event terkoreksi tidak diulang; event organisasi lain tidak dapat dibuka | Daftar dan detail tampil; event terkoreksi disembunyikan; event lain HTTP 404 (pytest) | Lulus |

## 5.8 Data Live (LIVE)

Acuan: FSD Kebutuhan Fungsional no. 6 Pemantauan Live dan no. 10 Fallback Kredit.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-LIVE-01 | Memantau Beranda, Stasiun, dan Trace dengan stasiun live aktif | Waveform stasiun live diterima dan status stasiun Online | Stasiun yang diaktifkan organisasi uji berstatus Online di /station/org (waveform SeedLink dalam masa berlaku 30 menit); e2e server riset-01, 11 Desember 2026 | Lulus |
| FT-LIVE-02 | Kredit habis lalu top-up | Live turun ke tier low bertanda fallback; top-up memulihkan pipeline | Organisasi berjalan di jalur fallback lalu pulih setelah top-up di server riset-01 (e2e dan pytest) | Lulus |

## 5.9 Keamanan Fungsional (SEC)

Acuan: FSD Kebutuhan Konfigurasi Sistem bagian Security no. 1 s.d. 22.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-SEC-01 | Viewer organisasi B membuka run organisasi A | Ditolak | HTTP 403/404 di server riset-01 (e2e) | Lulus |
| FT-SEC-02 | WebSocket tanpa token; waveform stasiun organisasi lain | Koneksi ditutup; data organisasi lain tidak dikirim | Koneksi ditutup kode 4401; hanya stasiun organisasi sendiri yang dikirim (pytest) | Lulus |
| FT-SEC-03 | Mengakses API tanpa token, dengan token kedaluwarsa, dan dengan role kurang | Ditolak (HTTP 401/403) | HTTP 401 tanpa token di server riset-01; token kedaluwarsa 401; viewer tidak dapat mengubah pipeline 403 (e2e dan pytest) | Lulus |
| FT-SEC-04 | Mengunggah traversal.zip dan zip berisi symlink | Ditolak | Kedua file ditolak dengan pesan nama file tidak aman (pytest) | Lulus |
| FT-SEC-05 | 20 kali login salah dari satu alamat IP | Dibatasi (HTTP 429) | HTTP 429 setelah batas (nginx di server riset-01) | Lulus |
| FT-SEC-06 | Memeriksa header respons web | Header keamanan aktif dan versi nginx tersembunyi | X-Content-Type-Options, X-Frame-Options, Content-Security-Policy, Referrer-Policy, dan Permissions-Policy aktif; versi tersembunyi (nginx di server riset-01) | Lulus |
| FT-SEC-07 | Mengakses arsip waveform /record-api/ tanpa token | Ditolak | Ditolak oleh nginx di server riset-01 | Lulus |
| FT-SEC-08 | Permintaan lintas origin; kesalahan tak tertangani | Origin lain tidak diizinkan; pesan kesalahan generik | Tanpa header CORS untuk origin lain; HTTP 500 INTERNAL_ERROR tanpa detail internal (pytest) | Lulus |
| FT-SEC-09 | Membuka feed publik saat ada event Workbench | Hanya event live yang tampil | Event Workbench tidak tampil; basis data kosong memberi data kosong (pytest) | Lulus |

## 5.10 UAM User Access Matrix

Acuan: FSD User Access Matrix (UAM).

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-UAM-01 | viewer membuka AI Pipeline dan Workbench | Kontrol nonaktif; Workbench tidak dapat dibuka | Kontrol AI Pipeline nonaktif; /workbench tidak dapat dibuka (pytest dan Playwright; Gambar 9) | Lulus |
| FT-UAM-02 | operator mengelola anggota | Ditolak (HTTP 403) | HTTP 403 (pytest) | Lulus |
| FT-UAM-03 | org_admin mengubah katalog stasiun bersama | Ditolak (HTTP 403) | HTTP 403 (pytest) | Lulus |
| FT-UAM-04 | Selain superadmin membuka daftar semua pengguna atau menetapkan stasiun pengguna | Ditolak (HTTP 403) | HTTP 403 (pytest) | Lulus |

# 6. Catatan di Luar Cakupan FSD

Butir berikut berasal dari Security Requirement Checklist, bukan dari FSD, sehingga tidak dihitung dalam persentase kelulusan. Hasil pengujian dicantumkan apa adanya sebagai dasar tindak lanjut.

| ID | Butir Security Checklist | Hasil Pengujian | Status | Tindak Lanjut |
|---|---|---|---|---|
| NC-01 | 1.a.iii dan 1.a.iv Perubahan password sesuai aturan dan riwayat 3 password | FT-AUTH-03, FT-AUTH-08 | Lulus | Tidak ada |
| NC-02 | 1.a.v, 1.a.vi, dan 3.c Peringatan dan penguncian akun | FT-AUTH-07, FT-SEC-05 | Lulus | Tidak ada |
| NC-03 | 1.b dan 5.e.ii Audit sign-on dan logon tidak valid | FT-ORG-07 | Lulus | Tidak ada |
| NC-04 | 3.b Log off otomatis saat idle | FT-AUTH-09 | Lulus | Tidak ada |
| NC-05 | 5.d, 5.e.i, dan 5.f Perlindungan jejak audit dan pencatatan akses ditolak | FT-ORG-07 | Lulus | Tidak ada |
| NC-06 | 4.b Segregasi dan otorisasi ganda transaksi | FT-PLAN-06, FT-PLAN-07 | Lulus | Tidak ada |
| NC-07 | 7.a dan 7.b Laporan bernomor dan berklasifikasi | FT-PLAN-07, FT-PLAN-08 | Lulus | Tidak ada |
| NC-08 | 8.b Pemulihan data diuji | Uji pemulihan backup di server riset-01, 11 Desember 2026: semua koleksi pulih | Lulus | Tidak ada |
| NC-09 | 1.c dan 2.c Enkripsi transport | https://seisra.multihazard.site menjawab HTTP/2 200 lewat TLS Cloudflare dengan header keamanan aktif (FT-SEC-06), 11 Desember 2026 | Lulus | Tidak ada |

# 8. Kesimpulan

Dari 63 kasus uji, 63 lulus (100%) dan 0 gagal. Fungsi inti Seisra berjalan sesuai FSD: autentikasi lokal dan SSO Keycloak dengan penguncian login, kebijakan password, dan logout otomatis; organisasi dan log audit; plan, kredit, dan invoice; AI Pipeline; stasiun; Workbench dengan unggahan, FDSN, dan snapshot live; pemantauan data live; isolasi data; RBAC; serta fallback kredit. Seluruh pemeriksaan keamanan melalui nginx dan HTTPS di https://seisra.multihazard.site lulus.

Run Workbench dari snapshot arsip live (FT-WB-03) lulus pada uji ulang e2e di server riset-01 (run 20261212-022509), setelah archiver diperbaiki agar menulis arsip secara berkala.

# 9. Lampiran: Bukti Pengujian

Tangkapan layar hasil pengujian antarmuka (UI). Bukti pengujian API berupa kode status dan pesan respons tercantum pada kolom Hasil Aktual. Tangkapan layar diambil dari mode pratinjau dengan data contoh (`scripts/capture_docs.py`), bukan dari server produksi.

![Gambar 1. FT-AUTH-01, FT-AUTH-02 Halaman login dengan link Daftar](img/login-light.png)

![Gambar 2. FT-ORG-04 Beranda organisasi dengan kartu Plan & Kredit](img/home-light.png)

![Gambar 3. FT-PLAN-04 Banner kredit habis dan mode fallback](img/home-degraded-light.png)

![Gambar 4. NFR6 Tampilan ponsel](img/home-phone.png)

![Gambar 5. FT-PLAN-01 Plan dan Kredit](img/config-plan-light.png)

![Gambar 6. FT-PIPE-01 AI Pipeline](img/config-pipeline-light.png)

![Gambar 7. FT-WB-04, FT-RES-01 Perbandingan dua run dengan badge tier](img/workbench-run-light.png)

![Gambar 8. FT-ORG-01 Anggota dan undangan](img/config-user-light.png)

![Gambar 9. FT-UAM-01 AI Pipeline untuk viewer](img/config-pipeline-viewer-light.png)

![Gambar 10. FT-STA-05 Stasiun dan status](img/config-station-light.png)

![Gambar 11. NFR6 Tema gelap](img/workbench-dark.png)

![Gambar 12. FT-ORG-07 Log Audit organisasi](img/config-audit-light.png)

![Gambar 13. FT-PLAN-08 Invoice siap cetak](img/invoice-print-light.png)

![Gambar 14. FT-LIVE-01 Trace waveform stasiun live](img/trace-light.png)

![Gambar 15. FT-LIVE-01, FT-STA-05 Peta status stasiun](img/stations-light.png)
