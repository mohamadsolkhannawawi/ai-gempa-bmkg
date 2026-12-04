# Rencana Pengembangan Seisra: Modular AI Pipeline, Tiered Subscription, & Multi-User Platform

Dokumen ini merangkum arsitektur target, strategi implementasi bertahap, desain diferensiasi respons antar-tier (saat model AI fisik masih dalam pengembangan), alur input stasiun dan data seismik, manajemen pengguna, serta rancangan antarmuka (UI/UX) yang selaras dengan tema **Seisra** (`seisra` / `seisra-dark`).

---

## 1. Latar Belakang & Kondisi Sistem Saat Ini

Berdasarkan kode saat ini di repositori `ai-gempa-bmkg` (Seisra):

- **Frontend (`web/`)**: Vue 3 + TypeScript + Tailwind CSS + DaisyUI dengan dua tema resmi di `web/tailwind.config.js` (`seisra` light dan `seisra-dark` dark), komponen desain bersama di `web/src/style.css` (`.app-card`, `.app-page`, `.app-segmented`, `.app-table`, `.app-dl`), dan halaman konfigurasi di `web/src/domain/config-view/` (`/config/user`, `/config/station`, `/config/pipeline`).
- **Backend (`services/api/`)**: FastAPI + MongoDB (`sispro-tews`) + Redis + Kafka. Sudah memiliki autentikasi JWT (`routes/user_routes.py`), manajemen stasiun (`routes/station_routes.py`), dan kerangka awal katalog pipeline (`routes/pipeline_routes.py`).
- **AI Pipeline (`ai/`)**: Terdiri dari 4 tahap terpisah yang berkomunikasi lewat Kafka & Redis:
  1. `ai/p-pick/` (saat ini memuat 1 model TF fisik: `models/cnnset_8s_20hz_0.h5`)
  2. `ai/phase-arrival/` (`phase-arrival_consumer.py`)
  3. `ai/association/` (`association_consumer.py`)
  4. `ai/locmag/` (saat ini memuat `models/cnnset_locmag_new.h5`, `minmax_scaler_new.joblib`, `th_mag.joblib`)
- **Gap Utama Saat Ini**:
  - `pipeline_routes.py` baru menyimpan konfigurasi ke koleksi `pipeline_config`, namun worker AI (`ai/*`) **belum membaca** konfigurasi user/tier tersebut saat inferensi.
  - Belum ada sistem **pemilihan fase parsial** (skip/enable stage), **model tiering + pricing/subscription**, **input data batch/offline untuk pengujian**, maupun **multi-tenant / user preference** antara mode *Default* dan *Custom*.

---

## 2. Konsep Produk: Modular Pipeline & Tiered Subscription

Sistem dirancang menyerupai model langganan AI modern (seperti paket pada ChatGPT / Gemini / Claude), dengan dua prinsip utama:

1. **Zero-Friction Default (Langsung Siap Pakai)**
   - Saat pertama kali login atau membuat workspace baru, sistem otomatis mengaktifkan **Default Operational Preset** (seluruh fase aktif dari awal sampai akhir: `P-Pick → Phase Arrival → Association → LocMag` dengan tier standar).
   - Total estimasi biaya dan spesifikasi model sudah terlihat jelas di awal tanpa pengguna wajib mengatur apa pun.
2. **Modular Custom Builder (Bayar Sesuai Kebutuhan & Budget)**
   - Pengguna dapat **mengaktifkan atau menonaktifkan fase** tertentu (tidak harus full end-to-end).
   - Untuk setiap fase yang aktif, pengguna dapat memilih **Tier Kualitas Model** (`Low`, `Medium`, `High`, `Extra High`) sesuai akurasi yang dibutuhkan dan anggaran.
   - Harga dihitung secara transparan dan *real-time* di backend dan frontend.

### 2.1 Struktur Fase Pipeline & Aturan Alur (Flow Dependency)

Setiap fase memiliki input, output, dan dependensi yang harus divalidasi oleh compiler pipeline (`POST /api/v1/pipeline/compile`):

