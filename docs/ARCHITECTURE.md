# Arsitektur Seisra

> Struktur sistem, alur data, dan aturan integrasi. Bagian 1–3 menjelaskan sistem **saat
> ini**; bagian 4 dan seterusnya menjelaskan **target** untuk fitur di [PRD.md](PRD.md).
> Skema data dan kontrak API ada di [DESIGN.md](DESIGN.md).

---

## 1. Tech stack & struktur folder

| Lapisan | Teknologi |
|---|---|
| Frontend | Vue 3 + TypeScript + Vite, Tailwind + DaisyUI (tema `seisra`/`seisra-dark`), OpenLayers, D3, TanStack Vue Query, Pinia (minimal) |
| API | FastAPI (Python 3.10), pymongo, kafka-python, redis-py, JWT (python-jose), passlib |
| AI worker | Python 3.10 (p-pick consumer 3.9), TensorFlow 2.10, scikit-learn, ObsPy |
| Data | MongoDB 4.4 (`sispro-tews`), Redis 7.2, Kafka 3.7 (KRaft) |
| Deploy | Satu `compose.yaml`; nginx di container `web` memproksi semua path backend |

```
web/                 dashboard Vue (domain/<halaman>/<komponen>/, components/, preview/)
services/api/        REST API + WebSocket (controller_*.py, routes/, services/, repository/)
services/seedlink/   ingest SeedLink → Kafka + Redis
services/archiver/   tulis waveform ke /archive (miniSEED SDS)
services/record-stream/, services/fdsn/, services/public-api/, services/flusher/
ai/p-pick/           consumer + service (gunicorn) + nginx LB
ai/phase-arrival/, ai/association/, ai/locmag/
scripts/             retensi + helper Windows untuk server kampus
docs/                PRD, ARCHITECTURE, DESIGN, IMPLEMENTATION_PLAN, local-development
compose.yaml         seluruh sistem
```

Setiap service Python di-copy utuh ke image (`COPY . .`) dan dijalankan oleh Dockerfile
atau `entrypoint.sh`-nya. Telusuri entrypoint sebelum menyebut kode "tidak dipakai".

## 2. Alur data (saat ini)

```
 stations ──SeedLink──▶ seedlink ──▶ [waveform_seedlink] ──┬──▶ archiver ──▶ /archive (miniSEED, SDS)
                                                           │
                                                           └──▶ p-pick-consumer ──HTTP──▶ p-pick-lb ──▶ p-pick ×N
                                                                                                          │
                                       ┌──────────────────────────────[pick]◀─────────────────────────────┤
                                       ▼                                                                  ▼
                                  association ──▶ [cluster] ──▶ locmag ──▶ [event]          [arrival_waveform]
                                                                  ▲                                       │
                                                                  └── Redis arrival_pick:* ◀── phase-arrival ──▶ [arrival_pick]

 [topic] = topic Kafka. Hasil disimpan di MongoDB; Redis juga menyimpan waveform terbaru
 untuk trace live (dibersihkan berkala oleh flusher).

 browser ──▶ web (nginx) ──┬── /api/*          ▶ api           :8003  REST (FastAPI)
                           ├── /record-api/*   ▶ record-stream :8001  potongan waveform dari /archive
                           ├── /socket.io/*    ▶ ws-waveform   :8004  waveform live (Socket.IO)
                           └── /ws{event,picking,arrivalpick} ▶ ws-general :8005  event & pick live
```

Nama topic berasal dari `.env` (`waveform_topic`, `pick_topic`, …). Pengecualian:
`services/seedlink` meng-hardcode `waveform_seedlink` (`seedlink_scheduler_roy.py:67`).

| Service | Folder | Fungsi |
|---|---|---|
| `web` | `web/` | Dashboard. nginx menyajikan build dan memproksi semua path backend (satu origin). |
| `api` | `services/api/` | REST API (`controller_api_app.py`); seed admin & stasiun saat start (`entrypoint.sh`). |
| `ws-general` | `services/api/` | WebSocket event, pick, arrival pick (`controller_web_socket.py`). |
| `ws-waveform` | `services/api/` | Socket.IO waveform live dari Redis (`controller_web_socket_redis.py`). |
| `seedlink` | `services/seedlink/` | Menarik stream SeedLink → Kafka; replika membagi daftar stasiun. |
| `archiver` | `services/archiver/` | Menulis waveform ke `/archive`. |
| `record-stream` | `services/record-stream/` | Menyajikan potongan waveform dari archive. |
| `fdsn`, `fdsn-api` | `services/fdsn/` | Mengisi celah archive dari FDSN dan melayani query gaya FDSN. |
| `public-api` | `services/public-api/` | API masuk untuk sistem eksternal. |
| `flusher` | `services/flusher/` | Memangkas data waveform lama di Redis. |
| `p-pick`, `p-pick-lb`, `p-pick-consumer` | `ai/p-pick/` | Picker P di belakang nginx LB (saat ini AIC, lihat §3). |
| `phase-arrival`, `association`, `locmag` | `ai/…` | Waktu tiba, asosiasi event, lokasi & magnitudo. |
| `kafka`, `redis`, `mongodb` | — | Kafka 3.7 (KRaft), Redis 7.2, MongoDB 4.4. |

