---
template: Template FSD.docx
file: FSD-Seisra-v1.0.docx
judul: Functional Specification Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 05 Desember 2026
---
# 1. Daftar Istilah

| Istilah | Keterangan |
|---|---|
| Seisra | Platform web pemantauan gempa dengan pipeline AI seismik modular. |
| Fase (stage) | Satu langkah pipeline AI: P-Pick, Phase Arrival, Association, LocMag. |
| P-Pick | Fase deteksi kedatangan gelombang P per stasiun. |
| Phase Arrival | Fase penentuan waktu tiba P dan S yang presisi. |
| Association | Fase pengelompokan pick lintas stasiun menjadi kandidat event (cluster). |
| LocMag | Fase penghitungan episenter, kedalaman, dan magnitudo. |
| Tier | Tingkat kualitas per fase: low, medium, high, extra_high. |
| Status tier | Tersedia (`available`), Preview (`preview`), atau Segera (`planned`). |
| Preset | Kombinasi tier siap pakai: Hemat (low), Standard (medium), Presisi (high). |
| Mode Default / Custom | Default = preset Standard otomatis; Custom = fase dan tier dipilih sendiri. |
| Plan | Paket langganan: kredit bulanan, kuota stasiun, tier tertinggi (`max_tier`). |
| Kredit | Satuan pemakaian. 1 kredit = 1 jam-stasiun × 1 fase di tier low. Disimpan sebagai mili-kredit. |
| Jam-stasiun | Satu jam waveform dari satu stasiun. |
| Lane | Jalur eksekusi live untuk satu profil pipeline unik; organisasi dengan profil sama berbagi lane. |
| Fallback | Lane `fallback-low` saat kredit habis: semua fase tier low, maks. 5 stasiun, bertanda `degraded`. |
| Workbench | Halaman pengolahan data sendiri (unggah, FDSN, snapshot) yang terpisah dari katalog live. |
| Run | Satu eksekusi Workbench (`analysis_runs`). Mode bandingkan = dua run dengan input sama. |
| `pipeline_ctx` | Envelope di setiap pesan Kafka setelah ingest: lane, org, run, sumber, fase, tier. |
| `execution_meta` | Bukti eksekusi di setiap hasil: fase, tier, status tier, mesin, latensi, field tak terhitung. |
| `source` | `live` (pemantauan) atau `sandbox` (Workbench). |
| SeedLink | Protokol streaming waveform real-time dari server stasiun seismik. |
| FDSN | Standar layanan web data seismik (station, dataselect, event). |
| miniSEED / SAC | Format file waveform seismik. |
| StationXML | Format XML metadata stasiun (FDSN). |
| Keycloak / OIDC | Server identitas (SSO) dan protokol OpenID Connect untuk mode `AUTH_PROVIDER=oidc`. |
| JWT | JSON Web Token; access token API. |
| RBAC | Role-Based Access Control: superadmin, org_admin, operator, viewer. |
| UAM | User Access Matrix. |
| Model card | Ringkasan model per tier beserta metrik benchmark. |

# 2. Pendahuluan

## 2.1 Deskripsi Sistem Aplikasi

Seisra adalah aplikasi web untuk memantau gempa bumi. Seisra menerima waveform dari stasiun seismik melalui SeedLink, memprosesnya dengan empat fase AI (P-Pick, Phase Arrival, Association, LocMag), lalu menampilkan hasilnya di dashboard: peta, katalog gempa, trace waveform, dan Origin Locator.

Rilis 1.0 menjadikan Seisra modular dan multi-organisasi:

- Setiap organisasi memilih fase yang aktif dan tier tiap fase. Pemakaian dihitung dengan kredit berbobot.
- Organisasi baru langsung memakai plan Gratis dan pipeline Standard tanpa konfigurasi.
- Data setiap organisasi terisolasi di REST API, WebSocket, dan Workbench.
- Pengguna dengan role operator ke atas dapat mengolah data sendiri di Workbench tanpa mencampurnya ke katalog live.
- Setiap hasil membawa `execution_meta`. Field yang tidak dapat dihitung tidak diisi dan alasannya dicatat di `execution_meta.unavailable` (PRD D10). Tidak ada nilai simulasi.
- Autentikasi berjalan dalam mode `local` atau `oidc` (Keycloak).

Komponen utama: dashboard web (Vue 3), API REST (FastAPI), layanan WebSocket, ingest SeedLink, worker AI per fase, runner Workbench, job kredit, serta Kafka, Redis, dan MongoDB. Seluruh layanan dijalankan dengan Docker Compose.

## 2.2 Ruang Lingkup

| Fitur | Release 1 |
|---|---|
| Login lokal (username/password) | ✓ Sesi 24 jam |
| Login SSO Keycloak (OIDC) | ✓ Siap integrasi; diuji dengan Keycloak uji di compose |
| Multi-organisasi dan empat role | ✓ |
| Undangan anggota | ✓ Email bila SMTP diatur; tanpa SMTP link disalin manual |
| Self-signup organisasi | ✓ Opsional (`ALLOW_SELF_SIGNUP`) |
| Plan dan kredit berbobot | ✓ |
| Invoice dan top-up | ✓ Pelunasan ditandai manual oleh superadmin |
| Payment gateway online | – Di luar lingkup (PRD §9); webhook membalas 501 |
| AI Pipeline Default/Custom | ✓ |
| Pemantauan live | ✓ Peta, gempa, trace, Origin Locator |
| Manajemen stasiun | ✓ Katalog, form manual, impor CSV/StationXML |
| Workbench | ✓ Unggah, FDSN, snapshot, mode bandingkan |
| Fallback kredit habis | ✓ Tier low, maks. 5 stasiun, `degraded` |
| Model AI khusus per tier | – Sebagian; tier tanpa model tervalidasi berstatus Preview (F6) |
| Nilai simulasi / skenario | – Dihapus (PRD D10) |
| Aplikasi mobile native | – Di luar lingkup |
| Multi-bahasa UI | – Hanya Bahasa Indonesia |
| Notifikasi WhatsApp/SMS | – Di luar lingkup |

## 2.3 Deskripsi Integrasi antar Aplikasi

