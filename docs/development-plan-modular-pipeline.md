# Rencana Pengembangan Seisra v2: Modular AI Pipeline, Tier Model, Langganan & Multi-Organisasi

> Versi 2 (2026-12-04). Menggantikan v1 (lihat riwayat git). Semua klaim tentang kondisi
> kode sudah dicek ke file sumber; rujukan ditulis sebagai `path:baris`.

---

## 1. Ringkasan & Keputusan

Seisra akan menawarkan pipeline AI yang bisa disusun pengguna: fase (`p_pick`,
`phase_arrival`, `association`, `locmag`) boleh dinyalakan atau dimatikan, dan setiap fase
punya tier kualitas `low` → `extra_high`. Tier lebih tinggi memakan kredit lebih banyak,
seperti paket langganan ChatGPT/Gemini/Claude. Org baru langsung mendapat plan **Gratis**
dengan pipeline default Standard, sehingga tidak perlu mengatur atau membayar apa pun, dan
pemakaian kreditnya terlihat sejak awal.

| # | Keputusan | Akibatnya |
|---|---|---|
| 1 | Pipeline **live** berjalan **per organisasi**; paketnya diatur `org_admin`. | Custom per-user hanya berlaku di **Workbench** (upload/replay). |
| 2 | Billing tahap ini **tanpa pembayaran online** (Rupiah). | Kredit dan harga dihitung, dikunci dan dicatat; invoice ditandai lunas manual oleh superadmin. Model data & interface `PaymentProvider` disiapkan untuk Midtrans/Xendit nanti. |
| 3 | Tier tanpa model khusus memakai **profil parameter nyata + badge "Preview"**. | Hasil tiap tier benar-benar berbeda; tier Preview tidak ditagih penuh. |
| 4 | Fokus tahap awal: **mekanisme Default vs Custom dan aturan bisnisnya**. | Payment gateway, proration dan invoice otomatis masuk tahap berikutnya. |
| 5 | Ada **paket Gratis**: pipeline default Standard dengan batas (stasiun + kredit bulanan). | User bisa langsung memakai tanpa membayar, lalu upgrade saat butuh lebih. |
| 6 | Pemakaian dihitung dengan **kredit berbobot**: jam-stasiun × bobot tier setiap fase aktif. Berlaku untuk live dan Workbench. | Tier lebih bagus memakan kredit lebih banyak; fase yang dimatikan tidak memakan kredit. |
| 7 | **Kredit habis** → live tetap berjalan tetapi turun ke tier `low` (gratis, maks. kuota stasiun Gratis). Workbench berhenti. Notifikasi di 80% dan 100%. | Pemantauan gempa tidak pernah putus karena kuota. |
| 8 | Setiap fase akan mendapat **model AI terpisah per tier**, dengan akurasi terukur. Sampai modelnya tervalidasi, tier itu berstatus Preview dan memakai bobot kredit tier di bawahnya. | Harga sepadan dengan kualitas, dan dibuktikan dengan angka benchmark. |

**Prinsip utama:**
1. Label tier harus selalu sama dengan perilaku nyata. Tier tidak boleh hanya berupa label
   UI, dan status setiap model ditampilkan jujur kepada pengguna.
2. Sistem **wajib menjalankan persis** konfigurasi Default/Custom yang dipilih, dan setiap
   hasil membuktikannya lewat `execution_meta`. Satu-satunya pengecualian adalah fallback
   saat kredit habis, yang selalu ditandai `degraded`.

---

## 2. Kondisi Aktual (Terverifikasi)

### 2.1 AI pipeline (`ai/`)

Alur topic Kafka (`.env.example:42-47`):

```
services/seedlink ──waveform_seedlink──▶ p-pick ──pick──────────▶ association ──cluster──▶ locmag ──event──▶
                                                └─arrival_waveform─▶ phase-arrival ──arrival_pick + Redis arrival_pick:*──┘
```

| Stage | Yang sebenarnya berjalan | Masalah |
|---|---|---|
| **p-pick** | Picking **AIC** (`ai/p-pick/service/utils/preprocessing.py:17`) dengan buffer Redis per kanal. Konstanta: `WINDOW_SIZE_SEC=10`, `THRESHOLD=500` (`ai/p-pick/service/config.py:27,33`). | Model CNN `cnnset_8s_20hz_0.h5` **tidak pernah dipanggil** (`_load_model`, `pick_service.py:67`). `gc_counter` diubah tanpa `global` (`pick_service.py:169-172`), jadi `/predict` bisa gagal (UnboundLocalError). |
| **phase-arrival** | **Stub**: kurva P/S dari `dummy_gen` (`ai/phase-arrival/phase-arrival_consumer.py:94-95`). | Tidak ada model. Waveform cache di-append ke dirinya sendiri (`:199`). |
| **association** | **Bypass**: 1 pick = 1 cluster (`ai/association/association_consumer.py:116-143`). `MIN_STATION=1` (`:38`). | Jalur DBSCAN tidak pernah jalan karena tulis ke Redis di-comment. Koordinat stasiun tidak dipakai. |
| **locmag** | CNN `cnnset_locmag_new.h5` + scaler + `th_mag`, prediksi offset dari 1 stasiun. | Membaca `cluster_data['id']` padahal association mengirim `_id` (`ai/locmag/locmag_consumer.py:198,258`), jadi kemungkinan **tidak ada event**. Scaler di-load ulang setiap panggilan. |

Masalah lintas worker:
- Tidak ada worker yang membaca `pipeline_config`.
- Pesan Kafka tidak membawa `user_id`, `org_id` maupun `run_id`.
- Key Redis global (`picked_station`, `ai_pick_*`).
- Tidak ada Kafka `group_id`.
- Redis memakai `allkeys-lru` 512 MB (`compose.yaml:57`), sehingga buffer pick bisa terusir.

### 2.2 Backend (`services/api/`)

| Area | Kondisi | Masalah |
|---|---|---|
| Auth | JWT HS256, payload `{sub, exp}`, kedaluwarsa 24 jam (`services/user_service.py:27-53`). Role hanya `user` dan `superadmin`. Tidak ada signup publik. | `get_current_user` disalin di setiap file route. Reset password memakai hardcode `sispro123#` (`user_service.py:151`). |
| Endpoint terbuka | `/api/v1/pipeline/*`, `GET /user/getall`, `GET /pick/getbystation`, dan semua WebSocket **tanpa auth**. | Data dan konfigurasi bisa dibaca serta diubah tanpa login. |
| Pipeline | `pipeline_config` berupa koleksi append-only dengan satu dokumen `is_active`, global. Tier hanya `CPU`/`GPU_BASIC`. `/compile` hanya menghitung hash. | Tidak ada pricing; tidak dibaca worker. |
| Stasiun | Katalog bersama; user hanya menyimpan daftar `stations[]`. | `station_add_to_user_service` salah jumlah argumen (`services/station_service.py:341-354`); `getallbystatus` memakai `datas` yang tidak terdefinisi (`:335`); seed menghapus stasiun yang tidak ada di CSV (`seed_ia_stations.py:125-133`). |
| Data | Database `sispro-tews`, Mongo 4.4. | Tidak ada index sama sekali. |
| Test | Tidak ada. | — |

### 2.3 Frontend (`web/`)

