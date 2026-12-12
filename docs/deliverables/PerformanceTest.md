---
template: Template Dokumen Pengujian Performa.docx
file: Performance-Test-Seisra-v1.0.docx
judul: Performance Testing Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 06 Desember 2026
---
# 1. Pendahuluan

## 1.1 Tujuan

Dokumen ini mendokumentasikan pengujian performa Seisra: waktu respons halaman web dan API dasbor di bawah beban, kapasitas koneksi WebSocket, latensi pipeline AI dari waveform sampai event, durasi run Workbench, serta kestabilan ingest stasiun live. Hasilnya menjadi dasar keputusan kapasitas sebelum rilis.

## 1.2 Ruang Lingkup

- Layanan sistem di server riset-01: web (nginx), api, ws-general, pipeline AI (p-pick, phase-arrival, association, locmag), runner, Kafka, Redis, MongoDB.
- Endpoint yang diuji: GET / (halaman web), GET /api/v1/user/me, /event/getall, /station/org, /billing/summary, /pipeline/catalog, dan WebSocket /wsevent.
- Di luar cakupan: uji ketahanan multi-hari, uji beban tulis (unggahan massal), latensi jaringan pengguna di luar server, dan akurasi model AI.

# 2. Target Performa

| Area | Target | Dasar |
|---|---|---|
| Halaman web dan API baca dasbor | p95 < 300 ms per endpoint dan untuk seluruh PT-02, error < 1% pada 50 pengguna serentak | PLAN_RILIS §7 |
| WebSocket live | 100 klien tersambung, ≥ 99% menerima pesan pertama `status: connected`, p95 waktu koneksi < 1 s, 0 penutupan 4401 | PLAN_RILIS §7 |
| Latensi pipeline live end-to-end (tier medium) | p50 dan p95 latensi origin sampai event tidak lebih buruk dari baris baseline (event pipeline lama) | PRD NFR5 |
| Ingest stasiun | 23 stasiun tanpa lag consumer P-Pick yang terus naik di tiga titik sampel | PLAN_RILIS §7 |
| Run Workbench | Selesai dalam batas tunggu runner (`RUNNER_SETTLE_MAX_SEC` = 900 s) | `.env.example` |

# 3. Lingkungan dan Alat Uji

## 3.1 Lingkungan Sistem

| Komponen | Spesifikasi |
|---|---|
| Server | riset-01, Docker Compose project `seisra`. Jumlah core CPU (`nproc`) dan RAM (`free -h`) tercatat otomatis di bagian Host hasil run. |
| Arsitektur | Satu node Docker Compose. Container `web` (nginx) menjadi satu-satunya pintu masuk. `api` uvicorn dengan `API_WORKERS` proses (bawaan 2); `ws-general` uvicorn 32 worker; `ws-waveform` 64 worker. Kafka 1 broker, topic waveform 4 partisi dengan key NET.STA. P-Pick 2 replika service (gunicorn 1 worker) di belakang `p-pick-lb` (nginx) dan 4 replika consumer; phase-arrival, association, locmag, dan runner masing-masing 1 container. MongoDB 4.4, Redis cache (512 MB, LRU), redis-ai (256 MB, tanpa eviksi). |
| Batas waktu aplikasi | Tugas P-Pick 300 s (`pick_service.py`); gunicorn P-Pick 330 s; `p-pick-lb` `proxy_read_timeout` 330 s; request consumer ke P-Pick 340 s; Kafka `max_poll_interval_ms` 600 s. nginx `web`: `/api/` memakai bawaan nginx 60 s, unggahan Workbench 300 s, WebSocket dan Socket.IO 1 jam. Tunggu hasil runner maks. 900 s. |
| Penyedia rute | nginx di container `web` (port `WEB_PORT`) meneruskan `/api`, `/record-api`, `/socket.io`, dan `/ws*` ke layanan internal (`web/nginx.conf`). |
| Batas waktu proxy publik | Ditentukan reverse proxy publik di depan `web`; konfigurasinya di luar repositori. Uji dijalankan langsung ke port `web` di host sehingga tidak melewati proxy publik. |
| Jaringan | Uji dijalankan di host server ke `http://localhost:<WEB_PORT>` (k6 dengan `--network host`). |

