# Implementation Plan

> Pecahan kerja untuk fitur di [PRD.md](PRD.md), mengikuti
> [ARCHITECTURE.md](ARCHITECTURE.md) dan [DESIGN.md](DESIGN.md). Dokumen ini adalah
> **status kerja yang hidup**: centang tugas yang selesai dan isi log di bagian akhir.

## Cara melanjutkan pekerjaan (setelah sesi/konteks di-reset)

1. Baca `AGENTS.md`, lalu bagian ini.
2. Cari tugas pertama yang belum dicentang (`- [ ]`) di fase paling awal yang belum selesai.
   Fase harus berurutan: F0 → F1 → F2 → F3 → F4. F5 boleh paralel sejak F2. F6 berjalan
   terus. F7 (rilis laporan) adalah prioritas saat ini.
3. Baca baris **Log progres** terakhir untuk konteks sesi sebelumnya.
4. Kerjakan **satu tugas**: ubah hanya file yang disebut (atau yang jelas terkait), jalankan
   cek di kolom "Selesai jika", lalu centang dan tambahkan baris log.
5. Jika tugas ternyata lebih besar dari perkiraan, pecah menjadi sub-tugas di sini
   sebelum mulai. Jika ada keputusan produk baru, catat di PRD §4, bukan hanya di log.

Legenda: `- [ ]` belum, `- [~]` sedang dikerjakan, `- [x]` selesai, `- [-]` dibatalkan
(sertakan alasan).

---

## F0 — Stabilisasi & keamanan dasar

Tujuan: pipeline yang ada benar-benar menghasilkan event, endpoint tidak terbuka, dan ada
kerangka test. Belum ada fitur baru.

- [x] **F0.1 Kerangka test backend.**
  - Isi: `services/api/tests/` (pytest + `mongomock`; `fakeredis` ditambahkan saat test pertama yang butuh Redis), `services/api/requirements-dev.txt`, job `api-tests` di `.github/workflows/ci.yml`.
  - Selesai jika: `pytest services/api` lulus lokal dan di CI dengan minimal satu test login.
- [x] **F0.2 Perbaiki key cluster di locmag.**
  - Isi: `ai/locmag/locmag_consumer.py` membaca `_id` (bukan `id`) di `:198,258-260` dan sekitarnya; scaler/threshold di-load sekali saat start.
  - Selesai jika: test unit dengan pesan cluster contoh dari association tidak melempar KeyError.
- [x] **F0.3 Perbaiki `gc_counter` p-pick.**
  - Isi: `ai/p-pick/service/pick_service.py:169-172` (`global` atau penghitung yang aman per proses).
  - Selesai jika: `/predict` memproses > `MAX_WORKERS` request tanpa error.
- [x] **F0.4 Perbaiki append cache phase-arrival.**
  - Isi: `ai/phase-arrival/phase-arrival_consumer.py:199` menggabungkan cache dengan data baru.
  - Selesai jika: test unit buffer menghasilkan panjang yang benar.
- [x] **F0.5 Kafka `group_id` + commit offset.**
  - Isi: consumer di keempat worker AI dan `p-pick-consumer`; nama group dari `.env` (`.env.example` diperbarui).
  - Selesai jika: dua replika association tidak memproses pesan yang sama (cek log).
- [x] **F0.6 Redis untuk buffer AI tanpa eviksi.**
  - Isi: `compose.yaml` (`volatile-lru`, atau instance `redis-ai` terpisah) + semua key buffer diberi TTL eksplisit.
  - Selesai jika: `docker compose config -q` lulus; key `ai_pick_*` punya TTL.
- [x] **F0.7 Auth di endpoint terbuka.**
  - Isi: `services/api/routes/pipeline_routes.py`, `user_routes.py` (`/getall`), `pick_routes.py` (`/getbystation`) memakai `get_current_user`; frontend halaman pipeline pindah ke instance `api` (`pipeline-view-page.vue`).
  - Selesai jika: request tanpa token → 401 (test); halaman pipeline tetap berfungsi di `dev:preview`.
- [x] **F0.8 Bug station service.**
  - Isi: `services/api/services/station_service.py:341-354` (jumlah argumen) dan `:335` (`datas`).
  - Selesai jika: test untuk `PUT /user/station` dan `GET /station/getallbystatus` (non-superadmin) lulus.
- [x] **F0.9 Seed stasiun tidak menghapus stasiun manual.**
  - Isi: `services/api/seed_ia_stations.py:125-133` hanya menghapus dokumen bertanda `seeded: true`; seed memberi tanda itu.
  - Selesai jika: stasiun yang ditambah lewat API bertahan setelah container `api` restart.
- [x] **F0.10 Hapus password reset hardcode.**
  - Isi: `services/api/services/user_service.py:151` membuat password acak dan mengembalikannya sekali.
  - Selesai jika: test reset tidak lagi menghasilkan `sispro123#`.
- [x] **F0.11 Status HTTP yang benar di exception handler.**
  - Isi: `services/api/controller_api.py:77-106`.
  - Selesai jika: 401/403/422 dikembalikan apa adanya (test).
- [x] **F0.12 Pencarian & pagination stasiun di frontend.**
  - Isi: `web/src/api-service/station/index.ts` meneruskan `params`.
  - Selesai jika: search di Config → Stasiun memfilter (preview + local stack).
- [x] **F0.13 Index MongoDB.**
  - Isi: `services/api/scripts/ensure_indexes.py` dipanggil dari `services/api/entrypoint.sh`; index untuk koleksi hasil (timestamp, station_id) dan `user.username`.
  - Selesai jika: script idempoten (aman dijalankan dua kali).
- [x] **F0.14 Replay harness.** *(Workbench + `tests/server/e2e_check.py`, lulus di riset-01 2026-12-05.)*
  - Isi: `scripts/replay_mseed.py` (publish miniSEED ke `waveform_seedlink` meniru `services/fdsn/engines/waveform_missing.py:93-112`) + satu file contoh kecil di `tests/data/` (sumber dan lisensi dicatat).
  - Selesai jika: replay di local stack profil `ai` menghasilkan pick → cluster → event di Mongo.
- [x] **F0.15 Type check frontend.**
  - Isi: script `typecheck` (`vue-tsc --noEmit`) di `web/package.json` + CI; perbaiki error yang muncul atau catat sebagai baseline.
  - Selesai jika: `npm run typecheck` lulus di CI.

**Gerbang F0:** replay menghasilkan event; semua endpoint di ARCHITECTURE §3.2 "Endpoint
terbuka" (kecuali WebSocket, yang masuk F1) membalas 401 tanpa token; CI hijau.

## F1 — Organisasi, role & manajemen pengguna

- [x] **F1.1 Modul auth bersama.**
  - Isi: `services/api/auth/` (`get_current_user`, `require_role`, `require_same_org`); ganti salinan di setiap `routes/*.py`.
  - Selesai jika: tidak ada lagi definisi `get_current_user` di `routes/`; test lulus.
- [x] **F1.2 Koleksi `organizations` + migrasi.**
  - Isi: `services/api/scripts/migrate_orgs.py` (idempoten, backup dulu); semua user masuk org "Seisra Default"; `user` → `operator`.
  - Selesai jika: dijalankan dua kali tanpa duplikat; jumlah user sama.
- [x] **F1.3 Role & JWT payload baru.**
  - Isi: `{sub, user_id, org_id, role, exp}`; otorisasi membaca DB.
  - Selesai jika: matriks izin DESIGN §2.2 tercakup test.
- [x] **F1.4 Filter `org_id` di semua query data.**
  - Isi: user/anggota, stasiun (katalog bersama + milik org), billing, pipeline. Data hasil (pick/event/…) baru membawa `org_ids` di F3.8, jadi filternya diterapkan di sana.
  - Selesai jika: test isolasi dua org (REST) lulus.
- [x] **F1.5 Undangan & anggota.**
  - Isi: endpoint DESIGN §4.3 (`/org/invites`, `/auth/accept-invite`, `/org/members*`).
  - Selesai jika: alur undang → terima → login lulus test.
