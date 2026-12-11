---
template: Template Dokumen Pengujian Fungsional.docx
file: Functional-Test-Seisra-v1.0.docx
judul: Functional Testing Document
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 11 Desember 2026
---
# 1. Pendahuluan

## 1.1 Tujuan

Dokumen ini mendokumentasikan rencana, pelaksanaan, dan hasil pengujian fungsional Seisra versi 1.0 sebagai bukti kesesuaian implementasi dengan Functional Specification Document (FSD), Business Requirement Document (BRD), dan User Manual Seisra versi 1.0. Setiap test case memuat skenario, hasil yang diharapkan, hasil aktual, dan status.

## 1.2 Ruang Lingkup

- Seluruh fitur pada FSD: autentikasi, organisasi dan anggota, plan dan kredit, invoice, AI Pipeline, pemantauan live, manajemen stasiun, Workbench, transparansi hasil, fallback kredit, katalog platform, dan log audit.
- User Access Matrix (UAM) dan aturan Konfigurasi Sistem (FSD bab Kebutuhan Konfigurasi Sistem, bagian Security).
- Butir Security Requirement Checklist dicatat pada bab tersendiri dan tidak dihitung dalam persentase kelulusan FSD.
- Di luar cakupan: akurasi deteksi dan lokasi gempa tingkat produksi serta trace lokasi stasiun secara penuh, karena keduanya membutuhkan data waveform dan ground truth tervalidasi dari BMKG dan penyedia FDSN; pembayaran online; dan performa (Dokumen Pengujian Performa).

## 1.3 Dokumen Acuan

| No | Dokumen | Versi / Tanggal |
|---|---|---|
| 1 | Business Requirement Document (BRD) Seisra | Versi 1.0 / 11 Desember 2026 |
| 2 | Functional Specification Document (FSD) Seisra | Versi 1.0 / 11 Desember 2026 |
| 3 | Security Requirement Checklist Seisra | Versi 1.0 / 11 Desember 2026 |
| 4 | User Manual Seisra | Versi 1.0 / 11 Desember 2026 |
| 5 | Paket data uji `samples/` (palu-2018-mseed.zip, invalid.zip, traversal.zip, stations-import.csv, stations.xml) | Repositori Seisra, 11 Desember 2026 |

# 2. Strategi dan Lingkungan Pengujian

## 2.1 Pendekatan

Pengujian dilakukan dengan metode black-box berbasis skenario. Setiap kebutuhan pada FSD diturunkan menjadi satu atau lebih test case positif dan negatif. Test case dijalankan otomatis sehingga dapat diulang dengan hasil yang konsisten, dalam empat lapis:

- **Uji otomatis unit dan integrasi (pytest):** API, public-api, runner Workbench, dan worker AI. Nama tes yang lulus dicantumkan pada kolom Hasil Aktual.
- **Uji end-to-end di server (`tests/server/e2e_check.py`):** stack lengkap di server riset-01 dengan data contoh `samples/palu-2018-mseed.zip`, lima konfigurasi pipeline, FDSN GEOFON, snapshot live, kredit dan fallback, isolasi organisasi, dan RBAC.
- **Pemeriksaan HTTP melalui nginx (`tests/server/http_checks.sh`):** header keamanan, rate limit, penguncian login, perlindungan arsip waveform, dan batas unggah.
- **Uji antarmuka (`tests/ui/ui_check.py`, Playwright/Chromium):** pengalihan wajib ganti password, logout otomatis, dan pembatasan menu per peran, dengan tangkapan layar sebagai bukti.

Seluruh uji server dijalankan dengan satu perintah `sh tests/server/run_release_tests.sh`. Hasilnya disimpan di `tests/results/<waktu UTC>/` (ringkasan, keluaran setiap langkah, laporan JUnit, dan log worker) lalu di-commit ke repositori sebagai bukti.

## 2.2 Lingkungan Pengujian

| Komponen | Keterangan |
|---|---|
| Sistem yang diuji | Seisra versi 1.0, branch `main` (commit pada `tests/results/*/info.txt`) |
| Lingkungan | Server riset-01 (Ubuntu, Docker Compose, project `seisra`): web (nginx), api (8 proses), ws-waveform, ws-general, kafka, redis, mongodb 4.4, seedlink, archiver, p-pick (4 replika) dan p-pick-consumer (4), phase-arrival, association, locmag, runner, jobs. Uji antarmuka: mode pratinjau `vite --mode preview` dengan data contoh |
| Peramban | Chromium (Playwright), 1440×900 dan 390×844 |
| Alat uji | pytest, Playwright (Python), `tests/server/e2e_check.py`, `tests/server/http_checks.sh` (curl), `tests/server/run_release_tests.sh` |
| Waktu pelaksanaan | 11 Desember 2026: pemeriksaan HTTP (run 20261211-080518), unit dan integrasi (run 20261211-093355), e2e (run 20261211-102120), uji antarmuka (20261211-ui-preview) |
| Data uji | `samples/palu-2018-mseed.zip` (Mw 7,5 Palu 2018; GE.BKB, LUWI, SANI, TNTI, TOLI2), `invalid.zip`, `traversal.zip`, `stations-import.csv`, `stations.xml`; waveform FDSN GEOFON; stasiun live SeedLink |