| Area | Kondisi | Masalah |
|---|---|---|
| Routing | `web/src/routes/index.ts`; login ditentukan di `App.vue`, bukan route guard. | Belum ada guard berbasis role. |
| Pipeline page | `web/src/domain/config-view/pipeline-view-page/pipeline-view-page.vue` | Memakai `axios` langsung (`:3,69,75,170,189`), jadi tidak mengirim token. |
| Stasiun | `getStationListAPI` mengabaikan argumen (`web/src/api-service/station/index.ts:12-14`). | Search dan pagination tidak bekerja. |
| User | Station picker hanya `console.log` (`user-view-page.vue:171`). | Penugasan stasiun tidak tersimpan. |
| Preview | `npm run dev:preview` memakai mock adapter + fixture (`web/src/preview/`). | Fondasi bagus untuk mengembangkan UI baru tanpa backend. |

**Kesimpulan:** sebelum tier bisa bermakna, pipeline harus distabilkan (**F0**). Tiga dari
empat stage belum menghasilkan output ilmiah yang valid.

---

## 3. Konsep Produk

### 3.1 Dua hal terpisah: Plan dan Pipeline

| Konsep | Menentukan | Diatur oleh |
|---|---|---|
| **Plan** (paket langganan) | Kredit per bulan, kuota stasiun, tier tertinggi yang boleh dipilih (`max_tier`), harga | `org_admin` (upgrade/downgrade), `superadmin` (katalog) |
| **Pipeline** (konfigurasi) | Fase mana yang aktif dan tier tiap fase, sehingga menentukan **laju pemakaian kredit** | `org_admin` untuk live, `operator` untuk Workbench |

| Mode pipeline | Untuk siapa | Perilaku |
|---|---|---|
| **Default** | Semua org baru, termasuk paket Gratis | Preset **Standard** aktif otomatis. Estimasi pemakaian kredit dan sisa kredit tampil di navbar dan halaman pipeline. Tidak perlu mengatur apa pun. |
| **Custom** | Org yang ingin hemat kredit atau butuh kualitas lebih | Fase dinyalakan/dimatikan dan tier dipilih per fase (≤ `max_tier` plan). Estimasi kredit per bulan dihitung ulang real-time sebelum diterapkan. |

Kembali ke Default cukup satu klik. Konfigurasi custom terakhir tetap disimpan sebagai draft.

### 3.2 Preset pipeline

| Preset | P-Pick | Phase Arrival | Association | LocMag | Bobot / jam-stasiun |
|---|---|---|---|---|---:|
| **Hemat** | low | low | low | low | 4 |
| **Standard** *(default)* | medium | medium | medium | medium | 8 |
| **Presisi** | high | high | high | high | 16 |
| **Custom** | bebas / off | bebas / off | bebas / off | bebas / off | Σ bobot fase aktif |

*Jam-stasiun* = satu jam waveform dari satu stasiun yang diproses (live atau Workbench).
Bobot dan kredit dijelaskan di bagian 7.

### 3.3 Fase, dependensi & alur yang didukung

| Fase | Input | Output | Jika dimatikan |
|---|---|---|---|
| `p_pick` | Waveform mentah | Pick P per stasiun | Live: **tidak boleh** (semua fase lain butuh pick). Workbench: boleh jika user mengunggah CSV pick. |
| `phase_arrival` | Potongan waveform + pick | Waktu tiba P & S presisi | LocMag memakai waktu P dari `p_pick` (`arrival_source: "p_pick"`), tanpa S. |
| `association` | Pick lintas stasiun | Cluster kandidat event | Live: `locmag` **wajib off**. Workbench: boleh jika user mengunggah cluster. |
| `locmag` | Cluster + arrival | Episenter, kedalaman, magnitudo | Output berhenti di cluster. |

| Alur | Fase aktif | Hasil |
|---|---|---|
| **A** Full (default) | semua | Katalog gempa lengkap + peta + Origin Locator |
| **B** Pick saja | `p_pick` | Deteksi sinyal per stasiun |
| **C** Clustering | `p_pick` → `association` | Kandidat event tanpa lokasi/magnitudo |
| **D** Rapid LocMag | `p_pick` → `association` → `locmag` | Lebih murah & cepat; tanpa S, kedalaman kurang akurat |
| **E** Post-pick (Workbench) | `phase_arrival`/`locmag` dari pick/cluster unggahan | Analisis ulang data pihak lain |

### 3.4 Compiler pipeline

`POST /api/v1/pipeline/compile` memvalidasi spesifikasi sebelum disimpan:

```json
// request
{ "stages": { "p_pick": {"enabled": true, "tier": "high"},
              "phase_arrival": {"enabled": false},
              "association": {"enabled": true, "tier": "medium"},
              "locmag": {"enabled": true, "tier": "medium"} },
  "context": "live" }

// response
{ "valid": true,
  "errors": [],
  "warnings": [{"code": "NO_S_PHASE", "message": "Phase Arrival mati: LocMag memakai waktu P dari P-Pick, tanpa fase S."}],
  "spec_hash": "sha256:4be1…",
  "tier_status": {"p_pick": "preview", "association": "available", "locmag": "available"} }
```

Contoh kode error: `PPICK_REQUIRED_LIVE`, `LOCMAG_NEEDS_ASSOCIATION`, `TIER_ABOVE_PLAN`,
`TIER_PLANNED` (tier belum bisa dipilih), `STATION_QUOTA_EXCEEDED`. Contoh warning:
`CREDITS_INSUFFICIENT` (estimasi pemakaian melebihi kredit bulanan; ditampilkan bersama
tanggal perkiraan kredit habis dan saran plan/top-up).

---

## 4. Tenancy & Eksekusi Live per Organisasi

### 4.1 Konsep lane

Satu **lane** adalah satu jalur eksekusi untuk satu kombinasi profil (fase + tier). Org
dengan profil identik berbagi lane. Dengan begitu jumlah compute dibatasi oleh jumlah
profil unik, bukan jumlah org atau user.

```
seedlink (union stasiun semua org)
   └─▶ waveform_seedlink
          └─▶ p-pick: untuk setiap lane yang memantau stasiun ini
                 ├─ lane "std-9f2c" (Standard: org A, org B)
                 └─ lane "cus-71ab" (Custom org C)
```

- `lane_id` = prefix preset + 4 karakter hash spec. Lane dihapus saat tidak dipakai org mana pun.
- API menulis profil lane ke Redis `pipeline:lane:{lane_id}` = `{version, spec, stations[]}`
  setiap ada apply. Worker membacanya dengan cache 10 detik, jadi perubahan paket **tidak perlu restart**.
- Ingest: `services/seedlink` mengambil **union** stasiun aktif semua org, menggantikan env
  `regional` yang sekarang membaca satu user (`services/seedlink/seedlink_scheduler_roy.py:277-283`).
- Semua key Redis per lane diberi prefix `{lane_id}:`, misalnya `{lane_id}:ai_pick_{N.S.L.C}`.

### 4.2 Envelope `pipeline_ctx`

Setiap pesan Kafka setelah ingest membawa envelope ini. Setiap worker wajib meneruskannya
apa adanya.

```json
"pipeline_ctx": {
  "lane_id": "std-9f2c",
  "org_ids": ["org_a", "org_b"],
  "run_id": null,
  "source": "live",
  "profile_version": 7,
  "stages": ["p_pick", "phase_arrival", "association", "locmag"],
  "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"}
}
```

Untuk Workbench: `source: "sandbox"`, `run_id: "run_…"`, `org_ids: [org peminta]`,
`lane_id: "run_…"`.

### 4.3 Stage gating