| No | Sistem | Deskripsi Sistem |
|---|---|---|
| 1 | Server SeedLink eksternal (GEOFON, EarthScope/IRIS, AusPass, dll.) | Sumber waveform live. Layanan `seedlink` menarik stream untuk gabungan stasiun aktif semua organisasi. |
| 2 | Layanan FDSN (GEOFON, EarthScope, USGS) | Sumber data Workbench rentang waktu, uji koneksi stasiun, dan impor dari URL FDSN. |
| 3 | Keycloak (divisi lain) | Sumber identitas, role, dan keanggotaan organisasi saat `AUTH_PROVIDER=oidc`. API memakai service account `seisra-admin` untuk mengelola akun. |
| 4 | Server SMTP | Opsional. Mengirim email undangan dan verifikasi. |
| 5 | Apache Kafka 3.7 (internal) | Bus pesan antar-fase: topic waveform, pick, arrival, cluster, event. Nama topic dari `.env`. |
| 6 | Redis 7.2 (internal) | `redis`: riwayat waveform live. `redis-ai`: buffer pipeline AI tanpa eviksi. |
| 7 | MongoDB 4.4 (internal) | Penyimpanan organisasi, user, plan, ledger kredit, profil pipeline, run, dan hasil AI. |
| 8 | `fdsn-api` dan `public-api` (internal, port publik) | Query arsip gaya FDSN dan API masuk untuk sistem eksternal. |

# 3. Kebutuhan Fungsional

## 3.1 Fitur Sistem Aplikasi

| No | Nama Fitur | Keterangan |
|---|---|---|
| 1 | Autentikasi | Login lokal atau SSO Keycloak, ganti password, wajib ganti password sementara. |
| 2 | Organisasi dan Anggota | Undangan, role, nonaktifkan, reset password, pengaturan organisasi, onboarding. |
| 3 | Plan dan Kredit | Saldo, perkiraan habis, kartu plan, riwayat pemakaian, notifikasi 80%/100%. |
| 4 | Invoice | Quote, invoice `pending`, tandai lunas/void oleh superadmin. |
| 5 | AI Pipeline | Mode Default/Custom, preset, toggle fase, tier, compile dan estimasi sebelum terapkan. |
| 6 | Pemantauan Live | Beranda, Gempa, Stasiun, Trace, Origin Locator; data real-time via WebSocket. |
| 7 | Manajemen Stasiun | Katalog bersama, form manual + uji koneksi, impor dengan pratinjau, status koneksi. |
| 8 | Workbench | Unggah/FDSN/snapshot, estimasi, run, bandingkan, hasil per fase, waveform. |
| 9 | Transparansi Hasil | Badge tier, Preview, fase mati, field tak terhitung, Fallback Low. |
| 10 | Fallback Kredit | Live turun ke tier low saat kredit habis; pulih saat periode baru atau top-up. |
| 11 | Katalog Platform | Superadmin: organisasi, plan, bobot dan status tier, model card, alert audit. |

## 3.2 Kebutuhan Fungsional Rinci

Semua endpoint berprefix `/api/v1`. Role "semua" berarti setiap pengguna yang sudah login. Role "operator+" berarti superadmin, org_admin, dan operator.

**Akun dan organisasi**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-A1 | Login username/password; sesi 24 jam. | publik | Login | `POST /user/login` |
| FR-A2 | org_admin mengundang anggota (link 72 jam) dan menentukan role. | org_admin | `/config/user`, `/accept-invite` | `POST /org/invites`, `GET /org/invites`, `DELETE /org/invites/{id}`, `POST /auth/accept-invite` |
| FR-A3 | Self-signup opsional: org baru + plan Gratis, dengan verifikasi email. | publik | `/signup`, `/verify-email` | `POST /auth/signup`, `POST /auth/verify-email` |
| FR-A4 | Reset password oleh admin menghasilkan password sementara yang wajib diganti. | org_admin; semua (ganti) | `/config/user`, `/config/account` | `POST /org/members/{id}/reset-password`, `PUT /user/updatepassword` |
| FR-A5 | Pengguna hanya melihat data organisasinya; superadmin melihat semua. | semua | Semua halaman data | Semua endpoint hasil, `GET /user/me` |
| FR-A6 | Onboarding org baru: banner plan Gratis, pilih maks. 5 stasiun, dashboard. | org_admin | Beranda (modal onboarding) | `GET /station/catalog`, `PUT /station/org/{station_id}` |

**Plan dan pipeline**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-P1 | Saldo, perkiraan habis, kartu plan, riwayat pemakaian. | semua | `/config/plan` | `GET /billing/summary`, `GET /billing/usage`, `GET /billing/plans` |
| FR-P2 | Mode Default/Custom, preset, toggle fase, tier dengan bobot dan metrik model card. | semua (lihat) | `/config/pipeline` | `GET /pipeline/catalog`, `GET /pipeline/profile` |
| FR-P3 | Perubahan divalidasi dan diestimasi sebelum diterapkan; yang tidak valid ditolak. | org_admin | `/config/pipeline` | `POST /pipeline/compile`, `POST /pipeline/estimate`, `POST /pipeline/apply`, `POST /pipeline/revert-default` |
| FR-P4 | Tier di atas `max_tier` terkunci dengan ajakan upgrade. | semua | `/config/pipeline` | `POST /pipeline/compile` (`TIER_ABOVE_PLAN`) |
| FR-P5 | Minta ganti plan atau top-up; sistem membuat invoice; superadmin menandai lunas. | org_admin; superadmin | `/config/plan`, `/config/billing` | `POST /billing/quote`, `POST /billing/checkout`, `GET /billing/invoices`, `POST /billing/invoices/{id}/mark` |
| FR-P6 | Pill sisa kredit di navbar; banner saat fallback aktif. | semua | Navbar, semua halaman | `GET /user/me`, `GET /billing/notifications` |