## 2.3 Akun dan Peran Uji

| Akun | Peran | Cakupan Org | Digunakan untuk |
|---|---|---|---|
| admin (akun superadmin awal) | superadmin | Semua organisasi | Pembuatan organisasi uji, katalog platform, pelunasan invoice |
| e2eorgadmin (dibuat otomatis oleh e2e) | org_admin | Organisasi uji A | Unggah, run, pipeline, stasiun, kredit |
| e2eviewer (dibuat otomatis oleh e2e) | viewer | Organisasi uji B | RBAC dan isolasi antar-organisasi |
| preview-admin (mode pratinjau) | org_admin, operator, viewer, superadmin | Organisasi pratinjau | Uji antarmuka dan pembatasan menu per peran |

## 2.4 Kriteria Status

| Status | Kriteria |
|---|---|
| Lulus | Hasil aktual sesuai hasil yang diharapkan, dengan bukti tes otomatis yang lulus, keluaran e2e atau pemeriksaan HTTP yang tercatat, atau tangkapan layar. |
| Gagal | Hasil aktual tidak sesuai, termasuk fitur pada FSD yang belum diimplementasikan. |
| Tidak dapat diuji | Dependensi tidak tersedia pada lingkungan uji. Alasannya dicantumkan pada kolom Hasil Aktual. |

# 3. Ringkasan Hasil Pengujian

Sebanyak 63 test case disusun untuk Seisra versi 1.0 (commit `efbd145`). Hasil: 53 lulus (84,1%), 0 gagal, dan 10 tidak dapat diuji.

| Kelompok Fitur | Jumlah TC | Lulus | Gagal | Tidak dapat diuji |
|---|---|---|---|---|
| AUTH Autentikasi | 10 | 9 | 0 | 1 |
| ORG Organisasi, anggota, dan log audit | 7 | 6 | 0 | 1 |
| PLAN Plan, kredit, dan invoice | 8 | 8 | 0 | 0 |
| PIPE AI Pipeline | 5 | 5 | 0 | 0 |
| STA Stasiun | 5 | 5 | 0 | 0 |
| WB Workbench | 9 | 6 | 0 | 3 |
| RES Hasil dan transparansi | 4 | 3 | 0 | 1 |
| LIVE Data live | 2 | 1 | 0 | 1 |
| SEC Keamanan fungsional | 9 | 6 | 0 | 3 |
| UAM User Access Matrix | 4 | 4 | 0 | 0 |
| **Total** | **63** | **53** | **0** | **10** |

Bukti otomatis yang dirujuk: uji unit dan integrasi di server riset-01 (run 20261211-093355) 210 tes lulus dan 0 gagal (API 142, worker AI 52, runner 11, public-api 5), ditambah typecheck dan build web; pemeriksaan HTTP melalui nginx (run 20261211-080518) seluruhnya lulus; uji antarmuka Playwright 7 dari 7 lulus. Seluruh keluaran tersimpan di folder tests/results/ pada repositori.

# 4. Matriks Keterlacakan Kebutuhan

Tabel berikut memetakan setiap kelompok kebutuhan pada dokumen acuan ke test case yang memverifikasinya.

