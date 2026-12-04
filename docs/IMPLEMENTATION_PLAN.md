# Implementation Plan

> Pecahan kerja untuk fitur di [PRD.md](PRD.md), mengikuti
> [ARCHITECTURE.md](ARCHITECTURE.md) dan [DESIGN.md](DESIGN.md). Dokumen ini adalah
> **status kerja yang hidup**: centang tugas yang selesai dan isi log di bagian akhir.

## Cara melanjutkan pekerjaan (setelah sesi/konteks di-reset)

1. Baca `AGENTS.md`, lalu bagian ini.
2. Cari tugas pertama yang belum dicentang (`- [ ]`) di fase paling awal yang belum selesai.
   Fase harus berurutan: F0 → F1 → F2 → F3 → F4. F5 boleh paralel sejak F2. F6 berjalan
   terus.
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

- [ ] **F0.1 Kerangka test backend.**
  - Isi: `services/api/tests/` (pytest + `mongomock` + `fakeredis`), `services/api/requirements-dev.txt`, job `pytest` di `.github/workflows/ci.yml`.
  - Selesai jika: `pytest services/api` lulus lokal dan di CI dengan minimal satu test login.
- [ ] **F0.2 Perbaiki key cluster di locmag.**
  - Isi: `ai/locmag/locmag_consumer.py` membaca `_id` (bukan `id`) di `:198,258-260` dan sekitarnya; scaler/threshold di-load sekali saat start.
  - Selesai jika: test unit dengan pesan cluster contoh dari association tidak melempar KeyError.
- [ ] **F0.3 Perbaiki `gc_counter` p-pick.**
  - Isi: `ai/p-pick/service/pick_service.py:169-172` (`global` atau penghitung yang aman per proses).
  - Selesai jika: `/predict` memproses > `MAX_WORKERS` request tanpa error.
- [ ] **F0.4 Perbaiki append cache phase-arrival.**
  - Isi: `ai/phase-arrival/phase-arrival_consumer.py:199` menggabungkan cache dengan data baru.
  - Selesai jika: test unit buffer menghasilkan panjang yang benar.
- [ ] **F0.5 Kafka `group_id` + commit offset.**
  - Isi: consumer di keempat worker AI dan `p-pick-consumer`; nama group dari `.env` (`.env.example` diperbarui).
  - Selesai jika: dua replika association tidak memproses pesan yang sama (cek log).
- [ ] **F0.6 Redis untuk buffer AI tanpa eviksi.**
  - Isi: `compose.yaml` (`volatile-lru`, atau instance `redis-ai` terpisah) + semua key buffer diberi TTL eksplisit.
  - Selesai jika: `docker compose config -q` lulus; key `ai_pick_*` punya TTL.
- [ ] **F0.7 Auth di endpoint terbuka.**
  - Isi: `services/api/routes/pipeline_routes.py`, `user_routes.py` (`/getall`), `pick_routes.py` (`/getbystation`) memakai `get_current_user`; frontend halaman pipeline pindah ke instance `api` (`pipeline-view-page.vue`).
  - Selesai jika: request tanpa token → 401 (test); halaman pipeline tetap berfungsi di `dev:preview`.
- [ ] **F0.8 Bug station service.**
  - Isi: `services/api/services/station_service.py:341-354` (jumlah argumen) dan `:335` (`datas`).
  - Selesai jika: test untuk `PUT /user/station` dan `GET /station/getallbystatus` (non-superadmin) lulus.
- [ ] **F0.9 Seed stasiun tidak menghapus stasiun manual.**
  - Isi: `services/api/seed_ia_stations.py:125-133` hanya menghapus dokumen bertanda `seeded: true`; seed memberi tanda itu.
  - Selesai jika: stasiun yang ditambah lewat API bertahan setelah container `api` restart.
- [ ] **F0.10 Hapus password reset hardcode.**
  - Isi: `services/api/services/user_service.py:151` membuat password acak dan mengembalikannya sekali.
  - Selesai jika: test reset tidak lagi menghasilkan `sispro123#`.
- [ ] **F0.11 Status HTTP yang benar di exception handler.**
  - Isi: `services/api/controller_api.py:77-106`.
  - Selesai jika: 401/403/422 dikembalikan apa adanya (test).
- [ ] **F0.12 Pencarian & pagination stasiun di frontend.**
  - Isi: `web/src/api-service/station/index.ts` meneruskan `params`.
  - Selesai jika: search di Config → Stasiun memfilter (preview + local stack).
