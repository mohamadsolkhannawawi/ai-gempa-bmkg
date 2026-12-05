---
template: Template Security Requirement.docx
file: Security-Requirement-Seisra-v1.0.docx
judul: Security Requirement Checklist
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 05 Desember 2026
---
# Pendahuluan

Dokumen ini menilai pemenuhan persyaratan keamanan Seisra terhadap checklist resmi. Penilaian dibuat dari kode sumber pada commit `fed04b6` (5 Desember 2026), konfigurasi deployment (`compose.yaml`, `web/nginx.conf`, `.env.example`), pengujian otomatis, dan pemindaian lokal. Nilai yang tidak dapat dibuktikan dari kode atau hasil uji dinilai tidak terpenuhi.

Seisra mendukung dua mode autentikasi (`AUTH_PROVIDER`): **local** (username/password milik aplikasi, token JWT HS256) dan **oidc** (Keycloak milik divisi lain, token RS256, PRD D11). Bila suatu butir dipenuhi berbeda di kedua mode, Remarks menyebutkan keduanya.

Template tidak memuat legenda kolom **R**. Dokumen ini memakai nilai berikut:

| Nilai R | Arti |
|---|---|
| Y | Terpenuhi, dengan bukti di Remarks |
| S | Sebagian terpenuhi; kekurangan disebut di Remarks |
| T | Tidak terpenuhi |
| N/A | Tidak berlaku untuk sistem ini |

# Requirement Checklist

## 1. Persyaratan User Authentication

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Sistem harus menyediakan aturan password berikut : | S | Rincian di bawah. |
| | Menyimpan kata sandi dalam bentuk terenkripsi di dalam sistem | Y | Hash satu arah ber-salt PBKDF2-SHA256 (passlib): `services/api/services/user_service.py:35`, `utils/util.py:15`. Token undangan dan verifikasi email disimpan sebagai SHA-256 (`routes/org_routes.py:40`). Mode oidc: password disimpan Keycloak. |
| | Password tidak muncul di layar ketika diketikkan | Y | Semua input password memakai `type="password"`: `login-form.vue:29`, `account-view-page.vue:75-80`, `signup-page.vue:40`, `accept-invite-page.vue:44-45`. |
| | Sistem dapat melakukan perubahan password sesuai aturan yang ditetapkan | S | `PUT /user/updatepassword` memeriksa password lama dan panjang minimum 8 (`user_service.py:130-134`, `org_routes.py:71`); reset admin memaksa ganti password (`must_change_password`). Belum ada aturan kompleksitas. Keycloak uji: `passwordPolicy` hanya `length(8)`. |
| | Menyimpan history password setidaknya 3 password terakhir | T | Mode local tidak menyimpan riwayat password. Realm Keycloak uji tidak memasang `passwordHistory` (`deploy/keycloak/realm-seisra.json:14`). |
| | Terdapat peringatan ketika terjadi kegagalan memasukkan password lebih dari 3 kali | S | Mode oidc: brute-force protection Keycloak aktif (`realm-seisra.json:10`). Mode local: tidak ada penghitung kegagalan; setiap kegagalan menjawab 401 `INVALID_CREDENTIALS`. |
| | Ketika password gagal di input melebihi jumlah maksimal kesalahan, sistem memberikan waktu tunggu sebelum password dapat di input kembali. | S | nginx membatasi `/api/v1/user/login` 10 permintaan/menit per IP, burst 5, lalu 429 (`web/nginx.conf:18-19,48-49`). Mode oidc: waktu tunggu brute-force Keycloak. Mode local belum punya penguncian per akun. |
| b. | Audit trail harus diimplementasikan untuk me-log proses sign-on  / user. | S | Access log nginx (IP, path, status) dan uvicorn mencatat setiap `POST /user/login`. Mode oidc menyimpan `last_login_at` (`auth/oidc.py:130`). Belum ada log sign-on khusus berisi user ID dan hasil; log middleware API nonaktif (`controller_api.py:124`); event login Keycloak belum diaktifkan di realm. |
| c. | Passwords harus terenkripsi ketika dikirim melalui jaringan. | S | Container web melayani HTTP port 80; TLS ditangani reverse proxy di depannya. HSTS masih dikomentari sampai TLS aktif (`web/security-headers.conf`). Keycloak `sslRequired: external`. |
| d. | Passwords tidak boleh tersimpan di dalam memory sistem setelah diproses | S | Backend memakai password hanya sebagai variabel lokal request, tidak menyimpan atau me-log-nya, dan respons login hanya berisi token. Browser tidak menyimpan password; mode oidc menyimpan token di memori (`web/src/auth/index.ts`). Penghapusan memori tidak dapat dijamin di Python. |