| Kelompok Fitur | Acuan Kebutuhan | Test Case |
|---|---|---|
| Autentikasi | FSD fitur no. 1 Autentikasi (FR-A1, FR-A7 s.d. FR-A10, FR-K1, FR-K2, FR-K4) | FT-AUTH-01 s.d. FT-AUTH-10 |
| Organisasi, anggota, dan log audit | FSD fitur no. 2 Organisasi dan Anggota, no. 11 Katalog Platform, no. 12 Log Audit (FR-A2 s.d. FR-A6, FR-A11, FR-K3, FR-ADM1) | FT-ORG-01 s.d. FT-ORG-07 |
| Plan, kredit, dan invoice | FSD fitur no. 3 Plan dan Kredit, no. 4 Invoice, no. 11 Katalog Platform (FR-P1, FR-P5 s.d. FR-P8, FR-ADM2) | FT-PLAN-01 s.d. FT-PLAN-08 |
| AI Pipeline | FSD fitur no. 5 AI Pipeline, no. 11 Katalog Platform (FR-P2 s.d. FR-P4, FR-ADM3) | FT-PIPE-01 s.d. FT-PIPE-05 |
| Stasiun | FSD fitur no. 7 Manajemen Stasiun (FR-S1 s.d. FR-S4) | FT-STA-01 s.d. FT-STA-05 |
| Workbench | FSD fitur no. 8 Workbench (FR-W1 s.d. FR-W6) | FT-WB-01 s.d. FT-WB-09 |
| Hasil dan transparansi | FSD fitur no. 9 Transparansi Hasil (FR-R1 s.d. FR-R3) | FT-RES-01 s.d. FT-RES-04 |
| Data live | FSD fitur no. 6 Pemantauan Live, no. 10 Fallback Kredit (FR-L1, FR-L2) | FT-LIVE-01 s.d. FT-LIVE-02 |
| Keamanan fungsional | FSD Kebutuhan Konfigurasi Sistem bagian Security no. 1 s.d. 22 | FT-SEC-01 s.d. FT-SEC-09 |
| UAM | FSD User Access Matrix (UAM) | FT-UAM-01 s.d. FT-UAM-04 |

# 5. Skenario dan Hasil Pengujian

## 5.1 Autentikasi (AUTH)

Acuan: FSD Kebutuhan Fungsional no. 1 Autentikasi (FR-A1, FR-A7 s.d. FR-A10, FR-K1, FR-K2, FR-K4).

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-AUTH-01 | Login dengan kredensial valid; ulangi dengan password salah dan username tidak dikenal | Token terbit; kredensial salah dan user tidak dikenal mendapat pesan sama (401 INVALID_CREDENTIALS) | test_login_returns_token, test_login_rejects_wrong_password, test_login_rejects_unknown_user_and_disabled_account lulus; e2e "API answers and admin can log in" dan pemeriksaan nginx "FT-AUTH-01 wrong credentials answer 401" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-AUTH-02 | Self-signup lalu buka link verifikasi email; periksa link Daftar di halaman login | Org baru plan Gratis dibuat setelah verifikasi; signup mati secara default; link Daftar hanya tampil bila signup dibuka | test_signup_is_off_by_default, test_signup_creates_free_org_after_email_verification, test_auth_config_tells_the_login_page_whether_signup_is_open lulus; Gambar 1 | Lulus |
| FT-AUTH-03 | Admin reset password anggota; anggota login lalu membuka halaman lain | Password sementara acak; selama `must_change_password` aplikasi mengarahkan ke `/config/account` sampai password diganti | test_reset_password_returns_a_random_temporary_password, test_reset_forces_password_change, test_new_admin_must_change_the_seeded_password lulus; Playwright pratinjau `?mustchange=1`: `/config/plan` dan `/workbench` dialihkan ke `/config/account` | Lulus |
| FT-AUTH-04 | Klik Masuk dengan SSO, login kc_operator di realm uji | Kembali ke Beranda sebagai operator org bmkg-demo | Mode rilis memakai autentikasi lokal (AUTH_PROVIDER=local). Realm Keycloak milik divisi lain belum tersedia untuk Seisra. Perilaku mode oidc diuji di tingkat API dengan JWKS uji (FT-AUTH-05, FT-AUTH-06) | Tidak dapat diuji |
| FT-AUTH-05 | Token Keycloak tanpa role Seisra atau tanpa group org | 403 NO_ROLE / NO_ORG | test_missing_role_or_organization_is_forbidden, test_valid_token_mirrors_the_user lulus | Lulus |
| FT-AUTH-06 | Mode oidc: panggil login/register/ganti password lokal | 404 AUTH_PROVIDER_OIDC; /auth/config melaporkan oidc | test_local_password_endpoints_are_off_and_config_says_oidc lulus (mode oidc dengan JWKS uji) | Lulus |
| FT-AUTH-07 | Login dengan password salah 5 kali, lalu dengan password benar; ulangi setelah 15 menit | Gagal ke-3 dan ke-4 menampilkan sisa percobaan; gagal ke-5 dan login berikutnya 403 ACCOUNT_LOCKED; setelah kunci habis login berhasil, penghitung direset, `last_login_at` terisi | test_login_warns_then_locks (user ada dan tidak ada), test_lock_expires_and_success_resets_counter lulus; pemeriksaan melalui nginx "FT-AUTH lockout: 5th failure answers 403 ACCOUNT_LOCKED" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-AUTH-08 | Ganti password dengan password lemah, password saat ini, dan salah satu dari 3 password terakhir | Ditolak 400 VALIDATION_ERROR (min. 8 karakter, huruf dan angka, tidak memuat username); password ke-4 terakhir boleh dipakai lagi; aturan sama saat signup | test_password_policy (5 kasus), test_password_change_enforces_policy_and_history, test_signup_uses_the_policy lulus | Lulus |
| FT-AUTH-09 | Login lalu biarkan tanpa aktivitas (pratinjau dengan `VITE_IDLE_LOGOUT_MIN=1`) | Peringatan 1 menit sebelum habis; setelah batas, sesi berakhir dan halaman login tampil dengan pesan alasan | Playwright pratinjau (tests/ui/ui_check.py, 11 Desember 2026): peringatan "Sesi akan berakhir dalam 1 menit" tampil, form login tampil setelah 61 detik dengan pesan "Sesi berakhir karena tidak ada aktivitas" | Lulus |
| FT-AUTH-10 | Admin awal mengganti password di aplikasi, lalu service `api` dijalankan ulang | Password yang sudah diganti tidak ditimpa `INITIAL_ADMIN_PASSWORD`, kecuali `FORCE_SEED_ADMIN=true` | test_restart_keeps_a_password_changed_in_the_app, test_new_admin_must_change_the_seeded_password lulus | Lulus |