| Fase mati | Perubahan perilaku worker |
|---|---|
| `phase_arrival` | p-pick tidak mengirim `arrival_waveform` untuk lane itu; locmag tidak menunggu `arrival_pick:*` dan memakai waktu P. |
| `association` | Rantai berhenti setelah pick (live). |
| `locmag` | Rantai berhenti setelah cluster. |

Fase yang tidak berjalan dicatat di `execution_meta.stages_skipped` (bagian 6).

### 4.4 Fallback saat kredit habis

- Meter pemakaian (bagian 7.3) menandai org `credits_exhausted` saat saldo ≤ 0.
- API memindahkan stasiun org itu ke lane fallback **`fallback-low`**: semua fase yang
  aktif dijalankan di tier `low`, maksimal sebanyak kuota stasiun paket Gratis (5 stasiun;
  urutan sesuai pilihan `org_admin`, default stasiun dengan event terbanyak).
- Lane fallback **tidak memakan kredit**. Semua hasilnya membawa
  `execution_meta.degraded = {"reason": "quota_exhausted", "requested_profile_version": 7}`.
- Workbench menolak run baru (`402 CREDITS_EXHAUSTED`).
- Org kembali ke profil semula otomatis saat periode baru dimulai atau setelah top-up.

### 4.5 Perbaikan infrastruktur yang diperlukan

- `group_id` per worker, supaya replika berbagi partisi dan offset di-commit.
- Redis: buffer pick dipindah ke instance/DB tanpa eviksi, atau policy diubah ke `volatile-lru` + TTL eksplisit.
- WebSocket (`services/api/controller_web_socket.py`) menerima token (`?token=`), lalu memfilter
  pesan berdasarkan `pipeline_ctx.org_ids` milik user.

---

## 5. Tier = Profil Eksekusi Nyata

### 5.1 Status model

| Status | Arti | Bisa dipilih | Bobot kredit |
|---|---|---|---|
| `available` | Model/algoritma khusus tier ini selesai dan lulus benchmark (bagian 5.4). | Ya | Bobot penuh tier itu |
| `preview` | Berjalan nyata dan hasilnya berbeda, tetapi model khusus belum ada atau belum lulus benchmark. | Ya, dengan badge **Preview** | Bobot tier `available` terdekat di bawahnya; bobot penuh tampil dicoret |
| `planned` | Belum ada implementasi. | Tidak (disabled + tooltip "Segera") | — |

Status disimpan di `pricing_catalog` dan dikirim di `execution_meta.tier_status`. Hanya
superadmin yang dapat menaikkan status, setelah validasi.

### 5.2 Matriks per fase

Kolom **Target status** = status setelah F3 selesai. Sebelum F3, semuanya `planned`
kecuali perilaku yang memang sudah berjalan sekarang.

**P-Pick** (parameter dari `ai/p-pick/service/config.py:26-36`)

| Tier | Algoritma & parameter | Field output tambahan | Target status |
|---|---|---|---|
| low | AIC, `THRESHOLD` dinaikkan (hanya sinyal kuat), kanal Z saja, `NCHECK` lebih besar | — | available |
| medium | AIC parameter saat ini, 3 kanal | `snr_db` | available |
| high | CNN `cnnset_8s_20hz_0.h5` disambungkan, ambang probabilitas, jendela overlap 75% | `confidence`, `pick_quality` (A/B/C) | preview → available setelah divalidasi |
| extra_high | Konsensus AIC + CNN + cek 3 komponen | + `uncertainty_sec` | preview |

**Phase Arrival** (`dummy_gen` dihapus)

| Tier | Algoritma & parameter | Field output tambahan | Target status |
|---|---|---|---|
| low | Konfirmasi P dari pick; S tidak dihitung | `p_time` | available |
| medium | `obspy.signal.trigger.ar_pick` (P+S) pada Z/N/E | `s_time` | available |
| high | `ar_pick` jendela rapat + cek konsistensi S−P dan Vp/Vs | + `sp_interval`, `vpvs_ratio` | available |
| extra_high | high + refinement korelasi silang sub-sampel | + `dt_p`, `dt_s` (interval kepercayaan) | preview |

**Association**

| Tier | Algoritma & parameter | Field output tambahan | Target status |
|---|---|---|---|
| low | Bypass per-pick (perilaku saat ini): event 1 stasiun | `n_stations=1` | available |
| medium | Grouping jendela waktu + jarak stasiun, `min_stations=3` | `n_stations`, `station_ids` | available |
| high | DBSCAN ruang-waktu dengan travel-time 1D, `min_stations=3` | + `azimuth_gap`, `rms_residual` | available |
| extra_high | Asosiasi probabilistik (GaMMA/PyOcto) + pruning outlier | + `association_score` | planned |

**LocMag**

| Tier | Algoritma & parameter | Field output tambahan | Target status |
|---|---|---|---|
| low | CNN single-pass, kedalaman tetap 10 km | `depth_fixed: true` | available |
| medium | CNN + `minmax_scaler_new.joblib` (perilaku saat ini, setelah bug `_id` diperbaiki) | `station_magnitude` | available |
| high | CNN per stasiun dalam cluster → rata-rata berbobot; sebaran = ketidakpastian | + `erh_km`, `erz_km`, `mag_uncertainty` | available (butuh association ≥ medium) |
| extra_high | Bootstrap: N perturbasi waktu pick → elips error | + `error_ellipse`, `confidence_level`, `station_residuals[]` | preview |

### 5.3 Paket bersama `ai/shared/seisra_pipeline/`

| Modul | Isi |
|---|---|
| `profiles.py` | Tabel `(stage, tier) → params`; dibaca dari JSON yang sama dengan backend & fixture preview (`shared/tier-profiles.json`). |
| `context.py` | Parse/validasi `pipeline_ctx`, prefix key Redis, cache profil lane. |
| `registry.py` | `BaseStageAdapter` + registry `(stage, tier) → adapter`. Model baru cukup didaftarkan di sini. |
| `meta.py` | Builder `execution_meta`. |

Build context compose untuk worker AI diubah ke `ai/` agar paket ini bisa di-`COPY`.
Image Python memakai `COPY . .` dan `entrypoint.sh` (lihat `AGENTS.md`), jadi Dockerfile
dan entrypoint setiap worker perlu disesuaikan.

### 5.4 Model AI khusus per tier & bukti kualitas

Target jangka panjang: setiap fase punya **model terpisah per tier**, dan semakin tinggi
tier, semakin tinggi akurasinya. Tabel 5.2 adalah titik awal (profil parameter); model
khusus menggantikannya satu per satu lewat registry, tanpa mengubah API maupun frontend.

| Fase | Contoh jalur model per tier (target) | Metrik benchmark |
|---|---|---|
| P-Pick | low: AIC · medium: CNN ringan · high: CNN/PhaseNet-class · extra_high: ensemble / EQTransformer-class | Presisi, recall, F1 pick; galat waktu (detik) |
| Phase Arrival | low: P saja · medium: AR picker · high: model P+S terlatih · extra_high: model P+S + refinement | F1 & galat waktu P dan S |
| Association | low: per-pick · medium: grouping · high: DBSCAN travel-time · extra_high: GaMMA/PyOcto | Event recall, false association rate |
| LocMag | low: CNN single-pass · medium: CNN + scaler · high: multi-stasiun · extra_high: model 3D/ensemble + bootstrap | Galat episenter (km), galat kedalaman, MAE magnitudo |

