---
template: Template Dokumen Pengujian Fungsional.docx
file: Functional-Test-Seisra-v1.0.docx
judul: Functional Testing Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 05 Desember 2026
---
# 1. Pendahuluan

## 1.1 Tujuan

Dokumen ini mencatat pengujian fungsional Seisra terhadap kebutuhan pada FSD v1.0: skenario, langkah, hasil yang diharapkan, hasil aktual, dan status setiap kasus uji. Dokumen ini juga menjadi bukti kriteria penerimaan produk (PRD §10).

## 1.2 Ruang Lingkup

- Seluruh fitur pada FSD: autentikasi, organisasi dan anggota, plan dan kredit, AI Pipeline, stasiun, Workbench, hasil dan transparansi tier, data live, dan keamanan fungsional.
- User Access Matrix (UAM) dan aturan konfigurasi sistem (FSD §3.3 dan §4).
- Di luar cakupan: akurasi seismologis model AI per tier (benchmark model card, PLAN_MODEL), pembayaran online, dan performa (Dokumen Pengujian Performa).

## 1.3 Dokumen Acuan

| No | Dokumen | Versi / Tanggal |
|---|---|---|
| 1 | Business Requirement Document (BRD) Seisra | 1.0 / 05 Desember 2026 |
| 2 | Functional Specification Document (FSD) Seisra | 1.0 / 05 Desember 2026 |
| 3 | Product Requirement Document (PRD) | Disetujui 04 Desember 2026 |
| 4 | Security Requirement Checklist Seisra | 1.0 / 05 Desember 2026 |
| 5 | Paket data contoh `samples/` (manifest.json) | 05 Desember 2026 |

# 2. Strategi dan Lingkungan Pengujian

## 2.1 Pendekatan

Pengujian dilakukan dalam tiga lapis:

- **Uji otomatis unit dan integrasi (pytest):** API dengan MongoDB tiruan (mongomock), worker AI dengan Kafka/Redis/Mongo/TensorFlow tiruan, dan runner Workbench. Setiap endpoint dan perbaikan bug punya tes.
- **Uji end-to-end di server (`tests/server/e2e_check.py`):** stack lengkap di server `riset-01`, data contoh resmi `samples/palu-2018-mseed.zip`, lima konfigurasi pipeline, kredit/fallback, isolasi, dan RBAC.
- **Uji antarmuka:** setiap halaman diperiksa di mode pratinjau (`npm run serve:preview`, data contoh) pada tema terang, gelap, dan lebar ponsel; screenshot diambil otomatis (`scripts/capture_docs.py`) dan dilampirkan sebagai bukti.

Pemeriksaan HTTP melalui nginx (header keamanan, rate limit, batas unggah) dijalankan dengan `tests/server/http_checks.sh`.

## 2.2 Lingkungan Pengujian

| Komponen | Keterangan |
|---|---|
| Server | riset-01 (Ubuntu, Docker Compose, project `seisra`) |
| Layanan | api, web (nginx), ws-waveform, ws-general, kafka (4 partisi waveform), redis, redis-ai, mongodb 4.4, seedlink, archiver, p-pick (2) + p-pick-consumer (4), phase-arrival, association, locmag, runner, jobs |
| Lokal | Windows 11, Python 3.10 venv, Node 20, Chromium (Playwright) |
| Data | samples/palu-2018-mseed.zip (Mw 7,5 Palu 2018, GE.BKB, LUWI, SANI, TNTI, TOLI2), invalid.zip, traversal.zip, stations-import.csv, stations.xml |
| Stasiun live | 23 stasiun publik (II, IU, PS, MY, MS, AU, GE) |
| Peramban | Chromium 1440×900 dan 390×844 |

## 2.3 Akun dan Peran Uji