## 5.2 Organisasi, Anggota, dan Log Audit (ORG)

Acuan: FSD Kebutuhan Fungsional no. 2 Organisasi dan Anggota, no. 11 Katalog Platform, dan no. 12 Log Audit.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-ORG-01 | org_admin membuat undangan (email/username + role); coba terima undangan yang sudah kedaluwarsa | Link undangan berlaku 72 jam; undangan kedaluwarsa ditolak 400 INVITE_INVALID | test_invite_accept_and_login, test_expired_invite_cannot_be_accepted lulus; Gambar 8 | Lulus |
| FT-ORG-02 | Penerima membuka link, mengisi password, login; link dipakai ulang | Akun aktif dengan role undangan; link sekali pakai | test_invite_accept_and_login lulus | Lulus |
| FT-ORG-03 | org_admin reset password anggota | Password sementara tampil sekali | test_reset_password_returns_a_random_temporary_password lulus | Lulus |
| FT-ORG-04 | Org baru login pertama | Plan Gratis + Standard aktif, kredit dan ledger seimbang | test_new_org_gets_free_plan_credits_and_ledger_balances, test_signup_creates_free_org_after_email_verification lulus; Gambar 2 (Beranda dengan kartu Plan & Kredit, pratinjau) | Lulus |
| FT-ORG-05 | Mode oidc: undang, ubah role, nonaktifkan anggota | Akun Keycloak dibuat/diubah lewat Admin API | test_invite_creates_the_keycloak_account lulus dengan Keycloak tiruan. Uji dengan Keycloak nyata menunggu realm Keycloak divisi lain (sama dengan FT-AUTH-04) | Tidak dapat diuji |
| FT-ORG-06 | superadmin membuat org, mengganti plan, lalu membekukan org | Org dibuat, plan berubah, anggota org beku mendapat 403 | test_member_and_plan_changes_keep_old_values (PUT /admin/orgs plan free→pro), test_frozen_org_is_locked_out lulus; e2e 05 Des: setiap org uji dibuat lewat POST /admin/orgs | Lulus |
| FT-ORG-07 | org_admin, superadmin, dan operator membuka Log Audit; viewer mencoba mengubah data; superadmin klik Periksa integritas; ubah satu entri di basis data | org_admin hanya melihat org sendiri; superadmin melihat semua org, filter aksi, dan halaman berikutnya; operator 403; penolakan akses tercatat sebagai access.denied; rantai hash utuh dan perubahan entri terdeteksi; tanpa password/token di detail; perubahan menyimpan nilai lama dan baru; label Rahasia tampil | test_audit_chain_and_org_scoping, test_viewer_write_refusal_is_audited_with_actor_and_endpoint, test_role_refusal_is_audited_and_listed_for_the_org_admin, test_login_refusal_is_not_audited_twice, test_superadmin_can_verify_the_audit_chain, test_station_edit_is_audited_with_old_and_new_values, test_member_and_plan_changes_keep_old_values, test_settings_invite_revoke_and_pipeline_revert_are_audited, test_older_write_endpoints_are_audited_without_body lulus (server riset-01, 11 Desember 2026); Playwright pratinjau: operator tidak dapat membuka /config/audit; Gambar 12 | Lulus |

## 5.3 Plan, Kredit, dan Invoice (PLAN)