## 3.2 Alat Uji dan Metode Pengukuran

| Alat | Fungsi |
|---|---|
| Grafana k6 0.54.0 (image `grafana/k6:0.54.0`) | `tests/perf/api_read.js` (PT-01, PT-02) dan `tests/perf/ws_clients.js` (PT-03). Metrik avg, p90, p95, maks, error rate, `vus_max`, dan threshold; hasil diekspor ke `api.json` dan `ws.json`. |
| `tests/perf/pipeline_stats.py` (Python, dijalankan di container `api`) | Latensi per tahap dari `execution_meta.latency_ms` hasil live, latensi end-to-end, baris baseline, dan durasi run Workbench (PT-04, PT-05). |
| `kafka-consumer-groups.sh` | Total lag consumer group P-Pick di semua partisi (PT-06). |
| `docker stats` + `/proc/loadavg` | CPU dan memori per container serta load average host (PT-06). |
| `tests/perf/run_perf.sh` | Menjalankan semua uji dengan satu perintah dan menulis tabel Ringkasan. |

Metode pengukuran:

- **API baca.** Setiap iterasi meminta enam endpoint sekaligus (`http.batch`) lalu jeda 1 detik. Permintaan dihitung berhasil bila halaman web menjawab 200 dan setiap API menjawab 200 dengan `status === true`. Setup login gagal menghentikan uji, sehingga hasil tidak pernah berisi 401. Threshold per endpoint membuat k6 mengekspor metrik per endpoint.
- **WebSocket.** Upgrade 101 terjadi sebelum token diperiksa, sehingga klien dihitung tersambung hanya bila pesan pertama server berisi `status: connected`. Kode penutupan dihitung per kode; penutupan 4401 (token ditolak) harus 0.
- **Latensi per tahap.** Waktu komputasi tahap itu saja (`execution_meta.latency_ms`) pada hasil live 24 jam terakhir.
- **Latensi end-to-end.** `event.created_at − event.origin_time` untuk event live: mencakup rambat gelombang, buffer SeedLink, antrean, dan semua tahap. Nilai di luar 0 sampai 3.600 s diabaikan karena berasal dari replay.
- **Baseline NFR5.** Baris yang sama dihitung dari 1.000 event terbaru tanpa `execution_meta`, yaitu event pipeline lama sebelum F0.
- **Ingest.** Lag consumer, `docker stats`, dan `/proc/loadavg` diambil tiga kali: sebelum uji, setelah PT-02, dan di akhir run.

Semua uji dijalankan dari root repositori di server dengan `sh tests/perf/run_perf.sh`. Akun uji dibaca dari `.env` dan diteruskan ke k6 sebagai environment, bukan argumen. Hasil tersimpan di `tests/perf/results/<waktu UTC>/` (`summary.md`, `api.json`, `ws.json`).

## 3.3 Data Uji

- Akun superadmin (melihat semua organisasi, kasus terberat untuk query baca).
- Data live dari 23 stasiun publik selama 24 jam terakhir; event lama tanpa `execution_meta` sebagai baseline.
- Run Workbench dari `samples/palu-2018-mseed.zip` (5 stasiun × 3 komponen, 6 menit, 20 Hz) yang dibuat oleh uji end-to-end (`tests/server/e2e_check.py`, 5 konfigurasi pipeline).

# 4. Skenario Pengujian

| ID | Jenis | Tujuan | Beban |
|---|---|---|---|
| PT-01 | Smoke | Memastikan halaman web dan API baca berfungsi serta baseline latensi | 5 pengguna, 1 menit, 6 endpoint per iterasi |
| PT-02 | Load | Latensi dan error pada beban target | Mulai menit 1:10; naik ke 50 pengguna (1 menit), tahan 3 menit, turun 1 menit |
| PT-03 | WebSocket | Kapasitas klien live | 100 klien /wsevent serentak, masing-masing 60 detik |
| PT-04 | Latensi pipeline | Waktu proses per tahap dan end-to-end pada data live, dibandingkan baseline | Hasil live 24 jam |
| PT-05 | Workbench | Durasi run dari mulai sampai selesai | Run selesai dalam 24 jam terakhir |
| PT-06 | Ingest | Kestabilan antrean dan sumber daya | Lag consumer, `docker stats`, dan load average pada 3 titik sampel |