## 2. Persyaratan Kerahasiaan Informasi

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Penanganan informasi pada sistem seperti klasifikasi dan pelabelan informasi harus sesuai dengan ketentuan yang berlaku | S | Data diberi label organisasi (`org_ids`, `org_id`) dan asal (`source: live/sandbox`) (DESIGN §3.3). Dokumen rilis berklasifikasi "Rahasia". Belum ada skema klasifikasi data formal di aplikasi. |
| b. | Database harus diproteksi agar tidak dapat diakses, dilihat, di copy oleh pihak yang tidak berwenang. | S | MongoDB, Redis, dan Kafka tidak membuka port ke host (`compose.yaml`). Setiap query API difilter organisasi lewat `auth.org_filter`/`auth.scope.scoped`. Kekurangan: MongoDB tanpa autentikasi; jaringan compose bukan `internal: true`; `public-api` (port 38007) adalah feed publik tanpa auth, hanya berisi event live (sandbox disaring). |
| c. | Informasi sensitif yang dikirimkan melalui jaringan harus diproteksi agar informasi tidak dicuri.  Misal menggunakan password, enkripsi, dsb | S | Token Bearer di header; mode oidc memakai Authorization Code + PKCE S256 (`web/src/auth/index.ts:52`). CSP, `X-Frame-Options`, dan `nosniff` aktif. Enkripsi transport bergantung pada TLS reverse proxy; trafik internal (Kafka `PLAINTEXT`, Mongo, Redis) tidak terenkripsi. |

## 3. Persyaratan Access Control

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Sistem harus merekam tanggal dan waktu terakhir user mengakses sistem. | S | Mode oidc: `last_login_at` diperbarui saat sinkronisasi user, paling lama tiap 60 detik (`auth/oidc.py:115-130`). Mode local tidak mencatatnya. |
| b. | Sistem secara otomatis harus menginisiasi log off ketika dalam masa idle | S | Mode oidc: SSO idle 30 menit, access token 5 menit (`realm-seisra.json:11-12`). Mode local: token berlaku 24 jam (`user_service.py:32`), cookie 1 hari, tanpa idle timeout. |
| c. | Sistem harus mengunci/mendisable akun user setelah kegagalan logon yang berkali-kali | S | Mode oidc: `bruteForceProtected: true`. Mode local: tidak ada penguncian otomatis; hanya rate limit per IP. Admin dapat menonaktifkan akun (`is_active`), dan token akun nonaktif langsung ditolak (`auth/__init__.py:74`). |