| Akun | Peran | Cakupan Org | Digunakan untuk |
|---|---|---|---|
| admin (INITIAL_ADMIN_USERNAME) | superadmin | Semua organisasi | Katalog platform, pelunasan invoice, e2e |
| e2eorgadmin… (dibuat e2e) | org_admin | e2e-A-… | Upload, run, pipeline, stasiun, kredit |
| e2eviewer… (dibuat e2e) | viewer | e2e-B-… | RBAC dan isolasi antar-organisasi |
| kc_superadmin, kc_org_admin, kc_operator, kc_viewer | Sesuai nama | /orgs/seisra-default, /orgs/bmkg-demo | Uji Keycloak (realm uji compose) |

## 2.4 Kriteria Status

| Status | Kriteria |
|---|---|
| Lulus | Hasil aktual sesuai hasil yang diharapkan, dengan bukti tes otomatis, keluaran e2e, atau screenshot |
| Gagal | Hasil aktual tidak sesuai; dicatat sebagai temuan dengan tindak lanjut |
| Belum diuji | Butuh lingkungan yang belum tersedia saat dokumen disusun; perintah uji sudah disiapkan |
| Tidak dapat diuji | Bergantung pada sistem eksternal di luar kendali tim |

# 3. Ringkasan Hasil Pengujian

| Kelompok Fitur | Jumlah TC | Lulus | Gagal | Belum diuji |
|---|---|---|---|---|
| AUTH Autentikasi | 6 | 4 | 0 | 2 |
| ORG Organisasi dan anggota | 6 | 5 | 0 | 1 |
| PLAN Plan dan kredit | 5 | 5 | 0 | 0 |
| PIPE AI Pipeline | 5 | 5 | 0 | 0 |
| STA Stasiun | 5 | 5 | 0 | 0 |
| WB Workbench | 9 | 6 | 1 | 2 |
| RES Hasil dan transparansi | 3 | 3 | 0 | 0 |
| LIVE Data live | 2 | 1 | 0 | 1 |
| SEC Keamanan fungsional | 7 | 4 | 0 | 3 |
| UAM User Access Matrix | 4 | 4 | 0 | 0 |
| **Total** | **52** | **42** | **1** | **9** |

Hasil otomatis 05 Desember 2026: pytest API 99 lulus, worker AI 34 lulus, runner 6 lulus; e2e server 68 dari 69 pemeriksaan lulus.

# 4. Matriks Keterlacakan Kebutuhan

| Kelompok Fitur | Acuan Kebutuhan | Test Case |
|---|---|---|
| Autentikasi | FR-A1, FR-A3, FR-A4, FR-K1, FR-K2, FR-K4 | FT-AUTH-01 s.d. 06 |
| Organisasi dan anggota | FR-A2, FR-A4, FR-A6, FR-K3, FR-ADM1 | FT-ORG-01 s.d. 06 |
| Plan dan kredit | FR-P1, FR-P5, FR-P6, FR-ADM2 | FT-PLAN-01 s.d. 05 |
| AI Pipeline | FR-P2, FR-P3, FR-P4, FR-ADM3 | FT-PIPE-01 s.d. 05 |
| Stasiun | FR-S1 s.d. FR-S4 | FT-STA-01 s.d. 05 |
| Workbench | FR-W1 s.d. FR-W6, PRD §10.2 | FT-WB-01 s.d. 09 |
| Hasil | FR-R1 s.d. FR-R3, PRD §10.3 | FT-RES-01 s.d. 03 |
| Data live | FR-L1, FR-L2, PRD §10.4 | FT-LIVE-01 s.d. 02 |
| Keamanan | FR-A5, NFR1, NFR2, PRD §10.5 | FT-SEC-01 s.d. 07 |
| UAM | FSD §3.3 | FT-UAM-01 s.d. 04 |

# 5. Skenario dan Hasil Pengujian

## 5.1 Autentikasi (AUTH)