- [x] **F1.6 Reset password wajib ganti.**
  - Isi: `must_change_password` + `PUT /user/updatepassword`.
  - Selesai jika: login dengan password sementara memaksa ganti (test API).
- [x] **F1.7 Self-signup (opsional) + verifikasi email.**
  - Isi: `ALLOW_SELF_SIGNUP`, SMTP opsional (tanpa SMTP, link dicetak di log admin).
  - Selesai jika: signup membuat org + org_admin; flag off → 404.
- [x] **F1.8 `GET /user/me` baru.**
  - Isi: bentuk DESIGN §4.3 (plan/credits/pipeline diisi placeholder Gratis/Standard sampai F2).
  - Selesai jika: kontrak sesuai contoh (test snapshot).
- [x] **F1.9 Auth & filter WebSocket.**
  - Isi: `services/api/controller_web_socket.py` (`?token=`, tutup 4401, filter org); frontend hook socket mengirim token.
  - Selesai jika: koneksi tanpa token ditolak; org A tidak menerima pesan org B.
- [~] **F1.10 Frontend akses & akun.**
  - Isi: `meta.roles` + guard di `web/src/routes/index.ts`; halaman `/config/account`, `/accept-invite`; `/config/user` dirombak (anggota & undangan); fixture preview + pengalih `?role=`.
  - Selesai jika: dicek di light/dark/ponsel; `npm run build` lulus.

**Gerbang F1:** test isolasi REST + WebSocket lulus; viewer tidak bisa mengubah apa pun.

## F2 — Plan, kredit, pipeline profile & stasiun org

- [x] **F2.1 `shared/tier-profiles.json`.**
  - Isi: profil keempat fase sesuai DESIGN §3.5 dan §5.2, plus loader Python kecil yang dipakai API.
  - Selesai jika: JSON tervalidasi oleh schema test.
- [x] **F2.2 Seed katalog.**
  - Isi: `plans` (Gratis, Basic, Pro, Institusi), `pricing_catalog` (bobot + status awal), `model_registry` kosong.
  - Selesai jika: seed idempoten.
- [x] **F2.3 `PricingService`.**
  - Isi: `services/api/services/pricing_service.py`: bobot tagih (preview → bobot di bawahnya), estimasi bulanan, biaya run, mili-kredit.
  - Selesai jika: semua contoh PRD §6.3 menjadi test unit dan lulus.
- [x] **F2.4 Compiler pipeline.**
  - Isi: semua aturan DESIGN §4.1 (error + warning).
  - Selesai jika: test per kode error/warning.
- [x] **F2.5 `pipeline_profiles` + endpoint pipeline.**
  - Isi: `catalog`, `profile`, `compile`, `estimate`, `apply`, `revert-default` di `routes/pipeline_routes.py`; migrasi dari `pipeline_config`; org baru otomatis Standard.
  - Selesai jika: apply menaikkan versi dan menulis `subscription_events`.
- [x] **F2.6 Subscriptions & `credit_ledger`.**
  - Isi: org baru → plan Gratis + `grant`; saldo dari ledger + cache Redis `credits:{org_id}`.
  - Selesai jika: test ledger seimbang (grant − usage = saldo).
- [x] **F2.7 Billing + `ManualProvider`.**
  - Isi: endpoint DESIGN §4.2; invoice `paid` → ganti plan / tambah top-up; selisih kredit proporsional saat upgrade.
  - Selesai jika: quote kedaluwarsa → `QUOTE_EXPIRED`; katalog berubah → `CATALOG_CHANGED` (test).
- [x] **F2.8 `org_stations` + kuota.**
  - Isi: migrasi dari `user.stations`; `PUT /station/org/{id}` menegakkan kuota; seed menghormati `owner_org_id`.
  - Selesai jika: melebihi kuota → `STATION_QUOTA_EXCEEDED`.
- [x] **F2.9 Endpoint stasiun baru.**
  - Isi: `catalog`, `org`, `test-connection`, `import/preview`, `import/commit` (DESIGN §4.4).
  - Selesai jika: test import (valid/duplikat/error) dan timeout test-connection.
- [x] **F2.10 `/user/me` & `/billing/summary` memakai data nyata.**
  - Selesai jika: kontrak sesuai DESIGN §4.3.

**Gerbang F2:** org baru otomatis Gratis + Standard; estimasi = perhitungan test; ledger
seimbang.

## F3 — Eksekusi bertingkat, lane, meter & fallback

- [x] **F3.1 Paket `ai/shared/seisra_pipeline/`.**
  - Isi: `profiles.py`, `context.py`, `registry.py`, `meta.py`; build context compose worker AI diubah ke root; Dockerfile/entrypoint disesuaikan.
  - Selesai jika: semua image AI ter-build; test unit paket lulus.
- [x] **F3.2 Lane manager di API.**
  - Isi: hitung lane dari profil aktif semua org, tulis/hapus `pipeline:lane:*`, batas `MAX_CUSTOM_LANES`.
  - Selesai jika: dua org berprofil sama berbagi satu lane (test).
- [x] **F3.3 Ingest union stasiun + `pipeline_ctx`.**
  - Isi: `services/seedlink` membaca `org_stations`; p-pick menyebar per lane dan menyematkan `pipeline_ctx`.
  - Selesai jika: pesan `pick` membawa `pipeline_ctx` yang valid.
- [x] **F3.4 P-Pick per tier.**
  - Isi: adapter low/medium (AIC), high (CNN tersambung), extra_high (konsensus).
  - Selesai jika: replay memberi jumlah pick berbeda per tier; field sesuai DESIGN §5.2.
- [x] **F3.5 Phase Arrival per tier.**
  - Isi: hapus `dummy_gen`; low (P saja), medium/high (`ar_pick`), extra_high (refinement).
  - Selesai jika: low tanpa S, medium+ dengan S.
- [x] **F3.6 Association per tier.**
  - Isi: low (per-pick), medium (grouping), high (DBSCAN + travel-time memakai koordinat stasiun).
  - Selesai jika: replay multi-stasiun → medium/high menghasilkan cluster > 1 stasiun.
- [x] **F3.7 LocMag per tier + gating.**
  - Isi: low/medium/high/extra_high sesuai DESIGN §5.2; tidak menunggu arrival jika `phase_arrival` mati.
  - Selesai jika: field bertingkat hanya muncul di tier yang benar.
- [x] **F3.8 Penyimpanan hasil.**
  - Isi: `org_ids`, `source`, `run_id`, `execution_meta` di semua dokumen hasil; endpoint hasil memfilter dan mengembalikan `execution_meta`.
  - Selesai jika: test kontrak endpoint hasil.
- [x] **F3.9 Service `jobs`.**
  - Isi: `usage_meter`, `credit_guard`, `period_rollover`, `compliance_audit`, `ledger_reconcile` (ARCHITECTURE §4.8) + service di `compose.yaml`.
  - Selesai jika: 24 jam simulasi (fakeredis + jam dipalsukan) → usage = estimasi.
- [x] **F3.10 Fallback kredit habis.**
  - Isi: lane `fallback-low`, maks. 5 stasiun, `degraded`, notifikasi 80%/100%, pemulihan otomatis.
  - Selesai jika: test saldo 0 → fallback; top-up → profil semula.
- [x] **F3.11 Golden test diferensiasi.** *(`tests/server/e2e_check.py`, 70/70 lulus di riset-01 2026-12-05.)*
  - Isi: replay satu file dengan Hemat/Standard/Presisi/Custom.
  - Selesai jika: PRD §10 butir 2 terpenuhi dan dicatat di log.

**Gerbang F3:** golden test + test kepatuhan + test fallback lulus.

## F4 — Workbench

- [x] **F4.1 Service `services/runner/`.**
  - Isi: baca file/FDSN/snapshot, resample 20 Hz, publish dengan `source=sandbox`; service compose.
  - Selesai jika: run file contoh selesai dengan status `done`.