## 4. Persyaratan Application Control

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Pengendalian input data dan validasi | Y | Rincian di bawah. |
| | Harus ada cek validasi input data seperti cek format data; tidak ada duplikasi data; ada highlight terhadap nilai (value) data yang tidak ditemukan. | Y | Stasiun divalidasi `_clean` (`station_org_routes.py:61`). Pratinjau impor mengembalikan `valid[]`, `duplicates[]`, `errors[{row, message}]`. Unggahan melaporkan `unknown_stations[]`. `username` unik (`scripts/ensure_indexes.py:38`). |
| b. | Authorisation | S | Rincian di bawah. |
| | Sistem harus menerapkan segregasi antara input dan otorisasi di dalam sistem. | Y | Matriks izin empat role (DESIGN §2.2). Invoice dibuat org_admin; hanya superadmin yang menandai lunas (`billing_service.mark_invoice`). Viewer hanya baca (`auth/__init__.py:96-102`). |
| | Rekaman/record harus dikunci selama proses otorisasi. | S | Quote berisi `catalog_version` dan `expires_at` (`QUOTE_EXPIRED`, `CATALOG_CHANGED`). Invoice hanya berpindah dari `pending` (`INVOICE_NOT_PENDING`); satu quote satu invoice (`DUPLICATE`). Tidak ada kunci record umum. |
| | Sistem harus memungkinkan untuk memberlakukan otorisasi ganda untuk posting transaksi keuangan. | T | Pelunasan invoice ditandai satu superadmin tanpa persetujuan kedua. Payment gateway di luar lingkup rilis. |
| c. | Kelengkapan dan Akurasi | S | Rincian di bawah. |
| | Pada key field, perlu ada proses validasi dan edit misal, ketika memasukkan tanggal perlu ada proses validasi. | Y | Rentang FDSN, durasi data 30 detik sampai 24 jam, dan snapshot maks. 60 menit divalidasi (`run_service.source_station_hours`). Koordinat divalidasi rentang. `ObjectId` tidak valid ditolak. |
| | Rincian dari rekaman/record lama dan rekaman/record yang baru setelah perubahan harus dijaga dalam sistem. | S | Profil pipeline lama disimpan sebagai versi, dan `subscription_events` mencatat `from`/`to` (`pipeline_service.py:126-158`). `credit_ledger` append-only. Perubahan anggota dan stasiun menimpa data tanpa riwayat. |
| d. | Data Processing Controls | Y | Rincian di bawah. |
| | Setiap transaksi memiliki identifikasi yang unik | Y | `run_id`, `upload_id` (`secrets.token_hex`), `quote_id`, nomor invoice `INV-YYYYMM-xxxxxx` (`billing_service.py:284`), `ref` ledger, dan `_id` Mongo. |
| | Pada seluruh key fields perlu ada pengecekan limit data. Misal, untuk input data berbentuk nomor perlu ada batasannya (1-999), dsb | Y | Lintang ±90, bujur ±180; 1–50 stasiun per run; unggahan maks. 200 MB dan 2.000 entri zip (`run_service.py:16-17`); impor maks. 500 baris; stasiun fallback maks. 5; nama org 2–120 karakter; top-up kelipatan 10.000. |

## 5. Persyaratan Audit Trail

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Berdasarkan jejak audit, dimungkinkan untuk merekonstruksi urutan peristiwa aktual, seperti: | S | Jejak tersedia untuk transaksi kredit, plan, pipeline, invoice, dan run Workbench. Rincian di bawah. |
| | Event ketika entry/input | S | `subscription_events` (`type`), `credit_ledger` (`type`), `analysis_runs`, dan `invoices`. Perubahan anggota dan stasiun tidak tercatat. |
| | Tanggal dan waktu terjadinya | Y | Field `at`, `created_at`, `marked_at`, dan `finished_at` dalam UTC (DESIGN §3.3). |
| | Program aplikasi / modul yang bersangkutan | S | Tersirat dari koleksi dan `kind: live/workbench` ledger; tidak ada field modul umum. |
| | Nomor urut transaksi | S | Versi profil pipeline berurutan; nomor invoice unik tetapi acak; tidak ada nomor urut global. |
| | Pengguna yang terlibat | S | `actor_id`, `created_by`, `marked_by`, `invited_by`, `updated_by`. Pemakaian kredit live dicatat sebagai proses sistem. |
| | Nama objek data yang bersangkutan | S | `org_id`, `ref`, `run_id`, dan `quote_id` pada catatan terkait. |
| | Terminal ID dimana event terjadi | S | IP klien hanya tercatat di access log nginx, tanpa user ID. Catatan audit di MongoDB tidak menyimpan IP. |
| b. | Semua akses ke sistem, termasuk Administrator Sistem harus di rekam/logged. | S | Setiap request tercatat di access log nginx (container `web`) dan uvicorn (container `api`, rotasi 3 × 50 MB, `compose.yaml:16-18`). Log tersebut tidak memuat identitas user. Container `web` belum diberi batas rotasi log. |
| c. | Informasi yang ditangkap dalam log harus mencakup: | S | Rincian di bawah. |
| | User ID | S | Ada pada catatan transaksi (lihat 5.a), tidak ada pada access log. |
| | Semua transaksi dibuat / diubah / dihapus | S | Plan, pipeline, invoice, ledger, dan run tercatat. Hapus run, ubah role, dan ubah stasiun tidak tercatat. |
| | Tanggal dan waktu pembuatan / amandemen / penghapusan | S | Tersedia untuk catatan pada butir di atas (UTC). |
| | Perubahan dibuat ke sistem | S | `pricing_catalog` memiliki `version`, `updated_by`, `updated_at` (`billing_routes.py:243`); profil pipeline berversi; model card memiliki `registered_by`. Perubahan plan admin tidak berversi. |
| d. | Semua file jejak audit harus dilindungi untuk memastikan bahwa amandemen atau penghapusan tidak diperbolehkan. | S | Kode tidak pernah mengubah atau menghapus `credit_ledger` dan `subscription_events` (diverifikasi dengan grep). Perlindungan belum ditegakkan di level database. |
| e. | Sistem harus menangkap dan melaporkan semua: | S | Rincian di bawah. |
| | Akses tidak sah ke file dan perintah (commands) yang dilindungi | S | Ditolak 401/403 dan tercatat di access log. Laporan `/admin/alerts` hanya memuat temuan kepatuhan dan anomali ledger (`jobs/run.py:111`), bukan percobaan akses. |
| | Logon tidak valid yang mencoba mengakses sistem | S | Login gagal tercatat sebagai 401/429 di access log. Belum ada laporan login gagal di aplikasi atau event Keycloak. |
| f. | Audit Trail tidak dapat dimodifikasi/dihapus bahkan oleh administrator sekalipun. | T | Administrator database dapat mengubah koleksi MongoDB. Tidak ada penyimpanan WORM atau rantai hash. |

