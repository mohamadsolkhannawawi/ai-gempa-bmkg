# Arsitektur Seisra

> Struktur sistem, alur data, dan aturan integrasi. Bagian 1–3 menjelaskan sistem **saat
> ini**; bagian 4 dan seterusnya menjelaskan **target** untuk fitur di [PRD.md](PRD.md).
> Skema data dan kontrak API ada di [DESIGN.md](DESIGN.md).

---

## 1. Tech stack & struktur folder

| Lapisan | Teknologi |
|---|---|
| Frontend | Vue 3 + TypeScript + Vite, Tailwind + DaisyUI (tema `seisra`/`seisra-dark`), OpenLayers, D3, TanStack Vue Query, Pinia (minimal) |
| API | FastAPI (Python 3.10), pymongo, kafka-python, redis-py, JWT (python-jose: HS256 lokal, RS256 Keycloak), passlib, requests |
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
 stations ──SeedLink──▶ seedlink ──▶ Redis ori_* ─────────────▶ archiver ──▶ /archive (miniSEED, SDS)
                        │
                        └──────────▶ [waveform_seedlink] ─────▶ p-pick-consumer ──HTTP──▶ p-pick-lb ──▶ p-pick ×N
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
                           └── /ws{event,picking,arrivalpick,cluster} ▶ ws-general :8005  event & pick live