- [x] **F4.2 Upload aman.**
  - Isi: batas 200 MB, validasi `obspy.read`, zip aman, simpan `/archive/uploads/{org}/{run}`, retensi 30 hari di `scripts/prune.sh`.
  - Selesai jika: test path traversal & ukuran.
- [x] **F4.3 Endpoint `/runs*` + reservasi kredit.**
  - Isi: DESIGN §4.5; `reservation` → `usage`/`release` saat selesai.
  - Selesai jika: saldo kurang → 402; ledger seimbang setelah run.
- [x] **F4.4 Compare & alur E (CSV pick/cluster).**
  - Selesai jika: dua run satu `compare_group_id` mengembalikan metrik berdampingan.
- [x] **F4.5 Isolasi sandbox.**
  - Selesai jika: hasil run tidak muncul di endpoint/WS live (test).

**Gerbang F4:** PRD FR-W1 s.d. FR-W6 terpenuhi.

## F5 — Frontend (boleh paralel sejak F2 lewat `dev:preview`)

Setiap tugas: fixture + mock di `web/src/preview/`, dicek di light/dark/ponsel, `npm run build`
dan `npm run typecheck` lulus.

- [~] **F5.1 Fixture & pengalih preview** (DESIGN §6.7), termasuk `tier-fixtures.ts`.
- [~] **F5.2 Pill kredit, banner fallback, dan banner ganti password** (DESIGN §6.1).
- [~] **F5.3 Halaman `/config/plan`** (DESIGN §6.2).
- [~] **F5.4 Halaman `/config/pipeline`** dirombak (DESIGN §6.3).
- [~] **F5.5 Halaman `/config/station`** tiga tab + tes koneksi + import (DESIGN §6.5).
- [~] **F5.6 Halaman `/config/organization` dan `/config/billing`, serta `/admin/catalog`.**
- [~] **F5.7 Onboarding org baru.**
- [~] **F5.8 Workbench `/workbench` dan `/workbench/runs/:id`** (DESIGN §6.4).
- [~] **F5.9 Render `execution_meta`** di Home, Events, Trace, Origin Locator (DESIGN §6.6).
- [~] **F5.10 Menu Workbench & bottom menu 7 kolom.**
- [x] **F5.11 Mode demo (PRD D9).**
  - Isi: registry model + simulasi field per tier, skenario runner, latensi per fase, waveform run (`GET /runs/{id}/waveform`), halaman run per fase, badge Simulasi/Skenario, banner demo, chip tier di Trace, catatan Phase Arrival mati di Picking, mock preview (`?demo=1`).
  - Selesai jika: test registry/skenario/waveform lulus; 4 konfigurasi Workbench pada file yang sama memberi hasil berbeda (`tests/server/e2e_check.py`).

## F6 — Model AI per tier (berkelanjutan)

Rencana lengkap (kandidat per tier, kriteria, data, prosedur pelatihan, pendaftaran):
[PLAN_MODEL.md](PLAN_MODEL.md). Dikerjakan setelah data dan waktu cukup.

- [ ] **F6.1 Dataset benchmark beku** (event katalog BMKG berlabel) + script evaluasi per fase (metrik DESIGN §5.3).
- [ ] **F6.2 Baseline:** ukur semua tier F3 dan isi `model_registry`.
- [ ] **F6.3 Model khusus per fase × tier.** Dilatih di luar aplikasi, ditaruh di `./models` dan didaftarkan di `models` (`shared/tier-profiles.json`, kontrak DESIGN §5.4). Field yang kini dihitung model dihapus dari `simulation`.
- [ ] **F6.4 Promosi status:** `preview` → `available` hanya jika lulus aturan DESIGN §5.3; dicatat di log.

## F7 — Rilis laporan: tanpa simulasi, siap Keycloak (PRD D10–D12)

Rancangan dan alasan: [PLAN_RILIS.md](PLAN_RILIS.md). Urutan: A → C1–C4 → B → D → C5–C8 → E.
Item bertanda **(persetujuan)** menunggu persetujuan pengguna (PLAN_RILIS §9).

**A. Output nyata per pilihan**
- [x] **F7.A1 `association_score` nyata di association extra_high** (PLAN_RILIS §3.1).
  - Selesai jika: test unit skor; tidak ada field association dari simulasi.
- [x] **F7.A2 `execution_meta.unavailable` {field: alasan}** di keempat worker + render di UI.
  - Selesai jika: sampel 1 stasiun memberi `min_stations`; UI menampilkan alasan; DESIGN §3.2 diperbarui.
- [x] **F7.A3 Hapus simulasi & skenario (persetujuan).** Registry, `simulation`, `scenario.py`, `simulate_live`, badge/banner, preview `?demo=1`, env, test, docs (PRD D9, AGENTS.md, DESIGN §5.4).
  - Selesai jika: `grep -ri "simulat\|scenario"` di kode aplikasi kosong; semua test lulus.
- [x] **F7.A4 Label mesin (`model_variants`) di halaman run, Events, Origin Locator.**
- [x] **F7.A5 Empty state Workbench dengan alasan.**
- [ ] **F7.A6 E2E diferensiasi tanpa simulasi** (5 konfigurasi, sampel multi-stasiun).
  - Selesai jika: `tests/server/e2e_check.py` lulus di riset-01 tanpa field `simulated`.

**B. Siap Keycloak**
- [x] **F7.B1 Provider auth backend** (`auth/oidc.py`, JWKS, JIT `idp_sub`, `GET /auth/config`, `GET /auth/check`).
  - Selesai jika: pytest token RS256 sah/salah/kedaluwarsa/alg palsu, pemetaan role & org, user nonaktif; mode `local` tidak berubah.
- [x] **F7.B2 Port `UserDirectory`** (`local`, `keycloak` Admin REST) + endpoint password lokal dimatikan di mode `oidc`.
- [x] **F7.B3 Lapisan `src/auth/` frontend** (`local`, `oidc` dengan `keycloak-js`), token untuk api/WS/Socket.IO, UI akun mode `oidc`.
  - Selesai jika: typecheck + build lulus; kedua mode login di preview dan compose.
- [ ] **F7.B4 Realm uji + profil compose `keycloak` (persetujuan)** dan `docs/keycloak-integration.md`.
  - Selesai jika: E2E login per role, isolasi org, logout lewat Keycloak di compose.

**C. Fungsi lengkap & keamanan**
- [x] **F7.C1 Auth ws-waveform** (Socket.IO `auth.token`, channel per stasiun org).
- [x] **F7.C2 nginx `auth_request`** untuk `/record-api/` (Socket.IO diperiksa di server, C1).
- [x] **F7.C3 Kode error login sesuai DESIGN §4.8** + frontend.
- [x] **F7.C4 Hapus kode mati** (`web/src/api-service/users`, boilerplate JWT di route/service, import `jose` tak terpakai).
- [x] **F7.C5 Seedlink reload stasiun otomatis.**
- [x] **F7.C6 Status LIVE/STALE stasiun** di `/config/station` dan Trace.
- [ ] **F7.C7 QA visual F5** (light/dark/ponsel) → tutup F5.1–F5.10, F1.10.
- [x] **F7.C8 Header keamanan nginx + rate limit login.**

**D. Data contoh**
- [x] **F7.D1 `scripts/make_samples.py` + `samples/`** (manifest, sha256, file PLAN_RILIS §6) dan daftar server FDSN di DEMO.md.
  - Selesai jika: setiap file sampel dipakai minimal satu kasus uji fungsional.

**E. Dokumen rilis** (`docs/deliverables/`)
- [x] **F7.E1 BRD.** `docs/deliverables/BRD.md` → `scripts/build_docs.py` → template `docs/laporan/`.
- [x] **F7.E2 FSD + matriks keterlacakan.**
- [ ] **F7.E3 User manual per role** (screenshot dari server rilis).
- [ ] **F7.E4 Dokumen uji fungsional** + hasil.
- [ ] **F7.E5 Security requirements & hasil uji** (ASVS L2, ZAP, pip-audit, npm audit, gitleaks, Trivy).
- [ ] **F7.E6 Rencana & hasil uji performa** (`tests/perf/`, k6).