Profil compose: default = infra + backend + web; `ai` = + pipeline AI; `all` = semuanya.

## 3. Kondisi aktual (terverifikasi 2026-12-04)

### 3.1 AI pipeline

| Fase | Yang sebenarnya berjalan | Masalah |
|---|---|---|
| p-pick | Picking **AIC** (`ai/p-pick/service/utils/preprocessing.py:17`), buffer Redis per kanal. `WINDOW_SIZE_SEC=10`, `THRESHOLD=500` (`ai/p-pick/service/config.py:27,33`). | CNN `cnnset_8s_20hz_0.h5` tidak pernah dipanggil (`_load_model`, `pick_service.py:67`). `gc_counter` diubah tanpa `global` (`pick_service.py:169-172`). |
| phase-arrival | **Stub** `dummy_gen` (`ai/phase-arrival/phase-arrival_consumer.py:94-95`). | Waveform cache di-append ke dirinya sendiri (`:199`). |
| association | **Bypass** 1 pick = 1 cluster (`ai/association/association_consumer.py:116-143`), `MIN_STATION=1` (`:38`). | DBSCAN tidak pernah jalan; koordinat stasiun tidak dipakai. |
| locmag | CNN `cnnset_locmag_new.h5` + scaler + `th_mag`, prediksi dari 1 stasiun. | Membaca `cluster_data['id']`, padahal yang dikirim `_id` (`ai/locmag/locmag_consumer.py:198,258`) → kemungkinan tidak ada event. Scaler di-load setiap panggilan. |

Lintas worker:
- Tidak ada worker yang membaca `pipeline_config`.
- Pesan Kafka tanpa `org_id`/`run_id`.
- Key Redis global (`picked_station`, `ai_pick_*`).
- Tanpa Kafka `group_id` (setiap replika menerima semua pesan, offset tidak di-commit).
- Redis `allkeys-lru` 512 MB (`compose.yaml:57`), sehingga buffer pick bisa terusir.

### 3.2 API

| Area | Kondisi | Masalah |
|---|---|---|
| Auth | JWT HS256, payload `{sub, exp}`, 24 jam (`services/api/services/user_service.py:27-53`). Role `user`/`superadmin` di dokumen user. | `get_current_user` disalin di setiap file route. Reset password hardcode `sispro123#` (`user_service.py:151`). |
| Endpoint terbuka | `/api/v1/pipeline/*`, `GET /user/getall`, `GET /pick/getbystation`, semua WebSocket. | Tanpa auth. |
| Pipeline | `pipeline_config` append-only, satu dokumen `is_active`, global. | Tidak ada pricing; tidak dibaca worker. |
| Stasiun | Katalog bersama; user menyimpan `stations[]`. | `station_add_to_user_service` salah jumlah argumen (`services/station_service.py:341-354`); `getallbystatus` memakai `datas` yang tidak terdefinisi (`:335`); seed menghapus stasiun di luar CSV (`seed_ia_stations.py:125-133`). |
| Respons | `{status, message, data}` dari `get_response` (`utils/util.py:30-36`). | Route pipeline menyimpang; exception handler selalu `code: 404`. |
| Data | Tidak ada index Mongo. Tidak ada test. | — |

### 3.3 Frontend

| Area | Masalah |
|---|---|
| Routing | Tidak ada route guard. Login ditentukan di `App.vue`. |
| Pipeline page | `axios` langsung, tanpa token (`web/src/domain/config-view/pipeline-view-page/pipeline-view-page.vue:3,69,75,170,189`). |
| Stasiun | `getStationListAPI` mengabaikan argumen (`web/src/api-service/station/index.ts:12-14`). |
| User | Station picker hanya `console.log` (`user-view-page.vue:171`). |
| Test | Tidak ada; `vue-tsc` belum terpasang di alur build. |