| Urutan | Fase | Input | Output | Wajib / Opsional |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **P-Pick** (`p_pick`) | Waveform kontinu (SeedLink / Upload miniSEED / FDSN) | Timestamp pick P & confidence (`pick`) | Opsional jika input sudah berupa daftar pick eksternal; Wajib untuk raw waveform |
| **2** | **Phase Arrival** (`phase_arrival`) | Waveform window + Pick awal (`arrival_waveform`) | Waktu tiba P & S yang lebih presisi (`arrival_pick`) | Opsional (jika dimatikan, `LocMag` menggunakan pick P kasar atau hanya mengolah cluster) |
| **3** | **Association** (`association`) | Kumpulan pick lintas stasiun (`pick`) | Event cluster kandidat gempa (`cluster`) | Wajib jika ingin membentuk event otomatis dari multi-stasiun |
| **4** | **LocMag** (`locmag`) | Cluster (`cluster`) + Arrival (`arrival_pick`) | Lokasi episenter, kedalaman, magnitudo, & error bounds (`event`) | Opsional (jika dimatikan, output berhenti di daftar cluster / deteksi anomali stasiun) |

**Contoh Skenario Alur yang Didukung:**
- **Flow A — Full End-to-End (Default)**: `P-Pick → Phase Arrival → Association → LocMag` (Menghasilkan katalog gempa lengkap + peta episenter + Origin Locator).
- **Flow B — Early Trigger / Monitoring Pick Saja**: `P-Pick` saja (Untuk user yang hanya butuh deteksi sinyal awal per stasiun tanpa inversi lokasi).
- **Flow C — Station Clustering Only**: `P-Pick → Association` (Menghasilkan cluster deteksi gempa tanpa kalkulasi magnitudo/LocMag).
- **Flow D — Rapid LocMag**: `P-Pick → Association → LocMag` tanpa `Phase Arrival` refinement (lebih cepat & hemat biaya, akurasi kedalaman/S-wave lebih rendah).
- **Flow E — Post-Pick Analysis**: User mengunggah/mengirim data pick atau cluster, lalu hanya menyalakan `Phase Arrival → LocMag` atau `LocMag` saja.

> **Aturan Validasi Compiler**: Jika pengguna mematikan fase prasyarat tanpa menyediakan sumber input alternatif (mis. menyalakan `LocMag` padahal `Association` mati dan tidak ada input `cluster` manual), UI & API menampilkan peringatan validasi dan menonaktifkan tombol aktivasi hingga alur valid.

---

## 3. Matriks Tier Model & Sistem Harga (Subscription)

Setiap fase menyediakan 4 level kualitas model (ditambah opsi `Disabled / Skip` untuk fase opsional):

| Tier | Target Penggunaan | Karakteristik Model & Komputasi | Dampak pada Kualitas Output | Faktor Biaya (Unit/Bulan)* |
| :--- | :--- | :--- | :--- | :--- |
| **Low** (`low`) | Pemantauan dasar, edukasi, budget minimal | Heuristik klasik / model ringan CPU (`STA/LTA`, `DBSCAN` dasar, `Geiger` cepat) | Latensi sangat rendah, cocok event besar, noise rejection terbatas, tanpa *uncertainty detail* | `1x` (Termasuk paket Starter) |
| **Medium** (`medium`) | Operasional standar regional | CNN ringan (`cnnset_8s_20hz_0.h5`), clustering standar, LocMag 1D standar | Keseimbangan recall & presisi, P+S dasar, cocok untuk **Default Preset** | `2x` |
| **High** (`high`) | Jaringan padat, deteksi gempa kecil/mikro | Deep Learning / Transformer-grade, `GaMMA` / `PyOcto` tuning rapat, LocMag multi-iterasi | Recall tinggi pada SNR rendah, S-wave refinement, error ellipsoid (`ERH/ERZ`) | `4x` |
| **Extra High** (`extra_high`) | Riset presisi tinggi, analisis pasca-gempa kritikal | Ensemble / multi-station attention + 3D velocity refinement | Confidence terkalibrasi, false-positive minimal, residual per stasiun & confidence interval penuh | `7x` |

*\*Angka pengali di atas disimpan sebagai konfigurasi katalog di database (`pricing_catalog`), bukan hardcoded di frontend.*

### 3.1 Formula Kalkulasi Harga Transparan