Acuan: FSD Kebutuhan Fungsional no. 3 Plan dan Kredit, no. 4 Invoice, dan no. 11 Katalog Platform.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-PLAN-01 | Buka Plan & Kredit | Saldo, perkiraan habis, kartu plan, riwayat | test_prd_examples (contoh PRD §6.3) lulus; Gambar 5 | Lulus |
| FT-PLAN-02 | Buat quote top-up/upgrade lalu checkout | Invoice pending; quote kedaluwarsa atau katalog berubah ditolak | test_upgrade_via_invoice_is_prorated, test_quote_expired_and_catalog_changed lulus; e2e "top-up restores the chosen pipeline" (quote → checkout → tandai lunas) lulus | Lulus |
| FT-PLAN-03 | superadmin menandai invoice lunas | Kredit bertambah, profil pulih | test_upgrade_via_invoice_is_prorated lulus; e2e "top-up restores the chosen pipeline" lulus | Lulus |
| FT-PLAN-04 | Kredit dikuras habis | /user/me exhausted=true, banner fallback, pill merah | e2e "/user/me reports credits exhausted" lulus; test_usage_beyond_plan_draws_from_topup_then_exhausts lulus; Gambar 3 | Lulus |
| FT-PLAN-05 | superadmin ubah status tier ke available tanpa model card | Ditolak 409 MODEL_CARD_REQUIRED | test_catalog_status_available_needs_a_model_card lulus | Lulus |
| FT-PLAN-06 | superadmin membuat quote/checkout; superadmin menandai invoice yang ia buat sendiri | Quote dan checkout hanya untuk org_admin (403); pembuat invoice tidak boleh menandainya (403 SELF_APPROVAL), invoice tetap pending | test_only_org_admin_can_quote_and_checkout, test_invoice_creator_cannot_mark_it lulus | Lulus |
| FT-PLAN-07 | Dua invoice dibuat berurutan; invoice yang sama ditandai lunas dua kali bersamaan; satu quote di-checkout dua kali | Nomor `INV-<tahun>-000001`, `-000002`; kredit top-up hanya masuk sekali, penandaan kedua 409 INVOICE_NOT_PENDING; checkout kedua DUPLICATE | test_invoice_numbers_are_sequential, test_concurrent_paid_marks_grant_credits_once, test_concurrent_checkout_of_one_quote_is_duplicate lulus | Lulus |
| FT-PLAN-08 | org_admin membuka invoice lalu Cetak | Halaman invoice siap cetak: nomor, status, rincian, total Rupiah, penanda Rahasia | Gambar 13 (pratinjau, `/config/billing/print/:id`) | Lulus |

## 5.4 AI Pipeline (PIPE)

Acuan: FSD Kebutuhan Fungsional no. 5 AI Pipeline dan no. 11 Katalog Platform.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-PIPE-01 | Buka AI Pipeline | Bobot, status tier, preset, algoritma per tier | test_catalog_lists_weights_status_and_presets, test_catalog_lists_each_tier_algorithm_and_fields lulus; Gambar 6 | Lulus |
| FT-PIPE-02 | Compile pipeline tidak valid (LocMag tanpa Association di live) | valid=false dengan pesan; tidak dapat diterapkan | test_compile_errors, test_planned_tier_cannot_be_used lulus | Lulus |
| FT-PIPE-03 | Terapkan Custom lalu kembali ke Default | Profil berubah dan tercatat; lane dihitung ulang tanpa restart; Default pulih | test_apply_custom_then_revert, test_custom_pipeline_gets_its_own_lane lulus | Lulus |
| FT-PIPE-04 | Pilih tier di atas max_tier plan; operator mencoba apply | Ditolak | test_apply_rejects_tier_above_plan_and_operator, test_compile_plan_limits_and_warnings lulus | Lulus |
| FT-PIPE-05 | Hasil dengan tier berbeda dari profil aktif | Audit kepatuhan menandai alert | test_compliance_audit_flags_mismatching_results lulus | Lulus |

## 5.5 Stasiun (STA)

Acuan: FSD Kebutuhan Fungsional no. 7 Manajemen Stasiun.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-STA-01 | Aktifkan stasiun dari katalog | Stasiun aktif untuk org | e2e "enable station COEN for the organization" dan "enable station DPH for the organization" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-STA-02 | Aktifkan melebihi kuota plan | Ditolak | test_station_quota_and_catalog_visibility lulus | Lulus |
| FT-STA-03 | Tambah manual + Tes koneksi ke host internal | Host internal diblokir | test_connection_test_blocks_internal_hosts lulus | Lulus |
| FT-STA-04 | Impor samples/stations-import.csv dan stations.xml | Pratinjau valid, lalu commit | test_import_preview_and_commit, test_station_import_samples_are_valid lulus | Lulus |
| FT-STA-05 | Lihat status stasiun | Online/Terlambat/Mati | test_get_all_by_status_for_a_regular_user, test_get_all_by_status_for_superadmin lulus; Gambar 10 | Lulus |