## 4. Arsitektur target

```
                   ┌───────────── api (REST + auth + PricingService + compiler) ─────────────┐
 browser ─▶ web ──▶│ org, user, plan, pipeline_profiles, credit_ledger, runs (Mongo)          │
                   │ tulis profil lane ─▶ Redis pipeline:lane:{lane_id}                        │
                   └──────────────────────────────────────────────────────────────────────────┘
 stations ─▶ seedlink (union stasiun semua org) ─▶ [waveform_seedlink] ─▶ p-pick ─▶ … ─▶ locmag
 upload/FDSN ─▶ runner (source=sandbox, run_id) ─▶ [waveform_seedlink] ─┘    │ pipeline_ctx di setiap pesan
                                                                             ▼
                                          worker membaca profil lane, menjalankan adapter (fase, tier)
                                          dan menulis hasil + execution_meta (source, lane_id, org_ids)
 jobs (image api): usage_meter tiap jam ─▶ credit_ledger · audit kepatuhan · grant kredit periode baru
 ws-general: auth token + filter org_ids
```

### 4.1 Lane (eksekusi live per organisasi)

- **Lane** = satu jalur eksekusi untuk satu profil pipeline unik. Org dengan profil
  identik berbagi lane, jadi compute dibatasi jumlah profil unik, bukan jumlah org.
- `lane_id` = prefix preset + 4 karakter hash spec (mis. `std-9f2c`). Lane dihapus saat
  tidak dipakai lagi. Jumlah lane custom aktif dibatasi env `MAX_CUSTOM_LANES`.
- Saat pipeline diterapkan, API menulis `pipeline:lane:{lane_id}` =
  `{version, spec, stations[], org_ids[]}` ke Redis. Worker membacanya dengan cache 10 detik,
  jadi perubahan berlaku tanpa restart (NFR7).
- `services/seedlink` meng-ingest **union** stasiun aktif semua org (`org_stations.enabled`),
  menggantikan env `regional` (`seedlink_scheduler_roy.py:277-283`).
- p-pick memproses setiap chunk sekali per lane yang memantau stasiun itu.

### 4.2 Envelope `pipeline_ctx`