**Aturan naik status ke `available`:**
1. Diuji pada **dataset benchmark tetap** (event katalog BMKG berlabel, dibekukan per versi).
2. Metrik utamanya harus **lebih baik secara bermakna** daripada tier di bawahnya. Jika
   tidak, tier itu tetap `preview` (kredit tetap bobot lebih rendah).
3. Hasil benchmark disimpan sebagai **model card** di `model_registry`:
   `{stage, tier, model_id, version, metrics{…}, benchmark_version, status, released_at}`.

Model card ditampilkan di UI pada kartu tier (mis. "F1 pick 0,91 · galat 0,12 s"), sehingga
user bisa melihat bahwa kredit lebih banyak memang memberi hasil lebih baik.

---

## 6. Kontrak Respons yang Berbeda per Tier

### 6.1 `execution_meta`

Wajib ada di setiap endpoint hasil (`/pick`, `/arrival`, `/cluster`, `/event`, `/runs`) dan
pesan WebSocket.

```json
"execution_meta": {
  "source": "live",
  "lane_id": "std-9f2c",
  "run_id": null,
  "profile_version": 7,
  "mode": "default",
  "preset": "standard",
  "stages_executed": ["p_pick", "phase_arrival", "association", "locmag"],
  "stages_skipped": [],
  "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"},
  "tier_status": {"p_pick": "available", "phase_arrival": "available", "association": "available", "locmag": "available"},
  "model_variants": {"p_pick": "aic_v1[medium]", "locmag": "cnnset_locmag_new[medium]"},
  "metrics": {"latency_ms": 412, "picks_detected": 14, "clusters_formed": 2},
  "credits": {"weight_per_station_hour": 8, "billing_weight": 8},
  "degraded": null
}
```

`degraded` berisi `{reason, requested_profile_version}` saat fallback kredit habis
berjalan (bagian 4.4); UI menampilkan banner peringatan di setiap halaman hasil.

**Kepatuhan eksekusi:** `tiers` dan `profile_version` di setiap hasil harus sama dengan
profil aktif org (kecuali `degraded`). Job audit tiap jam membandingkan keduanya dan
memberi alert ke superadmin jika ada selisih.

### 6.2 Field bertingkat

Contoh event yang sama dari dua tier. Field yang tidak dihitung **tidak dikirim**; tidak
diisi `null` atau angka palsu.

```json
// locmag: low
{ "lat": -8.41, "lon": 116.32, "depth_km": 10, "depth_fixed": true, "mag": 4.6 }

// locmag: extra_high (preview)
{ "lat": -8.437, "lon": 116.305, "depth_km": 14.2, "mag": 4.71, "mag_uncertainty": 0.12,
  "erh_km": 3.1, "erz_km": 5.4, "confidence_level": 0.9,
  "error_ellipse": {"major_km": 3.8, "minor_km": 2.2, "azimuth_deg": 41},
  "station_residuals": [{"station": "IA.MNAI", "residual_s": 0.21}] }
```

### 6.3 Aturan render frontend

| Kondisi di `execution_meta` | Tampilan |
|---|---|
| `tiers[stage]` ada | Badge `.app-chip`: `LocMag · High` |
| `tier_status[stage] == "preview"` | Badge tambahan `badge-warning badge-outline`: `Preview` + tooltip penjelasan |
| Stage ada di `stages_skipped` | Panel diganti `EmptyState` (`.app-card-muted`): "Fase ini tidak aktif di paket Anda" + tombol ke `/config/pipeline` |
| Field opsional tidak ada | Baris `app-dl` disembunyikan; tidak menampilkan "—" palsu |

### 6.4 dev:preview

Generator fixture deterministik (`web/src/preview/tier-fixtures.ts`) membaca
`shared/tier-profiles.json` yang sama dengan backend. Dari seed acak tetap, ia menghasilkan
pick/arrival/cluster/event yang mengikuti aturan tier: jumlah pick, ada/tidaknya S, dan
field ketidakpastian. Dengan begitu UI bisa diuji untuk semua preset tanpa backend, dan
mock tidak menyimpang dari aturan sebenarnya.

---

## 7. Bisnis: Plan, Kredit & Langganan

### 7.1 Satuan kredit & bobot tier

**1 kredit = memproses 1 jam-stasiun dengan 1 fase di tier `low`.**

| Tier | Bobot per fase per jam-stasiun |
|---|---:|
| low | 1 |
| medium | 2 |
| high | 4 |
| extra_high | 7 |

```
Bobot pipeline   = Σ_{fase aktif} bobot_tagih(fase, tier)
bobot_tagih      = bobot tier itu jika status = available,
                   bobot tier available terdekat di bawahnya jika status = preview
Kredit terpakai  = jam-stasiun yang diproses × bobot pipeline
```

- **Live**: dihitung per jam untuk setiap stasiun org yang **benar-benar mengirim data**
  pada jam itu. Stasiun offline tidak memakan kredit.
- **Workbench**: jam waveform × jumlah stasiun × bobot pipeline run itu, dipotong saat run selesai
  (diblokir di awal sebesar estimasi, lalu dikoreksi ke angka aktual).
- Fase yang dimatikan tidak memakan kredit. Itulah inti mode Custom: membayar hanya fase
  yang dipakai.
- Bobot dan harga disimpan di database (`pricing_catalog`), tidak di-hardcode.

### 7.2 Plan (angka ilustrasi; diatur superadmin)

| Plan | Harga / bulan | Kredit / bulan | Kuota stasiun | `max_tier` | Catatan |
|---|---:|---:|---:|---|---|
| **Gratis** *(default org baru)* | Rp 0 | 30.000 | 5 | medium | Pipeline Standard; cukup untuk 5 stasiun live 24/7 + ±150 jam-stasiun Workbench. |
| **Basic** | Rp 750.000 | 120.000 | 15 | high | |
| **Pro** | Rp 2.000.000 | 500.000 | 40 | extra_high | |
| **Institusi** | negosiasi | sesuai kontrak | sesuai kontrak | extra_high | Diatur superadmin. |
| **Top-up** | Rp 100.000 / 10.000 kredit | — | — | — | Dipakai setelah kredit plan habis; berlaku 12 bulan. |

Kredit plan tidak diakumulasi ke bulan berikutnya. Satu bulan dihitung 720 jam.

### 7.3 Contoh perhitungan

| Situasi | Perhitungan | Kredit / bulan | Hasil |
|---|---|---:|---|
| Gratis, 5 stasiun, Standard 24/7 | 5 × 720 × 8 | 28.800 | Cukup (sisa 1.200 untuk Workbench) |
| Basic, 15 stasiun, Standard | 15 × 720 × 8 | 86.400 | Cukup (sisa 33.600) |
| Basic, 15 stasiun, Custom: P-Pick + Association medium saja | 15 × 720 × (2+2) | 43.200 | Hemat; cukup untuk upgrade fase lain |
| Basic, 15 stasiun, Presisi (P-Pick high masih Preview → bobot 2) | 15 × 720 × (2+4+4+4) | 151.200 | Warning `CREDITS_INSUFFICIENT`: habis ± hari ke-24 → saran Pro atau top-up |
| Pro, 40 stasiun, Presisi (semua available) | 40 × 720 × 16 | 460.800 | Cukup |
| Workbench, 4 stasiun × 2 jam, extra_high di LocMag + medium lainnya | 8 × (2+2+2+7) | 104 | Dipotong dari saldo |

### 7.4 Model data (Mongo)