- [ ] **F0.13 Index MongoDB.**
  - Isi: `services/api/scripts/ensure_indexes.py` dipanggil dari `services/api/entrypoint.sh`; index untuk koleksi hasil (timestamp, station_id) dan `user.username`.
  - Selesai jika: script idempoten (aman dijalankan dua kali).
- [ ] **F0.14 Replay harness.**
  - Isi: `scripts/replay_mseed.py` (publish miniSEED ke `waveform_seedlink` meniru `services/fdsn/engines/waveform_missing.py:93-112`) + satu file contoh kecil di `tests/data/` (sumber dan lisensi dicatat).
  - Selesai jika: replay di local stack profil `ai` menghasilkan pick → cluster → event di Mongo.
- [ ] **F0.15 Type check frontend.**
  - Isi: script `typecheck` (`vue-tsc --noEmit`) di `web/package.json` + CI; perbaiki error yang muncul atau catat sebagai baseline.
  - Selesai jika: `npm run typecheck` lulus di CI.

**Gerbang F0:** replay menghasilkan event; semua endpoint di ARCHITECTURE §3.2 "Endpoint
terbuka" (kecuali WebSocket, yang masuk F1) membalas 401 tanpa token; CI hijau.

## F1 — Organisasi, role & manajemen pengguna

- [ ] **F1.1 Modul auth bersama.**
  - Isi: `services/api/auth/` (`get_current_user`, `require_role`, `require_same_org`); ganti salinan di setiap `routes/*.py`.
  - Selesai jika: tidak ada lagi definisi `get_current_user` di `routes/`; test lulus.
- [ ] **F1.2 Koleksi `organizations` + migrasi.**
  - Isi: `services/api/scripts/migrate_orgs.py` (idempoten, backup dulu); semua user masuk org "Seisra Default"; `user` → `operator`.
  - Selesai jika: dijalankan dua kali tanpa duplikat; jumlah user sama.
- [ ] **F1.3 Role & JWT payload baru.**
  - Isi: `{sub, user_id, org_id, role, exp}`; otorisasi membaca DB.
  - Selesai jika: matriks izin DESIGN §2.2 tercakup test.
- [ ] **F1.4 Filter `org_id` di semua query data.**
  - Isi: repository/service hasil, stasiun, user.
  - Selesai jika: test isolasi dua org (REST) lulus.
- [ ] **F1.5 Undangan & anggota.**
  - Isi: endpoint DESIGN §4.3 (`/org/invites`, `/auth/accept-invite`, `/org/members*`).
  - Selesai jika: alur undang → terima → login lulus test.
- [ ] **F1.6 Reset password wajib ganti.**
  - Isi: `must_change_password` + `PUT /user/updatepassword`.
  - Selesai jika: login dengan password sementara memaksa ganti (test API).
- [ ] **F1.7 Self-signup (opsional) + verifikasi email.**
  - Isi: `ALLOW_SELF_SIGNUP`, SMTP opsional (tanpa SMTP, link dicetak di log admin).
  - Selesai jika: signup membuat org + org_admin; flag off → 404.
- [ ] **F1.8 `GET /user/me` baru.**
  - Isi: bentuk DESIGN §4.3 (plan/credits/pipeline diisi placeholder Gratis/Standard sampai F2).
  - Selesai jika: kontrak sesuai contoh (test snapshot).
- [ ] **F1.9 Auth & filter WebSocket.**
  - Isi: `services/api/controller_web_socket.py` (`?token=`, tutup 4401, filter org); frontend hook socket mengirim token.
  - Selesai jika: koneksi tanpa token ditolak; org A tidak menerima pesan org B.
- [ ] **F1.10 Frontend akses & akun.**
  - Isi: `meta.roles` + guard di `web/src/routes/index.ts`; halaman `/config/account`, `/accept-invite`; `/config/user` dirombak (anggota & undangan); fixture preview + pengalih `?role=`.
  - Selesai jika: dicek di light/dark/ponsel; `npm run build` lulus.

**Gerbang F1:** test isolasi REST + WebSocket lulus; viewer tidak bisa mengubah apa pun.

## F2 — Plan, kredit, pipeline profile & stasiun org

- [ ] **F2.1 `shared/tier-profiles.json`.**
  - Isi: profil keempat fase sesuai DESIGN §3.5 dan §5.2, plus loader Python kecil yang dipakai API.
  - Selesai jika: JSON tervalidasi oleh schema test.
- [ ] **F2.2 Seed katalog.**
  - Isi: `plans` (Gratis, Basic, Pro, Institusi), `pricing_catalog` (bobot + status awal), `model_registry` kosong.
  - Selesai jika: seed idempoten.