## 5.6 Workbench (WB)

Acuan: FSD Kebutuhan Fungsional no. 8 Workbench.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-WB-01 | Unggah palu-2018-mseed.zip, jalankan run | Upload diterima, stasiun dikenali, run selesai | e2e "upload accepted", "upload stations are known (stations.csv)", "run hemat finished", "run standard finished", "run presisi finished", "run ekstra finished", "run custom finished" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-WB-02 | Tambahkan lima stasiun GEOFON (GE.BKB, LUWI, SANI, TNTI, TOLI2) lalu jalankan run dari rentang FDSN gempa Palu 2018 (−60 s s.d. +300 s) | Waveform diunduh dari FDSN GEOFON dan diproses; setiap fase memberi hasil atau alasan | e2e "FT-WB-02 five GEOFON stations added for the organization", "FT-WB-02 FDSN run accepted (GEOFON, Palu 2018, -60 s .. +300 s)", "FT-WB-02 FDSN run finished", dan "FT-WB-02 FDSN run produced picks from the downloaded waveforms" lulus (server riset-01, 11 Desember 2026; 14 pick dan 22 arrival dari waveform GEOFON) | Lulus |
| FT-WB-03 | Jalankan run dari snapshot stasiun live (menit terakhir yang sudah diarsipkan) | Waveform arsip SDS diproses; setiap fase memberi hasil atau alasan | PENDING | Tidak dapat diuji |
| FT-WB-04 | Mode bandingkan dua konfigurasi | Dua run, hasil berdampingan | test_upload_estimate_and_run_reserve_credits lulus; Gambar 7 (pratinjau) | Lulus |
| FT-WB-05 | Estimasi Hemat vs Standard; saldo kurang | Medium 2× low; run ditolak bila saldo kurang | e2e "medium costs twice low (weights 1 vs 2)" lulus; test_estimate_warns_when_credits_run_out lulus | Lulus |
| FT-WB-06 | Buka hasil run | Hasil per fase, waveform Z | e2e "run waveform answers with Z traces" lulus; test_run_waveform_results_and_delete lulus | Lulus |
| FT-WB-07 | Bandingkan katalog live setelah run | Hasil sandbox tidak muncul di live | test_sandbox_results_stay_out_of_live_views lulus | Lulus |
| FT-WB-08 | Unggah invalid.zip; unggah melebihi batas ukuran | Ditolak dengan pesan; melebihi batas 413 UPLOAD_TOO_LARGE | test_broken_and_unsafe_zips_are_rejected, test_upload_over_the_size_limit_is_rejected lulus; pemeriksaan nginx "FT-WB-08 30 MB upload reaches the API (not 413 from nginx)" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-WB-09 | Lima konfigurasi pada file yang sama (PRD §10.2) | Jumlah pick, fase S, kredit, dan field ketidakpastian berbeda per konfigurasi; Hemat menghasilkan event dengan kedalaman tetap | PENDING | Tidak dapat diuji |

## 5.7 Hasil dan Transparansi (RES)

Acuan: FSD Kebutuhan Fungsional no. 9 Transparansi Hasil.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-RES-01 | Periksa execution_meta hasil run tiap konfigurasi | Setiap hasil membawa tier yang sesuai konfigurasi dan status tier; badge Preview tampil | test_execution_meta_records_unavailable_fields_and_latency, test_compliance_audit_flags_mismatching_results lulus; e2e 05 Des "execution_meta tiers match the chosen pipeline" (5) lulus dengan pick dari semua tier; badge tier pada Gambar 7 (pratinjau) | Lulus |
| FT-RES-02 | Run dengan fase mati / fase tanpa hasil | Penjelasan fase mati dan alasan kosong | test_no_pick_explains_every_stage, test_too_few_stations_for_a_multi_station_association lulus; e2e "custom: no arrivals and no events (stages off)", "<konfigurasi>: <fase> has output or a reason" (18 pemeriksaan) lulus | Lulus |
| FT-RES-03 | Bandingkan field ketidakpastian per tier pada event | Field hanya ada bila dihitung, atau tercatat di unavailable; tanpa simulasi | PENDING | Tidak dapat diuji |
| FT-RES-04 | Buka katalog Gempa dan detail event live; event yang dikoreksi pengguna; event org lain | Event LocMag tampil dengan magnitudo dan total; event otomatis yang sudah dikoreksi pengguna disembunyikan; detail memuat arrival + stasiun; event tak terlihat 404 | test_getall_returns_flat_events_with_magnitudes_scoped_to_live_org, test_getall_keeps_legacy_origin_events_and_date_filter, test_getall_hides_auto_event_the_user_corrected, test_getdetail_joins_arrivals_with_pick_and_station, test_getdetail_of_hidden_or_unknown_event_is_404 lulus (F-03) | Lulus |