Acuan: FSD §3.2 FR-A1, FR-A3, FR-A4, FR-K1, FR-K2, FR-K4.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-AUTH-01 | Login dengan kredensial valid; ulangi dengan password salah dan username tidak dikenal | Token terbit; kredensial salah dan user tidak dikenal mendapat pesan sama (401 INVALID_CREDENTIALS) | test_login_returns_token, test_login_rejects_wrong_password, test_login_rejects_unknown_user_and_disabled_account lulus; e2e "admin can log in" lulus | Lulus |
| FT-AUTH-02 | Self-signup lalu buka link verifikasi email | Org baru plan Gratis dibuat setelah verifikasi; signup mati secara default | test_signup_is_off_by_default, test_signup_creates_free_org_after_email_verification lulus | Lulus |
| FT-AUTH-03 | Admin reset password anggota; anggota login | Password sementara acak; wajib ganti saat login | test_reset_password_returns_a_random_temporary_password, test_reset_forces_password_change lulus | Lulus |
| FT-AUTH-04 | Klik Masuk dengan SSO, login kc_operator di realm uji | Kembali ke Beranda sebagai operator org bmkg-demo | Realm uji dan profil compose keycloak siap (docs/keycloak-integration.md §4–5) | Belum diuji |
| FT-AUTH-05 | Token Keycloak tanpa role Seisra atau tanpa group org | 403 NO_ROLE / NO_ORG | test_missing_role_or_organization_is_forbidden, test_valid_token_mirrors_the_user lulus | Lulus |
| FT-AUTH-06 | Mode oidc: panggil login/register/ganti password lokal | 404 AUTH_PROVIDER_OIDC; /auth/config melaporkan oidc | test_local_password_endpoints_are_off_and_config_says_oidc lulus; uji di stack Keycloak menunggu FT-AUTH-04 | Belum diuji |

## 5.2 Organisasi dan Anggota (ORG)

Acuan: FSD §3.2 FR-A2, FR-A4, FR-A6, FR-K3, FR-ADM1.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-ORG-01 | org_admin membuat undangan (email/username + role) | Link undangan berlaku 72 jam | test_invite_accept_and_login lulus; screenshot Anggota (Gambar 8) | Lulus |
| FT-ORG-02 | Penerima membuka link, mengisi password, login | Akun aktif dengan role undangan | test_invite_accept_and_login lulus | Lulus |
| FT-ORG-03 | org_admin reset password anggota | Password sementara tampil sekali | test_reset_password_returns_a_random_temporary_password lulus | Lulus |
| FT-ORG-04 | Org baru login pertama | Plan Gratis + Standard aktif, kredit dan ledger seimbang | test_new_org_gets_free_plan_credits_and_ledger_balances lulus | Lulus |
| FT-ORG-05 | Mode oidc: undang, ubah role, nonaktifkan anggota | Akun Keycloak dibuat/diubah lewat Admin API | test_invite_creates_the_keycloak_account lulus; uji dengan Keycloak nyata menunggu FT-AUTH-04 | Belum diuji |
| FT-ORG-06 | superadmin membuat org dan mengganti plan | Org dibuat, plan berubah | e2e make_org (POST /admin/orgs, PUT /admin/orgs/{id}) lulus | Lulus |

## 5.3 Plan dan Kredit (PLAN)

Acuan: FSD §3.2 FR-P1, FR-P5, FR-P6, FR-ADM2.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-PLAN-01 | Buka Plan & Kredit | Saldo, perkiraan habis, kartu plan, riwayat | test_prd_examples (contoh PRD §6.3) lulus; screenshot Gambar 5 | Lulus |
| FT-PLAN-02 | Buat quote top-up/upgrade lalu checkout | Invoice pending; quote kedaluwarsa ditolak | test_upgrade_via_invoice_is_prorated, test_quote_expired_and_catalog_changed lulus; e2e checkout lulus | Lulus |
| FT-PLAN-03 | superadmin menandai invoice lunas | Kredit bertambah, profil pulih | e2e "top-up restores the chosen pipeline" lulus | Lulus |
| FT-PLAN-04 | Kredit dikuras habis | /user/me exhausted=true, banner fallback, pill merah | e2e "/user/me reports credits exhausted" lulus; screenshot Gambar 3 | Lulus |
| FT-PLAN-05 | superadmin ubah status tier ke available tanpa model card | Ditolak | test_catalog_status_available_needs_a_model_card lulus | Lulus |