---

## F8 — Integrasi Synerra (PRD D13)

Rancangan: ARCHITECTURE §4.10, DESIGN §4.9 dan §6.8, `docs/keycloak-integration.md` §2.1.

- [x] **F8.1 Feed publik `/feed/autogempa` dan `/feed/gempaterkini`** (nginx `web` → `public-api`, GET saja, rate limit) dan `format` bawaan `json`.
  - Selesai jika: `nginx -t` lulus; pytest public-api untuk `format` kosong/tidak dikenal.
- [x] **F8.2 `GET /platform/config` (publik) dan `GET /weather/near` (login, diteruskan dari Synerra).**
  - Selesai jika: pytest config, validasi koordinat, 503 `SYNERRA_UNAVAILABLE`, tautan hanya ke `SYNERRA_URL`; route publik terdaftar di `test_route_auth.py`.
- [x] **F8.3 Tautan "Cuaca · Synerra"** di navbar, login, dan halaman publik + kartu cuaca di detail kejadian; mock preview `?synerra=`.
  - Selesai jika: typecheck, lint (tanpa error baru), build lulus; cek visual light/dark/ponsel di preview.
- [x] **F8.4 Client `synerra-web` di realm uji** + variabel `SYNERRA_*` di `.env.example` dan service `keycloak`.
- [ ] **F8.5 Uji bersama Synerra** di compose: login SSO dua arah, kartu gempa di Synerra, kartu cuaca di Seisra.
  - Selesai jika: kedua aplikasi berjalan dengan `SYNERRA_URL` dan URL Seisra di Synerra terisi, satu sesi Keycloak dipakai di keduanya.
- [x] **F8.6 Login SSO di samping password (PRD D14).** `SSO_LOGIN=true` dalam mode `local`: `sso` di `/auth/config`, `POST /auth/sso/exchange`, tombol "Masuk dengan SSO" di bawah form login, logout mengakhiri sesi Keycloak.
  - Selesai jika: pytest config, exchange berhasil, tanpa akun, akun nonaktif, token asing/kedaluwarsa, audit; route publik terdaftar; typecheck, lint (tanpa error baru), build; cek visual halaman login di preview.

## Risiko teknis

| Risiko | Mitigasi | Fase |
|---|---|---|
| Compute naik seiring jumlah lane | Berbagi lane, `MAX_CUSTOM_LANES`, metrik latensi per lane | F3 |
| Buffer Redis terusir | F0.6 | F0 |
| Kredit salah hitung | Satu `PricingService`, ledger append-only, `ledger_reconcile`, test PRD §6.3 | F2–F3 |
| Hasil tidak sesuai pilihan | `execution_meta` wajib + `compliance_audit` | F3 |
| Upload berbahaya | F4.2 | F4 |
| Sandbox bocor ke live | Field `source` + index + F4.5 | F4 |
| Migrasi user lama gagal | Script idempoten + backup (F1.2) | F1 |
| Plan Gratis disalahgunakan | Verifikasi email, satu org Gratis per email, kuota kecil | F1–F2 |
| Server kampus terganggu | Tidak deploy ke `riset-01` tanpa permintaan eksplisit | semua |

## F9 — Demo terbatas realtime (15 Desember 2026)

- [x] **F9.1** Pulihkan ingest per sumber dan awasi pengiriman nyata ke Kafka dan Redis. Selesai jika reconnect lolos uji dan kedua replika mengirim data baru.
- [x] **F9.2** Perbaiki arsip UTC, umur sampel, riwayat, dan pembaruan langsung. Selesai jika uji batas waktu, worker, dan build web lulus.
- [x] **F9.3** Cocokkan lokasi instrumen dengan berkas arsip stasiun dan periksa grafik detail kandidat. Selesai jika jendela tiga stasiun dapat dibaca tanpa menutup celah sampel.
- [x] **F9.4** Verifikasi terbatas di riset-01. Catat status lima stasiun, hasil per tahap, tangkapan layar dan batas verifikasi.

## F10 — Cakupan stasiun dan bahan uji Workbench (15 Desember 2026)

- [x] **F10.1** Inventaris kanal regional per lokasi dan penyedia. Selesai jika paket nyata, umur, kelompok berdekatan dan CSV impor diperiksa terpisah dari metadata.
- [x] **F10.2** Siapkan contoh unggahan dari rekaman asli dan resep FDSN. Selesai jika format, jendela data, pick dan asosiasi diuji dengan alur aplikasi.
- [x] **F10.3** Pastikan sumber FDSN dapat dipakai dan tangani jendela kosong per stasiun. Selesai jika uji API dan runner lulus serta hasil dari jaringan kampus tercatat.
- [x] **F10.4** Verifikasi kesiapan demo dan dokumentasikan cara menambah stasiun, batas hasil, biaya dan status penerapan.
- [x] **F10.5** Atasi antrean P-Pick setelah aktivasi stasiun. Selesai jika regresi pemrosesan paket lulus dan selisih offset Kafka diukur kembali sesudah penerapan.
- [x] **F10.6** Cocokkan identitas stasiun pada unggahan lintas organisasi dan sumber live. Selesai jika pengujian kode stasiun ganda lulus dan semua pick uji merujuk ke stasiun organisasi atau katalog bersama.

## F11 — Perluasan stasiun live dan bukti asosiasi (16 Desember 2026)

Tujuan: lebih banyak aliran waveform yang benar-benar aktif dan berdekatan, supaya asosiasi
fase lebih sering terbentuk saat demo. Kredit mengikuti lewat plan organisasi demo; aturan
kredit tidak diubah.

- [x] **F11.1** Survei SeedLink dengan kotak wilayah dan penyedia yang dapat diatur. Selesai jika satu penyedia yang gagal tidak menghentikan survei dan uji seleksi lulus.
- [x] **F11.2** Peringkat stasiun menurut jumlah tetangga dalam jarak aturan Association. Selesai jika `kelompok-asosiasi.csv` dan `impor-padat.csv` terbentuk dari parameter `shared/tier-profiles.json`.
- [x] **F11.3** Skrip bukti asosiasi: rentang waktu, jarak dan jumlah stasiun tiap kelompok live dibandingkan dengan aturan tier-nya. Selesai jika uji aturan lulus.
- [ ] **F11.4** Inventaris kanal aktif (regional dan Selandia Baru) tersimpan di `docs/laporan/data/` beserta ringkasannya.
- [ ] **F11.5** Aktivasi bertahap di riset-01 dan uji demo ulang. Butuh persetujuan pengguna untuk setiap penulisan ke server. Selesai jika kelompok baru online, antrean P-Pick tidak tumbuh, dan bukti asosiasi tercatat.

## Log progres