**Stasiun**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-S1 | Aktifkan stasiun dari katalog bersama (peta, tabel, filter), dibatasi kuota. | org_admin | `/config/station` (Katalog) | `GET /station/catalog`, `PUT /station/org/{station_id}` |
| FR-S2 | Tambah stasiun manual dengan uji koneksi SeedLink/FDSN. | org_admin | `/config/station` (form) | `POST /station`, `PUT /station/{id}`, `DELETE /station/{id}`, `POST /station/test-connection` |
| FR-S3 | Impor CSV/StationXML dengan pratinjau (valid, duplikat, error). | org_admin | `/config/station` (Import) | `POST /station/import/preview`, `POST /station/import/commit` |
| FR-S4 | Status stasiun Online / Terlambat / Mati terlihat. | semua | `/config/station`, `/station-view` | `GET /station/org` |

**Workbench**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-W1 | Sumber data: unggah miniSEED/SAC/zip, rentang FDSN, atau snapshot live. | operator+ | `/workbench` | `POST /runs/upload`, `POST /runs` |
| FR-W2 | Konfigurasi per run dan mode bandingkan (2 konfigurasi, input sama). | operator+ | `/workbench` | `POST /runs` (`specs[2]`) |
| FR-W3 | Estimasi kredit sebelum run; run ditolak bila saldo kurang. | operator+ | `/workbench` | `POST /runs/estimate`, `POST /runs` (402 `CREDITS_EXHAUSTED`) |
| FR-W4 | Hasil per fase dan selisih metrik antar-run berdampingan. | operator+ | `/workbench/runs/:id` | `GET /runs/{id}`, `GET /runs/{id}/results`, `GET /runs/{id}/waveform` |
| FR-W5 | Hasil Workbench tidak tercampur ke katalog live. | operator+ | Halaman live dan run | Endpoint hasil (filter `source`), `GET /runs/{id}/results` |
| FR-W6 | Validasi input: kanal BH*/HH*/SH*, 30 detik–24 jam, maks. 200 MB; CSV pick/cluster. | operator+ | `/workbench` | `POST /runs/upload` |

**Hasil dan transparansi**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-R1 | Setiap hasil menampilkan tier yang dipakai dan status Preview. | semua | Beranda, `/eq-view`, Origin Locator, run | `GET /event/getall`, `GET /event/getdetail`, `GET /pick/getall` |
| FR-R2 | Panel fase yang dimatikan menampilkan penjelasan, bukan data kosong. | semua | Origin Locator (Picking), run | `GET /user/me` (pipeline), `GET /runs/{id}/results` |
| FR-R3 | Field ketidakpastian hanya muncul bila benar-benar dihitung. | semua | `/eq-view` (detail), run | `GET /event/getdetail`, `GET /runs/{id}/results` |

**Pemantauan live dan fallback (turunan PRD §6.4 BR6, DESIGN §4.7)**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-L1 | Data live (pick, arrival, event, waveform) tampil real-time, hanya milik org pengguna. | semua | Beranda, `/eq-view`, `/trace-view` | WS `/wsevent`, `/wspicking`, `/wsarrivalpick`; Socket.IO `/socket.io/` |
| FR-L2 | Kredit habis: live tetap jalan di tier low (maks. 5 stasiun) bertanda `degraded`; pulih setelah top-up atau periode baru. | semua (lihat) | Banner global, Trace | `GET /billing/summary`, `GET /user/me` |

**Autentikasi Keycloak (turunan PRD D11)**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-K1 | Frontend memilih alur login sesuai mode; mode `oidc` memakai SSO Keycloak (PKCE S256). | publik | Login ("Masuk dengan SSO") | `GET /auth/config` |
| FR-K2 | Token Keycloak diverifikasi; role dan org dari klaim; user dicerminkan saat request pertama. Tanpa role 403 `NO_ROLE`, tanpa org 403 `NO_ORG`. | semua | Semua | `GET /user/me`, `GET /auth/check` |
| FR-K3 | Kelola anggota (undang, ubah role, nonaktifkan, reset password) diteruskan ke Keycloak. | org_admin | `/config/user` | `POST /org/invites`, `PUT /org/members/{id}`, `DELETE /org/members/{id}`, `POST /org/members/{id}/reset-password` |
| FR-K4 | Mode `oidc`: endpoint akun lokal dinonaktifkan (404 `AUTH_PROVIDER_OIDC`). | publik | – | `POST /user/login`, `POST /auth/signup`, `POST /auth/accept-invite` |

**Katalog platform (turunan DESIGN §4.3)**

| ID | Kebutuhan | Role | Layar | Endpoint API |
|---|---|---|---|---|
| FR-ADM1 | Kelola organisasi: tambah, bekukan/aktifkan, plan kontrak. | superadmin | `/admin/catalog` (Organisasi) | `GET /admin/orgs`, `POST /admin/orgs`, `PUT /admin/orgs/{id}` |
| FR-ADM2 | Atur plan, bobot dan status tier, model card. Naik ke Tersedia butuh model card. | superadmin | `/admin/catalog` (Plan, Bobot tier, Model card) | `PUT /admin/plans/{plan_id}`, `PUT /admin/catalog/{stage}/{tier}`, `GET/POST /admin/models` |
| FR-ADM3 | Tinjau dan selesaikan alert audit kepatuhan dan ledger. | superadmin | `/admin/catalog` (Alert) | `GET /admin/alerts`, `PUT /admin/alerts/{id}` |

## 3.3 User Access Matrix (UAM)

Keterangan: C = buat, R = lihat, U = ubah, D = hapus, – = tidak ada akses. Sumber: DESIGN §2.2, `meta.roles` di `web/src/routes/index.ts`, dan `require_role` di API. Role viewer ditolak untuk semua request non-GET kecuali ganti password, compile, dan estimate.

| No | Fitur/Menu | superadmin | org_admin | operator | viewer |
|---|---|---|---|---|---|
| 1 | Beranda | R | R | R | R |
| 2 | Gempa (katalog event) | RU | RU | RU | R |
| 3 | Stasiun (peta status) | R | R | R | R |
| 4 | Trace | R | R | R | R |
| 5 | Origin Locator (koreksi pick, commit) | RU | RU | RU | R |
| 6 | Workbench (run, bandingkan) | CRUD | CRUD | CRUD (D run sendiri) | – |
| 7 | Plan & Kredit | CR | CR (invoice) | R | R |
| 8 | AI Pipeline | RU | RU | R | R |
| 9 | Stasiun (konfigurasi) | CRUD | CRUD | R | R |
| 10 | Anggota | CRUD | CRUD | – | – |
| 11 | Organisasi | RU | RU | – | – |
| 12 | Invoice | RU (tandai lunas) | R | – | – |
| 13 | Akun (profil, ganti password) | RU | RU | RU | RU |
| 14 | Katalog platform | CRUD | – | – | – |
| 15 | Notifikasi kredit | RU | RU | RU | R |