Total biaya langganan dihitung oleh service pricing terpusat di backend (`PricingService`) agar estimasi frontend dan tagihan backend selalu identik:

$$\text{Total Biaya Bulanan} = \text{Base Platform Fee} + \sum_{s \in \text{ActiveStages}} \text{StageBasePrice}(s, \text{tier}_s) + \text{StationQuotaFee}(N_{\text{stations}}, \text{tier}_{\max})$$

- **Paket Default Preset** yang langsung tersedia di halaman awal:
  1. **Starter Monitoring** (Semua fase `Low`, maks. 10 stasiun) — *Biaya tampil di awal*
  2. **Seisra Standard (Default Recommended)** (`P-Pick: Medium`, `Phase Arrival: Medium`, `Association: Medium`, `LocMag: Medium`, maks. 25 stasiun) — *Aktif otomatis untuk user baru*
  3. **BMKG Precision Pro** (Semua fase `High`, maks. 50 stasiun)
  4. **Custom Builder** (User bebas toggle On/Off per fase & pilih tier masing-masing)

---

## 4. Strategi Diferensiasi Respons Saat Model AI Fisik Belum Lengkap

Pada tahap pengembangan saat ini, model TensorFlow fisik baru tersedia sebagian (`cnnset_8s_20hz_0.h5` untuk `p-pick` dan `cnnset_locmag_new.h5` untuk `locmag`). Agar **backend dan frontend benar-benar memberikan perilaku, output data, metrik, dan tampilan yang berbeda untuk setiap kombinasi fase dan tier**, diterapkan arsitektur **Tiered Inference Strategy Engine** berikut:

### 4.1 Prinsip Utama: Tidak Boleh Sekadar Mengganti Label UI

Setiap pilihan tier dan alur fase harus mengubah **perilaku pemrosesan aktual** di backend melalui 4 mekanisme terukur:

#### A. Parameterized Execution Profile per Tier (Mengubah Perilaku Algoritma & Model)
Setiap model/worker menerima objek `execution_profile` yang diturunkan dari tier pilihan user:

1. **Fase 1 — `P-Pick` (`ai/p-pick/service/pick_service.py`)**:
   - **`low`**: Menjalankan detector ringan (`STA/LTA` / threshold CNN ketat `prob >= 0.85`), hanya kanal vertikal `Z` (`BHZ/HHZ`), step window lebih jarang -> menghasilkan jumlah pick lebih sedikit (hanya sinyal kuat), latensi tercepat, tidak ada estimasi *pick uncertainty*.
   - **`medium`**: Menjalankan `cnnset_8s_20hz_0.h5` dengan threshold standar (`prob >= 0.65`), window overlap 50% -> jumlah pick seimbang, menyertakan `confidence` dan `snr_db`.
   - **`high`**: Menjalankan `cnnset_8s_20hz_0.h5` + multi-window sliding overlap 75% + bandpass filter adaptif (`prob >= 0.48`) -> menangkap gempa bermagnitudo kecil/jarak jauh (jumlah pick lebih banyak), menyertakan `pick_quality` (`A/B/C`).
   - **`extra_high`**: Multi-pass consensus inference (kombinasi filter frekuensi ganda + voting antar-window + 3-component check `Z/N/E`) -> presisi paling tinggi, false-positive paling rendah, menyertakan `uncertainty_sec` dan `spectral_snr`.

2. **Fase 2 — `Phase Arrival` (`ai/phase-arrival/phase-arrival_consumer.py`)**:
   - **`low`**: Hanya konfirmasi P-arrival sederhana (`S-pick` tidak dihitung / null).
   - **`medium`**: Deteksi P + estimasi S-wave standar (berdasarkan rasio `Vp/Vs` & amplitude envelope).
   - **`high`**: Refinement P & S menggunakan analisis polarisasi 3-komponen + S-P time consistency check.
   - **`extra_high`**: Sub-sample cross-correlation refinement + `wadati_residual` + interval kepercayaan waktu tiba (`dt_p`, `dt_s`).