# 5. Hasil Pengujian

Sel bertanda "Diisi dari hasil run_perf.sh" diisi dari `tests/perf/results/<waktu UTC>/summary.md` hasil `sh tests/perf/run_perf.sh` di server rilis; bagian Ringkasan berkas itu memuat tabel per endpoint dalam urutan kolom yang sama.

Sumber data: `tests/perf/results/<waktu UTC>/summary.md`, `api.json`, dan `ws.json` (diisi dari hasil run_perf.sh).

## 5.1 API Baca (PT-01, PT-02)

| Metrik | Nilai |
|---|---|
| Total permintaan | Diisi dari hasil run_perf.sh |
| Throughput (req/s) | Diisi dari hasil run_perf.sh |
| Rata-rata PT-02 | Diisi dari hasil run_perf.sh |
| p90 PT-02 | Diisi dari hasil run_perf.sh |
| p95 PT-02 | Diisi dari hasil run_perf.sh |
| Maksimum PT-02 | Diisi dari hasil run_perf.sh |
| Error rate PT-02 | Diisi dari hasil run_perf.sh |
| VU maksimum | Diisi dari hasil run_perf.sh |
| Threshold p95 < 300 ms dan error < 1% | Diisi dari hasil run_perf.sh |

Metrik per endpoint mencakup PT-01 dan PT-02. Setiap iterasi meminta keenam endpoint satu kali, sehingga jumlah permintaan per endpoint sama dengan jumlah iterasi k6.

| Endpoint | Permintaan | Rata-rata | p90 | p95 | Maks | Error |
|---|---|---|---|---|---|---|
| GET / (halaman web) | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| user/me | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| event/getall | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| station/org | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| billing/summary | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| pipeline/catalog | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |

## 5.2 WebSocket (PT-03)

| Metrik | Nilai |
|---|---|
| Klien tersambung (pesan pertama `status: connected`) | Diisi dari hasil run_perf.sh |
| Rasio tersambung (target > 0,99) | Diisi dari hasil run_perf.sh |
| p95 waktu koneksi (`ws_connecting`) | Diisi dari hasil run_perf.sh |
| Penutupan 4401 | Diisi dari hasil run_perf.sh |

## 5.3 Pipeline dan Workbench (PT-04, PT-05)

| Tahap | n | p50 | p95 | Maks |
|---|---|---|---|---|
| p_pick | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| phase_arrival | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| association | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| locmag | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| End-to-end origin sampai event (live) | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| Baseline (event lama, NFR5) | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| Durasi run Workbench | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |

## 5.4 Ingest (PT-06)

| Titik sampel | Lag consumer P-Pick | Load average | CPU/memori container tertinggi |
|---|---|---|---|
| Sebelum uji | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| Setelah PT-02 | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |
| Akhir run | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh | Diisi dari hasil run_perf.sh |

Pengamatan selama uji end-to-end 5 Desember 2026, sebelum dan sesudah topic waveform dipartisi:

| Kondisi | Lag consumer P-Pick | Keterangan |
|---|---|---|
| Sebelum perbaikan (1 partisi, 1 consumer) | 4.266 pesan dan terus naik | Run Workbench menunggu hingga batas 15 menit; semua tier menghasilkan 0 pick |
| Setelah perbaikan (4 partisi, 4 consumer) | Tidak diukur ulang saat itu | Run selesai dalam batas tunggu; semua tier menghasilkan pick; e2e 68 dari 69 pemeriksaan lulus |

# 6. Analisis Bottleneck