## 3.4 Use Case

![Gambar 1. Diagram Use Case Seisra](img/diagram-usecase.png)

Role yang lebih tinggi mewarisi use case role di bawahnya (viewer → operator → org_admin → superadmin).

| Actor | Fitur/ Modul |
|---|---|
| viewer | Login, Beranda, Gempa, Stasiun, Trace, Origin Locator (lihat), Plan & Kredit (lihat), AI Pipeline (lihat), Akun |
| operator | Semua fitur viewer + koreksi pick dan commit event, Workbench (run, bandingkan, hapus run sendiri) |
| org_admin | Semua fitur operator + ubah AI Pipeline live, ganti plan/top-up, kelola stasiun, anggota, organisasi, lihat invoice |
| superadmin | Semua fitur org_admin untuk semua organisasi + Katalog platform, tandai invoice lunas |
| Keycloak (sistem) | Login SSO, sumber role dan org, pengelolaan akun saat mode `oidc` |
| Server SeedLink (sistem) | Sumber waveform live, target uji koneksi stasiun |
| Layanan FDSN (sistem) | Sumber data Workbench rentang waktu, uji koneksi, impor stasiun |

## 3.5 Entity Relationship Diagram

![Gambar 2. Entity Relationship Diagram Seisra](img/diagram-erd.png)

Basis data: MongoDB 4.4, database `sispro-tews`. Uang disimpan sebagai integer Rupiah, kredit sebagai integer mili-kredit, waktu dalam UTC.

| No | Koleksi | Keterangan |
|---|---|---|
| 1 | `organizations` | Organisasi: slug, status `active`/`frozen`, `credits_exhausted`, pengaturan. |
| 2 | `user` | Pengguna: `org_id`, role, aktif, `must_change_password`, cermin Keycloak (`idp_sub`). |
| 3 | `invites` | Undangan anggota; token disimpan sebagai hash, berlaku 72 jam. |
| 4 | `station` | Katalog stasiun; `owner_org_id` kosong = katalog bersama. |
| 5 | `org_stations` | Stasiun yang diaktifkan per organisasi. |
| 6 | `plans` | Katalog plan: harga, kredit, kuota stasiun, `max_tier`. |
| 7 | `subscriptions` | Plan aktif organisasi, periode, plan tertunda. |
| 8 | `credit_ledger` | Ledger kredit append-only (grant, usage, topup, reservation, release, adjustment). |
| 9 | `quotes`, `invoices` | Penawaran (15 menit) dan invoice `pending`/`paid`/`void`. |
| 10 | `pipeline_profiles` | Profil pipeline per organisasi, berversi, dengan draft custom. |
| 11 | `pipeline_lanes` | Lane live hasil gabungan profil; dibaca worker AI (cache 10 detik). |
| 12 | `pricing_catalog` | Bobot dan status per fase × tier. |
| 13 | `model_registry` | Model card per fase × tier beserta metrik benchmark. |
| 14 | `uploads`, `analysis_runs` | File unggahan dan run Workbench (status, kredit dicadangkan/ditagih). |
| 15 | `pick`, `arrival`, `cluster`, `event`, `magnitude` | Hasil AI; membawa `org_ids`, `source`, `run_id`, `lane_id`, `execution_meta`. |
| 16 | `station_imports` | Pratinjau impor stasiun (berlaku 1 jam). |
| 17 | `subscription_events`, `notifications`, `alerts` | Riwayat plan, notifikasi kredit 80%/100%, temuan audit. |

## 3.6 Flow Process

![Gambar 3. Diagram Alur Proses Seisra](img/diagram-flow.png)

**Alur live**

1. `seedlink` menarik waveform dari server SeedLink untuk gabungan stasiun aktif semua organisasi, lalu mengirimnya ke topic `waveform_topic` (key `NET.STA`, 4 partisi) dan ke Redis untuk trace live.
2. `archiver` menulis waveform ke arsip miniSEED (`/archive`).
3. `p-pick-consumer` meneruskan potongan waveform ke `P-Pick` melalui `p-pick-lb`. P-Pick memproses setiap potongan sekali per lane yang memantau stasiun itu, sesuai tier lane.
4. P-Pick menulis pick ke MongoDB dan topic `pick_topic`, serta buffer 20 Hz di `redis-ai`. Bila Phase Arrival aktif, pick juga diteruskan ke Phase Arrival.
5. Phase Arrival menghitung waktu tiba P (dan S sesuai tier) dan menyimpan hasil untuk LocMag (`arrival_pick`).
6. Association mengelompokkan pick lintas stasiun menjadi cluster (`cluster_topic`).
7. LocMag menghitung episenter, kedalaman, dan magnitudo, lalu menulis event dan magnitudo ke MongoDB serta `event_topic`.
8. Setiap hasil membawa `pipeline_ctx` dan `execution_meta`. Fase yang mati dicatat di `stages_skipped`; field yang tidak terhitung dicatat di `unavailable`.
9. API REST melayani data dengan filter organisasi dan `source = live`. `ws-general` dan `ws-waveform` meneruskan data real-time hanya kepada pengguna organisasi terkait.

**Alur konfigurasi pipeline**

1. org_admin mengubah pipeline di `/config/pipeline`. API menjalankan compile dan estimasi, lalu menyimpan profil versi baru.
2. API menghitung ulang `pipeline_lanes`. Worker membaca lane dengan cache 10 detik, sehingga perubahan berlaku tanpa restart.

**Alur Workbench**

1. Operator mengunggah file atau memilih rentang FDSN/snapshot, lalu meminta estimasi.
2. `POST /runs` membuat `analysis_runs` berstatus `queued` dan mencadangkan kredit.
3. `runner` membaca sumber, menyimpan input 20 Hz, lalu mem-publish potongan ke `waveform_topic` dengan `source = sandbox` dan `lane_id = run_id`.
4. Hasil melewati fase yang sama dengan live, tetapi hanya dapat dibaca lewat `GET /runs/{id}/results`.
5. Runner menunggu hasil stabil, mencatat alasan fase kosong, dan menandai `done`. Run gagal → kredit dikembalikan job `settle_runs`.

