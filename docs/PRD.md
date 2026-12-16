# PRD: Seisra Modular AI Pipeline, Plan & Kredit, Multi-Organisasi

> Dokumen persyaratan produk. Menjawab **apa** yang dibangun dan **mengapa**, serta apa
> yang **tidak** dibangun. Cara membangunnya ada di [ARCHITECTURE.md](ARCHITECTURE.md),
> kontrak detailnya di [DESIGN.md](DESIGN.md), dan urutan kerjanya di
> [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
>
> Status: disetujui pemilik produk, 2026-12-04.

---

## 1. Latar belakang & masalah

Seisra memantau gempa di Indonesia. Waveform dari stasiun seismik (SeedLink) diproses
oleh empat fase AI: P-Pick, Phase Arrival, Association, dan LocMag. Hasilnya ditampilkan
di dashboard web.

Masalah saat ini:
1. **Satu pipeline untuk semua.** Setiap pengguna memakai alur dan kualitas yang sama.
   Pengguna yang hanya butuh deteksi pick tetap "membayar" seluruh alur, dan pengguna yang
   butuh presisi tinggi tidak punya pilihan.
2. **Belum ada model bisnis.** Tidak ada paket, kuota, maupun cara memulai gratis.
3. **Belum multi-pengguna yang sebenarnya.** Hanya ada role `user` dan `superadmin`;
   belum ada organisasi, undangan, atau isolasi data.
4. **Tidak ada cara mengolah data sendiri.** Pengguna tidak bisa mengunggah rekaman atau
   memproses ulang rentang waktu tertentu.
5. **Pipeline belum stabil.** Tiga dari empat fase masih stub atau rusak (detail di
   [ARCHITECTURE.md §3](ARCHITECTURE.md#3-kondisi-aktual-terverifikasi-2026-12-04)).

## 2. Tujuan

| # | Tujuan | Ukuran keberhasilan |
|---|---|---|
| G1 | Pengguna bisa langsung memakai Seisra **tanpa membayar dan tanpa mengatur apa pun**. | Org baru melihat data live di dashboard ≤ 5 menit setelah login pertama, dengan plan Gratis + pipeline Standard. |
| G2 | Pengguna bisa **memilih fase dan kualitas** sesuai kebutuhan dan anggaran. | Setiap kombinasi fase/tier yang valid bisa diterapkan dan hasilnya terbukti berbeda (golden test). |
| G3 | **Harga sepadan dengan kualitas.** Tier lebih tinggi memakan kredit lebih banyak dan memberi hasil terukur lebih baik. | Setiap tier `available` punya model card dengan metrik lebih baik dari tier di bawahnya. |
| G4 | Sistem **menjalankan persis** apa yang dipilih pengguna. | 0 selisih antara profil aktif dan `execution_meta` hasil (audit per jam). |
| G5 | **Pemantauan tidak pernah putus** karena kuota. | Saat kredit habis, live tetap menghasilkan event (tier low, ditandai `degraded`). |
| G6 | Beberapa organisasi bisa memakai satu instalasi dengan **data terisolasi**. | Test isolasi REST + WebSocket lulus. |

## 3. Pengguna & role

| Role | Siapa | Kebutuhan utama |
|---|---|---|
| `superadmin` | Pengelola platform Seisra | Mengelola org, plan, bobot tier, status model, menandai invoice lunas. |
| `org_admin` | Kepala tim / admin institusi (mis. stasiun geofisika, kampus) | Mengatur plan & pipeline live org, stasiun, dan anggota. |
| `operator` | Analis seismik | Memantau, mengoreksi pick, menjalankan analisis di Workbench. |
| `viewer` | Pimpinan, publik internal, mahasiswa | Melihat peta, event, dan trace tanpa mengubah apa pun. |

Matriks izin lengkap: [DESIGN.md §2.2](DESIGN.md#22-matriks-izin).

## 4. Keputusan produk

| # | Keputusan |
|---|---|
| D1 | Pipeline **live** berjalan **per organisasi** dan diatur `org_admin`. Custom per pengguna hanya di **Workbench**. |
| D2 | Pembayaran manual tetap tersedia. Organisasi demo yang diizinkan otomatis memakai Midtrans Snap Sandbox untuk menguji plan atau top-up tanpa uang nyata. Hanya konfirmasi dari server Midtrans yang dapat melunasi invoice sandbox. |
| D3 | Tier tanpa model khusus memakai **profil parameter nyata + badge "Preview"**, dan tidak ditagih penuh. |
| D4 | Fokus awal: **mekanisme Default vs Custom dan aturan bisnisnya**. |
| D5 | Ada **plan Gratis**: pipeline default Standard dengan batas stasiun dan kredit bulanan. |
| D6 | Pemakaian dihitung dengan **kredit berbobot**: jam-stasiun × bobot tier tiap fase aktif, untuk live dan Workbench. |
| D7 | **Kredit habis** → live turun ke tier `low` (gratis, maks. kuota stasiun Gratis), Workbench berhenti, notifikasi di 80% dan 100%. |
| D8 | Setiap fase akan punya **model AI terpisah per tier** dengan akurasi terukur. Sebelum tervalidasi, tier itu Preview dan memakai bobot tier di bawahnya. |
| D9 | **Mode demo (2026-12-04)**, sampai model per tier siap. Workbench selalu boleh melengkapi field tier yang belum dihitung algoritma dengan **nilai simulasi** dari `simulation` di `shared/tier-profiles.json`. Live hanya jika server memakai `SIMULATE_TIERS=1`. Nilai simulasi tidak pernah menimpa nilai nyata, deterministik, dan dicatat di `execution_meta.simulated`; UI menandainya "Simulasi". Bila runner Workbench tidak menemukan apa pun, **skenario** (`RUNNER_SCENARIO=1`) membuat hasil contoh dari waveform yang diunggah dengan tanda `scenario: true` / badge "Skenario"; live tidak pernah memakai skenario. Model terlatih (`.h5` atau adapter Python) didaftarkan di `models` dan menggantikan algoritma bawaan per tier tanpa mengubah kontrak (DESIGN §5.4). **Digantikan D10.** |
| D10 | **Rilis tanpa simulasi (2026-12-05, F7).** Nilai simulasi dan skenario D9 dihapus. Setiap tier berbeda karena algoritmanya berbeda. Field yang tidak bisa dihitung dihilangkan beserta alasannya (`execution_meta.unavailable`). Label mesin (algoritma bawaan / `model_id`) dan badge `Preview` tetap ditampilkan jujur. Model per tier menyusul lewat registry ([PLAN_MODEL.md](PLAN_MODEL.md)). |
| D11 | **Siap Keycloak (2026-12-05, F7).** `AUTH_PROVIDER=local\|oidc`. Dalam mode `oidc`, Keycloak menjadi sumber identitas, role, dan keanggotaan org (klaim token). Aplikasi mencerminkan user (JIT) dan mendelegasikan pengelolaan akun lewat `UserDirectory`. Integrasi dilakukan tim divisi lain berdasarkan `docs/keycloak-integration.md`. |
| D12 | **Data contoh resmi (2026-12-05, F7).** Uji, dokumen pengujian, dan user manual memakai paket `samples/` ber-versi dan server FDSN yang terdokumentasi ([PLAN_RILIS.md](PLAN_RILIS.md) §6). |
| D13 | **Integrasi dengan Synerra (2026-12-11).** Seisra (gempa) dan Synerra (platform cuaca tim yang sama) tetap aplikasi terpisah dengan user management masing-masing (arahan rapat 28 Nov dan 5 Des 2026). Keduanya dihubungkan lewat tautan pindah platform, login bersama lewat realm Keycloak `seisra` (client `synerra-web`), dan data publik: Synerra membaca feed gempa terbaru dari `/feed/`, Seisra menampilkan cuaca di sekitar episenter dari Synerra. |
| D14 | **Login SSO di samping password (2026-12-12).** Dalam `AUTH_PROVIDER=local`, `SSO_LOGIN=true` menambahkan tombol "Masuk dengan SSO" di bawah form password. Keycloak hanya membuktikan identitas; akun, role, dan organisasi tetap milik Seisra (arahan rapat 28 Nov dan 5 Des 2026: user management di masing-masing aplikasi). `preferred_username` token (atau email) harus sama dengan akun Seisra yang aktif; akun tidak dibuat otomatis. Realm diambil dari `OIDC_ISSUER`, misalnya Keycloak bersama `https://sso.multihazard.site/realms/multihazard`. Mode `oidc` (D11) tetap tersedia. |
| D15 | **Harga dan periode berbayar (2026-12-16).** Basic Rp 599.000, Pro Rp 1.499.000, top-up Rp 75.000 per 10.000 kredit, berdasarkan riset pembanding. Plan yang dibeli berlaku satu periode 30 hari tanpa perpanjangan otomatis (BR7, BR10–BR12). Klasifikasi laporan layar dipindah ke halaman Ketentuan Layanan (`/terms`). |

**Prinsip yang tidak boleh dilanggar:**
1. Label tier = perilaku nyata. Tidak boleh ada tier yang hanya berupa label UI, data
   palsu, atau field yang diisi angka karangan. Field yang tidak terhitung dihilangkan dan
   alasannya dicatat di `execution_meta.unavailable` (D10).
2. Sistem menjalankan persis konfigurasi yang dipilih, dan setiap hasil membuktikannya.
   Satu-satunya pengecualian adalah fallback kredit habis, yang selalu ditandai `degraded`.
3. Status model ditampilkan jujur kepada pengguna.

## 5. Konsep produk

### 5.1 Plan dan Pipeline adalah dua hal terpisah

| Konsep | Menentukan | Diatur oleh |
|---|---|---|
| **Plan** | Kredit per bulan, kuota stasiun, tier tertinggi (`max_tier`), harga | `org_admin`; katalog oleh `superadmin` |
| **Pipeline** | Fase aktif dan tier tiap fase → laju pemakaian kredit | `org_admin` (live), `operator` (Workbench) |

| Mode pipeline | Perilaku |
|---|---|
| **Default** | Preset Standard aktif otomatis untuk setiap org baru. Tidak perlu mengatur apa pun. |
| **Custom** | Fase dinyalakan/dimatikan dan tier dipilih per fase (≤ `max_tier`). Estimasi kredit dihitung ulang sebelum diterapkan. Kembali ke Default cukup satu klik; draft custom tetap disimpan. |

### 5.2 Fase & tier

| Fase | Fungsi | Tier |
|---|---|---|
| P-Pick | Mendeteksi kedatangan gelombang P per stasiun | low · medium · high · extra_high |
| Phase Arrival | Menentukan waktu tiba P dan S yang presisi | low · medium · high · extra_high |
| Association | Mengelompokkan pick lintas stasiun menjadi kandidat event | low · medium · high · extra_high |
| LocMag | Menghitung episenter, kedalaman, dan magnitudo | low · medium · high · extra_high |

Spesifikasi teknis tiap tier: [DESIGN.md §5](DESIGN.md#5-spesifikasi-tier).

**Status tier** yang terlihat pengguna:
- **Tersedia**: model tier itu sudah lulus benchmark; kredit penuh.
- **Preview**: berjalan nyata, tetapi model khususnya belum lulus benchmark; kredit seperti tier di bawahnya.
- **Segera**: belum bisa dipilih.

### 5.3 Preset pipeline

| Preset | P-Pick | Phase Arrival | Association | LocMag | Bobot / jam-stasiun |
|---|---|---|---|---|---:|
| Hemat | low | low | low | low | 4 |
| **Standard** *(default)* | medium | medium | medium | medium | 8 |
| Presisi | high | high | high | high | 16 |
| Custom | bebas / off | bebas / off | bebas / off | bebas / off | Σ bobot fase aktif |

### 5.4 Alur yang didukung

| Alur | Fase aktif | Hasil | Live | Workbench |
|---|---|---|:-:|:-:|
| A Full (default) | semua | Katalog gempa lengkap + peta + Origin Locator | ✓ | ✓ |
| B Pick saja | P-Pick | Deteksi sinyal per stasiun | ✓ | ✓ |
| C Clustering | P-Pick → Association | Kandidat event tanpa lokasi/magnitudo | ✓ | ✓ |
| D Rapid LocMag | P-Pick → Association → LocMag | Lebih hemat; tanpa fase S | ✓ | ✓ |
| E Post-pick | Phase Arrival / LocMag dari pick atau cluster unggahan | Analisis ulang data pihak lain | | ✓ |

Aturan dependensi:
- P-Pick wajib di live.
- LocMag butuh Association di live.
- Phase Arrival mati → LocMag memakai waktu P saja.

Aturan validasi lengkap: [DESIGN.md §4.1](DESIGN.md#41-pipeline).

## 6. Model bisnis

### 6.1 Kredit

**1 kredit = memproses 1 jam-stasiun dengan 1 fase di tier low.**

| Tier | low | medium | high | extra_high |
|---|---:|---:|---:|---:|
| Bobot per fase per jam-stasiun | 1 | 2 | 4 | 7 |

- **Kredit terpakai** = jam-stasiun yang diproses × Σ bobot fase aktif.
- Tier **Preview** memakai bobot tier `available` terdekat di bawahnya.
- **Live** diukur tiap menit, hanya untuk stasiun yang benar-benar mengirim data, lalu dicatat
  ke ledger sekali per jam. Perubahan pipeline atau stasiun dihitung sejak menit perubahannya.
- **Workbench** dihitung dari durasi waveform × jumlah stasiun. Kredit dipesan saat run dibuat;
  bagian untuk waveform yang ternyata tidak ada dikembalikan setelah run selesai.
- Fase yang dimatikan tidak memakan kredit.

### 6.2 Plan (harga awal, dapat diubah superadmin; dasar: [keputusan harga](laporan/2026-12-16-keputusan-harga.md))

| Plan | Harga / bulan | Kredit / bulan | Stasiun | `max_tier` |
|---|---:|---:|---:|---|
| **Gratis** *(default org baru)* | Rp 0 | 30.000 | 5 | medium |
| Basic | Rp 599.000 | 120.000 | 15 | high |
| Pro | Rp 1.499.000 | 500.000 | 40 | extra_high |
| Institusi | negosiasi | kontrak | kontrak | extra_high |
| Top-up | Rp 75.000 / 10.000 kredit | — | — | — |

- Organisasi lama hasil migrasi ("Seisra Default") dipindahkan ke plan **Institusi**
  (seed 500 stasiun, 5.000.000 kredit/bulan) agar operasi live yang sudah berjalan tidak
  turun ke fallback. Angkanya diatur superadmin per kontrak.
- Kredit plan tidak diakumulasi ke bulan berikutnya.
- Kredit top-up berlaku 12 bulan dan dipakai setelah kredit plan habis.
- Satu bulan dihitung 720 jam.

### 6.3 Contoh

| Situasi | Perhitungan | Kredit / bulan | Hasil |
|---|---|---:|---|
| Gratis, 5 stasiun, Standard 24/7 | 5 × 720 × 8 | 28.800 | Cukup (sisa 1.200 untuk Workbench) |
| Basic, 15 stasiun, Standard | 15 × 720 × 8 | 86.400 | Cukup |
| Basic, 15 stasiun, Custom P-Pick + Association medium | 15 × 720 × 4 | 43.200 | Hemat |
| Basic, 15 stasiun, Presisi (P-Pick high masih Preview) | 15 × 720 × (2+4+4+4) | 151.200 | Peringatan: kredit habis ± hari ke-24 |
| Pro, 40 stasiun, Presisi | 40 × 720 × 16 | 460.800 | Cukup |
| Workbench 4 stasiun × 2 jam, LocMag extra_high, lainnya medium | 8 × 13 | 104 | Dipotong dari saldo |

Angka-angka ini dijadikan test unit perhitungan kredit.

### 6.4 Aturan bisnis

- **BR1:** Org baru otomatis mendapat plan Gratis + pipeline Default (Standard).
- **BR2:** Hanya `org_admin` dan `superadmin` yang boleh mengubah plan dan pipeline live.
- **BR3:** `operator` bebas memilih tier di Workbench selama ≤ `max_tier` plan dan saldo cukup.
- **BR4:** Perubahan pipeline berlaku segera dan tercatat dalam riwayat.
- **BR5:** Jumlah stasiun aktif tidak boleh melebihi kuota plan.
- **BR6:** Saat kredit mencapai 80%, kirim peringatan. Saat 100%, live pindah ke fallback
  tier low untuk maks. 5 stasiun (tanpa memakan kredit) dan Workbench ditolak. Profil
  semula kembali otomatis saat periode baru atau setelah top-up.
- **BR7:** Ganti plan atau top-up baru berlaku setelah invoice berstatus lunas. Upgrade memulai
  periode 30 hari baru dengan kredit penuh. Harganya dipotong nilai sisa plan berbayar
  sebelumnya, yaitu yang terkecil antara sisa waktu dan sisa kredit (dibulatkan ke bawah Rp 1.000).
- **BR8:** Satu org Gratis per email terverifikasi.
- **BR10:** Plan yang dibeli berlaku untuk satu periode 30 hari. Tanpa perpanjangan yang lunas,
  organisasi kembali ke Gratis di akhir periode. Plan Gratis dan plan kontrak berlanjut sendiri.
- **BR11:** Perpanjangan dan pindah ke plan lebih kecil berlaku di periode berikutnya. Hanya satu
  periode berikutnya yang dapat dibayar di muka dan hanya satu invoice plan yang boleh terbuka.
- **BR12:** Kredit Workbench yang dikembalikan masuk ke kantong asalnya (plan atau top-up), sekali.
  Kredit plan dari periode yang sudah ditutup ikut hangus.
- **BR9:** Status tier hanya naik ke Tersedia setelah lulus benchmark dan lebih baik dari
  tier di bawahnya.

## 7. Persyaratan fungsional

### 7.1 Akun & organisasi
- **FR-A1:** Login dengan username/password; sesi berlaku 24 jam.
- **FR-A2:** `org_admin` mengundang anggota lewat link undangan (berlaku 72 jam) dan menentukan role.
- **FR-A3:** Self-signup opsional (dinyalakan lewat konfigurasi) membuat org baru + plan Gratis, dengan verifikasi email.
- **FR-A4:** Reset password oleh admin menghasilkan password sementara yang wajib diganti saat login.
- **FR-A5:** Pengguna hanya melihat data organisasinya sendiri; `superadmin` melihat semua.
- **FR-A6:** Onboarding org baru: banner plan Gratis → pilih maks. 5 stasiun → dashboard.

### 7.2 Plan & pipeline
- **FR-P1:** Halaman Plan & Kredit menampilkan saldo, perkiraan tanggal habis, kartu plan, dan riwayat pemakaian.
- **FR-P2:** Halaman AI Pipeline menampilkan mode Default/Custom, preset, toggle fase, dan pilihan tier dengan bobot kredit + metrik model card.
- **FR-P3:** Setiap perubahan pipeline divalidasi dan diestimasi sebelum diterapkan. Pipeline tidak valid tidak bisa diterapkan.
- **FR-P4:** Tier di atas `max_tier` plan terkunci dengan ajakan upgrade.
- **FR-P5:** `org_admin` bisa meminta ganti plan atau top-up; sistem membuat invoice; superadmin menandai lunas.
- **FR-P6:** Pill sisa kredit selalu terlihat di navbar; banner muncul saat fallback aktif.

### 7.3 Stasiun
- **FR-S1:** Mengaktifkan stasiun dari katalog bersama (peta + tabel + filter), dibatasi kuota.
- **FR-S2:** Menambah stasiun manual, dengan tombol uji koneksi SeedLink/FDSN sebelum disimpan.
- **FR-S3:** Import CSV/StationXML dengan pratinjau (baris valid, duplikat, error) sebelum disimpan.
- **FR-S4:** Status tiap stasiun (Online / Terlambat / Mati) terlihat.

### 7.4 Workbench (olah data sendiri)
- **FR-W1:** Sumber data: upload miniSEED/SAC/zip, rentang waktu FDSN, atau snapshot live.
- **FR-W2:** Memilih konfigurasi pipeline per run, termasuk mode bandingkan (2 konfigurasi, input sama).
- **FR-W3:** Estimasi kredit sebelum run; run ditolak jika saldo kurang.
- **FR-W4:** Hasil per fase dan selisih metrik antar-run ditampilkan berdampingan.
- **FR-W5:** Hasil Workbench tidak pernah tercampur ke katalog live.
- **FR-W6:** Data yang diterima: waveform kanal BH*/HH*/SH* (3 komponen disarankan), durasi
  30 detik – 24 jam, ukuran maks. 200 MB; CSV pick/cluster untuk alur E. Detail format:
  [DESIGN.md §4.5](DESIGN.md#45-workbench).

### 7.5 Hasil & transparansi
- **FR-R1:** Setiap hasil (pick, arrival, cluster, event) menampilkan tier yang dipakai dan
  status Preview bila ada.
- **FR-R2:** Panel untuk fase yang dimatikan menampilkan penjelasan, bukan data kosong.
- **FR-R3:** Field ketidakpastian (error radius, elips, dsb.) hanya muncul bila benar-benar dihitung.

## 8. Persyaratan non-fungsional

| ID | Persyaratan |
|---|---|
| NFR1 | Keamanan: semua endpoint dan WebSocket butuh autentikasi, kecuali login, undangan, dan public API yang memang publik. |
| NFR2 | Isolasi: data antar-org tidak bocor lewat REST, WebSocket, maupun Workbench. |
| NFR3 | Ketersediaan pemantauan: live tidak berhenti karena kuota (BR6). |
| NFR4 | Akurasi uang & kredit: tanpa float; satu sumber perhitungan; riwayat append-only. |
| NFR5 | Latensi live (waveform → event) pada tier medium tidak lebih buruk dari kondisi saat ini setelah F0. |
| NFR6 | UI konsisten dengan tema Seisra (light/dark), responsif hingga lebar ponsel, berbahasa Indonesia. |
| NFR7 | Perubahan konfigurasi pipeline berlaku tanpa restart service. |

## 9. Di luar ruang lingkup (jangan dibangun sekarang)

- Payment gateway produksi, proration otomatis, pajak/faktur resmi.
- Aplikasi mobile native.
- Pipeline live per pengguna (live hanya per organisasi).
- Pelatihan model AI baru di dalam aplikasi; pelatihan dilakukan terpisah dan hasilnya didaftarkan (F6).
- Multi-bahasa UI (tetap Indonesia).
- Notifikasi WhatsApp/SMS. Email hanya jika SMTP diatur.
- Migrasi MongoDB ke versi baru.

## 10. Kriteria penerimaan produk

1. Org baru → plan Gratis + Standard aktif, sisa kredit terlihat, data live muncul (G1).
2. Empat konfigurasi (Hemat, Standard, Presisi, Custom P-Pick + Association) pada file
   yang sama menghasilkan jumlah pick, fase S, event, field ketidakpastian, dan kredit
   yang berbeda sesuai spesifikasi (G2, G3).
3. Tidak ada selisih antara profil aktif dan `execution_meta` hasil (G4).
4. Kredit dipaksa habis → live tetap jalan di tier low dengan tanda `degraded`; top-up
   mengembalikan profil semula (G5).
5. Pengguna org A tidak menerima data org B (G6).

## 11. Glosarium

| Istilah | Arti |
|---|---|
| Fase / stage | Satu langkah pipeline AI: P-Pick, Phase Arrival, Association, LocMag. |
| Tier | Tingkat kualitas model per fase: low, medium, high, extra_high. |
| Preset | Kombinasi fase + tier siap pakai (Hemat, Standard, Presisi). |
| Plan | Paket langganan yang memberi kredit, kuota stasiun, dan batas tier. |
| Kredit | Satuan pemakaian; lihat §6.1. |
| Jam-stasiun | Satu jam waveform dari satu stasiun. |
| Lane | Jalur eksekusi live untuk satu profil pipeline unik (teknis, lihat ARCHITECTURE). |
| Workbench | Halaman untuk memproses data sendiri (upload/replay) secara terpisah dari live. |
| Degraded | Hasil yang dibuat oleh fallback kredit habis, bukan oleh profil pilihan. |
| Model card | Ringkasan model per tier beserta metrik benchmark-nya. |