| Koleksi | Isi utama |
|---|---|
| `pricing_catalog` | `{stage, tier, weight, status, version, updated_by}` |
| `plans` | `{plan_id, name, price_idr, monthly_credits, station_quota, max_tier, is_default, is_free}` |
| `subscriptions` | `{org_id, plan_id, period_start, period_end, status: active\|past_due\|canceled, provider: "manual", price_snapshot_idr}` |
| `pipeline_profiles` | `{org_id, mode: default\|custom, preset, spec, spec_hash, version, billing_weight}` (live; satu aktif per org) |
| `credit_ledger` | Append-only: `{org_id, type: grant\|usage\|topup\|reservation\|release\|adjustment, credits, ref (run_id / jam / invoice), at}` |
| `subscription_events` | `{org_id, type: plan_changed\|pipeline_changed\|reverted_default\|credits_exhausted\|credits_restored, from, to, actor_id, at}` |
| `quotes` | Untuk transaksi uang (ganti plan, top-up): `{quote_id, org_id, items[], total_idr, catalog_version, expires_at}` |
| `invoices` | `{org_id, quote_id, amount_idr, status: pending\|paid\|void, provider, provider_ref}` |
| `model_registry` | Model card per (fase, tier), lihat bagian 5.4 |

- Uang disimpan sebagai **integer Rupiah**, kredit sebagai **integer mili-kredit**; tanpa float.
- Saldo = jumlah `credit_ledger` org di periode berjalan; di-cache di Redis
  `credits:{org_id}` agar meter dan pengecekan cepat.

### 7.5 Alur estimasi & penerapan

**Ganti pipeline (tanpa uang):**
1. UI mengirim spec ke `POST /pipeline/estimate` →
   `{weight_per_station_hour, lines[], monthly_credits_estimate, credits_left, exhaust_date_estimate}`.
   Panel biaya menampilkan `lines` apa adanya; tidak ada hitungan di frontend.
2. `POST /pipeline/apply {spec}` → compile ulang, cek `max_tier` & kuota stasiun → simpan
   `pipeline_profiles` (versi baru) + `subscription_events` → profil lane di Redis diperbarui.

**Ganti plan / top-up (dengan uang):**
1. `POST /billing/quote {plan_id | topup_credits}` → `{quote_id, items[], total_idr, expires_at (15 menit)}`.
2. `POST /billing/checkout {quote_id}` → membuat `invoice` lewat `PaymentProvider`.
3. Invoice `paid` → plan diganti atau kredit top-up ditambahkan ke `credit_ledger`.
   Upgrade plan memberi selisih kredit bulan berjalan secara proporsional.

Semua hitungan bobot dan harga ada di satu kelas `PricingService`
(`services/api/services/pricing_service.py`), dipakai oleh estimasi, meter, dan Workbench.

### 7.6 Meter pemakaian & batas

- Job **meter per jam** (`services/api/jobs/usage_meter.py`, dijadwalkan di scheduler yang ada):
  membaca stasiun yang mengirim data (Redis `_history`), mengalikannya dengan
  `billing_weight` profil aktif org, lalu menulis satu entri `usage` per org per jam.
- **Notifikasi** di 80% dan 100% kredit: banner di navbar + toast, dan email jika SMTP diatur.
- **Kredit habis** → fallback `low` (bagian 4.4); Workbench membalas `402 CREDITS_EXHAUSTED`.
- **Periode baru** → `grant` kredit plan, fallback dicabut otomatis.

### 7.7 Aturan bisnis

- Org baru otomatis mendapat plan **Gratis** + pipeline **Default (Standard)**.
- Hanya `org_admin` (dan `superadmin`) yang boleh mengubah plan dan pipeline live.
- `operator` bebas memilih tier di Workbench selama ≤ `max_tier` plan dan saldo cukup.
- Perubahan pipeline berlaku segera dan tercatat di `subscription_events`.
- Kuota stasiun ditegakkan saat stasiun diaktifkan (bagian 9). Error `STATION_QUOTA_EXCEEDED`
  menyertakan tautan "Upgrade plan".
- **Anti-penyalahgunaan Gratis**: satu org Gratis per email terverifikasi; self-signup
  memakai verifikasi email dan rate limit; superadmin bisa membekukan org.

### 7.8 Kesiapan payment gateway

```python
class PaymentProvider(Protocol):
    def create_invoice(self, quote) -> Invoice: ...
    def get_status(self, invoice_id) -> InvoiceStatus: ...
    def handle_webhook(self, payload, signature) -> InvoiceStatus: ...
```

- **Sekarang**: `ManualProvider`. Superadmin menandai invoice `paid` atau `void` dari UI
  (misalnya setelah transfer bank).
- **Nanti**: `MidtransProvider` atau `XenditProvider` dipilih lewat env `PAYMENT_PROVIDER`,
  plus `POST /billing/webhook/{provider}`. Koleksi dan alur lain tidak berubah karena kredit
  dan plan hanya berubah lewat invoice yang `paid`.

---

## 8. Manajemen Pengguna & Autentikasi

### 8.1 Organisasi & role

```json
// organizations
{ "_id": "org_a", "name": "BMKG Stasiun Geofisika Mataram", "slug": "bmkg-mataram",
  "created_at": "…", "settings": {"workbench_max_credits_per_run": 2000, "fallback_station_ids": []} }

// user (field baru)
{ "username": "…", "org_id": "org_a", "role": "operator", "must_change_password": false,
  "pipeline_mode_seen": "default", "invited_by": "…" }
```

| Aksi | superadmin | org_admin | operator | viewer |
|---|:-:|:-:|:-:|:-:|
| Kelola semua org, plan, bobot tier, status model, tandai invoice lunas | ✓ | | | |
| Kelola user dalam org (undang, role, nonaktifkan) | ✓ | ✓ | | |
| Ganti plan, top-up kredit, ubah pipeline live (Default/Custom) | ✓ | ✓ | | |
| Kelola stasiun org (aktifkan, tambah, import) | ✓ | ✓ | | |
| Jalankan & bandingkan run Workbench | ✓ | ✓ | ✓ | |
| Koreksi pick / commit event | ✓ | ✓ | ✓ | |
| Lihat peta, event, trace, Origin Locator | ✓ | ✓ | ✓ | ✓ |
| Lihat sisa kredit & pemakaian org | ✓ | ✓ | ✓ | ✓ |

Migrasi: user `role: "user"` menjadi `operator` di org **"Seisra Default"**. `superadmin`
tetap, dan `org_admin` org Default ditunjuk manual.

### 8.2 Auth bersama

- Modul baru `services/api/auth/` berisi `get_current_user`, `require_role(*roles)`, dan
  `require_same_org(resource_org_id)`. Salinan `get_current_user` di setiap route diganti.
- Payload JWT: `{sub, user_id, org_id, role, exp}`. **Otorisasi tetap membaca DB** pada
  setiap request, sehingga perubahan role langsung berlaku. Payload hanya dipakai sebagai
  petunjuk di frontend.
- Semua endpoint terbuka di bagian 2.2 diberi auth. Semua query data difilter `org_id`.

### 8.3 Login, undangan & onboarding