**Alur kredit dan fallback**

1. Job `usage_meter` mencatat pemakaian per jam: stasiun yang mengirim data × `billing_weight`.
2. Job `credit_guard` mengirim notifikasi 80% dan 100%. Saat saldo habis, stasiun organisasi dipindah ke lane `fallback-low` (tier low, maks. 5 stasiun, tanpa biaya, `degraded`).
3. Profil semula pulih saat grant periode baru atau saat invoice top-up/plan ditandai lunas.

## 3.7 Spesifikasi Tier per Fase

Parameter tier hanya berasal dari `shared/tier-profiles.json`. Status di bawah adalah status awal (`default_status`) dan dapat diubah superadmin. Tier Preview berjalan nyata dengan algoritma bawaan, tetapi model khususnya belum lulus benchmark; kredit dihitung dengan bobot tier Tersedia di bawahnya. Saat ini registry `models` masih kosong, sehingga semua tier memakai algoritma bawaan.

**Bobot kredit per fase per jam-stasiun**

| Tier | low | medium | high | extra_high |
|---|---|---|---|---|
| Bobot | 1 | 2 | 4 | 7 |

**P-Pick**

| Tier | Algoritma | Field tambahan | Status awal |
|---|---|---|---|
| low | AIC, ambang 800, kanal Z | – | Tersedia |
| medium | AIC, ambang 500, 3 kanal | `snr_db` | Tersedia |
| high | AIC (ambang 300) + CNN, prob ≥ 0,5 | + `confidence`, `pick_quality` | Preview |
| extra_high | Seperti high, prob ≥ 0,7, wajib 3 komponen | + `uncertainty_sec` | Preview |

**Phase Arrival**

| Tier | Algoritma | Field tambahan | Status awal |
|---|---|---|---|
| low | Konfirmasi P dari pick; tanpa S | `p_source` | Tersedia |
| medium | `ar_pick` P+S, jendela −5…+25 s | + S bila terdeteksi | Tersedia |
| high | `ar_pick` lebih rapat + uji 0,5 ≤ S−P ≤ 60 s | + `sp_interval` | Tersedia |
| extra_high | high pada 3 pita frekuensi, median | + `dt_p`, `dt_s` | Preview |

**Association**

| Tier | Algoritma | Field tambahan | Status awal |
|---|---|---|---|
| low | Per pick (cluster 1 stasiun) | `n_stations` | Tersedia |
| medium | Jendela 30 s, ≤ 500 km, min. 3 stasiun | `n_stations`, `station_ids` | Tersedia |
| high | DBSCAN waktu asal (eps 2 s), ≤ 500 km | + `azimuth_gap`, `rms_residual` | Tersedia |
| extra_high | DBSCAN eps 1,5 s, ≤ 600 km | + `association_score` | Preview |

**LocMag**

| Tier | Algoritma | Field tambahan | Status awal |
|---|---|---|---|
| low | CNN satu stasiun, kedalaman tetap 10 km | `depth_fixed` | Tersedia |
| medium | CNN + scaler, stasiun pertama | `station_magnitude` | Tersedia |
| high | CNN per stasiun, rata-rata berbobot | + `erh_km`, `erz_km`, `mag_uncertainty` | Tersedia |
| extra_high | Bootstrap 20× | + `error_ellipse`, `confidence_level`, `station_residuals` | Preview |

**Preset dan fallback**

| Konfigurasi | Tier semua fase | Bobot / jam-stasiun |
|---|---|---|
| Hemat | low | 4 |
| Standard (default) | medium | 8 |
| Presisi | high | 16 |
| Custom | bebas / mati | Jumlah bobot fase aktif |
| Fallback kredit habis | low, maks. 5 stasiun | 0 (tidak ditagih) |

**Status verifikasi.** Uji end-to-end di server dengan sampel Palu 2018 (`samples/palu-2018-mseed.zip`) menghasilkan pick di semua tier, dan Hemat menghasilkan event. Association medium dan high belum membentuk cluster pada sampel ini, sehingga Standard dan Presisi belum sampai event. Tugas F7.A6 masih terbuka dan temuan ini dicatat di dokumen uji fungsional.

## 3.8 Matriks Keterlacakan

Kasus uji memakai skema `FT-<grup>-<nn>`. Rujukan user manual memakai skema "UM n.n".

