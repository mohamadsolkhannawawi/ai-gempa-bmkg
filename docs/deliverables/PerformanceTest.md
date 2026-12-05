---
template: Template Dokumen Pengujian Performa.docx
file: Performance-Test-Seisra-v1.0.docx
judul: Performance Testing Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 05 Desember 2026
---
# 1. Pendahuluan

## 1.1 Tujuan

Dokumen ini mendokumentasikan pengujian performa Seisra: waktu respons API dasbor di bawah beban, kapasitas koneksi WebSocket, latensi pipeline AI dari waveform sampai event, durasi run Workbench, serta kestabilan ingest stasiun live. Hasilnya menjadi dasar keputusan kapasitas sebelum rilis.

## 1.2 Ruang Lingkup

- Layanan sistem di server riset-01: web (nginx), api, ws-general, pipeline AI (p-pick, phase-arrival, association, locmag), runner, Kafka, Redis, MongoDB.
- Endpoint yang diuji: GET /api/v1/user/me, /event/getall, /station/org, /billing/summary, /pipeline/catalog, dan WebSocket /wsevent.
- Di luar cakupan: uji ketahanan multi-hari, uji beban tulis (upload massal), dan akurasi model AI.

# 2. Target Performa

| Area | Target | Dasar |
|---|---|---|
| API baca dasbor | p95 < 300 ms, error < 1% pada 50 pengguna serentak | PLAN_RILIS §7 |
| WebSocket live | 100 klien tersambung, ≥ 99% upgrade berhasil, p95 koneksi < 1 s | PLAN_RILIS §7 |
| Latensi pipeline live (tier medium) | Tidak lebih buruk dari kondisi sebelum F0 | PRD NFR5 |
| Ingest stasiun | 23 stasiun tanpa antrean consumer yang terus naik | PLAN_RILIS §7 |
| Run Workbench | Selesai dalam batas tunggu runner (≤ 15 menit) | RUNNER_SETTLE_MAX_SEC |

# 3. Lingkungan dan Alat Uji

## 3.1 Lingkungan Sistem

| Komponen | Spesifikasi |
|---|---|
| Server | riset-01, Docker Compose project seisra (spesifikasi CPU/RAM tercatat otomatis di bagian Host hasil run) |
| Kafka | 1 broker, topic waveform_seedlink 4 partisi, key NET.STA |
| P-Pick | 2 replika service (gunicorn 1 worker) + 4 replika consumer |
| Penyimpanan | MongoDB 4.4, Redis (cache), redis-ai (buffer pipeline, tanpa eviksi) |
| Jaringan | Uji dijalankan di host server melalui port web (nginx) |

## 3.2 Alat Uji dan Metode Pengukuran

| Alat | Fungsi |
|---|---|
| k6 0.54 (image grafana/k6) | Beban HTTP dan WebSocket, metrik p50/p95/maks, error rate, threshold |
| tests/perf/pipeline_stats.py | Latensi per tahap dari execution_meta.latency_ms hasil live 24 jam, durasi run Workbench |
| kafka-consumer-groups.sh | Antrean (lag) consumer P-Pick |
| docker stats | CPU dan memori per container |

Semua uji dijalankan dengan satu perintah: `sh tests/perf/run_perf.sh`. Hasil tersimpan di tests/perf/results/<waktu>/summary.md.

## 3.3 Data Uji

- Akun superadmin (melihat semua organisasi, kasus terberat untuk query baca).
- Data live dari 23 stasiun publik selama 24 jam terakhir.
- Run Workbench dari samples/palu-2018-mseed.zip (5 stasiun × 3 komponen, 6 menit, 20 Hz).

# 4. Skenario Pengujian

| ID | Jenis | Tujuan | Beban |
|---|---|---|---|
| PT-01 | Smoke | Memastikan endpoint baca berfungsi dan baseline latensi | 5 pengguna, 1 menit, 5 endpoint per iterasi |
| PT-02 | Load | Latensi dan error pada beban target | Naik ke 50 pengguna (1 menit), tahan 3 menit, turun 1 menit |
| PT-03 | WebSocket | Kapasitas klien live | 100 klien /wsevent, masing-masing 60 detik |
| PT-04 | Latensi pipeline | Waktu proses per tahap pada data live | Hasil live 24 jam |
| PT-05 | Workbench | Durasi run end-to-end | Run e2e (5 konfigurasi) |
| PT-06 | Ingest | Kestabilan antrean dan sumber daya | Snapshot lag consumer dan docker stats |

# 5. Hasil Pengujian

## 5.1 API Baca (PT-01, PT-02)

