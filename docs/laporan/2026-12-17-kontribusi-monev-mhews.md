# Kontribusi GEMPA (Seisra) pada Penelitian MHEWS 2026

**Bahan pegangan tim untuk Monev Akhir Program Pendanaan Inovasi UI 2026 · 17 Desember 2026**

Dokumen ini memetakan isi *slide* Monev Akhir (*AI-Powered Multi-Hazard Early Warning System*, 15 halaman) ke kode GEMPA di repositori ini. Isinya: apa kontribusi modul gempa, bagian yang wajib dipahami tim sebelum presentasi, hasil verifikasi bahwa kode benar-benar berjalan, klaim *slide* yang perlu diselaraskan dengan kode, dan saran perbaikan khusus untuk bagian gempa.

Nama: pada *slide* modul ini disebut **AI-GEMPA**. Pada kode, dokumen rilis, dan aplikasi namanya **Seisra** (URL resmi: https://seisra.multihazard.site/). Keduanya merujuk ke aplikasi yang sama.

---

## 1. Ringkasan

1. **GEMPA adalah pilar "AI untuk Gempa" dari MHEWS.** Seisra menerima gelombang seismik *real-time* lewat SeedLink, menjalankan empat tahap AI (P-Pick, Phase Arrival, Association, LocMag), lalu menampilkan hasilnya di dasbor Vue untuk operator. Ini yang dirujuk *slide* 3, 10, 11, 12, dan 14.
2. **Kode terbaru berjalan.** Pada *commit* `8122db4` (main, 17 Desember 2026), seluruh 327 uji otomatis lulus, *build* produksi web, *typecheck*, dan *lint* lulus (0 *error*), uji antarmuka Playwright 7 dari 7 lulus, dan konfigurasi Docker Compose valid. Rinciannya di bagian 4.
3. **Kontribusi gempa lebih besar dari yang tampak di *slide*.** Seisra punya dokumen pengujian sendiri (uji fungsional 63/63, *Security Requirement* 52 butir terpenuhi, uji performa p95 80 ms pada 50 pengguna tanpa *error*), *audit log* berantai SHA-256, peninjauan manusia atas kandidat otomatis, dan integrasi langsung dengan Synerra (SSO Keycloak bersama, *feed* gempa ke dasbor cuaca). *Slide* 10 dan 11 belum memuat angka-angka ini.
4. **Ada beberapa klaim teknis di *slide* 10 yang tidak sama dengan kode** (CNN-LSTM, *bandpass* 1 sampai 10 Hz pada prapemrosesan, sumber data "BMKG", jumlah layanan, gambar antarmuka). Usulan teks penggantinya ada di bagian 6 dan 7.

---

## 2. Posisi GEMPA dalam MHEWS

### 2.1 Peta *slide* ke modul GEMPA

| *Slide* | Isi | Peran GEMPA (Seisra) | Bukti di repositori |
|---|---|---|---|
| 1 Judul | *Integrating Earthquake Detection and Weather Intelligence in a Unified Platform* | Bagian *earthquake detection* | `README.md`, `docs/PRD.md` |
| 2 Latar belakang | Tujuan "AI Gempa: deteksi gempa *real-time*"; target prototipe, dokumen pengujian, HKI | Prototipe dan enam dokumen rilis | `docs/rilis/`, `docs/deliverables/`, `tests/results/` |
| 3 Ringkasan capaian | Kartu AI-GEMPA: 20 stasiun, sembilan layanan, Apache Kafka | Alur SeedLink, Kafka, empat *worker* AI | `compose.yaml`, `docs/ARCHITECTURE.md` §2 |
| 4 sampai 5 AI Governance | HOTL/HITL, *audit log* SHA-256, RBAC | Diterapkan juga di Seisra (lihat 3.6) | `services/api/utils/audit.py`, Origin Locator |
| 10 AI untuk Gempa | Alur pemrosesan, antarmuka, kendala magnitudo | Seluruh *slide* ini tentang Seisra | `ai/`, `web/`, `shared/tier-profiles.json` |
| 11 Bukti TKT | "Sembilan layanan terintegrasi, uji unit *pipeline* lolos, latensi sub-menit" | Bukti per modul gempa | `tests/results/20261212-095340/`, dokumen Pengujian |
| 12 Capaian luaran | "Synerra, AI-GEMPA, dan *marketplace* berjalan"; dokumen pengujian | Seisra punya enam dokumen rilis sendiri | `/mnt/project-files/laporan/final/` |
| 13 Mitra | NVIDIA: kolaborasi riset AI pada modul gempa; BMKG: pakar seismologi | Modul gempa | Tidak ada di repositori |
| 14 Peta jalan | Uji operasional terbatas di BMKG (TKT 8, 2027) | Seisra kandidat utama uji operasional | `docs/laporan/2026-12-15-demo-realtime.md` |

### 2.2 Tiga hal yang membuat GEMPA relevan bagi penelitian

1. **Deteksi gempa *real-time* dari aliran data langsung**, bukan simulasi. Aturan repositori melarang keluaran simulasi atau skenario (`AGENTS.md`, PRD D10). Setiap hasil membawa `execution_meta` yang menyebut tier, model, dan alasan bila suatu nilai tidak dapat dihitung.
2. **Tata kelola AI yang sejalan dengan kerangka FATE di *slide* 4 dan 5.** Kandidat gempa otomatis ditandai perlu verifikasi analis, operator dapat mengoreksi *pick* P/S di Origin Locator, setiap aksi tercatat di *audit log* berantai SHA-256, dan peran dipisah dengan RBAC.
3. **Satu platform multi-bahaya bersama Synerra.** Seisra dan Synerra memakai satu *realm* Keycloak (satu sesi login), Synerra menampilkan kartu gempa terkini dari *feed* `GET /feed/autogempa?format=json` milik Seisra, dan Seisra menampilkan cuaca di sekitar lokasi gempa dari Synerra (`docs/ARCHITECTURE.md` §4.10). Integrasi ini mewujudkan kata "*Unified Platform*" pada judul, tetapi belum tampil di *slide* mana pun.

---

## 3. Bagian yang harus dipahami tim

### 3.1 Arsitektur dan alur data

```
Stasiun seismik (SeedLink)
  ke seedlink (replika) ke Redis (waveform terbaru) ke archiver ke /archive (miniSEED, SDS)
  ke Kafka topic waveform_seedlink
      ke p-pick-consumer ke p-pick-lb (nginx) ke p-pick (beberapa replika)  : topic pick
      ke phase-arrival (waktu tiba P dan S)                                  : topic arrival_pick
      ke association (pengelompokan pick antarstasiun)                       : topic cluster
      ke locmag (lokasi, kedalaman, magnitudo)                               : topic event
Hasil disimpan di MongoDB; dasbor menerima event, pick, dan waveform lewat WebSocket.
```

Peramban hanya berbicara dengan satu *origin* (nginx di layanan `web`), yang meneruskan `/api/*` ke REST API FastAPI, `/socket.io/*` ke *waveform live*, `/ws*` ke *event* dan *pick live*, dan `/record-api/*` ke potongan arsip.

**Jumlah layanan, agar konsisten saat ditanya:**

| Cara menghitung | Jumlah | Isi |
|---|---|---|
| Modul kode | 12 | 8 layanan *backend* (`services/`: api, seedlink, archiver, record-stream, fdsn, public-api, flusher, runner) dan 4 *worker* AI (`ai/`: p-pick, phase-arrival, association, locmag) |
| *Container* aplikasi (tanpa infrastruktur dan web) | 18 | termasuk ws-general, ws-waveform, jobs, fdsn-api, p-pick-lb, p-pick-consumer |
| Seluruh *container* profil `all` | 24 | ditambah Kafka, Redis, redis-ai, MongoDB, kafka-init, web |

Angka "sembilan layanan" di *slide* tidak cocok dengan cara hitung mana pun di atas. Lihat saran di bagian 7.

### 3.2 Empat tahap AI dan tier

Setiap tahap punya empat tier: `low`, `medium`, `high`, `extra_high`. *Preset* yang dipilih pengguna: **Hemat** (low), **Standard** (medium, bawaan), **Presisi** (high). Semua parameter tier hanya berasal dari `shared/tier-profiles.json`.

| Tahap | Metode sebenarnya di kode | Keterangan |
|---|---|---|
| Prapemrosesan | Gelombang diinterpolasi ke **20 Hz**, jendela **8 detik** (160 sampel) tiga komponen **Z, N, E**, dinormalisasi dengan konstanta 1000 | `ai/p-pick/service/utils/preprocessing.py`, `tiers.py`. Tidak ada filter *bandpass* pada tahap P-Pick. |
| P-Pick | **AIC** (Akaike *Information Criterion*) sebagai pemicu; tier high dan extra_high menambah konfirmasi **CNN** (`cnnset_8s_20hz_0`) dengan ambang probabilitas 0,5 atau 0,7 | Arsitektur CNN: Conv1D tiga lapis dan SeparableConv1D, blok *squeeze-and-excitation*, lalu blok **Transformer** (*Multi-Head Attention*). Tidak ada lapisan LSTM. |
| Phase Arrival | low: P saja. medium ke atas: **AR picker** ObsPy (STA/LTA dengan model autoregresif) pada pita **1 sampai 9 Hz**; extra_high mencoba tiga pita | Di sinilah STA/LTA dipakai, bukan untuk memvalidasi CNN. |
| Association | medium: jendela waktu 30 detik, radius 500 km, minimal 3 stasiun. high: *grid search* titik sumber lalu **DBSCAN** pada estimasi waktu asal (Vp 7,7 km/s, eps 2 detik, radius 600 km) | DBSCAN berjalan di dimensi waktu asal setelah koreksi jarak, jadi "spasio-temporal" masih tepat secara makna. |
| LocMag | **CNN** dengan arsitektur yang sama, keluaran 5 nilai: dx, dy, kedalaman, magnitudo, *offset* waktu asal. low satu stasiun dengan kedalaman tetap 10 km; high rata-rata berbobot multi-stasiun; extra_high *bootstrap* 20 kali untuk ketidakpastian | `ai/locmag/locmag_consumer.py`. Magnitudo dilaporkan sebagai Mw. |

Status tier: P-Pick high dan extra_high, serta seluruh extra_high tahap lain, berstatus **preview** (`default_status` di `tier-profiles.json`). Tier itu baru menjadi *available* setelah *benchmark* (DESIGN §5.3). Ini termasuk pengembangan lanjutan.

### 3.3 Data stasiun

| Sumber | Isi | Dipakai untuk |
|---|---|---|
| `station_public20.csv` (bawaan `.env.example`) | 20 stasiun SeedLink publik dari 6 negara (EarthScope, GEOFON), antara lain II.KAPI Sulawesi dan PS.JAY Jayapura | Ini asal angka "20 stasiun" di *slide* |
| Uji 15 Desember 2026 | Organisasi demo memantau **36 stasiun**, 34 *online* pada pemeriksaan terakhir; survei menemukan 230 kanal dari 37 stasiun | `docs/laporan/2026-12-15-demo-realtime.md` |
| `station.csv` | Katalog 206 stasiun jaringan IA BMKG | Siap dimuat (`STATION_CSV`), menunggu koneksi ke *server* SeedLink internal BMKG. Integrasi aliran IA BMKG adalah pengembangan lanjutan. |
| `samples/palu-2018-mseed.zip` | Rekaman Mw 7,5 Palu 2018 dari 5 stasiun GE | Workbench dan uji e2e |

### 3.4 Latensi: apa yang sudah terukur

| Ukuran | Nilai | Sumber |
|---|---|---|
| Umur sampel di Redis, 5 stasiun, 305 pengukuran | median 6,9 sampai 9,3 detik; P95 13,0 detik; 305/305 di bawah ambang 60 detik | demo 15 Des, Tahap 1 |
| Pick P pertama sampai asosiasi tersimpan (1 kejadian, Kimberley) | sekitar 29 detik (22:48:33,76 sampai 22:49:03 WIB) | demo 15 Des, Tahap 2 |
| Pick P pertama sampai kandidat lokasi tersimpan | sekitar **50 detik** (22:48:33,76 sampai 22:49:24 WIB) | demo 15 Des, Tahap 2 |

Klaim "< 1 menit" di *slide* didukung oleh satu kejadian uji, bukan statistik banyak kejadian. Uji latensi *end-to-end* berulang (p50 dan p95 dari banyak kejadian) termasuk pengembangan lanjutan.

### 3.5 Hasil pengujian resmi Seisra v1.0

| Dokumen | Hasil | Sumber |
|---|---|---|
| Pengujian Fungsional | 63 test case, 63 lulus (100%) | `laporan/final/Pengujian-Fungsional-Seisra-v1.0.docx` |
| Uji e2e Workbench dan data *live* | 78 dari 78 pemeriksaan lulus (run 20261212-095340, kelima *preset* termasuk Custom) | `tests/results/20261212-095340/summary.md` |
| Pengujian Performa (k6) | 50 pengguna serentak: 69.006 permintaan, p95 80 ms, *error* 0,00%. WebSocket: 100 dari 100 klien tersambung, p95 koneksi 36 ms | `tests/results/20261211-213926/perf` |
| *Security Requirement Checklist* | 52 butir bernilai V (terpenuhi) | `laporan/final/Security-Requirement-Seisra-v1.0.docx` |
| SSO Keycloak | 22 dari 22 pemeriksaan lulus | `tests/results/20261211-172411` |

Catatan: angka "70/70" dan "51/51" pada *slide* 3 dan 11 adalah milik Synerra, bukan Seisra.

### 3.6 Keselarasan dengan AI Governance (*slide* 4 dan 5)

| Kontrol di *slide* | Wujud di Seisra |
|---|---|
| Pengawasan manusia (HITL) | Kandidat gempa otomatis wajib diverifikasi analis; operator mengoreksi *pick* P/S dan meninjau lokasi di Origin Locator |
| *Audit log* SHA-256 | `services/api/utils/audit.py`: *append-only*, setiap entri menyimpan *hash* entri sebelumnya, `verify_chain` mendeteksi perubahan |
| RBAC | Empat peran: superadmin, org_admin, operator, viewer; isolasi data per organisasi |
| Transparansi | `execution_meta` di setiap hasil: tier, model, latensi, dan daftar nilai yang tidak dapat dihitung beserta alasannya |
| *Fallback* berlabel | Bila kredit habis, *lane* turun ke tier low dengan maksimal 5 stasiun, dan hal itu tercatat |
| Keamanan akun | *Lockout* 15 menit setelah 5 gagal login, riwayat 3 *password*, *logout* otomatis 30 menit |

### 3.7 Kendala magnitudo gempa besar

*Slide* 10 menyebut M7,7 NTT terbaca 4,9. Repositori tidak menyimpan catatan uji kejadian ini, jadi tim perlu menyiapkan buktinya (tanggal, stasiun, keluaran LocMag). Penjelasan teknis yang sesuai kode:

- LocMag hanya melihat **8 detik** gelombang pada 20 Hz. Untuk gempa besar, proses patahan berlangsung puluhan detik, sehingga amplitudo dalam 8 detik pertama belum mencerminkan ukuran gempa. Ini dikenal sebagai **saturasi magnitudo** pada metode peringatan dini berbasis jendela pendek.
- Data latih model didominasi gempa kecil sampai sedang, sehingga keluaran regresi cenderung tertarik ke rentang itu.
- Stasiun yang jauh dan sedikit memperbesar ketidakpastian.

Arah pengembangan lanjutan yang masuk akal: jendela lebih panjang atau magnitudo yang diperbarui seiring waktu, magnitudo berbasis amplitudo perpindahan (Pd) atau τc, model khusus magnitudo besar, penambahan stasiun dekat sumber, dan pelaporan ketidakpastian (tier extra_high sudah menyediakan *bootstrap*).

---

## 4. Verifikasi: kode benar-benar berjalan

Dijalankan pada 17 Desember 2026 di lingkungan Linux terisolasi, pada *commit* `8122db4` (hasil `git pull` terbaru dari main).

| Pemeriksaan | Perintah | Hasil |
|---|---|---|
| Uji API | `pytest services/api` (Python 3.10) | **189 lulus** |
| Uji *worker* AI | `pytest ai` | **87 lulus** (satu uji sengaja membuat proses anak *crash* untuk memastikan *worker* tetap hidup) |
| Uji runner Workbench | `pytest services/runner/tests` | **23 lulus** |
| Uji SeedLink | `pytest services/seedlink/tests` | **10 lulus** |
| Uji archiver | `pytest services/archiver/tests` | **7 lulus** |
| Uji public-api | `pytest services/public-api/tests` | **6 lulus** |
| Uji record-stream | `pytest services/record-stream/tests` | **5 lulus** |
| **Total uji otomatis** | | **327 lulus, 0 gagal** |
| *Build* produksi web | `npm run build` | Lulus (peringatan ukuran *chunk* 2 MB, bukan *error*) |
| *Typecheck* | `vue-tsc --noEmit` | Lulus, 0 *error* |
| *Lint* | `eslint src/**/*.{ts,vue}` | 0 *error*, 32 peringatan (`any` eksplisit) |
| Uji antarmuka | `tests/ui/ui_check.py` (Playwright, *build preview*) | **7 dari 7 lulus**: pengalihan ganti *password*, pembatasan peran operator dan viewer, peringatan dan *logout* otomatis |
| Kompilasi Python | `python -m compileall services ai` | Lulus |
| Konfigurasi Docker | `docker compose config -q` (dengan salinan `.env.example`) | Valid; profil `all` berisi 24 layanan |

### Yang tidak dapat diverifikasi dari sini

| Hal | Alasan | Bukti pengganti |
|---|---|---|
| Menjalankan seluruh *stack* Docker | Lingkungan ini tidak punya *daemon* Docker | Run rilis di *server* riset (`tests/results/20261212-095340`, 78/78) |
| Inferensi TensorFlow sungguhan | Uji AI memakai *stub* TensorFlow; model `.h5` hanya diperiksa strukturnya | e2e di *server* menghasilkan *event* pada tier Standard, Presisi, dan Ekstra |
| Aliran SeedLink *live* dan latensi | Jaringan lingkungan ini hanya mengizinkan *host* tertentu | Demo 15 Desember (bagian 3.4) |
| Aplikasi resmi https://seisra.multihazard.site/ | Tidak dapat diakses dari lingkungan ini | Perlu dicek manual sebelum presentasi |
| Kejadian M7,7 NTT | Tidak ada data atau log di repositori | Tim menyiapkan bukti sendiri |
| Akurasi terhadap katalog resmi | Belum ada uji *benchmark* | Pengembangan lanjutan |

### Cara menjalankan ulang

```bash
git pull origin main
cp .env.example .env                        # isi JWT_SECRET_KEY dan INITIAL_ADMIN_PASSWORD
docker compose --profile all up -d --build  # aplikasi di http://localhost:8080

cd web && npm ci && npm run dev:preview     # antarmuka saja dengan data contoh, tanpa backend

uv venv -p 3.10 .venv-api && uv pip install --python .venv-api -r services/api/requirements-dev.txt
cd services/api && ../../.venv-api/bin/python -m pytest -q
uv venv -p 3.10 .venv-ai && uv pip install --python .venv-ai -r ai/requirements-test.txt
.venv-ai/bin/python -m pytest -q ai
# seedlink dan archiver perlu tambahan: docker==7.1.0 filelock rocketry pydantic==1.10.10 natsort
```

---

## 5. Klaim *slide* dibandingkan dengan kode

| No | Klaim di *slide* | Kondisi di kode | Status |
|---|---|---|---|
| 1 | 20 stasiun seismik (*slide* 3, 10) | 20 stasiun publik bawaan; uji 15 Des memantau 36 | Benar, tetapi sudah usang |
| 2 | Sembilan layanan mikro (*slide* 3, 10, 11) | 12 modul, 18 *container* aplikasi, 24 *container* total | Perlu diselaraskan |
| 3 | Latensi proses < 1 menit | Sekitar 50 detik dari pick pertama ke kandidat, satu kejadian | Benar, sebutkan dasarnya |
| 4 | miniSEED ke 20 Hz, komponen Z/N/E | Sesuai | Benar |
| 5 | *Bandpass* 1 sampai 10 Hz pada prapemrosesan | P-Pick tanpa *bandpass*; Phase Arrival memakai pita 1 sampai 9 Hz | Perlu dikoreksi |
| 6 | CNN-1D dan CNN-LSTM | CNN-1D dengan blok Transformer (*attention*), tanpa LSTM | Perlu dikoreksi |
| 7 | Divalidasi STA/LTA dan AIC | AIC memicu, CNN mengonfirmasi; STA/LTA dipakai Phase Arrival | Perlu dirapikan |
| 8 | DBSCAN spasio-temporal | DBSCAN pada waktu asal setelah *grid search* lokasi (tier high) | Benar |
| 9 | Regresi *deep neural* dari gelombang tiga komponen | CNN, 5 keluaran termasuk magnitudo | Benar |
| 10 | Gambar "Antarmuka Pemantauan" | Gambar desain lama dengan teks contoh ("Data type", "Value") | Perlu diganti |
| 11 | "Berjalan di server riset dengan data BMKG" (*slide* 11) | Data *live* dari jaringan publik internasional; katalog BMKG siap, integrasi aliran IA pengembangan lanjutan | Perlu dirapikan |
| 12 | Bukti gempa "uji unit *pipeline* lolos" | Ada FT 63/63, e2e 78/78, 327 uji otomatis, performa, *security* | Terlalu merendah |

---

## 6. Saran perbaikan *slide* bagian gempa

### 6.1 *Slide* 10 (AI-GEMPA: Deteksi Gempa *Real-Time*)

1. **Judul kecil.** Ganti "Purwarupa *event-driven microservices* berbasis Apache Kafka, bersama NVIDIA" menjadi "Seisra: purwarupa *event-driven* berbasis Apache Kafka, bersama NVIDIA" agar nama aplikasi sama dengan dokumen rilis dan URL resmi.
2. **Kartu angka.** Usulan isi:
   - "36 stasiun dipantau (uji 15 Des 2026; 20 stasiun publik bawaan)" atau cukup "36 stasiun".
   - "12 layanan (8 *backend*, 4 *worker* AI)" menggantikan "9 layanan mikro".
   - "± 50 dtk dari *pick* P pertama ke kandidat gempa" menggantikan "< 1 mnt latensi proses", atau tetap "< 1 mnt" dengan catatan kaki "uji *live* 15 Des 2026".
3. **Kotak Alur Pemrosesan, teks pengganti:**
   - 1 · Prapemrosesan: "miniSEED ke 20 Hz, jendela 8 detik, komponen Z/N/E".
   - 2 · *Picking* fase P/S: "AIC memicu kandidat, CNN-1D dengan *attention* mengonfirmasi P; fase S dengan STA/LTA-AR pada 1 sampai 9 Hz".
   - 3 · Asosiasi fase: tetap, boleh ditambah "minimal 3 stasiun".
   - 4 · Hiposenter dan magnitudo: "CNN regresi dari gelombang tiga komponen; empat tier dari Hemat sampai Ekstra".
4. **Gambar antarmuka.** Gambar sekarang adalah desain lama dan masih berisi teks contoh, sehingga terlihat belum jadi. Ganti dengan tangkapan layar Seisra sungguhan, misalnya `docs/screenshots/home-dark.webp` (dasbor) atau `events.webp` (peta gempa), atau tangkapan layar dari https://seisra.multihazard.site/. Keterangan "Desain tampilan: Trace, Map, Event, dan Config View" diganti "Dasbor Seisra: Beranda, Gempa, Stasiun, Trace, Origin Locator, Workbench".
5. **Kotak Kendala.** Usulan teks: "Pengembangan lanjutan: magnitudo gempa besar masih tersaturasi karena model membaca 8 detik awal gelombang (contoh M7,7 NTT terbaca 4,9). Rencana: magnitudo yang diperbarui seiring waktu, model khusus gempa besar, dan penambahan stasiun dekat sumber." Pastikan tim punya bukti kejadian NTT bila ditanya penguji.
6. **Tambahkan satu baris tata kelola** (opsional): "Kandidat otomatis diverifikasi analis di Origin Locator; jejak keputusan di *audit log* SHA-256." Ini menghubungkan gempa dengan pilar AI Governance.

### 6.2 *Slide* 3 (Ringkasan Capaian)

- Kartu AI-GEMPA: ganti "dari 20 stasiun seismik; sembilan layanan" sesuai angka di 6.1.
- Angka besar "70/70 uji fungsional" dan "51/51 checklist keamanan" adalah milik Synerra. Tambahkan label "Synerra" atau tampilkan juga angka Seisra (63/63 dan 52 butir), agar penguji tidak mengira angka itu mencakup modul gempa.

### 6.3 *Slide* 11 (TKT 7: Prototipe Teruji)

- Isi kotak "Gempa · AI-GEMPA" dengan bukti nyata: "Uji fungsional 63/63, e2e 78/78, 327 uji otomatis, 50 pengguna serentak p95 80 ms tanpa *error*, *Security Requirement* 52 butir terpenuhi."
- Kalimat kanan atas "berjalan di *server* riset dengan data BMKG": untuk modul gempa, usulan "dengan data seismik *real-time* jaringan publik di Indonesia dan sekitarnya serta rekaman gempa Palu 2018". Integrasi aliran stasiun IA BMKG disebut sebagai pengembangan lanjutan di *slide* 14.

### 6.4 Tambahan yang memperkuat "*Unified Platform*"

Belum ada *slide* yang menunjukkan bahwa gempa dan cuaca benar-benar tersambung. Satu kotak kecil di *slide* 3, 6, atau 10 cukup: "Seisra dan Synerra: satu login Keycloak, kartu gempa terkini di dasbor Synerra, dan cuaca di sekitar episenter di Seisra."

### 6.5 *Slide* 14 (Peta Jalan)

Tambahkan butir khusus gempa pada kolom 2027 · TKT 8: "Integrasi aliran stasiun IA BMKG, *benchmark* akurasi terhadap katalog resmi, dan perbaikan magnitudo gempa besar."

---

## 7. Daftar pengembangan lanjutan modul gempa

1. Integrasi aliran SeedLink jaringan IA BMKG (katalog 206 stasiun sudah tersedia di `services/seedlink/data/station.csv`).
2. *Benchmark* akurasi deteksi, lokasi, dan magnitudo terhadap katalog resmi, lalu menaikkan tier *preview* menjadi *available*.
3. Perbaikan magnitudo gempa besar (bagian 3.7).
4. Uji latensi *end-to-end* berulang dan uji ketahanan jangka panjang.
5. Dukungan kanal EH dan stasiun tambahan yang belum lolos survei.
6. Pemecahan *bundle* web (2 MB) agar halaman pertama lebih cepat dimuat.

---

## 8. Rujukan

| Berkas | Isi |
|---|---|
| `README.md`, `AGENTS.md` | Gambaran aplikasi dan aturan kerja |
| `docs/ARCHITECTURE.md` | Alur data, layanan, integrasi Synerra (§4.10) |
| `docs/DESIGN.md` §5 | Algoritma tiap tier |
| `shared/tier-profiles.json` | Parameter tier |
| `docs/laporan/2026-12-15-demo-realtime.md` | Uji *live* 15 Desember 2026 |
| `tests/results/` | Bukti uji rilis di *server* riset |
| `/mnt/project-files/laporan/final/` | Enam dokumen rilis final Seisra v1.0 |