## 5.8 Data Live (LIVE)

Acuan: FSD Kebutuhan Fungsional no. 6 Pemantauan Live dan no. 10 Fallback Kredit.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-LIVE-01 | Pantau Beranda, Stasiun, dan Trace dengan stasiun live aktif | Waveform stasiun live diterima dan ditampilkan real-time; status stasiun Online | e2e "FT-LIVE-01 at least one live station is online (waveform within its expiry)" lulus (server riset-01, 11 Desember 2026); Gambar 14 dan Gambar 15. Pembentukan event dari gempa nyata bergantung pada kejadian gempa dan akurasi deteksi, dicatat sebagai batasan (bab Kesimpulan) | Lulus |
| FT-LIVE-02 | Kuras kredit lalu top-up | Fallback low bertanda degraded; top-up memulihkan | e2e "exhausted organization runs on a fallback lane", "top-up restores the chosen pipeline" lulus; test_credit_guard_switches_to_fallback_and_back lulus | Lulus |

## 5.9 Keamanan Fungsional (SEC)

Acuan: FSD Kebutuhan Konfigurasi Sistem bagian Security no. 1 s.d. 22.

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-SEC-01 | Viewer org B membuka run org A | 403/404 | e2e "other organization cannot open a run" lulus; test_org_admin_sees_only_their_members lulus | Lulus |
| FT-SEC-02 | WebSocket/Socket.IO tanpa token; waveform stasiun org lain | Koneksi ditutup 4401; data org lain tidak dikirim | test_socket_without_token_is_closed_with_4401, test_socket_streams_only_visible_messages, test_waveform_socket_sees_only_enabled_org_stations lulus | Lulus |
| FT-SEC-03 | Akses tiap route tanpa token, dengan token kedaluwarsa, dan dengan role kurang | 401/403 | test_every_route_requires_auth, test_open_endpoints_reject_anonymous, test_viewer_is_read_only, test_expired_local_token_is_rejected lulus; e2e "API without token answers 401", "viewer cannot change the pipeline" lulus | Lulus |
| FT-SEC-04 | Unggah traversal.zip dan zip berisi symlink | Ditolak: nama file tidak aman / symlink | test_zip_path_traversal_is_rejected, test_broken_and_unsafe_zips_are_rejected, test_zip_with_a_symlink_is_rejected lulus | Lulus |
| FT-SEC-05 | 20 kali login salah dari satu IP | HTTP 429 setelah batas | Pemeriksaan nginx "FT-SEC-05 login rate limit answers 429" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-SEC-06 | Periksa header respons web | nosniff, X-Frame-Options, CSP, Referrer-Policy, Permissions-Policy; versi nginx tersembunyi | Pemeriksaan nginx "FT-SEC-06 header" X-Content-Type-Options, X-Frame-Options, Content-Security-Policy, Referrer-Policy, Permissions-Policy dan "FT-SEC-06 server version hidden" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-SEC-07 | Akses /record-api/ tanpa token | 401/403 dari auth_request | test_auth_check_for_nginx lulus; pemeriksaan nginx "FT-SEC-07 record-api without token refused" lulus (server riset-01, 11 Desember 2026) | Lulus |
| FT-SEC-08 | Request lintas-origin; error tak tertangani dan kegagalan layanan | Tanpa header CORS untuk origin lain; 500 INTERNAL_ERROR dengan pesan generik, tanpa teks exception | test_cross_origin_requests_get_no_cors_grant, test_unhandled_error_hides_internal_detail, test_reset_password_failure_hides_internal_detail, test_service_errors_hide_exception_text lulus | Lulus |
| FT-SEC-09 | Feed public-api (autogempa, gempa terkini) saat ada event sandbox | Hanya event live; DB kosong memberi data kosong, bukan error | test_feeds_skip_sandbox_events, test_empty_feed_returns_none, test_auto_gempa_reads_flat_event_and_prefers_mlv, test_empty_db_gives_no_data_instead_of_error lulus | Lulus |

## 5.10 UAM User Access Matrix

Acuan: FSD User Access Matrix (UAM).

| ID | Skenario dan Langkah | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| FT-UAM-01 | viewer membuka AI Pipeline dan Workbench | Kontrol nonaktif; menu dan halaman Workbench tidak dapat dibuka | test_viewer_is_read_only lulus; Playwright pratinjau: viewer tidak dapat membuka `/workbench`; Gambar 9 | Lulus |
| FT-UAM-02 | operator mengelola anggota | Ditolak | test_operator_cannot_manage_members lulus | Lulus |
| FT-UAM-03 | org_admin mengubah katalog stasiun bersama | Ditolak | test_org_admin_cannot_edit_shared_catalog lulus | Lulus |
| FT-UAM-04 | Selain superadmin membuka daftar semua user atau menetapkan stasiun user | Ditolak | test_user_list_is_superadmin_only, test_only_superadmin_assigns_stations lulus | Lulus |