## 6. Persyaratan Documentation

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Panduan pengguna harus tersedia untuk referensi pengguna aplikasi. | S | User Manual per role sedang disusun (PLAN_RILIS §5). Alur demo tersedia di `docs/DEMO.md`. |
| b. | Manual administrasi harus tersedia untuk administrator aplikasi. | S | `docs/local-development.md`, `docs/keycloak-integration.md`, komentar `.env.example`, dan `scripts/prune.sh`. Belum disatukan menjadi manual administrator. |
| c. | Manual Sistem Spesifikasi harus tersedia untuk pemilik aplikasi / sistem. | Y | `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN.md`, dan BRD v1.0 (`docs/deliverables/BRD.md`). |
| d. | Prosedur Operasi yang Didokumentasikan harus tersedia. | S | Menjalankan dan men-deploy stack (`docs/local-development.md`) serta retensi data (`scripts/prune.sh`). Belum ada SOP backup, pemulihan, dan insiden. |

## 7. Persyaratan Report/Laporan

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Laporan dan formulir diberi nomor dengan benar dan urutannya diperhitungkan. | S | Invoice bernomor unik `INV-YYYYMM-xxxxxx`, tetapi bagian akhirnya acak sehingga urutan tidak dapat diperiksa. Dokumen rilis bernomor versi. |
| b. | Semua laporan dan formulir harus diklasifikasikan dan di katalogkan dengan benar sehingga tidak ada keraguan mengenai isi, periode, asal, tujuan dan tingkat kerahasiaannya. | S | Dokumen rilis memuat Informasi Dokumen (nama file, tanggal, versi, klasifikasi). Laporan di aplikasi (invoice, pemakaian kredit) memuat periode dan organisasi tetapi tanpa label kerahasiaan. |
| c. | Waktu dan tanggal berikut ini harus tersedia dalam laporan: | S | Rincian di bawah. |
| | Transaksi dikonfirmasi | Y | Invoice `marked_at`, run `finished_at`, dan ledger `at`. |
| | Pencetakan laporan | T | Aplikasi tidak menghasilkan laporan cetak bertanggal cetak. |
| d. | Terdapat laporan perubahan / penghapusan transaksi / catatan. | S | Riwayat pemakaian kredit (`GET /billing/usage`), daftar invoice, dan alert ledger tersedia. Riwayat `subscription_events` dan penghapusan run belum ditampilkan sebagai laporan. |

## 8. Persyaratan Backup dan Recovery

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Harus ada penjadwalan backup and recovery dari sistem. | T | Tidak ada job backup MongoDB atau arsip waveform di `compose.yaml` maupun `scripts/`. Yang terjadwal hanya penghapusan retensi (`scripts/prune.sh`, `ARCHIVE_RETENTION_DAYS`, `DB_PICKS_RETENTION_DAYS`). |
| b. | Pemulihan data harus diuji untuk memastikan ketersediaan data untuk sistem. | T | Belum ada uji pemulihan. |
| c. | Backup yang dilakukan pada disk, kaset atau media portabel harus disimpan. Akses ke backup ini harus dikontrol dan dibatasi hanya untuk staf yang berwenang. | T | Belum ada backup. Data hanya ada di volume Docker `mongo-data` dan `archive` pada satu host. |