| Alur | Mekanisme |
|---|---|
| Login | Tetap `POST /api/v1/user/login` (JSON) → cookie `access_token`. Jika `must_change_password`, UI memaksa halaman ganti password. |
| Undangan | `org_admin` → `POST /org/invites {email/username, role}` → link token (berlaku 72 jam) → `POST /auth/accept-invite {token, password}`. |
| Self-signup (opsional) | Aktif jika `ALLOW_SELF_SIGNUP=true`. `POST /auth/signup {org_name, username, password}` membuat org baru + `org_admin` + plan Gratis (pipeline Standard). Wajib verifikasi email. |
| Reset password | Admin membuat password sementara acak (ditampilkan sekali), lalu `must_change_password=true`. Hardcode `sispro123#` dihapus. |
| Onboarding org baru | Login → banner "Plan Gratis aktif · 30.000 kredit/bulan · pipeline Standard" → wizard 2 langkah: (1) pilih maks. 5 stasiun dari katalog (estimasi pemakaian kredit tampil langsung), (2) selesai → dashboard. |

`GET /user/me` mengembalikan:

```json
{ "user": {"username": "…", "role": "org_admin"},
  "org": {"id": "org_a", "name": "…"},
  "plan": {"id": "free", "name": "Gratis", "max_tier": "medium", "station_quota": 5,
           "stations_used": 5, "period_end": "2027-01-04"},
  "credits": {"monthly": 30000, "topup": 0, "used": 21400, "left": 8600,
              "exhaust_date_estimate": "2026-12-29", "exhausted": false},
  "pipeline": {"mode": "default", "preset": "standard", "version": 7,
               "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"},
               "weight_per_station_hour": 8} }
```

---

## 9. Input Stasiun

Model: **katalog bersama** (koleksi `station`, hasil seed CSV `services/api/data/*.csv`)
dan **pilihan org** (koleksi baru `org_stations {org_id, station_id, enabled}`). Stasiun
yang ditambahkan org diberi `owner_org_id` dan hanya terlihat oleh org tersebut. Seed
diubah agar **tidak menghapus** stasiun yang punya `owner_org_id`.

| Cara | Alur | Validasi |
|---|---|---|
| **1. Pilih dari katalog** | Config → Stasiun → tab "Katalog": peta + tabel dengan filter jaringan/wilayah, lalu centang untuk mengaktifkan. Header menampilkan `12 / 25 stasiun`. | Kuota plan; stasiun duplikat diabaikan. |
| **2. Form manual** | Form yang ada (`station-form.vue`): `name`, `code`, `network`, `location`, `channel[]`, `latitude`, `longitude`, `elevation`, `server_seedlink`, `server_fdsn`. Tombol **Tes Koneksi** sebelum simpan. | Rentang koordinat; `POST /station/test-connection` mencoba SeedLink INFO STREAMS dan FDSN `station/1/query` (timeout 5 detik), lalu menampilkan kanal yang tersedia. |
| **3. Import** | Upload CSV (kolom sama dengan `station.csv`) atau StationXML / URL FDSN → **pratinjau**: baris valid, duplikat (code+network), dan error per baris → konfirmasi. | Maks. 500 baris; tidak ada yang disimpan sebelum konfirmasi. |

Status per stasiun (`Online` / `Terlambat` / `Mati`) berasal dari `GET /station/getwaveformstatus`
(Redis `{N.S.L.C}_history`). Yang menonaktifkan stasiun ditandai dengan `org_stations.enabled`,
bukan dengan menghapus.

---

## 10. Input Data yang Diolah (Workbench)

### 10.1 Data yang diterima

| Jenis | Ketentuan |
|---|---|
| Waveform | miniSEED (`.mseed`, `.miniseed`), SAC (`.sac`), atau `.zip` berisi keduanya. Kanal `BH*`, `HH*`, `SH*`; 3 komponen Z/N/E disarankan (Z saja hanya untuk P-Pick low). Di-resample ke **20 Hz** (input model). Durasi minimal 30 detik, maksimal 24 jam per run. |
| Metadata stasiun | Wajib untuk `association` dan `locmag`: koordinat diambil dari katalog/org. Stasiun yang tidak dikenal harus ditambahkan dulu, atau disertakan `stations.csv` di zip. |
| Pick eksternal (alur E) | CSV `network,station,phase,time_utc[,uncertainty_s]`. |
| Cluster eksternal (alur E) | CSV `cluster_id,network,station,phase,time_utc`. |
| Batas | Maks. 200 MB per upload; divalidasi dengan `obspy.read` sebelum run dibuat. |

### 10.2 Sumber data

| Sumber | Cara | Catatan |
|---|---|---|
| Upload file | Drag-and-drop di Workbench | Disimpan di `/archive/uploads/{org_id}/{run_id}/`; dihapus otomatis setelah 30 hari. |
| Rentang waktu FDSN | Pilih stasiun + `start`/`end` | Dari `fdsn-api` lokal (`/archive`) atau server FDSN di `server_fdsn` stasiun. |
| Snapshot live | Pilih stasiun + "N menit terakhir" | Diambil dari Redis `_history` / archive. |

### 10.3 Eksekusi

- Service baru **`services/runner/`** membaca sumber data, lalu mem-publish pesan berbentuk
  sama dengan seedlink ke `waveform_seedlink` dengan `pipeline_ctx.source = "sandbox"`.
  Pola ini meniru `services/fdsn/engines/waveform_missing.py:93-112`, yang sudah melakukan
  hal serupa untuk backfill.
- Hasil disimpan di koleksi yang sama (`pick`, `arrival`, `cluster`, `event`) dengan field
  `source`, `run_id`, `org_id` (diberi index). Semua query dashboard live memfilter
  `source: "live"`, sehingga **katalog operasional tidak tercemar**.
- **Compare**: dua run dari input yang sama dengan spec berbeda (`compare_group_id` sama).

| Endpoint | Fungsi |
|---|---|
| `POST /runs/estimate` | Estimasi kredit run (jam-stasiun × bobot) dan sisa saldo, sebelum run dibuat. |
| `POST /runs` (multipart atau JSON sumber FDSN/snapshot) | Membuat run, mencadangkan kredit (`reservation`); mengembalikan `run_id` dan status `queued`. Saldo kurang → `402`. |
| `GET /runs?compare_group=…` | Daftar run org / pasangan compare. |
| `GET /runs/{id}` | Status (`queued`, `running`, `done`, `failed`), progres per fase, `execution_meta`. |
| `GET /runs/{id}/results` | Pick/arrival/cluster/event milik run. |
| `DELETE /runs/{id}` | Hapus run + file. |

---

## 11. Rancangan Frontend (Tema Seisra)

### 11.1 Aturan desain (mengikuti yang sudah ada)

- Tema `seisra` / `seisra-dark` dari `web/tailwind.config.js`, tanpa warna hardcode.
  Warna waveform memakai variabel CSS `--wave-stroke`, `--pick-p`, `--pick-s`.
- Kelas bersama di `web/src/style.css`: `.app-page`, `.app-card`, `.app-card-muted`,
  `.app-segmented`/`.app-segment-active`, `.app-chip`/`.app-chip-primary`, `.app-table`,
  `.app-dl`, `.app-modal-box`.
- Komponen yang dipakai ulang: `PageHeader`, `EmptyState`, `Pagination`, `Input`, `DateFilter`.
- Struktur `domain/<fitur>/<komponen>/<komponen>.vue` + `index.ts`. Ikon baru wajib
  didaftarkan di `web/src/main.ts`.
- Teks UI berbahasa Indonesia. Angka, waktu dan harga memakai `font-mono tabular-nums`.
- Semua panggilan API memakai instance `api` (`web/src/utils/api.ts`). Halaman pipeline
  pindah dari `axios` langsung.

### 11.2 Routing & navigasi