| ID Kebutuhan | Layar | Endpoint | Kasus Uji | Bagian User Manual |
|---|---|---|---|---|
| FR-A1 | Login | `POST /user/login` | FT-AUTH-01 | UM 2 |
| FR-A2 | `/config/user`, `/accept-invite` | `POST /org/invites`, `POST /auth/accept-invite` | FT-ORG-01, FT-ORG-02 | UM 5.4 |
| FR-A3 | `/signup`, `/verify-email` | `POST /auth/signup` | FT-AUTH-02 | UM 2 |
| FR-A4 | `/config/user`, `/config/account` | `POST /org/members/{id}/reset-password`, `PUT /user/updatepassword` | FT-ORG-03, FT-AUTH-03 | UM 5.4, UM 5.7 |
| FR-A5 | Semua halaman data | Endpoint hasil | FT-SEC-01 | UM 3 |
| FR-A6 | Beranda (onboarding) | `PUT /station/org/{station_id}` | FT-ORG-04 | UM 3 |
| FR-P1 | `/config/plan` | `GET /billing/summary` | FT-PLAN-01 | UM 5.1 |
| FR-P2 | `/config/pipeline` | `GET /pipeline/catalog` | FT-PIPE-01 | UM 5.2 |
| FR-P3 | `/config/pipeline` | `POST /pipeline/compile`, `POST /pipeline/apply` | FT-PIPE-02, FT-PIPE-03 | UM 5.2 |
| FR-P4 | `/config/pipeline` | `POST /pipeline/compile` | FT-PIPE-04 | UM 5.2 |
| FR-P5 | `/config/plan`, `/config/billing` | `POST /billing/checkout`, `POST /billing/invoices/{id}/mark` | FT-PLAN-02, FT-PLAN-03 | UM 5.1, UM 5.6 |
| FR-P6 | Navbar, banner | `GET /user/me` | FT-PLAN-04 | UM 2, UM 5.1 |
| FR-S1 | `/config/station` | `PUT /station/org/{station_id}` | FT-STA-01, FT-STA-02 | UM 5.3 |
| FR-S2 | `/config/station` | `POST /station/test-connection`, `POST /station` | FT-STA-03 | UM 5.3 |
| FR-S3 | `/config/station` | `POST /station/import/preview` | FT-STA-04 | UM 5.3 |
| FR-S4 | `/config/station`, `/station-view` | `GET /station/org` | FT-STA-05 | UM 3, UM 5.3 |
| FR-W1 | `/workbench` | `POST /runs/upload`, `POST /runs` | FT-WB-01, FT-WB-02, FT-WB-03 | UM 4 |
| FR-W2 | `/workbench` | `POST /runs` | FT-WB-04 | UM 4 |
| FR-W3 | `/workbench` | `POST /runs/estimate` | FT-WB-05 | UM 4 |
| FR-W4 | `/workbench/runs/:id` | `GET /runs/{id}/results` | FT-WB-06 | UM 4 |
| FR-W5 | `/eq-view`, run | Endpoint hasil | FT-WB-07 | UM 4 |
| FR-W6 | `/workbench` | `POST /runs/upload` | FT-WB-08 | UM 4 |
| FR-R1 | `/eq-view`, Origin Locator | `GET /event/getall` | FT-RES-01 | UM 3 |
| FR-R2 | Origin Locator, run | `GET /runs/{id}/results` | FT-RES-02 | UM 3, UM 4 |
| FR-R3 | `/eq-view`, run | `GET /event/getdetail` | FT-RES-03 | UM 3, UM 4 |
| FR-L1 | Beranda, `/eq-view`, `/trace-view` | WS `/wsevent`, Socket.IO | FT-LIVE-01 | UM 3 |
| FR-L2 | Banner, Trace | `GET /billing/summary` | FT-LIVE-02 | UM 3, UM 5.1 |
| FR-K1 | Login SSO | `GET /auth/config` | FT-AUTH-04 | UM 2 |
| FR-K2 | Semua | `GET /user/me` | FT-AUTH-05 | UM 2 |
| FR-K3 | `/config/user` | `POST /org/invites`, `PUT /org/members/{id}` | FT-ORG-05 | UM 5.4 |
| FR-K4 | – | `POST /user/login` (oidc) | FT-AUTH-06 | UM 2 |
| FR-ADM1 | `/admin/catalog` | `PUT /admin/orgs/{id}` | FT-ORG-06 | UM 6 |
| FR-ADM2 | `/admin/catalog` | `PUT /admin/catalog/{stage}/{tier}` | FT-PLAN-05 | UM 6 |
| FR-ADM3 | `/admin/catalog` | `GET /admin/alerts` | FT-PIPE-05 | UM 6 |
| NFR1 | Semua | Semua endpoint, WebSocket | FT-SEC-03, FT-SEC-05, FT-SEC-06, FT-SEC-07 | UM 2 |
| NFR2 | Semua | Endpoint hasil, WebSocket | FT-SEC-01, FT-SEC-02 | UM 3 |
| FR-W6 / NFR1 | `/workbench` | `POST /runs/upload` (zip) | FT-SEC-04 | UM 4 |

**Daftar kasus uji**

| Grup | ID | Ringkasan |
|---|---|---|
| AUTH | FT-AUTH-01 | Login lokal berhasil dan gagal |
| AUTH | FT-AUTH-02 | Self-signup dan verifikasi email |
| AUTH | FT-AUTH-03 | Wajib ganti password sementara |
| AUTH | FT-AUTH-04 | Login SSO Keycloak |
| AUTH | FT-AUTH-05 | Token tanpa role/org ditolak |
| AUTH | FT-AUTH-06 | Endpoint akun lokal 404 di mode oidc |
| ORG | FT-ORG-01 | Buat undangan anggota |
| ORG | FT-ORG-02 | Terima undangan |
| ORG | FT-ORG-03 | Reset password anggota |
| ORG | FT-ORG-04 | Onboarding organisasi baru |
| ORG | FT-ORG-05 | Kelola anggota via Keycloak |
| ORG | FT-ORG-06 | Superadmin kelola organisasi |
| PLAN | FT-PLAN-01 | Tampilan saldo dan pemakaian |
| PLAN | FT-PLAN-02 | Quote dan invoice ganti plan/top-up |
| PLAN | FT-PLAN-03 | Tandai invoice lunas |
| PLAN | FT-PLAN-04 | Pill kredit dan banner fallback |
| PLAN | FT-PLAN-05 | Superadmin atur plan, bobot tier, model card |
| PIPE | FT-PIPE-01 | Tampilan katalog tier dan profil |
| PIPE | FT-PIPE-02 | Compile menolak pipeline tidak valid |
| PIPE | FT-PIPE-03 | Terapkan Custom dan kembali ke Default |
| PIPE | FT-PIPE-04 | Tier di atas `max_tier` terkunci |
| PIPE | FT-PIPE-05 | Alert audit kepatuhan |
| STA | FT-STA-01 | Aktifkan stasiun dari katalog |
| STA | FT-STA-02 | Kuota stasiun ditegakkan |
| STA | FT-STA-03 | Tambah manual + uji koneksi |
| STA | FT-STA-04 | Impor CSV/StationXML |
| STA | FT-STA-05 | Status koneksi stasiun |
| WB | FT-WB-01 | Run dari unggahan |
| WB | FT-WB-02 | Run dari rentang FDSN |
| WB | FT-WB-03 | Run dari snapshot live |
| WB | FT-WB-04 | Mode bandingkan |
| WB | FT-WB-05 | Estimasi dan saldo kurang |
| WB | FT-WB-06 | Hasil per fase dan waveform |
| WB | FT-WB-07 | Hasil run tidak muncul di live |
| WB | FT-WB-08 | Validasi file tidak sah |
| RES | FT-RES-01 | Badge tier dan Preview |
| RES | FT-RES-02 | Panel fase mati |
| RES | FT-RES-03 | Field ketidakpastian sesuai tier |
| LIVE | FT-LIVE-01 | Data live real-time |
| LIVE | FT-LIVE-02 | Fallback kredit habis dan pemulihan |
| SEC | FT-SEC-01 | Isolasi data REST antar-org |
| SEC | FT-SEC-02 | Isolasi WebSocket dan Socket.IO |
| SEC | FT-SEC-03 | RBAC dan route guard |
| SEC | FT-SEC-04 | Zip path traversal dan symlink ditolak |
| SEC | FT-SEC-05 | Rate limit login |
| SEC | FT-SEC-06 | Header keamanan |
| SEC | FT-SEC-07 | Record-stream wajib token |