3. **Fase 3 — `Association` (`ai/association/association_consumer.py`)**:
   - **`low`**: Clustering cepat dengan radius spasial/waktu longgar dan `min_stations >= 5` -> hanya event besar lintas banyak stasiun yang terasosiasi.
   - **`medium`**: Asosiasi standar dengan `min_stations >= 4` dan travel-time table 1D regional.
   - **`high`**: Travel-time grid association resolusi tinggi (`min_stations >= 3` dengan validasi azimuth gap) -> event lokal kecil ikut terasosiasi.
   - **`extra_high`**: Probabilistic association dengan outlier station pruning + perhitungan `azimuth_gap`, `rms_residual`, dan `association_score`.

4. **Fase 4 — `LocMag` (`ai/locmag/locmag_consumer.py`)**:
   - **`low`**: Estimasi koordinat & magnitudo cepat (`cnnset_locmag_new.h5` single-pass, kedalaman dibulatkan/fixed depth fallback) tanpa error ellipsoid.
   - **`medium`**: Estimasi standar `cnnset_locmag_new.h5` dengan scaling `minmax_scaler_new.joblib` + `station_magnitude` rata-rata.
   - **`high`**: Refinement lokasi iteratif menggunakan residual bobot stasiun + output `erh_km`, `erz_km`, dan `mag_uncertainty`.
   - **`extra_high`**: Multi-perturbation / ensemble confidence estimation (menjalankan beberapa perturbasi bootstrap pada pick stasiun untuk menghasilkan **peta error ellipsoid**, `confidence_level`, serta peringkat kontribusi/residual tiap stasiun).

#### B. Dynamic Stage Gating (Pemangkasan Alur Nyata di Pipeline)
- Setiap job/stream membawa metadata `pipeline_spec` (`enabled_stages`, `stage_tiers`, `user_id`, `run_id`).
- Jika suatu fase **dimatikan** oleh user:
  - Worker fase tersebut **melewati pemrosesan** dan langsung meneruskan status `stage_status: "skipped"` (atau pipeline berhenti di fase terakhir yang aktif).
  - Data hasil yang disimpan ke MongoDB (`pick`, `arrival`, `cluster`, `event`) hanya berisi field/koleksi dari fase yang benar-benar dijalankan.
  - Di frontend, halaman terkait (mis. `Origin Locator` atau panel `Magnitude`) mendeteksi status `skipped` tersebut dan menampilkan **State Terkunci / Disabled Stage** sesuai paket yang dipilih, bukan data kosong palsu.

#### C. Kontrak `execution_meta` di Setiap Response API & WebSocket
Semua endpoint hasil (`/api/v1/pick/*`, `/api/v1/cluster/*`, `/api/v1/event/*`, `/api/v1/runs/*`) wajib menyertakan blok metadata standar:

```json
{
  "execution_meta": {
    "run_id": "run_20261204_001",
    "mode": "custom",
    "preset_name": "Custom Pipeline",
    "stages_executed": ["p_pick", "association"],
    "stages_skipped": ["phase_arrival", "locmag"],
    "tiers": {
      "p_pick": "high",
      "association": "medium"
    },
    "metrics": {
      "latency_ms": 412,
      "picks_detected": 14,
      "clusters_formed": 2,
      "avg_confidence": 0.89,
      "estimated_run_cost": 0.045
    },
    "model_variants": {
      "p_pick": "cnnset_8s_20hz_0+multiwindow_v1[high]",
      "association": "traveltime_cluster_v1[medium]"
    }
  }
}
```

#### D. Model Provider Adapter Pattern (Siap Swap ke Model Nyata)
Di masing-masing service `ai/*`, buat interface abstrak `BaseStageModelAdapter`:
- Saat ini adapter untuk `high` / `extra_high` memanggil model yang tersedia + parameter/post-processing khusus tier tersebut (dan menandai `adapter_mode: "calibrated_profile"` di log/telemetry internal).
- Ketika file model baru (mis. `eqtransformer_high.onnx`, `phasenet_medium.h5`, `nonlinloc_3d`) selesai dilatih, tim AI cukup menambahkan implementasi adapter baru di registry tanpa mengubah API backend maupun kode frontend.

---

## 5. Manajemen Pengguna, Autentikasi, & Setting User

Mengembangkan sistem user yang sudah ada (`services/api/routes/user_routes.py`, `services/api/services/user_service.py`) agar mendukung multi-user dan personalisasi pipeline:

### 5.1 Struktur Role & Hak Akses (RBAC)