# Hasil Pemindaian Otomatis

Pemindaian dijalankan lokal pada 5 Desember 2026 (Windows, commit `fed04b6`).

| Alat | Versi | Cakupan | Hasil | Tindak Lanjut |
|---|---|---|---|---|
| pip-audit | Rilis terbaru via uvx 0.12.15 | `services/archiver`, `fdsn`, `public-api`, `record-stream` | Masing-masing 8 kerentanan unik di 4 paket: `starlette` 0.50.0 (5, perbaikan ≥ 1.3.1), `pydantic` 1.10.10 (CVE-2024-3772, perbaikan 1.10.13), `python-jose` 3.5.0 (1) dan `ecdsa` 0.19.2 (1), keduanya belum punya versi perbaikan. | Naikkan `pydantic` ke ≥ 1.10.13 dan `fastapi`/`starlette`. Ganti `python-jose` dengan PyJWT. |
| pip-audit | Rilis terbaru via uvx 0.12.15 | `services/flusher` | 4 kerentanan unik: `kafka-python` 2.0.2 (2, perbaikan 2.3.2), `python-dotenv` 1.0.1 (1, perbaikan 1.2.2), `pydantic` 1.10.10 (1). | Naikkan ketiga paket. |
| pip-audit | Rilis terbaru via uvx 0.12.15 | `services/api` | Gagal resolusi di Windows: `uvloop` tidak dapat di-build. Ulangan tanpa `uvloop` dihentikan karena memori host habis. Paket yang sama (`pydantic` 1.10.10, `python-jose`, `fastapi`) dipakai, sehingga temuan di atas kemungkinan berlaku. | Jalankan ulang di Linux/container. |
| pip-audit | — | `services/runner`, `services/seedlink`, `ai/*` | Belum selesai; proses dihentikan karena memori host habis. | Jalankan ulang di server. |
| bandit | 1.9.4 | `services/`, `ai/` (159 file, 12.640 baris) | Non-tes: 1 high, 9 medium, 12 low. File tes: 285 low (`assert`). | Lihat rincian di bawah. |
| npm audit `--omit=dev` | npm 11.16.0 (Node 24.18.0) | `web/` dependensi produksi | 3 high (`socket.io-client` → `engine.io-client` → `ws` 8.0.0–8.22.2, DoS pong). | Naikkan `socket.io-client`; perbaikan tersedia. |
| npm audit (penuh) | npm 11.16.0 (Node 24.18.0) | `web/` semua dependensi (602 paket) | 20: 1 critical (`cross-spawn`), 4 high (`vite`, `ws`, dll.), 15 moderate (`eslint`, `minimatch`, dll.). | Dependensi build/dev; tidak masuk image produksi. Jalankan `npm audit fix`. |
| detect-secrets | 1.5.0 | Repo tanpa `node_modules`, `AI-TEWS`, `tews-ui-vue`, `audit-*`, `samples` | 20 temuan; tidak ada rahasia nyata di file ter-commit. | File `.env*` yang terdeteksi di-ignore git. Sisanya placeholder, contoh kode, dan nilai tes. |

Rincian bandit (kode non-tes):

| Temuan | Lokasi | Penilaian |
|---|---|---|
| B201 Flask `debug=True` (high) | `ai/p-pick/service/pick_service.py:194` | Hanya di blok `__main__`; image memakai gunicorn. Hapus untuk kebersihan. |
| B307 `eval` (medium) | `services/fdsn/fdsn_scheduler.py:128-129` | Mengevaluasi `str(list)` dari dokumen stasiun. Saat ini aman karena isinya repr daftar string, tetapi tetap rapuh. Ganti dengan `ast.literal_eval`. |
| B310 `urlopen` (medium) | `services/api/routes/station_org_routes.py:318` | Skema dibatasi http/https dan host privat diblokir (`_public_host`). Redirect ke host privat belum dicegah. |
| B104 bind `0.0.0.0` (medium, 6) | Server API, WebSocket, FDSN, public-api, record-stream | Wajar di dalam container. |
| B105/B110/B311/B405 (low, 12) | Berbagai | Nama variabel mirip password, `try/except/pass`, `random`, dan impor XML. Tidak berisiko langsung. |

# Pengujian Keamanan Fungsional