# 4. Kebutuhan Konfigurasi Sistem

## 4.1 Aplikasi

![Gambar 4. Antarmuka Seisra (Beranda)](img/home-light.png)

**Menu utama (navbar)**

| No | Menu | Standar Konfigurasi |
|---|---|---|
| 1 | Beranda (`/`) | Semua role. Kartu Plan & Kredit, gempa terbaru dengan badge tier. |
| 2 | Gempa (`/eq-view`) | Semua role. Katalog event live organisasi. |
| 3 | Stasiun (`/station-view`) | Semua role. Peta dan status stasiun organisasi. |
| 4 | Trace (`/trace-view`) | Semua role. Waveform live stasiun aktif organisasi. |
| 5 | Locator (`/origin-locator-view/events`) | Semua role; koreksi dan commit untuk operator ke atas. |
| 6 | Workbench (`/workbench`) | Hanya superadmin, org_admin, operator; tersembunyi untuk viewer. |
| 7 | Pengaturan (`/config/plan`) | Semua role; sub-menu di bawah. |

**Sub-menu Pengaturan**

| No | Menu | Standar Konfigurasi |
|---|---|---|
| 1 | Plan & Kredit | Org baru: plan Gratis (30.000 kredit/bulan, 5 stasiun, `max_tier` medium). |
| 2 | AI Pipeline | Org baru: mode Default, preset Standard (4 fase medium, 8 kredit/jam-stasiun). |
| 3 | Stasiun | Maks. stasiun aktif = kuota plan. |
| 4 | Anggota | Hanya org_admin dan superadmin. Undangan berlaku 72 jam. |
| 5 | Organisasi | Hanya org_admin dan superadmin. Batas kredit per run, stasiun prioritas fallback (maks. 5). |
| 6 | Invoice | Hanya org_admin dan superadmin. `PAYMENT_PROVIDER=manual`. |
| 7 | Akun | Semua role. Profil dan ganti password (mode `local`). |
| 8 | Katalog platform | Hanya superadmin. Organisasi, plan, bobot tier, model card, alert. |

**Konfigurasi bawaan lain**

| No | Hal | Standar Konfigurasi |
|---|---|---|
| 1 | Akun superadmin awal | Dibuat saat start pertama dari `INITIAL_ADMIN_*`; password diganti setelah login pertama. |
| 2 | Organisasi migrasi "Seisra Default" | Plan Institusi agar operasi live lama tidak masuk fallback. |
| 3 | Mode autentikasi | `AUTH_PROVIDER=local` (default) atau `oidc`. |
| 4 | Self-signup | `ALLOW_SELF_SIGNUP` (aktif untuk demo; matikan bila dibuka ke publik). |
| 5 | Tema dan bahasa | Tema terang/gelap; seluruh teks UI Bahasa Indonesia; responsif hingga lebar ponsel. |
| 6 | Data contoh | Paket `samples/` (Palu 2018, gempa regional, file uji validasi) untuk uji dan pelatihan. |

## 4.2 Infrastruktur

Seluruh sistem berjalan dari satu `compose.yaml` dan satu file `.env` (salinan `.env.example`). Hanya nama variabel yang dicantumkan; nilai rahasia tidak pernah ditulis di dokumen atau di-commit.

**Layanan aplikasi**

| No | Infrastruktur | Penjelasan |
|---|---|---|
| 1 | `web` | nginx: build dashboard + proxy `/api`, `/record-api`, `/socket.io`, `/ws*`. Port publik `WEB_PORT` (default compose 8080). |
| 2 | `api` | REST API FastAPI, port internal 8003. Mount `./shared` (ro) dan volume arsip. |
| 3 | `jobs` | Image `api`; job `usage_meter`, `credit_guard`, `period_rollover`, `compliance_audit`, `ledger_reconcile`, `settle_runs`. |
| 4 | `ws-general` | WebSocket event, pick, arrival, cluster; port internal 8005. |
| 5 | `ws-waveform` | Socket.IO waveform live; port internal 8004. |
| 6 | `record-stream` | Potongan waveform dari arsip; port internal 8001, dilindungi `auth_request`. |
| 7 | `seedlink` | Ingest SeedLink; replika `seedlink_replica_count` (default 2). |
| 8 | `archiver` | Penulis arsip miniSEED; replika `archive_replica_count` (default 3). |
| 9 | `fdsn`, `fdsn-api` | Pengisi celah arsip dan query FDSN; port publik `FDSN_API_PORT` (38002). |
| 10 | `public-api` | API untuk sistem eksternal; port publik `PUBLIC_API_PORT` (38007). |
| 11 | `flusher` | Memangkas riwayat waveform lama di Redis. |
| 12 | `runner` | Runner Workbench (profil `ai`). |

**Layanan AI (profil `ai` / `all`)**

| No | Infrastruktur | Penjelasan |
|---|---|---|
| 1 | `p-pick` | Replika `p_pick_replicas` (default 2), batas memori 2 GB. |
| 2 | `p-pick-lb` | nginx load balancer di depan `p-pick`. |
| 3 | `p-pick-consumer` | Replika `p_pick_consumer_replicas` (default 4, ≤ jumlah partisi). |
| 4 | `phase-arrival`, `association`, `locmag` | Worker per fase; mount `./shared`, `./ai/shared`, `./models` (ro). |

**Infrastruktur data**

