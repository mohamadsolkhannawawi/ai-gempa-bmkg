# Rencana Pengembangan Model per Tier

> Rencana jangka panjang untuk fase F6 di [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
> Dikerjakan setelah data dan waktu cukup. Sampai saat itu aplikasi berjalan dengan
> **algoritma bawaan** per tier (DESIGN §5.2), dan model baru cukup **didaftarkan** tanpa
> mengubah kode aplikasi (DESIGN §5.4).

## 1. Prinsip

1. **Kontrak tetap, mesin bisa diganti.** Setiap fase × tier punya kontrak input/output yang
   sama (DESIGN §5.4). Model baru menggantikan algoritma bawaan lewat registry
   (`shared/tier-profiles.json` → `models`) tanpa perubahan di API atau frontend.
2. **Diukur sebelum dipromosikan.** Model naik dari `preview` ke `available` hanya jika lulus
   kriteria §4 pada benchmark beku yang sama (DESIGN §5.3).
3. **Pelatihan di luar aplikasi** (PRD §9). Repo aplikasi hanya menerima file model, adapter,
   dan *model card*.
4. **Tier = kompromi biaya × akurasi.** Tier lebih tinggi boleh lebih lambat dan lebih mahal,
   tetapi harus terbukti lebih akurat dan memberi informasi ketidakpastian yang lebih kaya.

## 2. Kondisi saat ini

| Fase | low | medium | high | extra_high |
|---|---|---|---|---|
| P-Pick | AIC ketat, Z saja | AIC 3 kanal | AIC + CNN `cnnset_8s_20hz_0.h5` (model lama, belum tervalidasi) | AIC + CNN ketat + `uncertainty_sec` |
| Phase Arrival | P dari pick | `ar_pick` P+S | `ar_pick` rapat + uji S−P | 3 pita frekuensi, `dt_p`/`dt_s` |
| Association | per-pick | jendela waktu + jarak | DBSCAN travel-time + `azimuth_gap`, `rms_residual` | DBSCAN rapat |
| LocMag | CNN 1 stasiun, kedalaman tetap | CNN + scaler (`cnnset_locmag_new.h5`) | CNN per stasiun, rata-rata berbobot + galat | bootstrap 20× + elips |

Semua sel di atas adalah perhitungan nyata. Model `.h5` yang ada berasal dari sistem lama
dan belum pernah diukur dengan benchmark. Itulah alasan tier high/extra_high masih `preview`.

## 3. Target arsitektur model per tier

Kolom "Kandidat" adalah usulan awal. Kandidat lain boleh dipakai selama kontraknya sama dan
kriteria §4 terpenuhi. Kandidat yang butuh PyTorch/SeisBench memerlukan persetujuan
dependency (AGENTS.md) dan dijalankan lewat adapter `entry`.

| Fase | Tier | Kandidat | Jenis | Perangkat | Bentuk pendaftaran |
|---|---|---|---|---|---|
| P-Pick | low | STA/LTA atau AIC (tetap) | algoritma | CPU | — (bawaan) |
| | medium | CNN ringan 3C (arsitektur `cnnset` dilatih ulang dengan data Indonesia) | model | CPU | `file` `.h5` (160×3 → prob) |
| | high | PhaseNet (U-Net), *fine-tune* data Indonesia | model | CPU/GPU | `entry` adapter |
| | extra_high | Ensemble PhaseNet + EQTransformer, MC-dropout → `uncertainty_sec` | model | GPU disarankan | `entry` adapter |
| Phase Arrival | low | P dari pick (tetap) | algoritma | CPU | — |
| | medium | `ar_pick` (tetap) | algoritma | CPU | — |
| | high | PhaseNet P+S | model | CPU/GPU | `entry` |
| | extra_high | EQTransformer + ensemble; `dt_p`/`dt_s` = sebaran ensemble | model | GPU | `entry` |
| Association | low | per-pick (tetap) | algoritma | CPU | — |
| | medium | jendela waktu + jarak (tetap) | algoritma | CPU | — |
| | high | REAL atau DBSCAN travel-time dengan model kecepatan 1D | algoritma | CPU | `entry` |
| | extra_high | GaMMA atau PyOcto → `association_probability` | model probabilistik | CPU | `entry` |
| LocMag | low | CNN 1 stasiun (tetap), kedalaman tetap | model | CPU | `file` |
| | medium | CNN 1 stasiun dilatih ulang + scaler | model | CPU | `file` (160×3 → 5 nilai) |
| | high | Lokasi grid-search (gaya NonLinLoc, model kecepatan 1D Indonesia) + ML magnitude terkalibrasi BMKG | algoritma + model | CPU | `entry` |
| | extra_high | Lokasi probabilistik (PDF/bootstrap) + magnitudo multi-stasiun (GNN atau ensemble) + elips | model | CPU/GPU | `entry` |

## 4. Kriteria penerimaan per tier

Angka di bawah adalah **target awal**. Angka final dikalibrasi setelah baseline F6.2, lalu
dibekukan per versi benchmark. Aturan tambahan: metrik utama tier harus lebih baik secara
bermakna dari tier `available` di bawahnya (uji bootstrap, p < 0,05).

| Fase | Metrik | low | medium | high | extra_high |
|---|---|---|---|---|---|
| P-Pick | F1 pick (toleransi 0,5 s) | ≥ 0,70 | ≥ 0,80 | ≥ 0,88 | ≥ 0,92 |
| | Median \|Δt\| P | ≤ 0,50 s | ≤ 0,30 s | ≤ 0,15 s | ≤ 0,10 s |
| | Kalibrasi probabilitas (ECE) | — | — | ≤ 0,05 | ≤ 0,03 |
| | Cakupan interval 90% `uncertainty_sec` | — | — | — | ≥ 85% |
| Phase Arrival | F1 S | — | ≥ 0,60 | ≥ 0,75 | ≥ 0,85 |
| | Median \|Δt\| S | — | ≤ 0,60 s | ≤ 0,40 s | ≤ 0,25 s |
| Association | Event recall | — | ≥ 0,70 | ≥ 0,85 | ≥ 0,92 |
| | False association rate | — | ≤ 0,20 | ≤ 0,10 | ≤ 0,05 |
| LocMag | Median galat episenter | ≤ 50 km | ≤ 30 km | ≤ 15 km | ≤ 10 km |
| | Median galat kedalaman | — | ≤ 30 km | ≤ 20 km | ≤ 10 km |
| | MAE magnitudo | ≤ 0,6 | ≤ 0,4 | ≤ 0,3 | ≤ 0,2 |
| | Cakupan elips 90% | — | — | — | ≥ 85% |
| Semua | Latensi per pesan (p95) | ≤ 0,1 s | ≤ 0,5 s | ≤ 2 s | ≤ 5 s |

## 5. Data

### 5.1 Sumber

| Sumber | Isi | Kegunaan |
|---|---|---|
| Katalog + pick manual BMKG (butuh kerja sama) | P/S analis, lokasi, kedalaman, magnitudo | Label utama Indonesia (sangat disarankan) |
| ISC Bulletin (reviewed) | Arrival P/S dari banyak agensi, termasuk Indonesia | Label publik pengganti |
| USGS ComCat, GEOFON | Lokasi & magnitudo | Ground truth lokasi/magnitudo |
| Waveform FDSN: GEOFON (GE, termasuk arsip GE-BMKG sampai Agustus 2026), EarthScope (II, IU, PS, MY, MS), AusPass (S1, AU) | Waveform 3 komponen | Input pelatihan dan benchmark |
| Dataset publik: STEAD, INSTANCE, ETHZ (lewat SeisBench) | Jutaan jendela berlabel | *Pretraining* sebelum *fine-tune* Indonesia |

### 5.2 Volume minimum (perkiraan)

| Tier | Jendela P berlabel | Jendela S | Event (lokasi/magnitudo) | Jendela noise |
|---|---|---|---|---|
| medium | 10.000 | 5.000 | 2.000 | ≥ jumlah jendela P |
| high | 50.000 | 25.000 | 5.000 | ≥ jumlah jendela P |
| extra_high | 100.000+ (+ pretraining) | 50.000+ | 10.000+ | ≥ jumlah jendela P |

### 5.3 Spesifikasi sampel

- **Kanal:** 3 komponen (Z/N/E atau Z/1/2 dirotasi ke N/E), tanpa gap > 0,5 s, tidak clipping.
- **Laju & panjang:** model `file` mengikuti kontrak bawaan, yaitu 20 Hz × 8 s (160 sampel × 3).
  Model `entry` boleh memakai jendela/laju sendiri (misalnya 100 Hz × 30 s) dan melakukan
  resampling di adapter.
- **Normalisasi:** sama persis saat latih dan inferensi (misalnya per jendela, per
  komponen, dibagi deviasi standar), dan dicatat di model card.
- **Label:** waktu P/S (UTC), bobot/kualitas pick analis, id event, lokasi, kedalaman,
  magnitudo beserta jenisnya (Mw/ML/mb disatukan dengan konversi yang terdokumentasi),
  dan metadata stasiun (koordinat, respons instrumen).
- **Kontrol mutu:** SNR minimum, buang pick dengan residual travel-time ekstrem, buang
  duplikat stasiun-event.

## 6. Prosedur pelatihan

1. **Ingest:** unduh katalog + arrival (ISC/BMKG) dan waveform FDSN untuk setiap pasangan
   event-stasiun. Simpan sebagai dataset ber-versi (DVC), jangan di repo aplikasi.
2. **Pra-proses:** detrend, taper, bandpass 1–20 Hz (atau sesuai model), resample,
   koreksi respons bila dibutuhkan magnitudo.
3. **Split anti-bocor:** pembagian per **event** (bukan per jendela), 70/15/15. Ditambah
   *holdout* waktu (6 bulan terakhir) dan *holdout* geografis (satu wilayah tidak dilihat
   saat latih).
4. **Augmentasi:** noise nyata, geser waktu, skala amplitudo, gap sintetis, kanal hilang
   (untuk ketahanan tier medium ke bawah).
5. **Latih:** pretraining dataset publik → fine-tune Indonesia. Catat seed, konfigurasi,
   hash data, dan metrik di MLflow (repo terpisah, misalnya `seisra-models`).
6. **Kalibrasi:** kalibrasi probabilitas (temperature scaling), pilih ambang per tier dari
   kurva presisi–recall pada set validasi.
7. **Evaluasi:** jalankan skrip benchmark F6.1 pada benchmark beku; bandingkan dengan tier di
   bawahnya dan dengan baseline bawaan.
8. **Ekspor:** file `.h5` (kontrak `file`) atau modul adapter + bobot (kontrak `entry`),
   checksum sha256, dan model card (DESIGN §5.3).

Perangkat yang disarankan: 1 GPU 24 GB untuk high/extra_high, CPU cukup untuk medium.
Inferensi di server mengikuti anggaran latensi §4.

## 7. Pendaftaran & rilis

1. Salin file/adapter ke `./models` di server (tidak masuk git, lihat `models/README.md`).
2. Daftarkan di `shared/tier-profiles.json` → `models.<fase>.<tier>` (`file` atau `entry`,
   `model_id`, versi).
3. Simpan model card di `shared/model-cards/<model_id>.json` (masuk git, tanpa bobot model).
4. Restart worker AI fase tersebut. `execution_meta.model_variants` kini menampilkan
   `model_id[tier]`.
5. Bandingkan dengan Workbench Compare (input sama, tier lama vs baru) dan jalankan
   `tests/server/e2e_check.py`.
6. Bila lulus §4: superadmin mengubah status di `/admin/catalog` (`preview` → `available`)
   dan mencatatnya di log IMPLEMENTATION_PLAN.
7. **Rollback:** hapus entri di `models` lalu restart worker; registry kembali ke algoritma
   bawaan tanpa downtime data.

## 8. Tahapan & perkiraan effort

Asumsi: 1 ML engineer penuh waktu + 1 seismolog paruh waktu, data BMKG/ISC tersedia.

| Tahap | Isi | Perkiraan |
|---|---|---|
| M1 = F6.1 | Benchmark beku (≥ 300 event Indonesia berlabel) + skrip evaluasi per fase | 2–3 minggu |
| M2 = F6.2 | Ukur semua tier bawaan, isi `model_registry`, kalibrasi angka §4 | 1 minggu |
| M3 | Integrasi model *pretrained* (PhaseNet/EQTransformer, GaMMA) lewat adapter | 3–4 minggu |
| M4 = F6.3 | Fine-tune Indonesia per fase × tier, mulai P-Pick dan LocMag | 2–4 bulan |
| M5 = F6.4 | Promosi status, pemantauan drift (distribusi SNR/confidence per minggu) | berkelanjutan |

## 9. Risiko

| Risiko | Mitigasi |
|---|---|
| Label BMKG tidak tersedia | Mulai dari ISC + dataset publik; tandai model "belum dikalibrasi Indonesia" di model card |
| Stasiun live sedikit dan banyak di luar Indonesia | Benchmark memakai arsip FDSN historis (termasuk arsip GE-BMKG); evaluasi per konfigurasi stasiun |
| Kebocoran data latih → metrik palsu | Split per event + holdout waktu/geografis (§6.3) |
| Model berat memperlambat live | Anggaran latensi §4; tier berat hanya untuk Workbench bila gagal anggaran |
| Dependency PyTorch membesar image | Adapter di worker terpisah atau image khusus tier high+, setelah disetujui |