| Route | Halaman | Role |
|---|---|---|
| `/config/plan` | Plan & Kredit: pilihan plan, top-up, riwayat pemakaian | lihat: semua · ubah: org_admin |
| `/config/pipeline` | AI Pipeline Default/Custom (dirombak) | lihat: semua · ubah: org_admin |
| `/config/station` | Stasiun (katalog, form, import) | lihat: semua · ubah: org_admin |
| `/config/user` | Pengguna org (role, undangan) | org_admin |
| `/config/organization` | Profil org, batas kredit per run Workbench, stasiun prioritas saat fallback | org_admin |
| `/config/billing` | Invoice (manual sekarang, gateway nanti) | org_admin, superadmin |
| `/admin/catalog` | Plan, bobot tier, status & model card | superadmin |
| `/config/account` | Profil pribadi, ganti password | semua |
| `/workbench` | Data Workbench | operator+ |
| `/workbench/runs/:id` | Detail / compare run | operator+ |

- Router diberi `meta.roles` + guard `beforeEach` yang membaca profil (`useGetProfile`).
  Akses ditolak → kembali ke `/` dengan toast.
- `web/src/constants/navbar.ts` mendapat menu **Workbench**; grid bottom menu mobile
  (`admin-bottom-menu.vue`) dari 6 menjadi 7 kolom (ikon tanpa label di < 380 px).
- `admin-navbar.vue` mendapat **pill kredit** di sebelah `LatestEventChip`:
  `Gratis · 8.600 kredit` dengan mini progress bar (`.app-chip-primary`; berubah ke
  warna `warning` di ≥ 80% dan `error` saat habis). Klik membuka `/config/plan`.
- Saat `degraded` aktif, banner `alert alert-warning` di atas konten semua halaman:
  "Kredit habis — pipeline berjalan di tier Low untuk 5 stasiun. [Top-up] [Upgrade plan]".

### 11.3 `/config/plan` dan `/config/pipeline`

**Plan & Kredit (`/config/plan`)**

```
┌ PageHeader: Plan & Kredit ─────────────────────────────── [Top-up kredit] ┐
│ ┌ Saldo ──────────────────────────────────────────────────────────────┐   │
│ │ 8.600 / 30.000 kredit  ███████████████████░░░░░  72% terpakai       │   │
│ │ Perkiraan habis 29 Des · periode baru 4 Jan · laju 40 kredit/jam    │   │
│ └─────────────────────────────────────────────────────────────────────┘   │
│ ┌ Gratis ✓ Aktif ┐ ┌ Basic ─────────┐ ┌ Pro ───────────┐ ┌ Institusi ┐   │
│ │ Rp 0           │ │ Rp 750rb/bln   │ │ Rp 2jt/bln     │ │ Hubungi   │   │
│ │ 30.000 kredit  │ │ 120.000 kredit │ │ 500.000 kredit │ │ kami      │   │
│ │ 5 stasiun      │ │ 15 stasiun     │ │ 40 stasiun     │ │           │   │
│ │ s.d. Medium    │ │ s.d. High      │ │ s.d. Extra High│ │           │   │
│ │ (dipakai)      │ │ [Upgrade]      │ │ [Upgrade]      │ │           │   │
│ └────────────────┘ └────────────────┘ └────────────────┘ └───────────┘   │
│ Riwayat pemakaian: grafik kredit per hari (live vs Workbench)            │
└───────────────────────────────────────────────────────────────────────────┘
```

**AI Pipeline (`/config/pipeline`)**

```
┌ PageHeader: AI Pipeline ──────────────────────────── [Default | Custom] ┐
│                                                                         │
│ Mode Default: kartu "Standard · 4 fase Medium · 8 kredit/jam-stasiun"   │
│ (+ preset Hemat 4 dan Presisi 16 sebagai pilihan cepat)                 │
│                                                                         │
│ Mode Custom:                                         ┌ Ringkasan ─────┐ │
│ (1 P-Pick)──▶(2 Arrival)──▶(3 Association)──▶(4 LocMag)│ P-Pick  High  │ │
│               redup+Skipped                         │  2 (normal 4)  │ │
│ ┌ 1 P-Pick ─────────────────────── [●On] ┐          │ Arrival  off 0 │ │
│ │ [Low 1][Medium 2][High 4·Preview][XH 7]│          │ Assoc.  Med  2 │ │
│ │ F1 0,82 → 0,91 · galat 0,12 s          │          │ LocMag  Med  2 │ │
│ └────────────────────────────────────────┘          │ = 6 kredit/jam │ │
│ ┌ 2 Phase Arrival ─────────────── [○Off] ┐          │ ×5 stasiun ×720│ │
│ │ LocMag akan memakai waktu P saja.      │          │ ≈21.600/bulan ✓│ │
│ └────────────────────────────────────────┘          │ ⚠ Tanpa fase S │ │
│                                                     │ [Validasi &    │ │
│                                                     │  Terapkan]     │ │
└─────────────────────────────────────────────────────└────────────────┘─┘
```

Catatan: plan Gratis punya `max_tier = medium`, jadi contoh P-Pick High di atas berlaku
untuk org Basic/Pro; di plan Gratis tombol High terkunci dengan tautan "Upgrade plan".

- Setiap tombol tier menampilkan bobot kreditnya dan, jika ada, metrik model card
  (bagian 5.4). Tier di atas `max_tier` plan dikunci.
- Panel ringkasan sticky di desktop; di mobile menjadi bar bawah (bobot + estimasi +
  tombol) yang bisa dibuka.
- Setiap perubahan → `POST /pipeline/compile` + `POST /pipeline/estimate` (debounce 300 ms).
  Tombol terapkan nonaktif jika `valid=false`; error tampil di kartu fase terkait. Warning
  `CREDITS_INSUFFICIENT` menampilkan tanggal perkiraan habis + saran plan.
- Viewer dan operator melihat halaman yang sama dalam mode baca (kontrol disabled +
  catatan "Hanya admin organisasi yang dapat mengubah pipeline").

### 11.4 `/workbench`

```
┌ PageHeader: Data Workbench ─────────────────────────── [Riwayat run] ┐
│ ┌ Input ───────────────────┐ ┌ Hasil ───────────────────────────────┐ │
│ │ [Upload|FDSN|Snapshot]   │ │ Run A: Standard     Run B: Custom    │ │
│ │ ⇪ tarik file .mseed/.zip │ │ ┌ Pick ──┐┌ Arrival ┐┌ Event ──────┐ │ │
│ │ Stasiun: IA.MNAI, +3     │ │ │ 14 | 22││ P | P+S ││ M4.6 | M4.71│ │ │
│ │ Konfigurasi A: Standard ▾│ │ └────────┘└─────────┘│ ERH — | 3.1 │ │ │
│ │ ☑ Bandingkan  B: Custom ▾│ │ Latensi 412 | 1.380 ms└─────────────┘ │ │
│ │ Estimasi: A 32 + B 52 kr │ │ waveform Z/N/E + garis P (--pick-p)   │ │
│ │ (saldo 8.600 kredit)     │ │ dan S (--pick-s) per run              │ │
│ │ [Jalankan analisis]      │ │                                       │ │
│ └──────────────────────────┘ └───────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────┘
```

Di mobile, kedua panel ditumpuk. Hasil menjadi tab per run, dan kartu selisih metrik
diletakkan di atas waveform.

### 11.5 Perubahan halaman lain