- [ ] **F2.3 `PricingService`.**
  - Isi: `services/api/services/pricing_service.py`: bobot tagih (preview → bobot di bawahnya), estimasi bulanan, biaya run, mili-kredit.
  - Selesai jika: semua contoh PRD §6.3 menjadi test unit dan lulus.
- [ ] **F2.4 Compiler pipeline.**
  - Isi: semua aturan DESIGN §4.1 (error + warning).
  - Selesai jika: test per kode error/warning.
- [ ] **F2.5 `pipeline_profiles` + endpoint pipeline.**
  - Isi: `catalog`, `profile`, `compile`, `estimate`, `apply`, `revert-default` di `routes/pipeline_routes.py`; migrasi dari `pipeline_config`; org baru otomatis Standard.
  - Selesai jika: apply menaikkan versi dan menulis `subscription_events`.
- [ ] **F2.6 Subscriptions & `credit_ledger`.**
  - Isi: org baru → plan Gratis + `grant`; saldo dari ledger + cache Redis `credits:{org_id}`.
  - Selesai jika: test ledger seimbang (grant − usage = saldo).
- [ ] **F2.7 Billing + `ManualProvider`.**
  - Isi: endpoint DESIGN §4.2; invoice `paid` → ganti plan / tambah top-up; selisih kredit proporsional saat upgrade.
  - Selesai jika: quote kedaluwarsa → `QUOTE_EXPIRED`; katalog berubah → `CATALOG_CHANGED` (test).
- [ ] **F2.8 `org_stations` + kuota.**
  - Isi: migrasi dari `user.stations`; `PUT /station/org/{id}` menegakkan kuota; seed menghormati `owner_org_id`.
  - Selesai jika: melebihi kuota → `STATION_QUOTA_EXCEEDED`.
- [ ] **F2.9 Endpoint stasiun baru.**
  - Isi: `catalog`, `org`, `test-connection`, `import/preview`, `import/commit` (DESIGN §4.4).
  - Selesai jika: test import (valid/duplikat/error) dan timeout test-connection.
- [ ] **F2.10 `/user/me` & `/billing/summary` memakai data nyata.**
  - Selesai jika: kontrak sesuai DESIGN §4.3.

**Gerbang F2:** org baru otomatis Gratis + Standard; estimasi = perhitungan test; ledger
seimbang.

## F3 — Eksekusi bertingkat, lane, meter & fallback

- [ ] **F3.1 Paket `ai/shared/seisra_pipeline/`.**
  - Isi: `profiles.py`, `context.py`, `registry.py`, `meta.py`; build context compose worker AI diubah ke root; Dockerfile/entrypoint disesuaikan.
  - Selesai jika: semua image AI ter-build; test unit paket lulus.
- [ ] **F3.2 Lane manager di API.**
  - Isi: hitung lane dari profil aktif semua org, tulis/hapus `pipeline:lane:*`, batas `MAX_CUSTOM_LANES`.
  - Selesai jika: dua org berprofil sama berbagi satu lane (test).
- [ ] **F3.3 Ingest union stasiun + `pipeline_ctx`.**
  - Isi: `services/seedlink` membaca `org_stations`; p-pick menyebar per lane dan menyematkan `pipeline_ctx`.
  - Selesai jika: pesan `pick` membawa `pipeline_ctx` yang valid.
- [ ] **F3.4 P-Pick per tier.**
  - Isi: adapter low/medium (AIC), high (CNN tersambung), extra_high (konsensus).
  - Selesai jika: replay memberi jumlah pick berbeda per tier; field sesuai DESIGN §5.2.
- [ ] **F3.5 Phase Arrival per tier.**
  - Isi: hapus `dummy_gen`; low (P saja), medium/high (`ar_pick`), extra_high (refinement).
  - Selesai jika: low tanpa S, medium+ dengan S.
- [ ] **F3.6 Association per tier.**
  - Isi: low (per-pick), medium (grouping), high (DBSCAN + travel-time memakai koordinat stasiun).
  - Selesai jika: replay multi-stasiun → medium/high menghasilkan cluster > 1 stasiun.
- [ ] **F3.7 LocMag per tier + gating.**
  - Isi: low/medium/high/extra_high sesuai DESIGN §5.2; tidak menunggu arrival jika `phase_arrival` mati.
  - Selesai jika: field bertingkat hanya muncul di tier yang benar.