| Role | Hak Akses Utama |
| :--- | :--- |
| **`superadmin`** | Mengelola semua akun user, katalog model & harga tier, kuota sistem global, serta memantau seluruh aktivitas. |
| **`org_admin`** *(baru)* | Mengelola operator dalam organisasinya/regionnya, mengatur paket subscription workspace, mengelola daftar stasiun, dan melihat ringkasan billing. |
| **`operator`** *(pengganti/penjelas role user biasa)* | Login, memilih mode **Default** atau **Custom** (dalam batas izin paket), memasukkan stasiun/data uji, dan menganalisis hasil di Dashboard & Origin Locator. |
| **`viewer`** *(baru)* | Akses read-only untuk memantau peta gempa, waveform, dan katalog event tanpa bisa mengubah pipeline atau mengedit pick. |

### 5.2 Alur Registrasi, Login, & Onboarding

1. **Login (`POST /api/v1/user/login`)**:
   - Tetap menggunakan JWT (`HS256`), dengan payload token yang diperkaya: `sub`, `user_id`, `role`, `org_id`, dan `active_plan_id`.
   - Response `/api/v1/user/me` mengembalikan profil user + **konfigurasi pipeline aktif miliknya** (`pipeline_preference`: `default` atau `custom`) + **kuota stasiun & ringkasan paket**.
2. **Registrasi / Onboarding (`POST /api/v1/user/signup` atau Admin Create)**:
   - Mendukung pembuatan akun oleh `superadmin`/`org_admin` maupun alur pendaftaran mandiri (opsional dapat di-toggle melalui env `ALLOW_SELF_SIGNUP`).
   - User baru otomatis mendapat **Default Operational Preset** (`Standard`) dan akses ke himpunan stasiun default agar dashboard langsung terisi data tanpa layar kosong.
3. **User Settings (`Default` vs `Custom`)**:
   - Disimpan di koleksi `user_pipeline_profiles` (terpisah per `user_id` / `org_id`, tidak lagi satu dokumen global tunggal seperti `pipeline_config` saat ini):
     - `mode`: `"default" | "custom"`
     - `default_preset_id`: `"starter" | "standard" | "precision_pro"`
     - `custom_config`: konfigurasi per-fase (`enabled: bool`, `tier: "low" | "medium" | "high" | "extra_high"`)
     - `active_station_ids`: daftar stasiun yang dipantau oleh user/workspace tersebut
     - `billing_summary`: estimasi biaya bulanan terkini + status kuota.

---

## 6. Alur Input Stasiun & Input Data yang Diolah

### 6.1 Bagaimana User Memasukkan Stasiun

Sesuai struktur data di `services/api/routes/station_routes.py` dan `web/src/domain/config-view/station-form/station-form.vue`, user memiliki **3 cara** memasukkan stasiun di menu **Config → Stasiun**:

1. **Pilih dari Katalog Stasiun Terdaftar (BMKG / GEOFON / Public20)**
   - Memanfaatkan data stasiun yang sudah di-seed (`station_public20.csv`, `station_indonesia.csv`, `station_geofon.csv`).
   - User cukup mencentang stasiun yang ingin diaktifkan di peta atau tabel, dengan indikator kuota stasiun (mis. `12 / 25 stasiun terpakai`).
2. **Tambah Stasiun Manual via Form**
   - Field input: `name`, `code` (mis. `JAGI`), `network` (`IA` / `GE`), `channel` (`BHZ`, `BHN`, `BHE`, `HHZ`, dll.), `latitude`, `longitude`, `elevation`, `server_seedlink`, dan `server_fdsn`.
   - Dilengkapi tombol **Test Koneksi SeedLink/FDSN** sebelum simpan agar user tahu stream stasiun benar-benar hidup.
3. **Bulk Import Stasiun (CSV / FDSN StationXML)**
   - Upload file `.csv` (kolom standar sesuai `station.csv`) atau impor dari endpoint FDSN `/fdsnws/station/1/query` dengan preview validasi koordinat & deteksi duplikat sebelum disimpan.

### 6.2 Data Apa Saja yang Diolah & Bagaimana User Memasukkannya