| No | Infrastruktur | Penjelasan |
|---|---|---|
| 1 | `kafka` | Kafka 3.7.1 KRaft satu node, retensi log 24 jam, volume `kafka-data`. |
| 2 | `kafka-init` | Membuat topic waveform dengan `waveform_partitions` partisi (default 4). |
| 3 | `redis` | Redis 7.2, 512 MB, `allkeys-lru` (riwayat waveform). |
| 4 | `redis-ai` | Redis 7.2, 256 MB, `noeviction`, semua key ber-TTL (buffer AI). |
| 5 | `mongodb` | MongoDB 4.4, database `database_name`, volume `mongo-data`. |
| 6 | `keycloak` | Keycloak uji 26.6.4 (`start-dev`), profil `keycloak`, port `KEYCLOAK_PORT` (38008). Produksi memakai Keycloak divisi lain. |
| 7 | Volume `archive` | Arsip waveform, unggahan, dan folder run; dapat diganti host path `ARCHIVE_PATH`. |

**Profil compose dan variabel lingkungan**

| No | Infrastruktur | Penjelasan |
|---|---|---|
| 1 | Profil compose | Default = infra + backend + web; `ai` = + pipeline AI; `all` = semuanya; `keycloak` = Keycloak uji. |
| 2 | Port dan URL | `WEB_PORT`, `FDSN_API_PORT`, `PUBLIC_API_PORT`, `PUBLIC_BASE_URL`. |
| 3 | Koneksi data | `kafka_host`, `kafka_port`, `redis_host`, `redis_port`, `database_host`, `database_port`, `database_name`, `MONGO_*`. |
| 4 | Topic dan consumer group | `waveform_topic`, `pick_topic`, `arrival_waveform_topic`, `arrival_pick_topic`, `cluster_topic`, `event_topic`; `*_group` per worker. |
| 5 | Skala dan retensi | `*_replica_count`, `p_pick_replicas`, `waveform_partitions`, `p_pick_consumer_replicas`, `ARCHIVE_RETENTION_DAYS`, `LOG_RETENTION_DAYS`, `DB_PICKS_RETENTION_DAYS`. |
| 6 | Akun dan auth | `JWT_SECRET_KEY`, `INITIAL_ADMIN_*`, `SEED_DEMO_PASSWORD`, `ALLOW_SELF_SIGNUP`, `AUTH_PROVIDER`, `OIDC_*`, `KEYCLOAK_*`. |
| 7 | Email | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` (opsional). |
| 8 | Kredit dan lane | `PAYMENT_PROVIDER`, `MAX_CUSTOM_LANES`, `ALLOW_PRIVATE_STATION_HOSTS`. |
| 9 | Runner Workbench | `RUNNER_SPEEDUP`, `RUNNER_SETTLE_SEC`, `RUNNER_SETTLE_MAX_SEC`. |
| 10 | Data seismik | `seedlink_url`, `STATION_CSV`, `ARCHIVE_PATH`. |

Catatan: API menerima unggahan hingga 200 MB, tetapi nginx di container `web` saat ini membatasi body request 20 MB (`client_max_body_size`). Unggahan lebih dari 20 MB melalui port web akan ditolak nginx sampai batas itu disesuaikan.

## 4.3 Security

| No | Fitur | Aspek Pengamanan | Keterangan |
|---|---|---|---|
| 1 | Autentikasi lokal | JWT HS256, berlaku 24 jam | Kunci `JWT_SECRET_KEY` dari `.env`. Pesan gagal login sama untuk user tidak ada dan password salah. |
| 2 | Autentikasi OIDC | JWT RS256 dari JWKS Keycloak | `iss` dan `aud` wajib cocok, toleransi waktu 60 s, `alg` lain ditolak. Frontend: Authorization Code + PKCE S256, token di memori. |
| 3 | Otorisasi (RBAC) | `require_role` di API, `meta.roles` di router | Viewer ditolak untuk request non-GET kecuali ganti password, compile, estimate. Otorisasi membaca user dari DB, bukan dari payload token. |
| 4 | Isolasi organisasi | Filter `org_ids` dan `source` | Semua query hasil lewat modul auth; live tidak pernah mengembalikan `sandbox`. Org `frozen` mendapat 403 `ORG_FROZEN`. |
| 5 | WebSocket | Token wajib, filter org | `ws-general`: `?token=`, ditutup kode 4401 tanpa token sah. Socket.IO: `auth.token`, hanya kanal stasiun aktif org. |
| 6 | Arsip waveform | nginx `auth_request` | `/record-api/` diperiksa ke `GET /api/v1/auth/check` sebelum diteruskan. |
| 7 | Unggahan Workbench | Validasi format dan ukuran | Ekstensi `.mseed/.miniseed/.sac/.zip`, dibaca `obspy.read`, maks. 200 MB, total ekstraksi dibatasi. |
| 8 | Ekstraksi zip | Anti path traversal | Path absolut, `..`, dan symlink ditolak. |
| 9 | Uji koneksi dan impor stasiun | Pembatasan host | Host jaringan privat ditolak kecuali `ALLOW_PRIVATE_STATION_HOSTS=true`. |
| 10 | Rate limit login | nginx `limit_req` | `/api/v1/user/login` maks. 10 request/menit per IP (burst 5), lebih dari itu 429. |
| 11 | Header keamanan | CSP dan header HTTP | CSP `script-src 'self'`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `nosniff`, `server_tokens off`. |
| 12 | Password | Hash `pbkdf2_sha256` (passlib) | Reset admin membuat password sementara acak + `must_change_password`. Mode `oidc`: dikelola Keycloak. |
| 13 | Token undangan dan verifikasi | Disimpan sebagai hash | Undangan berlaku 72 jam, verifikasi email 48 jam. |
| 14 | Jejak audit | Data append-only dan berversi | `credit_ledger` append-only, `subscription_events`, versi `pipeline_profiles`, job `compliance_audit` → `alerts`. |
| 15 | Rahasia | Lewat `.env` | `.env` tidak di-commit; hanya `.env.example`. Kredensial Keycloak (`KEYCLOAK_ADMIN_CLIENT_SECRET`) dan SMTP hanya di `.env`. |
| 16 | Webhook pembayaran | Tertutup | `POST /billing/webhook/{provider}` butuh token dan membalas 501 `NOT_IMPLEMENTED`. |