| Metrik | Nilai |
|---|---|
| Total permintaan | Menunggu hasil run_perf.sh |
| Throughput (req/s) | Menunggu hasil run_perf.sh |
| p95 http_req_duration PT-02 | Menunggu hasil run_perf.sh |
| Error rate PT-02 | Menunggu hasil run_perf.sh |
| Threshold p95 < 300 ms | Menunggu hasil run_perf.sh |

| Endpoint | Permintaan | Rata-rata | p95 | Maks | Error |
|---|---|---|---|---|---|
| user/me | – | – | – | – | – |
| event/getall | – | – | – | – | – |
| station/org | – | – | – | – | – |
| billing/summary | – | – | – | – | – |
| pipeline/catalog | – | – | – | – | – |

## 5.2 WebSocket (PT-03)

| Metrik | Nilai |
|---|---|
| Klien tersambung (101) | Menunggu hasil run_perf.sh |
| p95 waktu koneksi | Menunggu hasil run_perf.sh |

## 5.3 Pipeline dan Workbench (PT-04, PT-05)

| Tahap | n | p50 | p95 | Maks |
|---|---|---|---|---|
| p_pick | – | – | – | – |
| phase_arrival | – | – | – | – |
| association | – | – | – | – |
| locmag | – | – | – | – |
| Durasi run Workbench | – | – | – | – |

## 5.4 Ingest (PT-06)

Hasil pengamatan selama uji end-to-end 05 Desember 2026:

| Kondisi | Lag consumer P-Pick | Keterangan |
|---|---|---|
| Sebelum perbaikan (1 partisi, 1 consumer) | 4.266 pesan dan naik | Run Workbench menunggu hingga batas 15 menit; semua tier 0 pick |
| Setelah perbaikan (4 partisi, 4 consumer) | Turun; run selesai dalam batas tunggu | Semua tier menghasilkan pick (e2e 68/69) |

# 6. Analisis Bottleneck

| No | Bottleneck | Bukti | Dampak |
|---|---|---|---|
| 1 | Topic waveform satu partisi dan consumer P-Pick sinkron (satu request HTTP per pesan) | Lag 4.266 pesan; replika p-pick menganggur | Diperbaiki: 4 partisi dengan key per stasiun, 4 consumer; skala lanjut dengan menaikkan waveform_partitions dan replika |
| 2 | Pemuatan model CNN tier high pada request pertama | Timeout lama 120 s lebih kecil dari batas tugas 300 s | Diperbaiki: timeout gunicorn/nginx 330 s, consumer 340 s, max_poll_interval 600 s; preload model direkomendasikan |
| 3 | Bundel JavaScript utama 1,96 MB (gzip 639 KB) | Keluaran vite build | Muat awal halaman lebih lambat di jaringan lambat; code splitting per route direkomendasikan |
| 4 | Kafka, MongoDB, dan Redis satu node | compose.yaml | Tidak ada redundansi; kapasitas dibatasi satu server |

# 7. Kesimpulan dan Rekomendasi

## 7.1 Kesimpulan

Pipeline Workbench dan live kini mampu memproses 23 stasiun live bersamaan dengan run Workbench setelah topic waveform dipartisi per stasiun. Angka latensi API, kapasitas WebSocket, dan latensi pipeline diisi dari hasil `tests/perf/run_perf.sh` di server rilis.

## 7.2 Rekomendasi

| Prioritas | Rekomendasi | Perkiraan dampak |
|---|---|---|
| Tinggi | Jalankan run_perf.sh setelah setiap perubahan pipeline dan simpan summary.md sebagai baseline | Regresi performa terdeteksi sebelum rilis |
| Tinggi | Pantau lag consumer P-Pick; naikkan waveform_partitions dan p_pick_consumer_replicas bila lag terus naik | Latensi live tetap rendah saat stasiun bertambah |
| Sedang | Preload model CNN saat worker p-pick start | Menghilangkan jeda request pertama tier high |
| Sedang | Code splitting route dashboard | Muat awal lebih cepat |
| Rendah | Rencanakan replikasi MongoDB/Kafka untuk produksi institusi | Ketersediaan lebih tinggi |

# 8. Batasan Pengujian

- Uji dijalankan dari host server yang sama, sehingga latensi jaringan pengguna tidak terukur.
- Server riset-01 dipakai bersama; beban lain dapat memengaruhi hasil.
- Latensi pipeline bergantung pada gempa nyata yang terjadi selama periode pengamatan.
- Tier high/extra_high memakai model Preview; latensi akan berubah saat model per tier didaftarkan.