Saat ini sistem hanya mengambil stream SeedLink secara global di latar belakang. Untuk mendukung eksperimen multi-tier dan kebutuhan pengguna nyata, sistem akan mendukung **3 jalur input data**:

| Sumber Data | Format / Protokol | Cara User Memasukkan | Kapan Digunakan |
| :--- | :--- | :--- | :--- |
| **1. Live Real-Time Stream** | SeedLink (`miniSEED` real-time 20Hz–100Hz, kanal `BH*/HH*/SH*`) | User memilih/menambah stasiun aktif di Config → Stasiun, lalu mengaktifkan *Live Monitoring* | Operasional pemantauan gempa 24/7 secara real-time |
| **2. Batch File Upload (Baru)** | `.mseed` / `.miniseed`, `.sac`, atau arsip `.zip` berisi multi-stasiun + opsional file `stations.csv` | Drag-and-drop di halaman **Data Workbench / Uji Pipeline**, pilih konfigurasi pipeline/tier, lalu klik **Jalankan Analisis** | Pengujian, riset, replay kejadian gempa historis, atau membandingkan hasil tier `Low` vs `High` pada file yang sama |
| **3. FDSN Time-Window Query (Baru)** | Request rentang waktu (`start_time`, `end_time`) + daftar stasiun dari server FDSN / `/archive` lokal | Form pemilih tanggal/jam & stasiun di Workbench | Mengambil ulang rekaman gempa masa lalu dari `/archive` atau server FDSN eksternal untuk diproses ulang dengan tier lebih tinggi |

**Alur Pemrosesan Data Upload / Replay (Sandbox Isolation):**
- Data dari *Batch Upload* atau *FDSN Replay* diberi `run_id` terpisah (koleksi `analysis_runs` / flag `source_type: "sandbox"`), sehingga **tidak mencemari katalog gempa operasional real-time** dan memungkinkan user menjalankan **Side-by-Side Comparison** (mis. menjalankan data gempa yang sama dengan tier `Low` dan `Extra High` lalu membandingkan selisih jumlah pick, magnitudo, dan error lokasi).

---

## 7. Rancangan Tampilan Frontend (Selaras Tema Seisra)

Seluruh pembaruan UI **wajib mengikuti design system Seisra** yang sudah ada:
- **Palet Warna & Token**:
  - Light (`data-theme="seisra"`): latar `#ffffff` / `#f6f7f9`, border `#e4e7ec`, primary `#2f4e7e`, secondary `#0f766e`, accent `#b45309`, teks `#0f172a`.
  - Dark (`data-theme="seisra-dark"`): latar `#10151d` / `#161c26`, border `#222b38`, primary `#7aa2e3`, secondary `#2dd4bf`, accent `#fbbf24`, teks `#e2e8f0`.
- **Tipografi**: `Inter` untuk UI & tabel, `JetBrains Mono` (`tabular-nums`) untuk koordinat, timestamp, SHA256, metrik latensi, dan harga.
- **Building Blocks CSS (`web/src/style.css`)**: tetap memakai `.app-page`, `.app-card`, `.app-card-muted`, `.app-segmented`, `.app-chip`, `.app-chip-primary`, `.app-table`, `.app-dl`, `.app-modal-box`, dan layout responsif (desktop + mobile bottom menu).

### 7.1 Peta Halaman & Perubahan Komponen UI

1. **Halaman Login & Onboarding (`App.vue` / Login Screen)**
   - Tetap bersih menggunakan card terpusat `.app-card` di atas `bg-base-200` (support light/dark).
   - Menambahkan tab/tautan ringkas *"Daftar Akun"* (jika self-signup aktif) dan pratinjau singkat bahwa akun baru langsung aktif dengan **Default Standard Plan**.

2. **Navbar Atas (`components/admin-navbar/`)**
   - Menambahkan **Active Plan Pill** di sebelah chip event terbaru (mis. `Plan: Standard (Default)` atau `Plan: Custom · Rp ... / bln`) menggunakan `.app-chip` / `.app-chip-primary`. Mengklik pill ini langsung membuka halaman pengaturan pipeline atau ringkasan kuota user.