```

Nama topic berasal dari `.env` (`waveform_topic`, `pick_topic`, …). Nama bawaan untuk gelombang
adalah `waveform_seedlink`. Setiap koneksi SeedLink berjalan di worker terpisah dan mengulang
koneksi setelah 15 detik. Klien memiliki batas waktu jaringan 60 detik. Replika membaca ulang
konfigurasi tiap 60 detik. Pengawas memeriksa bukti pengiriman ke Kafka **dan** Redis, dengan
umur sampel maksimum 60 detik. Docker menilai tanda pengiriman setelah 90 detik. Jika semua
worker dalam satu replika tidak mengirim selama 180 detik atau satu worker mati, proses
berhenti agar Compose memulai ulang replika itu. Saat tidak ada tugas, replika tetap siaga.

Paket lebih tua dari 300 detik hanya masuk antrean arsip. Paket lebih dari 5 detik di masa
depan ditolak. Arsip menyimpan resolusi asli, sedangkan Trace menerima versi 5 Hz bila laju
asal di atas 5 Hz. Archiver membagi sampel pada tengah malam UTC dan mengunci setiap kanal.
Penggantian berkas dilakukan secara atomik sebelum memangkas awalan antrean yang sudah
tersimpan. Berkas lama yang berisi rekaman dari hari lain disalin lewat hard link dengan
akhiran `.before-utc-fix` sebelum dikoreksi. Snapshot lima menit berhenti pada sampel arsip
terakhir yang tersedia dan ditolak bila sampel terakhir lebih tua dari 30 menit.

| Service | Folder | Fungsi |
|---|---|---|
| `web` | `web/` | Dashboard. nginx menyajikan build dan memproksi semua path backend (satu origin). |
| `api` | `services/api/` | REST API (`controller_api_app.py`, `API_WORKERS` proses uvicorn, default 8); seed admin & stasiun saat start (`entrypoint.sh`, sekali sebelum worker jalan). Worker tidak berbagi memori: cache per proses (JWKS OIDC, `tier-profiles.json`) aman diduplikasi. |
| `ws-general` | `services/api/` | WebSocket event, pick, arrival pick, cluster (`controller_web_socket.py`, `module_websockets/kafka_stream.py`). Satu consumer Kafka per klien, topic dari `.env`, tanpa `group_id` (broadcast); consumer dihentikan begitu klien putus. Access log mati karena URL membawa `?token=`. |
| `backup` | — | Profil `backup`: `mongodump --gzip` harian + mirror `/archive` ke `BACKUP_PATH` (`scripts/backup.sh`). |
| `ws-waveform` | `services/api/` | Socket.IO waveform live dari Redis (`controller_web_socket_redis.py`). |
| `seedlink` | `services/seedlink/` | Menarik stream SeedLink → Kafka; replika membagi daftar stasiun. Daftar = gabungan `org_stations` aktif; perubahan memicu restart otomatis dalam 60 s. |
| `archiver` | `services/archiver/` | Menulis waveform ke `/archive`. |
| `record-stream` | `services/record-stream/` | Menyajikan potongan waveform dari archive. |
| `fdsn`, `fdsn-api` | `services/fdsn/` | Mengisi celah archive dari FDSN dan melayani query gaya FDSN. |
| `public-api` | `services/public-api/` | API masuk untuk sistem eksternal. |
| `flusher` | `services/flusher/` | Memangkas data waveform lama di Redis. |
| `p-pick`, `p-pick-lb`, `p-pick-consumer` | `ai/p-pick/` | Picker P di belakang nginx LB (saat ini AIC, lihat §3). |
| `phase-arrival`, `association`, `locmag` | `ai/…` | Waktu tiba, asosiasi event, lokasi & magnitudo. |
| `kafka`, `redis`, `mongodb` | — | Kafka 3.7 (KRaft), Redis 7.2 (`allkeys-lru`, riwayat waveform), MongoDB 4.4. |
| `redis-ai` | — | Redis khusus buffer pipeline AI (`noeviction`, 256 MB). Worker AI diarahkan ke sini lewat `redis_host` di anchor `x-ai` (`compose.yaml`). |

Profil compose: default = infra + backend + web; `ai` = + pipeline AI; `all` = semuanya.

## 3. Kondisi aktual (terverifikasi 2026-12-04)

### 3.1 AI pipeline

| Fase | Yang sebenarnya berjalan | Masalah |
|---|---|---|
| p-pick | Picking **AIC** (`ai/p-pick/service/utils/preprocessing.py:17`), buffer Redis stream per kanal (TTL 10 menit). `WINDOW_SIZE_SEC=10`, `THRESHOLD=500` (`ai/p-pick/service/config.py:27,33`). | CNN `cnnset_8s_20hz_0.h5` tidak pernah dipanggil (`_load_model`). *Diperbaiki F0.3:* `/predict` dulu selalu membalas gagal karena `gc_counter`. |
| phase-arrival | **Stub** `dummy_gen` (`ai/phase-arrival/phase-arrival_consumer.py`). | *Diperbaiki F0.4:* waveform cache dulu di-append ke dirinya sendiri. Potongan mentah masih memakai sampling rate asli stasiun (diselesaikan F3.5). |
| association | **Bypass** 1 pick = 1 cluster (`ai/association/association_consumer.py`), `MIN_STATION=1`. | DBSCAN tidak pernah jalan; koordinat stasiun tidak dipakai. |
| locmag | CNN `cnnset_locmag_new.h5` + scaler, prediksi dari 1 stasiun. | *Diperbaiki F0.2:* dulu membaca `cluster_data['id']` (yang dikirim `_id`), scaler di-load setiap panggilan, dan polling arrival tanpa jeda. |

Lintas worker:
- Tidak ada worker yang membaca `pipeline_config`.
- Pesan Kafka tanpa `org_id`/`run_id`.
- Key Redis global (`picked_station`, `ai_pick_*`).
- *Diperbaiki F0.5:* setiap worker kini punya Kafka `group_id` (dari `.env`), sehingga replika berbagi pesan dan offset di-commit.
- *Diperbaiki F0.6:* buffer AI pindah ke `redis-ai` (`noeviction`); Redis utama tetap `allkeys-lru` untuk riwayat waveform.

### 3.2 API

| Area | Kondisi | Masalah |
|---|---|---|
| Auth | JWT HS256, payload `{sub, exp}`, 24 jam (`services/api/services/user_service.py`). Role `user`/`superadmin` di dokumen user. | `get_current_user` disalin di setiap file route. *Diperbaiki F0.10:* reset password kini membuat password sementara acak (dulu hardcode). |
| Endpoint terbuka | *Diperbaiki F0.7:* `/api/v1/pipeline/*`, `GET /user/getall` (kini khusus superadmin), `GET /pick/getbystation`, `GET /arrival/getbystation`. Test `test_route_auth.py` menolak route baru tanpa auth. | WebSocket masih tanpa auth (F1.9). |
| Pipeline | `pipeline_config` append-only, satu dokumen `is_active`, global. | Tidak ada pricing; tidak dibaca worker. |
| Stasiun | Katalog bersama; user menyimpan `stations[]`. | *Diperbaiki F0.8:* `PUT /user/station` (kini khusus superadmin) dan kedua cabang `getallbystatus`. *Diperbaiki F0.9:* seed hanya menghapus stasiun bertanda `seeded: true`; stasiun dari API bertahan. |
| Respons | `{status, message, data}` dari `get_response` (`utils/util.py:30-36`). | Route pipeline menyimpang. *Diperbaiki F0.11:* body error kini memuat status HTTP sebenarnya. |
| Data | Tidak ada index Mongo. Tidak ada test. | — |

### 3.3 Frontend

| Area | Masalah |
|---|---|
| Routing | Tidak ada route guard. Login ditentukan di `App.vue`. |
| Pipeline page | *Diperbaiki F0.7:* dulu memakai `axios` langsung tanpa token. |
| Stasiun | *Diperbaiki F0.12:* `getStationListAPI` dulu mengabaikan argumen; search kini mencocokkan nama atau kode, dan `total` hanya menghitung stasiun milik user. |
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
 jobs (image api): ukur tiap menit, tagih tiap jam ─▶ credit_ledger · audit kepatuhan · grant kredit periode baru
 ws-general: auth token + filter org_ids
```

### 4.1 Lane (eksekusi live per organisasi)

- **Lane** = satu jalur eksekusi untuk satu profil pipeline unik. Org dengan profil
  identik berbagi lane, jadi compute dibatasi jumlah profil unik, bukan jumlah org.
- `lane_id` = prefix preset + 4 karakter hash spec (mis. `std-9f2c`). Lane dihapus saat
  tidak dipakai lagi. Jumlah lane custom aktif dibatasi env `MAX_CUSTOM_LANES`.
- `services/api/services/lane_service.py` menghitung lane dari profil aktif, `org_stations`,
  dan status kredit, lalu menulis koleksi `pipeline_lanes` setiap profil, stasiun, plan, atau
  status org berubah. Worker membacanya lewat `LaneDirectory` dengan cache 10 detik, jadi
  perubahan berlaku tanpa restart (NFR7). Mongo dipilih (bukan Redis) karena worker sudah
  punya koneksinya dan API tidak bergantung pada `redis-ai`.
- `services/seedlink` meng-ingest **union** stasiun aktif semua org (`org_stations.enabled`),
  menggantikan env `regional`. Daftar dibaca saat start; stasiun baru berlaku setelah seedlink
  di-restart.
- p-pick memproses setiap chunk sekali per lane yang memantau stasiun itu, dan menulis buffer
  20 Hz 3 komponen `buf:{scope}:{N.S}:{C}` di `redis-ai` yang juga dibaca Phase Arrival.
- Phase Arrival menerima pesan `{"type": "pick"}`, menyimpannya sebagai pending, dan memprosesnya
  saat buffer sudah mencakup jendela pick−5…+25 s (atau setelah 90 s dengan data yang ada).
- Setiap pick membawa jendela 8 s × 3 komponen sampai ke LocMag, jadi LocMag tetap jalan saat
  Phase Arrival mati.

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
| `buffer.py` | `StationBuffer`: buffer waveform 20 Hz per scope/stasiun di `redis-ai`. |
| `meta.py` | Builder `execution_meta` (termasuk `latency_ms`, `model_variants`, `unavailable`). |
| `registry.py` | Model terdaftar per (fase, tier) dari `models` + `MODELS_DIR`, dan adapter Python (DESIGN §5.4). |

Pemilihan algoritma per tier ada di tiap worker, berdasarkan `params[stage][tier].algorithm`
(mis. `aic`, `aic+cnn`, `ar_pick`, `dbscan_traveltime`, `cnn_bootstrap`). Model khusus baru
(F6) **tidak** perlu mengubah worker: file `.h5` atau adapter Python ditaruh di `./models`
(di-mount ke `/models`, read-only) dan didaftarkan di `models` pada `shared/tier-profiles.json`;
`registry` memakainya sebelum algoritma bawaan. Tidak ada nilai simulasi (PRD D10); field tier
yang tidak terhitung dicatat di `execution_meta.unavailable`.

- `shared/tier-profiles.json` di root repo adalah **satu sumber** profil tier. Dipakai oleh
  worker AI, API (`PricingService`, compiler), dan fixture `dev:preview`.
- Compose me-mount `./shared` ke `/shared` (read-only) di container yang membutuhkannya, dan
  `./ai/shared` ke `/opt/seisra` untuk worker AI (`PYTHONPATH`). Build context tidak diubah,
  jadi Dockerfile lama tetap berlaku. `TIER_PROFILES_PATH` dapat menimpa lokasi JSON.

### 4.6 Runner Workbench `services/runner/`

- API menyimpan unggahan di `/archive/uploads/{org_id}/{upload_id}/` (zip diekstrak aman) dan
  meringkasnya dengan ObsPy; `POST /runs` membuat `analysis_runs` berstatus `queued` dan
  mencadangkan kredit.
- Runner mengklaim run antrean dari Mongo, membaca sumber (unggahan, FDSN, atau arsip SDS untuk
  snapshot), lalu mem-publish potongan 5 s berbentuk pesan seedlink ke `waveform_seedlink`
  dengan `pipeline_ctx` (`source: sandbox`, `lane_id` = `run_id`). Laju diputar
  `RUNNER_SPEEDUP` (default 10×) agar buffer `redis-ai` sempat dibaca Phase Arrival.
- FDSN dan snapshot meneruskan `station_id` pilihan pengguna pada pesan waveform. P-Pick mencocokkan
  ID dengan jaringan, kode dan katalog organisasi atau katalog bersama. Unggahan tanpa ID
  mendahulukan metadata organisasi pengunggah. Untuk live, hanya ID yang terpantau pada
  `pipeline_lanes` dapat dipakai. Association dan LocMag membaca koordinat terkini berdasarkan
  ID stasiun yang terlihat oleh organisasi terkait. Pesan lama tanpa ID memakai jaringan
  dan kode dalam cakupan yang sama.
- Runner mempertahankan celah FDSN. Untuk setiap stasiun, pilih satu lokasi dan kelompok
  kanal dari data historis. Utamakan Z/N/E lengkap dan durasi terpanjang, kemudian BH, HH,
  SH. Bila batas akhir inklusif menghasilkan satu sampel tersisa, sertakan di potongan sebelumnya
  agar interpolasi ke 20 Hz tidak menerima potongan berisi satu sampel.
- Alur E: `picks.csv`/`clusters.csv` dikirim langsung ke topic pick/cluster beserta jendela
  waveform yang dipotong runner dari data unggahan. Baris P dengan ID stasiun dan waktu UTC
  identik memakai satu ID pick per run. Jumlah stasiun menghitung ID unik.
- Sebelum publish, runner menyimpan input (20 Hz) ke `/archive/runs/{run_id}/input.mseed`
  untuk `GET /runs/{id}/waveform`.
- `waveform_seedlink` dibuat `kafka-init` dengan `waveform_partitions` partisi (default 4). Semua
  producer (seedlink, runner, fdsn) memberi key `NET.STA`, sehingga urutan per stasiun terjaga dan
  `p-pick-consumer` bisa diskalakan hingga jumlah partisi (`p_pick_consumer_replicas`).
- Setelah publish, runner menunggu consumer group P-Pick melewati pesan waveform terakhir run di setiap partisi (worker juga melayani lane live), lalu `RUNNER_SETTLE_SEC`, lalu sampai jumlah hasil stabil 30 s (maks. `RUNNER_SETTLE_MAX_SEC`). Kemudian runner menghitung hasil, mencatat alasan fase kosong
  di `progress.empty`, dan menandai `done`; gagal → `failed`, kredit dikembalikan job `settle_runs`.
- Unggahan dan folder run dihapus setelah 30 hari (`scripts/prune.sh`).

### 4.7 Auth & isolasi

- Modul `services/api/auth/` menyediakan `get_current_user`, `require_role(*roles)`,
  `require_same_org(user, org_id)`, `org_filter(user)`, dan `user_from_token(token)` (dipakai
  WebSocket). Salinan lama di setiap route sudah dihapus (F1.1).
- `get_current_user` juga menegakkan dua aturan global: `viewer` ditolak untuk request
  non-GET (kecuali ganti password, compile, estimate), dan user dari org berstatus `frozen`
  mendapat 403 `ORG_FROZEN`.
- Kode baru memakai satu handle DB bersama `configuration.database.get_db()`; route lama
  masih membuat koneksinya sendiri.
- Otorisasi selalu membaca user dari DB; payload JWT hanya petunjuk untuk UI.
- Semua query data difilter `org_id` (dan `source`). Satu-satunya pengecualian adalah
  `superadmin`.
- `ws-general` menerima token lewat `?token=`, menolak koneksi tanpa token, dan hanya
  meneruskan pesan yang `pipeline_ctx.org_ids`-nya memuat org user.
- `ws-waveform` (Socket.IO) memeriksa `auth.token` saat connect dan hanya melayani kanal
  stasiun aktif org (`module_websockets.access.station_keys`). `record-stream` tidak punya
  auth sendiri: nginx `auth_request` ke `GET /api/v1/auth/check` lebih dulu.
- **Provider (PRD D11):** `AUTH_PROVIDER=local` (default) memverifikasi token HS256 aplikasi.
  `AUTH_PROVIDER=oidc` memverifikasi access token Keycloak (`auth/oidc.py`): RS256 dari JWKS
  realm (cache, refresh saat `kid` baru), `iss`/`aud` wajib, toleransi `exp` 60 s, `alg` lain
  ditolak. Role dari `resource_access.seisra-api.roles` (bisa dipetakan `OIDC_ROLE_MAP`), org
  dari group `/orgs/<slug>`. User dicerminkan ke `user` (`idp`, `idp_sub`) saat request pertama,
  sehingga route, filter org, dan audit tidak berubah. Pengelolaan akun lewat
  `services/user_directory.py` (Admin REST API, service account `seisra-admin`).
- **SSO di samping password (PRD D14):** `AUTH_PROVIDER=local` + `SSO_LOGIN=true`. Login page
  menampilkan form password dan tombol "Masuk dengan SSO". Browser login ke Keycloak
  (`keycloak-js`, Authorization Code + PKCE S256, client `seisra-web`), lalu saat kembali dan
  sebelum aplikasi di-mount, access token Keycloak ditukar sekali di `POST /auth/sso/exchange`
  (`services/sso_service.py`) dengan token HS256 aplikasi; token Keycloak dibuang. Verifikasi
  memakai `auth/oidc.py` yang sama (realm dari `OIDC_ISSUER`, ditambah `azp`). Akun dicocokkan
  lewat `preferred_username` (atau email) ke akun lokal yang aktif; role, org, dan user
  management tetap di Seisra. Sesudahnya sesi sama persis dengan login password (REST, WS,
  `auth_request`). Logout sesi SSO juga mengakhiri sesi Keycloak.
- Frontend `src/auth/`: `local` = cookie dari form login; `oidc` = `keycloak-js`
  (Authorization Code + PKCE S256, token di memori, `updateToken` sebelum request). Satu
  `getAccessToken()` dipakai REST, WebSocket, dan Socket.IO.
- nginx menambah header keamanan (CSP tanpa inline script, `X-Frame-Options`,
  `Referrer-Policy`, `nosniff`) dan rate limit `/api/v1/user/login` serta `/api/v1/auth/sso/exchange`. IP klien diambil dari
  `X-Forwarded-For` hanya bila peer berasal dari jaringan privat (reverse proxy), lalu
  diteruskan ke API sebagai satu alamat (`X-Forwarded-For $remote_addr`), sehingga rate limit
  dan audit tidak bisa dikelabui header palsu dari luar.
- Mode `local` (`services/user_service.py`): satu aturan password (`check_password_policy`:
  min. 8, huruf + angka, tanpa username) + `password_history` 3 hash, sama dengan
  `passwordPolicy` realm Keycloak. Login gagal dihitung per username di `login_attempts`
  (username yang tidak ada juga, agar jawaban tidak membocorkan akun): peringatan sejak gagal
  ke-3, kunci 15 menit (403 `ACCOUNT_LOCKED`) pada gagal ke-5.
- Audit log (`utils/audit.py` → koleksi `audit_log`): `audit.record(db, request, actor, action, …)`
  dipanggil route untuk login, password, undangan, anggota, stasiun, pipeline, billing, admin,
  dan hapus run. Entri berantai hash (`seq` unik, `prev_hash`, `hash`), tidak pernah diubah atau
  dihapus; gagal menulis hanya dicatat di log server, request tetap jalan. Dibaca lewat
  `GET /admin/audit` (org_admin: org sendiri); setiap respons 403 dicatat sebagai `access.denied`;
  superadmin memeriksa rantai lewat `GET /admin/audit/verify`.

### 4.8 Kredit, meter & job

- `PricingService` (`services/api/services/pricing_service.py`) adalah satu-satunya tempat
  menghitung bobot, estimasi, dan biaya. Dipakai oleh estimasi, meter, dan Workbench.
- `billing_service` memegang subscription, ledger, quote, dan invoice. Ledger punya dua
  bucket: `plan` (per periode 30 hari, tidak diakumulasi) dan `topup` (satu pool yang
  kedaluwarsa 12 bulan setelah top-up terakhir). Pemakaian mengambil `plan` dulu. Periode
  baru dijalankan otomatis saat subscription dibaca (`subscription()`), jadi tetap benar
  walau job terlambat.
- Org baru → hook `on_org_created` → plan Gratis + grant kredit + pipeline Standard.
  `pipeline_service.save_profile` memanggil hook `on_profile_changed` (lane manager, F3.2).
- Service baru `jobs` (image yang sama dengan `api`, entrypoint berbeda) menjalankan:

  | Job | Jadwal | Fungsi |
  |---|---|---|
  | `usage_sample` | tiap menit | Stasiun yang mengirim data (Redis `_history`) × bobot pipeline → `usage_minutes`. Menit yang sama tidak pernah dihitung dua kali. |
  | `usage_meter` | tiap jam | Semua jam tertutup yang belum ditagih → satu entri `usage` per org per jam, juga setelah job sempat mati. |
  | `credit_guard` | tiap menit | Notifikasi 80%/100% dari kredit tersedia (plan + top-up, termasuk jam berjalan); aktifkan/cabut fallback. |
  | `period_rollover` | harian | `grant` kredit untuk org yang periodenya berganti. |
  | `compliance_audit` | tiap jam | Bandingkan `execution_meta` hasil dengan profil aktif; alert jika selisih. |
  | `ledger_reconcile` | harian | Satu entri meter per jam per org; bucket plan tidak negatif; invoice lunas sudah diterapkan. |
  | `settle_runs` | tiap menit | Run gagal atau hilang (> 6 jam) gratis; run selesai membayar `processed_station_hours`. Sisa pesanan kembali ke kantong asalnya, sekali. |

- Saldo dihitung langsung dari `credit_ledger` dikurangi `usage_minutes` yang belum ditagih.
- Stasiun "mengirim data" pada satu menit bila potongan terbaru di `{N.S.L.C}_history` tiba dalam
  5 menit sebelumnya (dari `expiration_timestamp − 1800`). Menit saat job mati tidak ditagih.
- Pergantian periode memakai update bersyarat pada `period_start`, jadi API dan job yang membaca
  bersamaan hanya memberi kredit sekali.
- Temuan audit & ledger masuk koleksi `alerts` (`GET /admin/alerts`).

### 4.9 Payment provider

`PaymentProvider` (`create_invoice`, `get_status`, `handle_webhook`) dengan implementasi
`ManualProvider` dan `midtrans_sandbox` otomatis untuk checkout berbayar organisasi demo melalui Mandiri Bill Payment. Quote mengembalikan sandbox ready atau unconfigured hanya untuk organisasi demo. Invoice sandbox menyimpan order unik berdasarkan ID invoice. Callback browser hanya memicu sinkronisasi. Webhook ditandatangani dan hasil GET Status diverifikasi sebelum transisi bersyarat dari pending. Plan dan kredit **hanya**
berubah ketika invoice berstatus `paid`, sehingga menambah gateway tidak mengubah alur lain.
Perpindahan `pending → paid|void` adalah satu `update_one` bersyarat `status: pending`; plan
dan top-up diterapkan hanya bila update itu berhasil, jadi dua tanda `paid` bersamaan tidak
memberi kredit dua kali. Index unik `invoices.quote_id` dan `invoices.number`; nomor invoice
dari counter atomik (`counters`). Pembeli (org_admin, `created_by`) tidak bisa menandai
invoicenya sendiri (`SELF_APPROVAL`).

### 4.10 Integrasi Synerra

Synerra (platform cuaca, repo `weather-ai-platform`) dan Seisra tetap dua aplikasi dan dua
deployment terpisah (PRD D13). Hubungannya:

| Arah | Jalur | Keterangan |
|---|---|---|
| Pengguna | Tautan "Cuaca · Synerra" di Seisra dan tautan ke Seisra di Synerra | `SYNERRA_URL` di Seisra; alamat Seisra diatur di Synerra |
| Login | Realm Keycloak `seisra`, client `seisra-web` (public, PKCE) dan `synerra-web` (confidential) | Satu sesi Keycloak untuk dua aplikasi. Role dan user management tetap di masing-masing aplikasi; Synerra mencocokkan `preferred_username` dengan akun lokalnya |
| Synerra → Seisra | `GET <seisra>/feed/autogempa?format=json` (nginx `web` → `public-api:8007`) | Kartu gempa terkini di dasbor Synerra; feed publik read-only, hanya kejadian live |
| Seisra → Synerra | API `GET /api/v1/weather/near` → `GET <SYNERRA_URL>/api/weather/near` | Dipanggil dari server (`services/synerra_service.py`, timeout 5 s); browser tidak memanggil origin lain |

Kedua aplikasi tidak berbagi database, Kafka, atau Redis. Bila Synerra mati, Seisra tetap
berjalan; hanya kartu cuaca yang menampilkan pesan gagal.

## 5. Aturan integrasi

| Area | Aturan |
|---|---|
| Kafka | Topic dari `.env`; jangan hardcode nama baru. Setiap consumer punya `group_id` sendiri. Pesan setelah ingest wajib membawa `pipeline_ctx`. |
| Redis | Key yang isinya berbeda per lane wajib berprefix `{lane_id}:`. Key global baru harus didaftarkan di DESIGN §3.4. Buffer AI ada di `redis-ai` (tanpa eviksi), jadi setiap key buffer wajib punya TTL. |
| Mongo | Dokumen hasil (`pick`, `arrival`, `cluster`, `event`, `magnitude`) wajib punya `org_ids`, `source`, `run_id`, `execution_meta`. Index baru didefinisikan di script index (`services/api/scripts/ensure_indexes.py`). |
| API | Respons pakai envelope `get_response` (`{status, message, data}`). Error memakai kode di DESIGN §4.8. Semua endpoint lewat modul auth. |
| Uang & kredit | Integer Rupiah dan integer mili-kredit. Hanya `PricingService` yang menghitung. `credit_ledger` append-only. |
| Profil tier | Hanya dari `shared/tier-profiles.json`. Jangan menyalin angka tier ke kode lain. |
| Frontend | Semua HTTP lewat instance `api` (`web/src/utils/api.ts`). Tidak menghitung harga/kredit sendiri; selalu tampilkan angka dari API. |

## 6. Catatan deployment

- Satu compose file, satu `.env`, satu port publik (`WEB_PORT`, default 8080). FDSN API dan
  public API tidak berautentikasi, jadi hanya bisa diakses di jaringan internal Docker; dua
  rute public API (`autogempa`, `gempaterkini`) dibuka read-only lewat `web` di `/feed/` (§4.10).
- Server kampus `riset-01` adalah sistem bersama. Lihat [local-development.md](local-development.md)
  dan [AGENTS.md](../AGENTS.md).
- Folder `./models` (isi di-gitignore kecuali `README.md`) berisi model terlatih per tier
  ([PLAN_MODEL.md](PLAN_MODEL.md)).
- Backup: service `backup` (profil `backup`, image `mongo:4.4`) menjalankan
  `scripts/backup.sh` tiap 24 jam: dump Mongo ke `BACKUP_PATH/mongo` (disimpan
  `BACKUP_KEEP_DAYS` hari) dan mirror archive ke `BACKUP_PATH/archive` (mengikuti
  `ARCHIVE_RETENTION_DAYS`). `scripts/restore_test.sh` memulihkan dump terbaru ke database
  sementara dan membandingkan jumlah dokumen. Cara pakai di
  [local-development.md](local-development.md#backup--restore).
- `fdsn-api` dan `record-stream` adalah API data read-only: CORS `*` tanpa credentials, dan
  error 500 hanya membalas pesan umum (detail di log).
- Celah yang diketahui:
  - MongoDB 4.4 sudah end-of-life.
  - `seedlink`/`archiver` membaca nomor replika lewat Docker socket.
  - Beberapa route membaca setting `ssh_*`.

### Asosiasi lintas benua (16 Desember 2026)

Worker membaca parameter dasar dari shared/tier-profiles.json. Variabel ASSOC_<TIER>_<PARAMETER> di .env mengganti nilai per tier untuk semua lane live dan Workbench. Lihat .env.example. Nilai efektif tersimpan dalam execution_meta.association_params pada cluster. Redis menyimpan marker waktu dan titik acuan per lane selama 900 detik. Marker lama hanya mempertimbangkan waktu sampai kedaluwarsa. Mode travel-time memisahkan komponen stasiun berjarak sambung maksimal dua kali radius dan membuka bujur di sekitar garis tanggal sebelum pencarian grid. SeedLink membatasi 60 stasiun per koneksi dan memberi waktu negosiasi sesuai jumlah stasiun.