| Halaman | Perubahan |
|---|---|
| Home | Kartu "Plan & Kredit" (plan, sisa kredit, perkiraan habis, pipeline aktif) dan badge tier pada feed event. |
| Events (`eq-view`) | Badge tier di `EventDetailDrawer`; elips error di peta jika `error_ellipse` ada. |
| Trace | Garis S hanya muncul jika fase S dihitung. Legenda menjelaskan tier pick. |
| Origin Locator | Tab Magnitudo/Lokasi menampilkan `EmptyState` jika `locmag` di-skip; field ketidakpastian hanya jika ada. |
| Config → Pengguna | Kolom Role & status undangan; tombol "Undang". Penugasan stasiun per user diganti `org_stations`. |
| Config → Stasiun | Tab Katalog / Stasiun Org / Import; progress kuota (`progress progress-primary`); status koneksi. |

### 11.6 dev:preview

- Fixture baru di `web/src/preview/fixtures.ts`: `plans`, `pricingCatalog`, `credits`,
  `pipelineProfile`, `modelCards`, `runs`, `invites`; rute mock baru di `mock-adapter.ts` untuk
  `/pipeline/estimate`, `/pipeline/apply`, `/billing/*`, `/runs*`, `/org/*`.
- `tier-fixtures.ts` (bagian 6.4) untuk hasil per tier.
- Pengalih di preview lewat query, mis. `?role=viewer&plan=free&credits=0`, supaya semua
  kombinasi (termasuk kredit 80%, habis, dan `degraded`) bisa diuji di light/dark dan
  lebar ponsel.

---

## 12. Roadmap Bertahap

| Fase | Isi | Selesai jika |
|---|---|---|
| **F0 Stabilisasi & keamanan** | Bug di bagian 2 (locmag `_id`, `gc_counter`, append arrival, station service, seed), auth di semua endpoint terbuka, `group_id`, policy Redis, index Mongo, kerangka pytest (`services/api/tests`). | Satu file mseed replay menghasilkan pick → cluster → event; endpoint tanpa token membalas 401. |
| **F1 Organisasi & user** | `organizations`, role baru, modul auth bersama, migrasi user, undangan, reset password, `/user/me` baru. | Matriks izin 8.1 lulus test; data org lain tidak terlihat. |
| **F2 Plan, kredit & langganan** | `pricing_catalog` (bobot), `plans` (termasuk Gratis), `subscriptions`, `pipeline_profiles`, `credit_ledger`, `PricingService`, estimate/apply pipeline, quote/checkout plan & top-up, `ManualProvider`, compiler baru. | Org baru otomatis Gratis + Standard; estimasi = perhitungan meter (test); ledger seimbang. |
| **F3 Eksekusi bertingkat** | `ai/shared/seisra_pipeline`, `pipeline_ctx`, lane, gating, profil tier di 4 worker, `execution_meta`, meter kredit per jam, fallback `low` + `degraded`, job audit kepatuhan. | Test diferensiasi & kepatuhan (bagian 14) lulus; kredit habis → fallback tanpa putus. |
| **F4 Workbench** | `services/runner`, upload/FDSN/snapshot, `/runs`, compare, reservasi & pemotongan kredit. | Dua run compare dari file sama menghasilkan metrik berbeda dan kredit tercatat sesuai bobot. |
| **F5 Frontend** | Semua bagian 11. Bisa dikerjakan paralel sejak F2 lewat `dev:preview`. | Lulus cek visual light/dark/ponsel + `npm run build`. |
| **F6 Model per tier** | Dataset benchmark beku, pelatihan model khusus per fase × tier, model card di `model_registry`, adapter didaftarkan di registry. | Setiap model lulus aturan 5.4 (lebih baik dari tier di bawahnya) sebelum status naik `preview` → `available`. |

Urutan wajib: F0 → F1 → F2 → F3 → F4. F5 berjalan paralel. F6 berkelanjutan.

---

## 13. Risiko & Mitigasi

| Risiko | Mitigasi |
|---|---|
| Compute naik seiring jumlah lane | Lane dibagi antar org berprofil sama; batas jumlah lane custom aktif (env `MAX_CUSTOM_LANES`); metrik latensi per lane. |
| Buffer Redis terusir (LRU) | Pisahkan Redis buffer AI tanpa eviksi atau `volatile-lru` + TTL eksplisit. |
| Tier dianggap menyesatkan | Badge Preview, bobot Preview = tier di bawahnya, status hanya dinaikkan setelah lulus benchmark; model card tampil di UI. |
| Paket Gratis disalahgunakan / membebani compute | Satu org Gratis per email terverifikasi, kuota 5 stasiun, `max_tier` medium, fallback `low` dibatasi 5 stasiun. |
| Kredit salah hitung | `credit_ledger` append-only, satu `PricingService`, rekonsiliasi harian ledger vs meter, test angka contoh bagian 7.3. |
| Hasil tidak sesuai pilihan user | `execution_meta` wajib + job audit kepatuhan per jam + alert. |
| File upload berbahaya/besar | Batas ukuran, validasi `obspy.read`, ekstraksi zip aman (tolak path traversal), folder per org, retensi 30 hari. |
| Data sandbox bocor ke katalog live | Field `source` wajib + index; query live selalu memfilter; test khusus. |
| Migrasi user lama | Script migrasi idempoten + backup sebelum jalan; semua user lama masuk org Default. |
| Deploy ke server kampus (`riset-01`) | Sistem bersama: deploy hanya atas permintaan eksplisit (lihat `AGENTS.md`). |

---

## 14. Verifikasi

1. **Diferensiasi hasil (golden test pytest).** Satu file mseed gempa dijalankan dengan
   Hemat, Standard, Presisi, dan Custom `p_pick + association`. Jumlah pick, ada/tidaknya
   fase S, jumlah event, field ketidakpastian, latensi dan kredit terpakai harus berbeda
   sesuai matriks bagian 5 dan bobot bagian 7.
2. **Default/Custom & Gratis.** Org baru langsung plan Gratis + pipeline Standard dengan
   sisa kredit tampil; beralih ke Custom lalu kembali ke Default dengan satu klik;
   `subscription_events` mencatat semuanya. Tier di atas `max_tier` ditolak (`TIER_ABOVE_PLAN`).
3. **Kredit.** Estimasi `/pipeline/estimate` sama dengan hasil meter untuk 24 jam simulasi;
   angka contoh bagian 7.3 menjadi test unit `PricingService`; quote plan/top-up yang
   kedaluwarsa atau versi katalog berubah → checkout ditolak.
4. **Kredit habis.** Saldo dipaksa 0 → dalam ≤ 1 jam live pindah ke `fallback-low` (maks.
   5 stasiun), hasil membawa `degraded`, Workbench membalas `402`, banner muncul; top-up →
   profil semula kembali.
5. **Kepatuhan eksekusi.** Untuk setiap kombinasi preset/custom yang diuji, `tiers` dan
   `profile_version` di semua hasil sama dengan profil aktif org (job audit tidak memberi alert).
6. **RBAC & isolasi.** Viewer tidak bisa mengubah apa pun; user org A tidak menerima
   data org B lewat REST maupun WebSocket.
7. **Stage gating.** Phase Arrival mati → event tanpa S dan `arrival_source: "p_pick"`,
   dan bobotnya tidak dihitung; LocMag mati → UI menampilkan `EmptyState`, bukan data kosong.
8. **UI.** Semua halaman baru dicek di tema `seisra`, `seisra-dark`, dan lebar ponsel lewat
   `npm run dev:preview`; `npm run build` lulus.
9. **Integritas.** `docker compose config -q`, `python -m compileall -q services ai`, dan
   pytest lulus.