## 5.4 AI Pipeline (PIPE)

Acuan: FSD §3.2 FR-P2, FR-P3, FR-P4, FR-ADM3.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-PIPE-01 | Buka AI Pipeline | Bobot, status tier, preset, algoritma per tier | test_catalog_lists_weights_status_and_presets, test_catalog_lists_each_tier_algorithm_and_fields lulus; Gambar 6 | Lulus |
| FT-PIPE-02 | Compile pipeline tidak valid (LocMag tanpa Association di live) | valid=false dengan pesan; tidak dapat diterapkan | test_compile_errors, test_planned_tier_cannot_be_used lulus | Lulus |
| FT-PIPE-03 | Terapkan Custom lalu kembali ke Default | Profil berubah dan tercatat; Default pulih | test_apply_custom_then_revert lulus | Lulus |
| FT-PIPE-04 | Pilih tier di atas max_tier plan; operator mencoba apply | Ditolak | test_apply_rejects_tier_above_plan_and_operator, test_compile_plan_limits_and_warnings lulus | Lulus |
| FT-PIPE-05 | Hasil dengan tier berbeda dari profil aktif | Audit kepatuhan menandai alert | test_compliance_audit_flags_mismatching_results lulus | Lulus |

## 5.5 Stasiun (STA)

Acuan: FSD §3.2 FR-S1 s.d. FR-S4.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-STA-01 | Aktifkan stasiun dari katalog | Stasiun aktif untuk org | e2e "enable station COEN/DPH for the organization" lulus | Lulus |
| FT-STA-02 | Aktifkan melebihi kuota plan | Ditolak | test_station_quota_and_catalog_visibility lulus | Lulus |
| FT-STA-03 | Tambah manual + Tes koneksi ke host internal | Host internal diblokir | test_connection_test_blocks_internal_hosts lulus | Lulus |
| FT-STA-04 | Impor samples/stations-import.csv dan stations.xml | Pratinjau valid, lalu commit | test_import_preview_and_commit, test_station_import_samples_are_valid lulus | Lulus |
| FT-STA-05 | Lihat status stasiun | Online/Terlambat/Mati | test_get_all_by_status_for_a_regular_user, test_get_all_by_status_for_superadmin lulus; Gambar 10 | Lulus |

## 5.6 Workbench (WB)

Acuan: FSD §3.2 FR-W1 s.d. FR-W6; PRD §10.2.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-WB-01 | Unggah palu-2018-mseed.zip, jalankan run | Upload diterima, stasiun dikenali, run selesai | e2e "upload accepted", "upload stations are known", "run … finished" (5 run) lulus | Lulus |
| FT-WB-02 | Run dari rentang FDSN (PS.JAY, MY.KOM, EarthScope, 2024-04-09 09:47–09:57 UTC) | Waveform diunduh dan diproses | Contoh di samples/README.md; belum dijalankan di server | Belum diuji |
| FT-WB-03 | Run dari snapshot live | Waveform arsip SDS diproses | Belum dijalankan di server | Belum diuji |
| FT-WB-04 | Mode bandingkan dua konfigurasi | Dua run, hasil berdampingan | Gambar 7 (perbandingan run); test_upload_estimate_and_run_reserve_credits lulus | Lulus |
| FT-WB-05 | Estimasi Hemat vs Standard; saldo kurang | Medium 2× low; run ditolak bila saldo kurang | e2e "medium costs twice low" lulus; test_estimate_warns_when_credits_run_out lulus | Lulus |
| FT-WB-06 | Buka hasil run | Hasil per fase, waveform Z | e2e "run waveform answers with Z traces" lulus; test_run_waveform_results_and_delete lulus | Lulus |
| FT-WB-07 | Bandingkan katalog live setelah run | Hasil sandbox tidak muncul di live | test_sandbox_results_stay_out_of_live_views lulus | Lulus |
| FT-WB-08 | Unggah invalid.zip; unggah > 200 MB | Ditolak dengan pesan | test_broken_and_unsafe_zips_are_rejected lulus; batas nginx diselaraskan 210 MB (http_checks.sh) | Lulus |
| FT-WB-09 | Lima konfigurasi pada file yang sama (PRD §10.2) | Jumlah pick, fase S, event, field ketidakpastian, dan kredit berbeda | 68/69: pick dan kredit berbeda (Hemat 3 pick 3 event; Standard 26 pick; Presisi/Ekstra pick dengan confidence); Standard belum menghasilkan event | Gagal |