# 6. Catatan di Luar Cakupan FSD

Butir berikut berasal dari Security Requirement Checklist, bukan dari FSD, sehingga tidak dihitung dalam persentase kelulusan. Hasil pengujian dicantumkan apa adanya sebagai dasar tindak lanjut.

| ID | Butir Security Checklist | Hasil Pengujian | Status | Tindak Lanjut |
|---|---|---|---|---|
| NC-01 | Pemindaian dependensi dan SAST (pip-audit, npm audit, bandit) | Kerentanan dependensi ditemukan (antara lain `starlette`, `pydantic`, `python-jose`, `socket.io-client`) dan temuan bandit; rincian di Security Requirement Checklist bab Hasil Pemindaian Otomatis | Gagal | Naikkan versi paket sesuai rekomendasi dokumen keamanan |
| NC-02 | OWASP ZAP baseline, Trivy, gitleaks, pip-audit image `api`/runner/worker AI | Butuh Docker di server rilis | Tidak dapat diuji | Jalankan perintah di Security Requirement Checklist bab Pemindaian yang Dijalankan di Server |

# 8. Kesimpulan

Dari 63 kasus uji, 53 lulus (84,1%), 0 gagal, dan 10 tidak dapat diuji. Fungsi inti Seisra berjalan sesuai FSD: autentikasi dengan penguncian login, kebijakan password, dan logout otomatis; organisasi dan log audit; plan, kredit, dan invoice; AI Pipeline; stasiun; Workbench; isolasi data; RBAC; dan fallback kredit.

Sepuluh kasus "Tidak dapat diuji" membutuhkan lingkungan server: Keycloak nyata (FT-AUTH-04, FT-ORG-05), FDSN dan arsip live (FT-WB-02, FT-WB-03), gempa live (FT-LIVE-01), pemeriksaan HTTP melalui nginx (FT-SEC-05 s.d. 07), serta e2e dengan perbaikan Association (FT-WB-09, FT-RES-03). Perbaikan temuan F-01 sudah ada di kode dengan bukti tes unit dan replay offline, tetapi belum dikonfirmasi di server. Kasus tersebut diselesaikan dengan menjalankan `sh tests/server/run_server_tests.sh e2e`, `sh tests/server/http_checks.sh http://localhost:<WEB_PORT>`, dan uji Keycloak sesuai docs/keycloak-integration.md §5, lalu dokumen ini diperbarui.

# 9. Lampiran: Bukti Pengujian

Tangkapan layar hasil pengujian antarmuka (UI). Bukti pengujian API berupa kode status dan pesan respons tercantum pada kolom Hasil Aktual. Tangkapan layar diambil dari mode pratinjau dengan data contoh (`scripts/capture_docs.py`), bukan dari server produksi.

![Gambar 1. FT-AUTH-01, FT-AUTH-02 Halaman login dengan link Daftar](img/login-light.png)

![Gambar 2. FT-ORG-04 Beranda organisasi dengan kartu Plan & Kredit](img/home-light.png)

![Gambar 3. FT-PLAN-04 Banner kredit habis dan mode fallback](img/home-degraded-light.png)

![Gambar 4. NFR6 Tampilan ponsel](img/home-phone.png)

![Gambar 5. FT-PLAN-01 Plan dan Kredit](img/config-plan-light.png)

![Gambar 6. FT-PIPE-01 AI Pipeline](img/config-pipeline-light.png)

![Gambar 7. FT-WB-04, FT-RES-01 Perbandingan dua run dengan badge tier](img/workbench-run-light.png)

![Gambar 8. FT-ORG-01 Anggota dan undangan](img/config-user-light.png)

![Gambar 9. FT-UAM-01 AI Pipeline untuk viewer](img/config-pipeline-viewer-light.png)

![Gambar 10. FT-STA-05 Stasiun dan status](img/config-station-light.png)

![Gambar 11. NFR6 Tema gelap](img/workbench-dark.png)

![Gambar 12. FT-ORG-07 Log Audit organisasi](img/config-audit-light.png)

![Gambar 13. FT-PLAN-08 Invoice siap cetak](img/invoice-print-light.png)

![Gambar 14. FT-LIVE-01 Trace waveform stasiun live](img/trace-light.png)

![Gambar 15. FT-LIVE-01, FT-STA-05 Peta status stasiun](img/stations-light.png)