- [ ] **F3.8 Penyimpanan hasil.**
  - Isi: `org_ids`, `source`, `run_id`, `execution_meta` di semua dokumen hasil; endpoint hasil memfilter dan mengembalikan `execution_meta`.
  - Selesai jika: test kontrak endpoint hasil.
- [ ] **F3.9 Service `jobs`.**
  - Isi: `usage_meter`, `credit_guard`, `period_rollover`, `compliance_audit`, `ledger_reconcile` (ARCHITECTURE §4.8) + service di `compose.yaml`.
  - Selesai jika: 24 jam simulasi (fakeredis + jam dipalsukan) → usage = estimasi.
- [ ] **F3.10 Fallback kredit habis.**
  - Isi: lane `fallback-low`, maks. 5 stasiun, `degraded`, notifikasi 80%/100%, pemulihan otomatis.
  - Selesai jika: test saldo 0 → fallback; top-up → profil semula.
- [ ] **F3.11 Golden test diferensiasi.**
  - Isi: replay satu file dengan Hemat/Standard/Presisi/Custom.
  - Selesai jika: PRD §10 butir 2 terpenuhi dan dicatat di log.

**Gerbang F3:** golden test + test kepatuhan + test fallback lulus.

## F4 — Workbench

- [ ] **F4.1 Service `services/runner/`.**
  - Isi: baca file/FDSN/snapshot, resample 20 Hz, publish dengan `source=sandbox`; service compose.
  - Selesai jika: run file contoh selesai dengan status `done`.
- [ ] **F4.2 Upload aman.**
  - Isi: batas 200 MB, validasi `obspy.read`, zip aman, simpan `/archive/uploads/{org}/{run}`, retensi 30 hari di `scripts/prune.sh`.
  - Selesai jika: test path traversal & ukuran.
- [ ] **F4.3 Endpoint `/runs*` + reservasi kredit.**
  - Isi: DESIGN §4.5; `reservation` → `usage`/`release` saat selesai.
  - Selesai jika: saldo kurang → 402; ledger seimbang setelah run.
- [ ] **F4.4 Compare & alur E (CSV pick/cluster).**
  - Selesai jika: dua run satu `compare_group_id` mengembalikan metrik berdampingan.
- [ ] **F4.5 Isolasi sandbox.**
  - Selesai jika: hasil run tidak muncul di endpoint/WS live (test).

**Gerbang F4:** PRD FR-W1 s.d. FR-W6 terpenuhi.

## F5 — Frontend (boleh paralel sejak F2 lewat `dev:preview`)

Setiap tugas: fixture + mock di `web/src/preview/`, dicek di light/dark/ponsel, `npm run build`
dan `npm run typecheck` lulus.

- [ ] **F5.1 Fixture & pengalih preview** (DESIGN §6.7), termasuk `tier-fixtures.ts`.
- [ ] **F5.2 Pill kredit, banner fallback, dan banner ganti password** (DESIGN §6.1).
- [ ] **F5.3 Halaman `/config/plan`** (DESIGN §6.2).
- [ ] **F5.4 Halaman `/config/pipeline`** dirombak (DESIGN §6.3).
- [ ] **F5.5 Halaman `/config/station`** tiga tab + tes koneksi + import (DESIGN §6.5).
- [ ] **F5.6 Halaman `/config/organization` dan `/config/billing`, serta `/admin/catalog`.**
- [ ] **F5.7 Onboarding org baru.**
- [ ] **F5.8 Workbench `/workbench` dan `/workbench/runs/:id`** (DESIGN §6.4).
- [ ] **F5.9 Render `execution_meta`** di Home, Events, Trace, Origin Locator (DESIGN §6.6).
- [ ] **F5.10 Menu Workbench & bottom menu 7 kolom.**

## F6 — Model AI per tier (berkelanjutan)

- [ ] **F6.1 Dataset benchmark beku** (event katalog BMKG berlabel) + script evaluasi per fase (metrik DESIGN §5.3).
- [ ] **F6.2 Baseline:** ukur semua tier F3 dan isi `model_registry`.
- [ ] **F6.3 Model khusus per fase × tier.** Dilatih di luar aplikasi, didaftarkan sebagai adapter di `registry.py`.
- [ ] **F6.4 Promosi status:** `preview` → `available` hanya jika lulus aturan DESIGN §5.3; dicatat di log.

---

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

## Log progres

| Tanggal | Tugas | Hasil / catatan |
|---|---|---|
| 2026-12-04 | — | Dokumen PRD, ARCHITECTURE, DESIGN, AGENTS, dan rencana ini dibuat dari rencana pengembangan v2. Belum ada kode yang diubah. |