Bukti pytest diambil dari `services/api/tests/` (seluruh 102 tes API lulus pada 5 Desember 2026, Python 3.10, termasuk 73 tes terkait keamanan) dan `services/public-api/tests/` (2 tes). Bukti e2e diambil dari `tests/server/e2e_check.py`, yang dijalankan di server pada 5 Desember 2026.

| ID | Skenario | Hasil yang Diharapkan | Bukti | Status |
|---|---|---|---|---|
| ST-01 | Endpoint API dipanggil tanpa token | 401 | `test_route_auth.py::test_every_route_requires_auth`, `::test_open_endpoints_reject_anonymous`; e2e "API without token answers 401" | Lulus |
| ST-02 | Membuka run Workbench milik organisasi lain | 403/404 | e2e "other organization cannot open a run" | Lulus |
| ST-03 | Viewer mengubah pipeline atau data | 403 | `test_org_access.py::test_viewer_is_read_only`; `test_pricing_pipeline.py::test_apply_rejects_tier_above_plan_and_operator`; e2e "viewer cannot change the pipeline" | Lulus |
| ST-04 | WebSocket tanpa token | Koneksi ditutup 4401 | `test_websocket_access.py::test_socket_without_token_is_closed_with_4401` | Lulus |
| ST-05 | Waveform stasiun organisasi lain | Tidak dikirim | `test_oidc_auth.py::test_waveform_socket_sees_only_enabled_org_stations`; `test_websocket_access.py::test_socket_streams_only_visible_messages` | Lulus |
| ST-06 | Zip berisi path traversal atau symlink | 400 `VALIDATION_ERROR` | `test_lanes_jobs_runs.py::test_zip_path_traversal_is_rejected`; `test_samples.py::test_broken_and_unsafe_zips_are_rejected` | Lulus |
| ST-07 | Unggahan format salah atau rusak | 400 | `test_samples.py::test_broken_and_unsafe_zips_are_rejected[invalid.zip]` | Lulus |
| ST-08 | Login berulang dari satu IP | 429 setelah 10/menit + burst 5 | Konfigurasi `web/nginx.conf:18,49`; uji `tests/server/http_checks.sh` | Belum diuji (menunggu run server) |
| ST-09 | Username tidak ada vs password salah | Pesan dan kode sama (401 `INVALID_CREDENTIALS`) | `test_user_auth.py::test_login_rejects_wrong_password`, `::test_login_rejects_unknown_user_and_disabled_account` | Lulus |
| ST-10 | Token OIDC dengan `aud`/`iss` salah, `alg` HS256 atau `none` | 401 | `test_oidc_auth.py::test_wrong_audience_issuer_or_expired_token_is_rejected`, `::test_hs256_and_unsigned_tokens_are_rejected` | Lulus |
| ST-11 | Token kedaluwarsa | 401 | `test_oidc_auth.py::test_wrong_audience_issuer_or_expired_token_is_rejected` (mode oidc). Mode local: `exp` diperiksa `jose.jwt.decode`, belum ada tes khusus. | Lulus (oidc) |
| ST-12 | Akun dinonaktifkan atau organisasi dibekukan | 401/403 | `test_oidc_auth.py::test_user_deactivated_in_the_app_is_rejected`; `test_org_access.py::test_frozen_org_is_locked_out` | Lulus |
| ST-13 | Uji koneksi stasiun ke host internal (SSRF) | Ditolak | `test_billing_stations.py::test_connection_test_blocks_internal_hosts` | Lulus |
| ST-14 | Hasil sandbox tampil di tampilan live | Tidak tampil | `test_lanes_jobs_runs.py::test_sandbox_results_stay_out_of_live_views` | Lulus |
| ST-15 | Feed publik `/autogempa`, `/gempaterkini` dengan event sandbox lebih baru | Hanya event live | `services/public-api/tests/test_live_only.py::test_feeds_skip_sandbox_events` | Lulus |
| ST-16 | Error tak tertangani dan reset password gagal | 500 `INTERNAL_ERROR` tanpa detail internal | `test_security_hardening.py::test_unhandled_error_hides_internal_detail`, `::test_reset_password_failure_hides_internal_detail` | Lulus |
| ST-17 | Permintaan dari origin lain | Tanpa header `Access-Control-Allow-Origin` | `test_security_hardening.py::test_cross_origin_requests_get_no_cors_grant` | Lulus |