| Tanggal | Tugas | Hasil / catatan |
|---|---|---|
| 2026-12-04 | — | Dokumen PRD, ARCHITECTURE, DESIGN, AGENTS, dan rencana ini dibuat dari rencana pengembangan v2. Belum ada kode yang diubah. |
| 2026-12-04 | F0.1 | `services/api/tests/` dengan 4 test login/`me`. Modul API membuat koneksi Mongo saat import, jadi `conftest.py` mengganti `pymongo.MongoClient` dengan satu client mongomock sebelum import. obspy 1.4.0 butuh `setuptools<70` (`pkg_resources`). Di Windows, `uvloop` dilewati. 4 lulus lokal; CI belum dijalankan. |
| 2026-12-04 | F0.2–F0.4 | Kerangka `ai/tests/` (worker diimpor dengan Kafka/Redis/Mongo/TensorFlow palsu) + job CI `ai-tests`. locmag: `_id`, scaler di-load sekali, polling arrival diberi jeda 0,5 s, cache kedaluwarsa tidak error. p-pick: blok `gc_counter` dihapus (`task()` sudah `gc.collect()`), `/predict` kini membalas `success: true`. phase-arrival: potongan baru digabung ke cache. 4 test AI lulus. **Catatan F3:** potongan mentah ke phase-arrival memakai sampling rate asli stasiun, sedangkan cache berasal dari waveform 20 Hz p-pick; diselesaikan saat phase-arrival ditulis ulang (F3.5). |
| 2026-12-04 | F0.5–F0.6 | Empat consumer AI memakai `group_id` dari `.env` (`*_group`, default `seisra-<worker>`); test memastikan setiap worker membuat tepat satu consumer dengan group-nya. Service `redis-ai` (`noeviction`, 256 MB) untuk buffer AI; anchor `x-ai` menimpa `redis_host`; stream `ai_pick_*` diberi TTL 10 menit. Tidak ada service di `services/` yang membaca key AI. Docker tidak ada di mesin dev ini: `docker compose config -q` dan cek dua replika di stack ditunda ke CI/F0.14. |
| 2026-12-04 | F0.7, F0.12 | Test `test_route_auth.py` memeriksa **semua** route; selain tiga yang tercatat, ia menemukan `GET /arrival/getbystation` juga terbuka. Ketujuhnya kini butuh token; `/user/getall` khusus superadmin (403). Halaman pipeline memakai instance `api`. Stasiun: frontend meneruskan `page/limit/q`; backend mencari di nama **atau** kode (sesuai placeholder UI) dan `total` menghitung stasiun milik user saja (aggregation `$indexOfArray` diganti `find` + urut di Python). Mock preview ikut memfilter. 9 test API lulus; `npm run build` lulus, tanpa kode preview di `dist`. Belum dicek visual di browser (perubahan non-visual). |
| 2026-12-04 | F0.8–F0.11 | F0.8: tiga bug, bukan dua (cabang superadmin `getallbystatus` juga salah memanggil repository); `PUT /user/station` kini khusus superadmin. F0.9: seed memberi `seeded: true` dan hanya menghapus dokumen bertanda itu. Akibat satu kali: stasiun dari CSV lama yang di-seed **sebelum** perubahan ini tidak terhapus otomatis saat `STATION_CSV` diganti (dipilih agar data manual tidak hilang). F0.10: password sementara acak (`secrets`), dikembalikan sekali; route `/resetpassword` duplikat dihapus. Wajib-ganti-password masuk F1.6. F0.11: `code` = status HTTP; header `WWW-Authenticate` diteruskan; handler WebSocket yang rusak dihapus. 16 test API lulus. |
| 2026-12-04 | F0.13, F0.15 | F0.13: `services/api/scripts/ensure_indexes.py` (station network+code, pick/arrival station_id+timestamp, arrival pick_source_id, event created_at, user username unik; username duplikat tidak menghentikan start) dipanggil dari `entrypoint.sh`. F0.15: `vue-tsc` 1.8 tidak jalan dengan TypeScript 5.5, jadi di-upgrade ke ^2 (devDependency yang sudah ada). Lima error diperbaiki: model `Input` kini `string \| number \| null` (input number di Vue menghasilkan angka), formatter angka menerima nilai kosong, `tsconfig` menambah `DOM.Iterable`. `npm run typecheck` masuk CI. 18 test API + 8 test AI lulus. |
| 2026-12-04 | F0.14 | **Terblokir:** Docker tidak terpasang di mesin dev ini, jadi replay end-to-end (Kafka + worker AI) tidak bisa dijalankan. Butuh mesin dengan Docker; server kampus `riset-01` tidak dipakai tanpa izin eksplisit. |
| 2026-12-04 | F0.14 | Ditunda atas keputusan pengguna: seluruh uji Docker/end-to-end dijalankan pengguna di server setelah implementasi selesai. Unit test pytest tetap ditulis (jalan lokal tanpa Docker). |
| 2026-12-04 | F1.1–F1.9 | `services/api/auth/` (get_current_user, require_role, require_same_org, org_filter, user_from_token) menggantikan 13 salinan; viewer read-only dan org `frozen` ditegakkan di sana. `organizations` + `migrate_orgs.py` (idempoten; `legacy_role` menyimpan role lama; stasiun user → `org_stations`; org Default dipindah ke plan Institusi agar operasi tidak turun ke fallback). JWT `{sub, user_id, org_id, role}`. Endpoint `/org/members*`, `/org/invites*`, `/org/settings`, `/auth/accept-invite`, `/auth/signup` (flag `ALLOW_SELF_SIGNUP`, verifikasi email; tanpa SMTP link dicetak ke log), `/auth/verify-email`. Reset password → password sementara + wajib ganti. `/user/me` mempertahankan field user di level atas (kompatibel frontend lama) + `org/plan/credits/pipeline` (DESIGN §4.3 disesuaikan). WebSocket: `?token=`, close 4401, filter `pipeline_ctx.org_ids`; pesan tanpa `pipeline_ctx` (sebelum F3) tetap diteruskan ke user login. Data hasil difilter org di F3.8. |
| 2026-12-04 | F2.1–F2.10 | `shared/tier-profiles.json` (bobot, status awal = target F3, preset, parameter per fase × tier). `PricingService` (bobot tagih Preview = tier available di bawahnya, mili-kredit); semua contoh PRD §6.3 jadi test — satu contoh di test awal salah hitung (LocMag extra_high Preview ditagih seperti high, bukan medium). Compiler dengan semua kode DESIGN §4.1. `pipeline_profiles` berversi + `subscription_events`. `billing_service`: subscription 30 hari dengan rollover otomatis saat dibaca, ledger dua bucket (plan/topup), quote → checkout → invoice, `ManualProvider`, upgrade prorata, downgrade di periode berikutnya, `assign_plan` untuk kontrak. `/billing/*`, `/admin/{orgs,plans,catalog,models}` (status `available` butuh model card). Stasiun: katalog bersama + milik org, kuota, CRUD, `test-connection` (ObsPy, blok host internal kecuali `ALLOW_PRIVATE_STATION_HOSTS`), import CSV/StationXML/URL dengan pratinjau. 62 test API lulus. |
| 2026-12-04 | F3.1–F3.10 | `ai/shared/seisra_pipeline` (profiles, context + `LaneDirectory`, buffer, meta) di-mount ke worker (`PYTHONPATH=/opt/seisra`). Lane disimpan di koleksi Mongo `pipeline_lanes` (bukan Redis) oleh `lane_service.sync_lanes`; org dengan spec sama berbagi lane, org kehabisan kredit → lane `fb-*` (tier low, maks. 5 stasiun, `billing_weight` 0). Seedlink meng-ingest union `org_stations` (berlaku setelah restart). P-Pick: AIC berparameter per tier, kandidat AIC + konfirmasi CNN untuk high/extra_high (model ternyata classifier 160×3 sigmoid), SNR/quality/uncertainty, jendela 8 s × 3 komponen ikut ke LocMag. Phase Arrival ditulis ulang: `dummy_gen` dihapus, membaca buffer bersama, `ar_pick` (parameter awal dari contoh ObsPy 100 Hz gagal di 20 Hz → disetel ulang), uji S−P, sebaran multi-pita. Association: per-pick / time window / DBSCAN travel-time + azimuth gap. LocMag: single / scaled / multi-station / bootstrap + elips. Hasil membawa `org_ids/source/run_id/execution_meta`; endpoint hasil memakai `auth.scope.scoped` (filter org + bukan sandbox); data lama di-backfill ke org Default. Service `jobs`: meter per jam (idempoten), credit guard + fallback, rollover, audit kepatuhan, rekonsiliasi, `settle_runs`. 72 test API + 27 test AI lulus. |
| 2026-12-04 | F4.1–F4.5 | `POST /runs/upload` (200 MB, zip aman, ringkasan ObsPy) → estimate → `POST /runs` (1 atau 2 spec, reservasi kredit, batas per run, `UNKNOWN_STATIONS`). `services/runner` (Mongo queue, upload/FDSN/arsip SDS, laju `RUNNER_SPEEDUP`, alur E dari CSV). Hasil sandbox hanya lewat `/runs/{id}/results`. `scripts/prune.sh`: unggahan > 30 hari dihapus, dan nama koleksi pick/arrival yang salah (`picks`, `arrival_picks`) diperbaiki — sebelumnya tidak ada yang terhapus. |
| 2026-12-04 | F3.11 | `tests/server/` (`run_server_tests.sh`, `e2e_check.py`, README): unit test di container, stack penuh, gempa Palu 2018 dari GEOFON lewat Workbench dengan 4 konfigurasi, cek diferensiasi, kepatuhan, fallback kredit, isolasi. Menunggu dijalankan pengguna di server. |
| 2026-12-04 | F1.10, F5.1–F5.10 | Frontend selesai ditulis: guard `meta.roles`, `/config/{account,user,organization,plan,pipeline,station,billing}`, `/admin/catalog`, `/accept-invite`, `/verify-email`, `/signup`, pill kredit + banner, onboarding, Workbench + halaman run (compare), `TierBadges` di Home/Events/Origin Locator. `web/src/preview/platform.ts` meniru semua endpoint §4 dari `shared/tier-profiles.json` (lewat `import.meta.glob`) dengan pengalih `?role=&plan=&credits=&degraded=`; `tier-fixtures.ts` terpisah tidak dibuat (hasil run dibangkitkan di `platform.ts`). Komponen lama `user-form`, `user-station-form`, `station-form` dihapus. `npm run typecheck`, `npm run build` (dist bebas kode preview) dan `npm run build:preview` lulus; lint: tinggal 3 error lama di `api-service/{station,users}`. **Belum:** cek visual light/dark/ponsel (sesi ini tanpa browser; jalankan `npm run dev:preview`), waveform per run di Workbench, elips error di peta. |
| 2026-12-04 | F5.11 (PRD D9) | Mode demo sampai model per tier siap. `registry.py`: model terdaftar (`models` + `MODELS_DIR`, mount `./models`) → algoritma bawaan → simulasi field dari `simulation` (hanya sandbox atau `SIMULATE_TIERS=1`; tidak menimpa nilai nyata; dicatat di `execution_meta.simulated`). `latency_ms` per fase diukur di keempat worker. Association extra_high: DBSCAN lebih rapat, status preview (sebelumnya planned). Runner menyimpan input 20 Hz untuk `GET /runs/{id}/waveform` dan menjalankan skenario (`RUNNER_SCENARIO=1`) bila ada koleksi run kosong; dokumen skenario bertanda `scenario`. Hasil run ditambah `station` dan `magnitudes`; catalog/`/user/me` membawa `model`/`simulate_live`. Frontend: halaman run per fase (latensi, magnitudo, waveform Z/N/E + garis P/S A/B), badge Simulasi/Skenario/fase mati, banner demo, chip tier live di Trace, catatan Phase Arrival mati di Picking, label model per tier di `/config/pipeline`, peta katalog stasiun dan elips error di peta event (warna penanda stasiun katalog masih nama warna `green`/`gray`, tanpa clustering). Preview: `?demo=1`, trace sintetis. 74 test API, 35 AI + 3 runner lulus; typecheck + build (dist bebas preview) lulus. `tests/server` ditambah cek D9 dan unit runner. **Belum:** cek visual browser (light/dark/ponsel) dan uji di server. |
| 2026-12-05 | F3.11 (server) | Uji pertama di riset-01: unit test lulus. Tiga bug ditemukan dan diperbaiki: (1) `pricing_service` mencari `tier-profiles.json` di `parents[3]`, yang tidak ada di image (`/app/services/`), sehingga api crash; kini semua parent dicoba (test regresi). (2) `phase-arrival` tidak mem-pin NumPy, jadi terpasang NumPy 2 yang membuat matplotlib<3.7 crash; di-pin `numpy<1.24` seperti worker lain. (3) `e2e_check.py`: CSV stasiun tanpa quoting (nama situs GEOFON berkoma) dan org uji tanpa stasiun aktif (lane live butuh stasiun). Ditambah `scripts/seed_demo.py` (aktif bila `SEED_DEMO_PASSWORD` diisi): org BMKG Demo (Pro) dengan demo_admin/demo_operator/demo_viewer dan Org Gratis dengan gratis_admin. |
| 2026-12-05 | F0.14, F3.11 | E2E di riset-01: **70 lulus, 0 gagal**; semua container `Up`. Gempa Palu 2018 (GEOFON) lewat Workbench: hemat 7 pick/7 event (per-pick, P saja, kedalaman tetap), standard 28 pick/40 arrival/1 event, presisi 6 pick/1 event + `erh_km`, ekstra + elips dan `uncertainty_sec`, custom tanpa arrival/event; biaya 0,6/1,2/2,1/2,1/0,6 kredit. Kepatuhan tier, fallback kredit habis → top-up, isolasi org, viewer read-only, dan waveform run lulus. **Belum:** cek visual UI light/dark/ponsel; tampilan F5 masih `[~]`. |
| 2026-12-05 | F3 (ingest) | Trace di riset-01 kosong. `seedlink_scheduler_roy.py`: `batch_run_client` adalah coroutine yang memblokir (`client.run()` tanpa await), sehingga `asyncio.gather` hanya menjalankan klien server SeedLink pertama; stasiun AusPass tidak pernah tersambung. Kini tiap klien berjalan di thread executor, dan reconnect diberi jeda 15 detik (EarthScope memblokir IP yang reconnect beruntun). `scripts/check_seedlink.py`: satu INFO STREAMS per server, status LIVE/STALE/NO DATA/UNKNOWN per stasiun. Cek dari laptop: S1.AUDHS, S1.AUNHS, S1.AUKAT (AusPass) dan GE.PMG LIVE; semua GE-BMKG tidak lagi didistribusikan GEOFON. S1.AUKAT ditambahkan ke `station_public20.csv`. EarthScope belum bisa dicek dari laptop (IP diblokir sementara). |
| 2026-12-05 | F3 (ingest) | Hasil cek di riset-01: EarthScope bisa dijangkau (COEN/MTN masuk), tetapi hanya 5 stasiun AU yang di-ingest karena hanya itu yang diaktifkan organisasi. Organisasi admin (Seisra Default) tidak mengaktifkan satu pun, padahal superadmin melihat seluruh katalog di Trace. Daftar live diambil dari `http://rtserve.earthscope.org/streams` (ringserver HTTP, tanpa koneksi SeedLink) + FDSN EarthScope. `station_public20.csv` kini berisi 23 stasiun live terdekat (≤ 6,1° dari kotak Indonesia, kanal BHZ/HHZ). TM.SKLT/TM.SRIT dikeluarkan (tidak ada di EarthScope), MS.KAPK juga (hanya EH*, tidak tampil di Trace). PS.JAY, II.COCO, PS.KOR, AU.KNRA ditambahkan. Stasiun dengan dua location code (II.KAPI, IU.DAV, II.COCO) kini memakai `location` 00, dan seedlink memilih stream dengan selector `LLCCC` agar dua sensor tidak tercampur. `seed_demo.py`: Seisra Default mengikuti semua stasiun seeded (`$setOnInsert`, sehingga stasiun yang dimatikan manual tetap mati); test diperluas. |
| 2026-12-05 | F3 (ingest, server) | Di riset-01 setelah rebuild api + seedlink: ke-23 stasiun mengirim trace (log `Received trace`, 3 menit), baik dari EarthScope maupun AusPass. |
| 2026-12-05 | F6, F7 (rencana) | `PLAN_MODEL.md`: kandidat model per fase × tier, kriteria penerimaan, data, prosedur pelatihan, pendaftaran, dan effort. `PLAN_RILIS.md` + fase F7: rilis tanpa simulasi (D10), siap Keycloak (D11, pemetaan auth saat ini), data contoh (D12), dokumen BRD/FSD/manual/uji. Temuan keamanan dicatat di F7.C1–C2: ws-waveform dan record-stream belum memakai auth. |
| 2026-12-05 | F7.A1–A5 | Simulasi & skenario dihapus (registry, `simulation`/`scenario` di tier-profiles, `services/runner/scenario.py`, `simulate_live`, banner demo, badge Simulasi/Skenario, `SIMULATE_TIERS`/`RUNNER_SCENARIO`). `fields` per fase × tier di tier-profiles; worker mengisi `execution_meta.unavailable` {field: alasan} untuk field yang tidak terhitung. Association extra_high menghitung `association_score`. Katalog memuat `algorithm` + `fields`. Runner mengisi `progress.empty` (alasan fase kosong); UI menampilkan badge "n tak dihitung", mesin per fase, dan alasan kosong. pytest AI 32, runner 3, API 76; typecheck lulus. A6 menunggu run di server. |
| 2026-12-05 | F7.B1–B3, C1–C4, C8 | `AUTH_PROVIDER=local\|oidc`. `auth/oidc.py`: RS256 lewat JWKS (cache, refresh `kid`), `iss`/`aud`/`exp` (leeway 60 s), alg lain ditolak, role dari `resource_access.seisra-api.roles` (+`OIDC_ROLE_MAP`), org dari group `/orgs/<slug>`, cermin user `idp_sub` (user lokal lama dihubungkan lewat username). `GET /auth/config`, `GET /auth/check`. `services/user_directory.py` (Keycloak Admin REST) dipakai halaman Anggota di mode oidc; endpoint password lokal 404 `AUTH_PROVIDER_OIDC`. Frontend `src/auth/` dengan `keycloak-js` 26.2.5 (chunk terpisah, PKCE S256, token di memori); REST, WS, dan Socket.IO memakai `getAccessToken()`. ws-waveform menolak koneksi tanpa token dan hanya melayani stasiun aktif org. nginx: `auth_request` untuk `/record-api/`, rate limit login 10/menit, header keamanan + CSP (inline script dipindah ke file). Login memakai 401 `INVALID_CREDENTIALS` / 403 `ACCOUNT_DISABLED` / `EMAIL_NOT_VERIFIED`. Boilerplate JWT mati dan `fake_users_db` berpassword hardcode dihapus dari api/record-stream/fdsn/public-api; `api-service/users` dihapus. Realm uji `deploy/keycloak/realm-seisra.json` + profil compose `keycloak` (26.6.4) + `docs/keycloak-integration.md`. Middleware log tidak lagi crash pada respons 204. pytest API 90. B4 menunggu E2E Keycloak di compose. |
| 2026-12-05 | F7.D1 | `scripts/make_samples.py` membuat `samples/` (1,1 MB) dari USGS, GEOFON, dan EarthScope: Palu 2018 (5 stasiun GE) dalam miniSEED dan SAC, gempa M 6,4 Halmahera 2024 dari 5 stasiun live, satu stasiun, Z saja, noise, picks/clusters iasp91, impor stasiun CSV/StationXML, zip rusak dan traversal. `manifest.json` berisi sumber dan sha256. `test_samples.py` (9) menjalankan semua file lewat validator upload dan impor yang asli. II.KAPI/IU.DAV/II.COCO tidak masuk paket regional karena kanalnya BH1/BH2, bukan N/E. |
| 2026-12-05 | F7.C5, C6 | Seedlink memeriksa gabungan `org_stations` aktif tiap 60 s; bila berubah, proses keluar dan restart policy compose memuat daftar baru (klien SeedLink memblokir thread, jadi restart lebih aman daripada mengganti klien di tempat). Status stasiun (Online/Terlambat/Mati dari `expiration_timestamp` di Redis) sudah tampil di `/config/station` lewat `GET /station/org`. |
| 2026-12-05 | F7.A6 (server) | E2E di riset-01: 67/69. Standard/Presisi/Ekstra tanpa pick. Penyebab 1: `detect_pick` crash pada jendela datar (AIC tanpa nilai hingga), sehingga seluruh trace gagal; kini jendela itu dianggap tanpa pick (+test). Penyebab 2: runner menghitung hasil 90 s setelah publish, padahal P-Pick juga memproses 23 stasiun live; kini runner menunggu offset consumer group P-Pick melewati pesan terakhir run, lalu menunggu hasil stabil (+test). |
| 2026-12-05 | F7.A6 (server) | E2E ulang: 66/69, semua tier 0 pick; lag consumer P-Pick 4266. Penyebab: `waveform_seedlink` hanya 1 partisi dan `p-pick-consumer` 1 replika yang mengirim request sinkron per pesan, sehingga replika `p-pick` tidak terpakai. Kini `kafka-init` membuat topic dengan `waveform_partitions` (4), producer memberi key `NET.STA`, `p-pick-consumer` 4 replika, dan runner memeriksa offset di setiap partisi (+test). |
| 2026-12-05 | F7.A6 (server) | E2E ulang: 68/69. Hemat 2 event; Standard 11 pick, 0 cluster; Presisi/Ekstra 0 pick. Association: TTL set pick tertunda 4 × `window_sec` (120 s jam dinding) habis sebelum pick dari partisi yang tertinggal tiba; kini 900 s, pemangkasan tetap menurut waktu data (+test). Presisi/Ekstra: dugaan CNN menolak semua pick; diagnosis lewat `tests/server/diag_cnn.py`. |
| 2026-12-05 | F7.A6 (server) | Diagnosis: CNN memisahkan P dari noise dengan baik (TOLI2 0,99, SANI 0,99, noise ≈ 0), jadi model bukan penyebab. Pick run e2e hanya dari BKB dan LUWI (stasiun unduhan GEOFON tidak tetap), dan pick Presisi tiba setelah run dihitung. Perbaikan: e2e kini memakai `samples/palu-2018-mseed.zip`. Association medium `max_distance_km` 300 menjadi 500, karena dari TOLI2 stasiun terdekat berikutnya berjarak 326 km (LUWI) dan 497 km (BKB). Timeout p-pick diselaraskan di atas batas tugas 300 s (gunicorn/nginx 330 s, consumer 340 s, `max_poll_interval_ms` 600 s), sehingga offset baru di-commit setelah pesan selesai diproses. |
| 2026-12-05 | F7.A6 (server) | E2E dengan sampel Palu: 68/69. Semua tier menghasilkan pick (Presisi/Ekstra dengan `confidence`, `pick_quality`, `uncertainty_sec`), Hemat sampai event. Terbuka: Standard 26 pick tanpa cluster (Presisi/Ekstra juga belum ber-cluster); dugaan pick AIC palsu dan pick benar < 3 stasiun dalam jendela. Dicatat sebagai temuan di dokumen uji fungsional; A6 tetap terbuka. |
| 2026-12-05 | F7.E1 | Dokumen ditulis sebagai Markdown di `docs/deliverables/` dan dibangun ke template `.docx` resmi (`docs/laporan/`) oleh `scripts/build_docs.py` (python-docx, alat tulis, bukan dependency aplikasi). Sampul, tabel persetujuan, daftar isi, dan header dipertahankan; `.docx` hasil tidak di-commit. BRD selesai. |
| 2026-12-05 | F7.E2–E6 | FSD selesai (UAM, use case, ERD, alur, matriks keterlacakan). User manual, uji fungsional, security, dan performa sudah ditulis dan dibangun. Screenshot diambil otomatis dari mode pratinjau (`scripts/capture_docs.py`). Masih terbuka: E3 screenshot dari server rilis; E4 9 kasus menunggu `tests/server/http_checks.sh` dan uji Keycloak; E5 ZAP, Trivy, gitleaks, dan pip-audit `services/api`, runner, seedlink, `ai/*`; E6 hasil `tests/perf/run_perf.sh`. Temuan security yang perlu perbaikan kode: `public-api` tanpa auth dan ikut mengembalikan data sandbox, `str(exc)` dikirim ke klien, CORS `*` dengan credentials. |
| 2026-12-06 | F7.A6 (kode), F7.C | Perbaikan dari evaluasi dokumen: Association mempertahankan pick tidak berurutan, satu cluster per gempa, grid search high/extra_high (`8838a35`; replay offline `ai/tests/replay_association.py`: medium 127/127, high 111/127, extra_high 117/127); daftar event LocMag, admin awal tidak di-reset saat restart, wajib ganti password, kunci login, aturan dan riwayat password, invoice atomik + `SELF_APPROVAL` + nomor berurutan, pesan error generik, CORS, port fdsn-api/public-api ditutup, layanan backup (`c50e1f5`, `9b1179d`); audit log untuk semua penulisan data dengan nilai lama/baru, logout idle saat browser dibuka ulang (`3e27435`, `e6b61a4`); `eval` dan Flask debug dihapus (`efbd145`). pytest total 200 lulus. A6 tetap terbuka sampai e2e server lulus. |
| 2026-12-06 | F7.E3–E6 | Dokumen difinalkan terhadap kode `efbd145`: uji fungsional 63 kasus (53 Lulus, 0 Gagal, 10 Tidak dapat diuji), security 60 butir (42 Y, 17 S, 1 T), FSD + NFR + keterlacakan, BRD, rencana uji performa. Pemeriksaan UI pratinjau `tests/ui/ui_check.py` 7/7. Masih terbuka (server riset-01): `run_server_tests.sh e2e`, `tests/perf/run_perf.sh`, `http_checks.sh`, `restore_test.sh`, ZAP/Trivy/gitleaks/pip-audit, uji Keycloak; E3 screenshot dari server rilis. |
| 2026-12-11 | F8.1–F8.4 | Integrasi Synerra di branch lokal `integration/synerra` (belum di-push). `public-api` membalas JSON bila `format` kosong atau tidak dikenal (sebelumnya `KeyError` → 500). nginx membuka `/feed/autogempa` dan `/feed/gempaterkini` read-only (GET, 60/menit per IP). API: `GET /platform/config` (publik) dan `GET /weather/near` yang meneruskan `GET <SYNERRA_URL>/api/weather/near` dari server (timeout 5 s, 400 `VALIDATION_ERROR`, 503 `SYNERRA_UNAVAILABLE`, `url` hanya ke `SYNERRA_URL`). Frontend: `SynerraLink`, `EventWeather`, mock preview `?synerra=station\|nowcast\|none\|error\|off`. Realm uji ditambah client confidential `synerra-web`. pytest API 148, public-api 6; typecheck, lint (0 error), build lulus; cek visual preview light/dark/ponsel. F8.5 menunggu Synerra sisi lain siap. |
| 2026-12-12 | F8.6 | Login SSO di samping password (PRD D14). `services/sso_service.py`: `POST /auth/sso/exchange` memverifikasi access token Keycloak dengan `auth/oidc.py` (RS256, `iss`, `aud` `seisra-api`, `exp`, `azp` `seisra-web`), mencocokkan `preferred_username` lalu email ke satu akun lokal aktif, dan menerbitkan token aplikasi lewat `issue_login` yang kini dipakai bersama `/user/login`. `/auth/config` menambah `sso` bila `SSO_LOGIN=true`. nginx: rate limit login juga untuk exchange. Frontend: `src/auth/sso.ts` (keycloak-js dimuat saat dipakai, penukaran token sebelum mount, pesan gagal di halaman login, logout mengakhiri sesi Keycloak); preview `?sso=0`. Realm hanya dari `OIDC_ISSUER`; Keycloak bersama di repo terpisah memakai realm `multihazard`. pytest API 163; typecheck, lint (0 error), build lulus. |
| 2026-12-15 | F9.1 | Pulihkan koneksi SeedLink per sumber, tunggu konfirmasi Kafka dan Redis, pantau replika dari waktu sampel dan atur ulang koneksi ketika terputus. Sepuluh uji ingest lulus. |
| 2026-12-15 | F9.2 | Arsip harian UTC, snapshot berbatas umur, pemantauan berdasarkan waktu sampel, riwayat pick, langganan Socket.IO, koneksi ulang, peta dan Trace aktif. Uji API, archiver, runner dan build web lulus. |
| 2026-12-15 | F9.3 | Perbaiki pembacaan lokasi instrumen dan fase UTC. Lima uji arsip rekaman lulus. Tiga permintaan rekaman untuk kandidat asal 13:28:43 UTC sukses di browser dan celah rekaman tetap terlihat. |
| 2026-12-15 | F9.4 | Uji terbatas riset-01 pukul 20:42:38–21:12:38 WIB. Lima kanal vertikal, 61 pemeriksaan, 305/305 usia ≤ 60 detik, P95 13,0 detik, maksimum 13,8 detik. Seluruh jalur live bertambah 90 pick dan 130 waktu tiba, tanpa kandidat baru pada jendela ini. Kandidat otomatis 20:28:43 WIB dipakai sebagai contoh riwayat. Login admin, operator, pengiriman delta, sambung ulang, peta, tampilan ponsel dan waktu tiba di Locator diperiksa. Bukti tersimpan lokal. |
| 2026-12-15 | F10.1 | Dua pengamatan publik dari kampus mencatat 230 kanal unik dari 37 stasiun. Dua pengamatan menyepakati 13 tambahan dengan tiga komponen yang lolos pemeriksaan. Dua uji penyeleksi CSV lulus. |
| 2026-12-15 | F10.2 | Delapan unggahan Palu dari rekaman asli dan contoh FDSN EarthScope serta GEOFON telah diuji. Pick impor yang sama di dua CSV memakai satu ID per run. Uji Standard di server untuk Palu menghasilkan 23 pick, 38 waktu tiba dan satu asosiasi. Tobelo menghasilkan 16 pick, 32 waktu tiba dan satu asosiasi. |
| 2026-12-15 | F10.3 | Runner membaca FDSN per stasiun dan arsip lokal, memilih satu instrumen, mengabaikan respons tanpa data per stasiun dan mempertahankan celah. 189 uji API dan 23 uji runner lulus. |
| 2026-12-15 | F10.4 | Superadmin mengaktifkan 13 stasiun untuk Seisra Default di riset-01. Seluruh 39 kanal tambahan online dalam 624 pemeriksaan. Tiga stasiun baru AU.KIM08, S1.AUBRM, AU.KIM05 membentuk asosiasi live pada 22.49 WIB. Rentang pick 18,57 detik, radius maksimum 281,88 km. Kandidat otomatis perlu verifikasi. |
| 2026-12-15 | F10.5 | Hilangkan pengumpulan sampah penuh per paket dan parsing ulang waktu di luar jendela. Selisih offset partisi 0 turun dari 1.839 menjadi 20 pesan pada dua titik ukur. Jumlah berubah mengikuti trafik. |
| 2026-12-15 | F10.6 | ID stasiun per organisasi dan jalur live diverifikasi pada P-Pick, Association dan LocMag. Uji duplikat lintas organisasi lulus dan analisis Palu diulang dengan ID stasiun yang tepat. 83 uji AI di Windows lulus, empat uji yang memerlukan fork lulus ketika dijalankan terpisah dengan fungsi pekerja Linux. |
| 2026-12-16 | F11.1–F11.3 | Survei menerima `--bbox`, `--server` dan `--top`; kotak bawaan 25° LS–25° LU, 85°–160° BT. Penyedia yang gagal dicatat dan survei berlanjut; GeoNet menolak `includerestricted` sehingga permintaan diulang tanpa parameter itu. Batas tunggu mengikuti jumlah stasiun dan daftar INFO dicoba dua kali. `kelompok-asosiasi.csv` dan `impor-padat.csv` memakai `max_distance_km` dan `min_stations` preset bawaan. `tests/server/association_evidence.py` membandingkan kelompok live dengan aturan tier-nya (hanya membaca). Pemeriksaan INFO dari jaringan lokal: 88 stasiun dengan Z/N/E segar di kotak baru dan 102 di Selandia Baru (GeoNet); GE Indonesia tidak mengirim data. 5 uji survei dan 5 uji bukti asosiasi lulus; API 194, runner 23, AI 83 di Windows (4 uji `fork` tidak jalan di Windows). F11.4 menunggu survei paket; F11.5 menunggu persetujuan penulisan ke riset-01. |