| No | Bottleneck | Bukti | Dampak |
|---|---|---|---|
| 1 | Topic waveform satu partisi dan consumer P-Pick sinkron (satu request HTTP per pesan) | Lag 4.266 pesan dan naik; replika p-pick menganggur | Diperbaiki: 4 partisi dengan key per stasiun dan 4 consumer (`compose.yaml`, `kafka-init`). Skala lanjut dengan menaikkan `waveform_partitions` dan `p_pick_consumer_replicas`. |
| 2 | Pemuatan model CNN tier high pada request pertama | Timeout lama 120 s lebih kecil dari batas tugas 300 s | Diperbaiki: gunicorn dan `p-pick-lb` 330 s, consumer 340 s, `max_poll_interval_ms` 600 s. Preload model direkomendasikan. |
| 3 | API satu proses dengan middleware yang menyalin setiap body respons ke memori | `services/api/controller_api.py` sebelum commit `c50e1f5` | Diperbaiki: middleware dihapus dan API berjalan dengan `API_WORKERS` proses uvicorn (bawaan 2). Dampaknya diukur oleh PT-02. |
| 4 | Consumer Kafka per klien WebSocket tetap berjalan setelah klien putus | `services/api/module_websockets/kafka_stream.py` sebelum commit `c50e1f5` | Diperbaiki: consumer berhenti saat klien putus (tes `test_websocket_access.py::test_kafka_consumer_stops_when_client_disconnects`). |
| 5 | Bundel JavaScript utama 1,97 MB (gzip ±641 KB) | `web/dist/assets/index-*.js` hasil build 6 Desember 2026: 1.974.697 byte | Muat awal halaman lebih lambat di jaringan lambat; code splitting per route direkomendasikan. |
| 6 | Kafka, MongoDB, dan Redis satu node di satu server | `compose.yaml` | Tidak ada redundansi; kapasitas dibatasi satu server. |

# 7. Kesimpulan dan Rekomendasi

## 7.1 Kesimpulan

Setelah topic waveform dipartisi per stasiun, pipeline memproses data live dan run Workbench bersamaan: run end-to-end selesai dalam batas tunggu dan semua tier menghasilkan pick. Hambatan di API (middleware penyalin respons, satu proses) dan di WebSocket (consumer yang tidak berhenti) telah dihapus. Angka latensi halaman web dan API, kapasitas WebSocket, latensi pipeline terhadap baseline NFR5, dan kestabilan ingest ditetapkan dari hasil `sh tests/perf/run_perf.sh` di server rilis.

## 7.2 Rekomendasi

| Prioritas | Rekomendasi | Perkiraan dampak |
|---|---|---|
| Tinggi | Jalankan `run_perf.sh` setelah setiap perubahan pipeline dan simpan `summary.md` sebagai baseline | Regresi performa terdeteksi sebelum rilis |
| Tinggi | Pantau lag consumer P-Pick; naikkan `waveform_partitions` dan `p_pick_consumer_replicas` bila lag terus naik | Latensi live tetap rendah saat stasiun bertambah |
| Sedang | Sesuaikan `API_WORKERS` dengan jumlah core bebas bila p95 PT-02 mendekati 300 ms | Kapasitas baca bertambah tanpa perubahan kode |
| Sedang | Preload model CNN saat worker p-pick start | Menghilangkan jeda request pertama tier high |
| Sedang | Code splitting route dashboard | Muat awal lebih cepat |
| Rendah | Rencanakan replikasi MongoDB/Kafka untuk produksi institusi | Ketersediaan lebih tinggi |

# 8. Batasan Pengujian

- Uji dijalankan dari host server yang sama, sehingga latensi jaringan pengguna dan reverse proxy publik tidak terukur.
- Server riset-01 dipakai bersama; beban lain dapat memengaruhi hasil.
- Latensi end-to-end bergantung pada gempa nyata yang terjadi selama periode pengamatan; tanpa event live, baris itu bernilai n = 0.
- Baseline NFR5 memakai event lama yang tersimpan, bukan pengukuran ulang pipeline lama.
- k6 login dengan `INITIAL_ADMIN_USERNAME`/`INITIAL_ADMIN_PASSWORD` dari `.env`. Bila password admin telah diganti di aplikasi, setup k6 gagal dan PT-01 sampai PT-03 berhenti dengan pesan `login failed`.
- Tier high/extra_high sebagian memakai status Preview; latensi akan berubah saat model per tier didaftarkan.
