# Pengujian di server

Semua pengujian yang membutuhkan Docker dijalankan di server, bukan di mesin pengembang.

```sh
cd /path/ke/ai-gempa-bmkg
cp .env.example .env        # isi JWT_SECRET_KEY dan INITIAL_ADMIN_PASSWORD
sh tests/server/run_server_tests.sh          # unit test + jalankan stack + end-to-end
sh tests/server/run_server_tests.sh unit     # hanya unit test (tanpa stack)
sh tests/server/run_server_tests.sh e2e      # hanya end-to-end, stack sudah berjalan
```

> Server kampus `riset-01` adalah sistem bersama. Menjalankan `all` membangun ulang dan
> menyalakan seluruh stack di folder ini. Pastikan tidak ada stack lain yang memakai port yang
> sama (`WEB_PORT` di `.env`).

## Uji rilis untuk dokumen (hasil disimpan ke repo)

```sh
sh tests/server/run_release_tests.sh                 # info, unit, http, e2e
sh tests/server/run_release_tests.sh restore perf    # uji pemulihan backup dan uji beban k6
git add tests/results && git commit -m "test: release run" && git push
```

Hasil masuk ke `tests/results/<waktu UTC>/` (`summary.md`, log per langkah, JUnit XML, hasil k6).
Nilai rahasia dari `.env` dan token disensor otomatis sebelum skrip selesai. Skrip ini tidak
me-restart atau membangun ulang container; langkah `e2e` membuat organisasi uji berawalan `e2e-`
dan menonaktifkan lagi stasiun yang ia aktifkan.

## Yang diuji

| Bagian | Isi | Rencana |
|---|---|---|
| Unit API | pytest + mongomock: auth, organisasi, undangan, plan & kredit (angka PRD §6.3), compiler, stasiun, WebSocket, Workbench | F0–F4 |
| Unit AI | worker dengan Kafka/Redis/Mongo/TensorFlow palsu: tier P-Pick, Phase Arrival (`ar_pick` pada data sintetis), Association, LocMag | F3 |
| Unit runner | alasan fase kosong di Workbench (`progress.empty`, PRD D10) | F7.A5 |
| Web | `vue-tsc`, build produksi, tidak ada kode preview di `dist` | F0.15, F5 |
| End-to-end | satu gempa nyata (Palu 2018, diunduh dari GEOFON) diunggah ke Workbench dan dijalankan dengan Hemat, Standard, Presisi, Ekstra (extra_high), dan Custom. Hasilnya dicek: tier di `execution_meta`, ada/tidaknya fase S, field ketidakpastian, jumlah pick, biaya kredit, output tiap fase aktif, `latency_ms`, tidak ada nilai simulasi (field tier dihitung atau tercatat di `execution_meta.unavailable`, fase kosong punya alasan di `progress.empty`), dan `GET /runs/{id}/waveform`. Lalu kredit dihabiskan → lane fallback → top-up → kembali normal; isolasi antar-organisasi dan viewer read-only. | F0.14, F3.11, F5.11, PRD §10 |

`e2e_check.py` membuat organisasi sendiri berawalan `e2e-` dengan plan Pro, sehingga data live
organisasi lain tidak tersentuh. Tanpa internet, berikan file sendiri:

```sh
docker compose cp event.mseed api:/app/event.mseed
docker compose cp stations.csv api:/app/stations.csv
sh tests/server/run_server_tests.sh e2e --mseed /app/event.mseed --stations /app/stations.csv
```

`stations.csv` memakai kolom `services/api/data/station.csv`. Runner memutar data 10× lebih
cepat dari waktu nyata (`RUNNER_SPEEDUP`), jadi empat run untuk 3 menit data selesai dalam
beberapa menit.

## Bila gagal

- Log worker: `docker compose logs --tail 200 p-pick phase-arrival association locmag runner`.
- Run gagal: `error` di `GET /api/v1/runs/{run_id}`; kreditnya dikembalikan oleh service `jobs`.
- "standard produced at least one event" gagal: AIC/CNN tidak menemukan pick yang cukup di data
  uji. Coba event lain lewat `--mseed` (misalnya dari `samples/`), lalu catat temuannya di
  `docs/IMPLEMENTATION_PLAN.md`. Alasan fase kosong ada di `progress.empty` run.

## Demo untuk presentasi (PRD D10)

1. Workbench: unggah satu file, jalankan dua konfigurasi dengan **Bandingkan**, buka halaman
   run. Tier lebih tinggi menambah field (confidence, ketidakpastian, elips) dari perhitungan
   nyata. Field yang tidak bisa dihitung ditampilkan dengan alasannya ("butuh 3 stasiun").
2. Model baru: taruh file di `./models`, daftarkan di `models` pada
   `shared/tier-profiles.json` (lihat `models/README.md`), lalu restart worker terkait.