## 5.7 Hasil dan Transparansi (RES)

Acuan: FSD §3.2 FR-R1 s.d. FR-R3; PRD §10.3.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-RES-01 | Periksa execution_meta setiap hasil 5 run | Tier sama dengan konfigurasi; badge Preview | e2e "execution_meta tiers match the chosen pipeline" (5) lulus | Lulus |
| FT-RES-02 | Run dengan fase mati / fase tanpa hasil | Penjelasan fase mati dan alasan kosong | e2e "custom: no arrivals and no events (stages off)", "has output or a reason" (19) lulus | Lulus |
| FT-RES-03 | Bandingkan field ketidakpastian per tier | Field hanya ada bila dihitung, atau tercatat di unavailable; tanpa simulasi | e2e "no uncertainty fields on events", "picks report confidence and pick_quality", "nothing simulated or scenario" (5) lulus | Lulus |

## 5.8 Data Live (LIVE)

Acuan: FSD §3.2 FR-L1, FR-L2; PRD §10.4.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-LIVE-01 | Pantau Beranda/Trace dengan stasiun live aktif | Waveform dan event muncul real-time | Ingest 23 stasiun berjalan (offset consumer bergerak); event live bergantung pada gempa nyata | Belum diuji |
| FT-LIVE-02 | Kuras kredit lalu top-up | Fallback low bertanda degraded; top-up memulihkan | e2e "exhausted organization runs on a fallback lane", "top-up restores the chosen pipeline" lulus; test_credit_guard_switches_to_fallback_and_back lulus | Lulus |

## 5.9 Keamanan Fungsional (SEC)

Acuan: FSD §3.2 FR-A5, NFR1, NFR2; PRD §10.5.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-SEC-01 | Viewer org B membuka run org A | 403/404 | e2e "other organization cannot open a run" lulus; test_org_admin_sees_only_their_members lulus | Lulus |
| FT-SEC-02 | WebSocket/Socket.IO tanpa token; waveform stasiun org lain | Koneksi ditutup 4401; data org lain tidak dikirim | test_socket_without_token_is_closed_with_4401, test_socket_streams_only_visible_messages, test_waveform_socket_sees_only_enabled_org_stations lulus | Lulus |
| FT-SEC-03 | Akses tiap route tanpa token dan dengan role kurang | 401/403 | test_every_route_requires_auth, test_open_endpoints_reject_anonymous, test_viewer_is_read_only lulus; e2e "API without token answers 401", "viewer cannot change the pipeline" lulus | Lulus |
| FT-SEC-04 | Unggah traversal.zip | Ditolak: nama file tidak aman | test_zip_path_traversal_is_rejected, test_broken_and_unsafe_zips_are_rejected lulus | Lulus |
| FT-SEC-05 | 20 kali login salah dari satu IP | HTTP 429 setelah batas | http_checks.sh disiapkan | Belum diuji |
| FT-SEC-06 | Periksa header respons web | nosniff, X-Frame-Options, CSP, Referrer-Policy, Permissions-Policy; versi nginx tersembunyi | http_checks.sh disiapkan | Belum diuji |
| FT-SEC-07 | Akses /record-api/ tanpa token | 401/403 dari auth_request | test_auth_check_for_nginx lulus; http_checks.sh disiapkan | Belum diuji |