Ditambahkan ke setiap pesan Kafka setelah ingest. Setiap worker **wajib meneruskannya**
apa adanya ke pesan keluaran. Skema: [DESIGN.md §3.1](DESIGN.md#31-pipeline_ctx).

### 4.3 Stage gating

| Fase mati | Perilaku |
|---|---|
| `phase_arrival` | p-pick tidak mengirim `arrival_waveform` untuk lane itu; locmag memakai waktu P dari pick (`arrival_source: "p_pick"`) dan tidak menunggu `arrival_pick:*`. |
| `association` | Rantai berhenti setelah pick (live). |
| `locmag` | Rantai berhenti setelah cluster. |

Fase yang tidak berjalan dicatat di `execution_meta.stages_skipped`.

### 4.4 Fallback kredit habis

- Meter menandai org `credits_exhausted` saat saldo ≤ 0.
- API memindahkan stasiun org itu ke lane `fallback-low`: semua fase aktif di tier low,
  maksimal 5 stasiun (urutan `org.settings.fallback_station_ids`, default stasiun dengan
  event terbanyak).
- Lane fallback tidak memakan kredit. Hasilnya membawa `execution_meta.degraded`.
- Profil semula dipulihkan saat `grant` periode baru atau top-up lunas.

### 4.5 Paket AI bersama `ai/shared/seisra_pipeline/`

| Modul | Isi |
|---|---|
| `profiles.py` | Resolver `(stage, tier) → params`, dibaca dari `shared/tier-profiles.json`. |
| `context.py` | Parse/validasi `pipeline_ctx`, prefix key Redis per lane, cache profil lane. |
| `registry.py` | `BaseStageAdapter` + registry `(stage, tier) → adapter`. Model baru cukup didaftarkan di sini. |
| `meta.py` | Builder `execution_meta`. |

- `shared/tier-profiles.json` di root repo adalah **satu sumber** profil tier. Dipakai oleh
  worker AI, API (`PricingService`, compiler), dan fixture `dev:preview`.
- Build context compose worker AI diubah ke root repo agar `ai/shared` dan `shared/` bisa di-`COPY`.

### 4.6 Runner Workbench `services/runner/`

- Membaca sumber run (file upload, FDSN, snapshot), me-resample ke 20 Hz, lalu mem-publish
  pesan berbentuk seedlink ke `waveform_seedlink` dengan
  `pipeline_ctx.source = "sandbox"` dan `run_id`.
- Pola dasarnya sudah ada di `services/fdsn/engines/waveform_missing.py:93-112`.
- File upload disimpan di `/archive/uploads/{org_id}/{run_id}/` dan dihapus setelah 30 hari
  (diperluas di `scripts/prune.sh`).

### 4.7 Auth & isolasi

- Modul `services/api/auth/` menyediakan `get_current_user`, `require_role(*roles)`, dan
  `require_same_org(org_id)`. Salinan lama di setiap route dihapus.
- Otorisasi selalu membaca user dari DB; payload JWT hanya petunjuk untuk UI.
- Semua query data difilter `org_id` (dan `source`). Satu-satunya pengecualian adalah
  `superadmin`.
- `ws-general` menerima token lewat `?token=`, menolak koneksi tanpa token, dan hanya
  meneruskan pesan yang `pipeline_ctx.org_ids`-nya memuat org user.

### 4.8 Kredit, meter & job

- `PricingService` (`services/api/services/pricing_service.py`) adalah satu-satunya tempat
  menghitung bobot, estimasi, dan biaya. Dipakai oleh estimasi, meter, dan Workbench.
- Service baru `jobs` (image yang sama dengan `api`, entrypoint berbeda) menjalankan:

  | Job | Jadwal | Fungsi |
  |---|---|---|
  | `usage_meter` | tiap jam | Stasiun yang mengirim data (Redis `_history`) × `billing_weight` → entri `usage` per org. |
  | `credit_guard` | setelah meter | Notifikasi 80%/100%; aktifkan/cabut fallback. |
  | `period_rollover` | harian | `grant` kredit untuk org yang periodenya berganti. |
  | `compliance_audit` | tiap jam | Bandingkan `execution_meta` hasil dengan profil aktif; alert jika selisih. |
  | `ledger_reconcile` | harian | Bandingkan ledger dengan meter. |

- Saldo dihitung dari `credit_ledger` dan di-cache di Redis `credits:{org_id}`.

### 4.9 Payment provider

`PaymentProvider` (`create_invoice`, `get_status`, `handle_webhook`) dengan implementasi
`ManualProvider`. Gateway dipilih lewat env `PAYMENT_PROVIDER`. Plan dan kredit **hanya**
berubah ketika invoice berstatus `paid`, sehingga menambah gateway tidak mengubah alur lain.

## 5. Aturan integrasi

| Area | Aturan |
|---|---|
| Kafka | Topic dari `.env`; jangan hardcode nama baru. Setiap consumer punya `group_id` sendiri. Pesan setelah ingest wajib membawa `pipeline_ctx`. |
| Redis | Key per lane wajib berprefix `{lane_id}:`. Key global baru harus didaftarkan di DESIGN §3.4. Buffer AI tidak boleh bergantung pada eviksi LRU. |
| Mongo | Dokumen hasil (`pick`, `arrival`, `cluster`, `event`, `magnitude`) wajib punya `org_ids`, `source`, `run_id`, `execution_meta`. Index baru didefinisikan di script index (`services/api/scripts/ensure_indexes.py`). |
| API | Respons pakai envelope `get_response` (`{status, message, data}`). Error memakai kode di DESIGN §4.8. Semua endpoint lewat modul auth. |
| Uang & kredit | Integer Rupiah dan integer mili-kredit. Hanya `PricingService` yang menghitung. `credit_ledger` append-only. |
| Profil tier | Hanya dari `shared/tier-profiles.json`. Jangan menyalin angka tier ke kode lain. |
| Frontend | Semua HTTP lewat instance `api` (`web/src/utils/api.ts`). Tidak menghitung harga/kredit sendiri; selalu tampilkan angka dari API. |

## 6. Catatan deployment

- Satu compose file, satu `.env`, satu port publik (8080) plus FDSN API (38002) dan public
  API (38007).
- Server kampus `riset-01` adalah sistem bersama. Lihat [local-development.md](local-development.md)
  dan [AGENTS.md](../AGENTS.md).
- Celah yang diketahui:
  - MongoDB 4.4 sudah end-of-life.
  - `seedlink`/`archiver` membaca nomor replika lewat Docker socket.
  - Beberapa route membaca setting `ssh_*`.