# Pemindaian yang Dijalankan di Server

Pemindaian berikut membutuhkan Docker dan dijalankan di server rilis oleh pihak yang berwenang. `<WEB_URL>` adalah URL web Seisra.

| Alat | Perintah | Status |
|---|---|---|
| OWASP ZAP baseline | `docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t <WEB_URL> -r zap-baseline.html` | Belum dijalankan |
| Trivy (image) | Untuk setiap image dari `docker compose config --images`: `docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:latest image --severity HIGH,CRITICAL <image>` | Belum dijalankan |
| gitleaks (riwayat git) | `docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest detect --source /repo --redact` | Belum dijalankan |

# Risiko Residual dan Rekomendasi

| No | Risiko | Dampak | Rekomendasi |
|---|---|---|---|
| 1 | `public-api` (port 38007) tanpa auth; `/autogempa` dan `/gempaterkini` dahulu ikut membaca event `source: sandbox` | Hasil Workbench organisasi bocor ke feed publik | Diperbaiki: kedua feed hanya membaca event live (`services/public-api/repositories/auto_gempa_repo.py`, tes `services/public-api/tests/test_live_only.py`). Feed ini sengaja publik (event live dari stasiun publik); tutup port bila tidak dipakai. |
| 2 | Handler 500 dan reset/ganti password dahulu mengembalikan `str(exc)` | Detail internal bocor ke klien | Diperbaiki: pesan generik `INTERNAL_ERROR`, detail hanya di log server (`controller_api.py`, `user_service.py`, tes `test_security_hardening.py`). |
| 3 | CORS dahulu `allow_origins=["*"]` dengan `allow_credentials=True` | Origin mana pun dapat memanggil API dari browser | Diperbaiki: API hanya menerima origin sendiri; origin tambahan lewat `CORS_ORIGINS` (`controller_api.py`, tes `test_cross_origin_requests_get_no_cors_grant`). |
| 4 | Mode local: token di cookie yang dapat dibaca JavaScript, tanpa `Secure`, berlaku 24 jam (`web/src/auth/index.ts:21`, `user_service.py:32`) | Token dapat dicuri bila ada XSS | Pakai mode oidc di produksi, atau perpendek umur token. |
| 5 | HSTS dikomentari; container web hanya HTTP | Password dan token terbaca bila TLS tidak dipasang | Pasang TLS di reverse proxy, lalu aktifkan HSTS. |
| 6 | Keycloak compose memakai `start-dev` | Tidak layak produksi | Hanya untuk uji; produksi memakai Keycloak divisi terkait dengan TLS. |
| 7 | Kafka, MongoDB, dan Redis satu node tanpa autentikasi; jaringan compose bukan `internal: true` | Container yang disusupi dapat membaca atau mengubah semua data | Aktifkan auth Mongo/Redis, SASL Kafka, dan jaringan internal. |
| 8 | `/var/run/docker.sock` dipasang ke `seedlink` dan `archiver` (`compose.yaml:143,150`); flag `:ro` tidak membatasi Docker API | Penyusupan container berarti kendali penuh atas host | Ganti dengan variabel replika atau proxy socket yang dibatasi. |
| 9 | Tidak ada backup MongoDB dan arsip | Data hilang permanen bila disk rusak | Jadwalkan `mongodump` dan salinan arsip ke media terpisah; uji pemulihan. |
| 10 | Tidak ada log audit login dan perubahan anggota; jejak audit dapat diubah admin DB | Insiden sulit direkonstruksi | Tambah koleksi audit append-only (user, aksi, IP, waktu); aktifkan event Keycloak. |
| 11 | Dependensi Python tidak di-pin (`services/api/requirement.txt`); pip-audit menemukan `pydantic`, `starlette`, `python-jose`, dan `kafka-python` yang rentan | Build tidak dapat diulang; versi rentan masuk image | Pin versi, naikkan paket rentan, dan audit ulang tiap rilis. |
| 12 | `client_max_body_size 20m` di nginx, sedangkan batas unggahan API 200 MB (`web/nginx.conf:25`) | Unggahan lebih dari 20 MB ditolak 413 oleh nginx | Diperbaiki: `location = /api/v1/runs/upload` dengan batas 210 MB (`web/nginx.conf:38-46`). |