## 5.10 UAM User Access Matrix

Acuan: FSD §3.3.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-UAM-01 | viewer membuka AI Pipeline dan Workbench | Kontrol nonaktif; menu Workbench tidak tampil | Gambar 9; test_viewer_is_read_only lulus | Lulus |
| FT-UAM-02 | operator mengelola anggota | Ditolak | test_operator_cannot_manage_members lulus | Lulus |
| FT-UAM-03 | org_admin mengubah katalog stasiun bersama | Ditolak | test_org_admin_cannot_edit_shared_catalog lulus | Lulus |
| FT-UAM-04 | Selain superadmin membuka daftar semua user | Ditolak | test_user_list_is_superadmin_only, test_only_superadmin_assigns_stations lulus | Lulus |

# 6. Catatan di Luar Cakupan FSD

| ID | Butir Security Checklist | Hasil Pengujian | Status | Tindak Lanjut |
|---|---|---|---|---|
| NC-01 | Pemindaian dependensi dan SAST | Lihat Security Requirement Checklist §Hasil Pemindaian Otomatis | Lihat dokumen | Sesuai rekomendasi dokumen keamanan |
| NC-02 | OWASP ZAP baseline, Trivy, gitleaks | Butuh Docker di server | Belum diuji | Jalankan perintah di Security Requirement Checklist |

# 7. Temuan dan Tindak Lanjut

| ID | Temuan | Dampak | Tindak Lanjut |
|---|---|---|---|
| F-01 | FT-WB-09: pada sampel Palu, Association medium/high belum membentuk cluster (Standard 26 pick, 0 cluster) | Kriteria PRD §10.2 untuk event Standard belum terpenuhi | Analisis pick per stasiun dan jendela waktu association; target sebelum rilis (F7.A6) |
| F-02 | Batas unggah nginx 20 MB lebih kecil dari batas API 200 MB | Unggahan 20–200 MB gagal 413 | Diperbaiki: location khusus /api/v1/runs/upload 210 MB; verifikasi dengan http_checks.sh |

# 8. Kesimpulan

Dari 52 kasus uji, 42 lulus, 1 gagal, dan 9 belum diuji karena membutuhkan lingkungan server tambahan (Keycloak, FDSN, snapshot, pemeriksaan HTTP melalui nginx). Fungsi inti Seisra (autentikasi, organisasi, plan dan kredit, AI Pipeline, stasiun, Workbench, isolasi data, RBAC, dan fallback kredit) berjalan sesuai FSD. Satu temuan terbuka (F-01) terkait pembentukan cluster tier medium/high pada data contoh dan menjadi prioritas sebelum rilis. Kasus "Belum diuji" diselesaikan dengan menjalankan `sh tests/server/http_checks.sh` dan uji Keycloak sesuai docs/keycloak-integration.md §5, lalu dokumen ini diperbarui.

# 9. Lampiran: Bukti Pengujian

![Gambar 1. FT-AUTH-01 Halaman login](img/login-light.png)

![Gambar 2. FT-ORG-04 Beranda organisasi dengan kartu Plan & Kredit](img/home-light.png)

![Gambar 3. FT-PLAN-04 Banner kredit habis dan mode fallback](img/home-degraded-light.png)

![Gambar 4. NFR6 Tampilan ponsel](img/home-phone.png)

![Gambar 5. FT-PLAN-01 Plan dan Kredit](img/config-plan-light.png)

![Gambar 6. FT-PIPE-01 AI Pipeline](img/config-pipeline-light.png)

![Gambar 7. FT-WB-04 Perbandingan dua run](img/workbench-run-light.png)

![Gambar 8. FT-ORG-01 Anggota dan undangan](img/config-user-light.png)

![Gambar 9. FT-UAM-01 AI Pipeline untuk viewer](img/config-pipeline-viewer-light.png)

![Gambar 10. FT-STA-05 Stasiun dan status](img/config-station-light.png)

![Gambar 11. NFR6 Tema gelap](img/workbench-dark.png)