3. **Config → AI Pipeline & Subscription (`/config/pipeline` — Upgrade `pipeline-view-page.vue`)**
   - **Header & Mode Switcher**:
     - Kontrol `.app-segmented` untuk memilih mode: **`Default Preset`** vs **`Custom Pipeline`**.
     - Badge status paket aktif (`badge-success` untuk aktif, `badge-warning` jika ada perubahan belum disimpan).
   - **Mode Default Preset (3–4 Kartu Paket)**:
     - Grid `.app-card` berisi paket siap pakai (*Starter*, *Standard — Default*, *Precision Pro*).
     - Setiap kartu menampilkan daftar fase yang aktif, tier model tiap fase, kuota stasiun, dan **harga bulanan jelas di bagian atas kartu**. Satu klik *"Gunakan Preset Ini"* langsung mengaktifkan seluruh pipeline.
   - **Mode Custom Pipeline (Visual Flow + 4 Stage Cards)**:
     - **Diagram Alur Interaktif**: 4 node horizontal (`1. P-Pick` ➔ `2. Phase Arrival` ➔ `3. Association` ➔ `4. LocMag`). Node yang dimatikan tampil redup (`opacity-50` + badge `Skipped`).
     - **4 Kartu Konfigurasi Fase**:
       - Toggle Switch On/Off fase (memperlihatkan pesan validasi jika prasyarat tidak terpenuhi).
       - Pemilih Tier (`.app-segmented` atau radio card 4 level: `Low`, `Medium`, `High`, `Extra High`) lengkap dengan info estimasi akurasi, kebutuhan compute, dan **tambahan biaya per tier**.
     - **Sticky Cost & Summary Panel**:
       - Menggunakan `.app-card` + `.app-dl` menampilkan rincian biaya per fase, faktor jumlah stasiun aktif, total biaya per bulan, dan tombol **`Validasi & Terapkan`**.

4. **Config → Stasiun (`/config/station` — Upgrade `station-view-page.vue`)**
   - Penambahan indikator kuota stasiun di header (progress bar DaisyUI `progress-primary`).
   - Penambahan tab/tombol **Import CSV / Pilih dari Katalog** di samping tombol **Tambah Stasiun** yang sudah ada.
   - Status koneksi SeedLink per stasiun (`Online` / `Timeout` / `Disabled`).

5. **Halaman Baru: Data Input & Pipeline Workbench (`/workbench`)**
   - Menu baru di navbar untuk menguji data secara langsung:
     - **Panel Input Data (Kiri)**: Tab pilih sumber data (`Upload miniSEED/SAC`, `Ambil Rentang Waktu FDSN`, atau `Snapshot Live SeedLink`), pilih stasiun, dan pilih preset/tier yang ingin dijalankan (bisa pilih 1 atau 2 konfigurasi untuk *Compare Mode*).
     - **Panel Hasil & Komparasi (Kanan)**: Menampilkan hasil eksekusi nyata per tahap (`Picks`, `Arrivals`, `Clusters`, `Events & Magnitude`) + kartu metrik perbedaan antar tier (`Latensi`, `Jumlah Pick`, `Confidence`, `Error Radius ERH/ERZ`), serta visualisasi waveform P/S memakai warna CSS variabel tema (`--wave-stroke`, `--pick-p`, `--pick-s`).

6. **Penyesuaian Dashboard Monitoring (`Home`, `Events`, `Trace`, `Origin Locator`)**
   - Menampilkan badge tier pada setiap event/pick yang dihasilkan (mis. `LocMag: High · Conf 94%`).
   - Jika suatu fase dinonaktifkan di paket user (mis. `LocMag` off), panel terkait di `Events` atau `Origin Locator` menampilkan empty-state informatif (`.app-card-muted`) dengan penjelasan fase tersebut tidak aktif pada paket saat ini dan tombol shortcut ke `/config/pipeline`.

7. **Config → User & Account Settings (`/config/user` & `/config/account`)**
   - Di `/config/user` (Admin): tambah kolom `Role`, `Paket Aktif`, `Kuota Stasiun`, dan aksi ubah paket/role user.
   - Di `/config/account` (Semua User): halaman profil pribadi untuk ganti password, lihat riwayat pemakaian/estimasi tagihan, serta switch cepat antara **Default Pipeline** vs **Custom Pipeline**.

---

## 8. Roadmap Implementasi Bertahap

### Tahap 1 — Fondasi Data, Katalog Tier, & Pricing API (Backend Core)
1. Tambah skema MongoDB: `pricing_catalog`, `user_pipeline_profiles`, dan `analysis_runs`.
2. Perluas `services/api/routes/pipeline_routes.py` untuk mendukung:
   - 4 fase (`p_pick`, `phase_arrival`, `association`, `locmag`) + status `enabled` & `tier` (`low`, `medium`, `high`, `extra_high`).
   - Endpoint preset default, kalkulasi harga (`POST /api/v1/pipeline/estimate`), dan validasi dependensi alur (`POST /api/v1/pipeline/compile`).
   - Penyimpanan profil pipeline per `user_id` (`default` vs `custom`).
3. Perluas `user_routes.py` & `user_service.py` untuk mendukung role (`superadmin`, `org_admin`, `operator`, `viewer`), metadata paket pada `/user/me`, serta endpoint preferensi user.

### Tahap 2 — Tiered Execution & Stage Gating pada AI Pipeline
1. Buat `ExecutionProfileResolver` bersama yang menerjemahkan `(stage, tier)` menjadi parameter threshold, windowing, clustering, dan uncertainty calculation.
2. Integrasikan pembacaan `pipeline_spec` & penyematan `execution_meta` ke 4 worker AI:
   - `ai/p-pick/service/pick_service.py` & `ai/p-pick/consumer/pick_consumer.py`
   - `ai/phase-arrival/phase-arrival_consumer.py`
   - `ai/association/association_consumer.py`
   - `ai/locmag/locmag_consumer.py`
3. Implementasikan *stage gating* (melewati stage yang berstatus disabled dan mencatat status `skipped`).

### Tahap 3 — Data Workbench & Multi-Source Input
1. Tambah endpoint upload `.mseed`/`.sac` & FDSN replay (`POST /api/v1/runs/execute`, `GET /api/v1/runs/{run_id}`) dengan isolasi `run_id` agar tidak mengganggu feed live operasional.
2. Tambah endpoint bulk import CSV stasiun & test koneksi SeedLink di `station_routes.py`.

### Tahap 4 — Frontend Upgrade (Vue 3 + Tema `seisra` / `seisra-dark`)
1. Upgrade `web/src/domain/config-view/pipeline-view-page/pipeline-view-page.vue` menjadi **Default Preset + Custom 4-Stage Flow Builder + Live Cost Calculator**.
2. Tambah mode `dev:preview` fixture untuk semua paket, tier, dan hasil komparasi agar UI bisa dikembangkan & diuji di tema light/dark dan viewport mobile (`npm run dev:preview`).
3. Bangun halaman **Data Workbench & Tier Comparison** (`/workbench`) dan **Account & Billing Settings** (`/config/account`).
4. Perbarui `Home`, `Events`, `Origin Locator`, dan `Station Config` agar menampilkan `execution_meta` (tier badge, uncertainty, skipped-stage guard, kuota stasiun).

---

## 9. Kriteria Verifikasi Keberhasilan

Setelah seluruh tahap diimplementasikan, sistem diverifikasi dengan skenario berikut:

1. **Diferensiasi Hasil Nyata**: Menjalankan file `.mseed` gempa yang sama pada 4 konfigurasi berbeda (`Low` semua, `Medium` semua, `High` semua, dan `Partial Flow` hanya `P-Pick + Association`) harus menghasilkan jumlah pick, ada/tidaknya S-arrival, jumlah event, nilai error/uncertainty, latensi, serta estimasi biaya yang **berbeda dan terukur**.
2. **Default vs Custom User Flow**: User baru yang login tanpa menyentuh konfigurasi langsung melihat harga & pipeline default berjalan normal, dan dapat beralih ke *Custom* lalu kembali ke *Default* lewat 1 klik di `/config/pipeline` atau `/config/account`.
3. **Konsistensi Tema & Responsivitas**: Seluruh halaman baru lulus uji visual pada tema `seisra` (light), `seisra-dark` (dark), dan ukuran layar mobile (`npm run dev:preview` & `npm run build`).
4. **Integritas Sistem**: `docker compose config -q`, `python -m compileall -q services ai`, dan `cd web && npm run build` berjalan tanpa error.

