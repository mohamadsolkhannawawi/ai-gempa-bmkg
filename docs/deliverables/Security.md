---
template: Template Security Requirement.docx
file: Security-Requirement-Seisra-v1.0.docx
judul: Security Requirement Checklist
topik: Platform Pipeline AI Seismik Modular
sistem: Seisra
versi: 1.0
tanggal: 06 Desember 2026
---
# Pendahuluan

Dokumen ini menilai pemenuhan persyaratan keamanan Seisra terhadap checklist resmi. Penilaian dibuat dari kode sumber pada commit `efbd145` (6 Desember 2026), konfigurasi deployment (`compose.yaml`, `web/nginx.conf`, `web/security-headers.conf`, `.env.example`, `deploy/keycloak/realm-seisra.json`), pengujian otomatis, dan pemindaian lokal. Butir yang tidak dapat dibuktikan dari kode atau hasil uji tidak dinilai terpenuhi. Butir yang hanya dapat dibuktikan di server rilis ditandai "menunggu eksekusi di server" beserta perintahnya.

Seisra mendukung dua mode autentikasi (`AUTH_PROVIDER`): **local** (username/password milik aplikasi, token JWT HS256; mode rilis saat ini) dan **oidc** (Keycloak milik divisi lain, token RS256, PRD D11). Bila suatu butir dipenuhi berbeda di kedua mode, Remarks menyebutkan keduanya.

Template tidak memuat legenda kolom **R**. Dokumen ini memakai nilai berikut:

| Nilai R | Arti |
|---|---|
| Y | Terpenuhi, dengan bukti di Remarks |
| S | Sebagian terpenuhi; kekurangan disebut di Remarks |
| T | Tidak terpenuhi |
| N/A | Tidak berlaku untuk sistem ini |

## Ringkasan Penilaian

Checklist memuat 60 baris bernilai (termasuk baris induk a., b., dan seterusnya).

| Nilai R | Penilaian 5 Desember 2026 (commit fed04b6) | Penilaian 6 Desember 2026 (commit efbd145) | Penilaian 11 Desember 2026 |
|---|---|---|---|
| Y | 12 | 42 | 48 |
| S | 41 | 17 | 12 |
| T | 7 | 1 | 0 |
| N/A | 0 | 0 | 0 |

Uji pemulihan backup (8.b) lulus di server rilis pada 11 Desember 2026, sehingga tidak ada lagi butir T.

# Requirement Checklist

## 1. Persyaratan User Authentication

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Sistem harus menyediakan aturan password berikut : | Y | Rincian di bawah. |
| | Menyimpan kata sandi dalam bentuk terenkripsi di dalam sistem | Y | Hash satu arah ber-salt PBKDF2-SHA256 (passlib): `services/api/services/user_service.py`, `services/api/utils/util.py`. Token undangan dan verifikasi email disimpan sebagai SHA-256 (`services/api/routes/org_routes.py`). Mode oidc: password disimpan Keycloak. |
| | Password tidak muncul di layar ketika diketikkan | Y | Semua input password memakai `type="password"`: `login-form.vue`, `account-view-page.vue`, `signup-page.vue`, `accept-invite-page.vue`. |
| | Sistem dapat melakukan perubahan password sesuai aturan yang ditetapkan | Y | Mode local: `PUT /user/updatepassword` memeriksa password lama lalu aturan `check_password_policy` (minimal 8 karakter, berisi huruf dan angka, tidak memuat username) yang juga berlaku untuk pendaftaran dan pembuatan user (`user_service.py`). Reset oleh admin memberi password sementara dengan `must_change_password`. Mode oidc: realm memakai `passwordPolicy` `length(8) and digits(1) and notUsername and passwordHistory(3)`. Tes: `test_security_controls.py::test_password_policy`, `::test_signup_uses_the_policy`, `::test_password_change_enforces_policy_and_history`. |
| | Menyimpan history password setidaknya 3 password terakhir | Y | Mode local: hash password lama disimpan di `password_history`; password baru ditolak bila sama dengan password saat ini atau 3 password sebelumnya (`user_service.change_password`). Mode oidc: `passwordHistory(3)` di realm. Tes: `test_password_change_enforces_policy_and_history`. |
| | Terdapat peringatan ketika terjadi kegagalan memasukkan password lebih dari 3 kali | Y | Mode local: kegagalan dihitung per username di `login_attempts`; mulai kegagalan ke-3 pesan login menyebut sisa percobaan sebelum akun dikunci (`user_service._login_failed`). Penghitung juga berjalan untuk username yang tidak ada, sehingga jawaban tidak membocorkan keberadaan akun. Mode oidc: brute-force protection Keycloak (`bruteForceProtected: true`); teks peringatan mengikuti tema login Keycloak. Tes: `test_security_controls.py::test_login_warns_then_locks`. |
| | Ketika password gagal di input melebihi jumlah maksimal kesalahan, sistem memberikan waktu tunggu sebelum password dapat di input kembali. | Y | Mode local: setelah 5 kegagalan akun dikunci 15 menit dan login menjawab 403 `ACCOUNT_LOCKED`; login berhasil mengosongkan penghitung. nginx juga membatasi `/api/v1/user/login` 10 permintaan/menit per IP, burst 5, lalu 429 (`web/nginx.conf`). Mode oidc: waktu tunggu brute-force Keycloak. Tes: `test_login_warns_then_locks`, `test_lock_expires_and_success_resets_counter`. |
| b. | Audit trail harus diimplementasikan untuk me-log proses sign-on user. | Y | Setiap login local (berhasil, gagal, dikunci, akun nonaktif, email belum terverifikasi) dicatat di koleksi `audit_log` dengan user, waktu UTC, IP, hasil, dan alasan, tanpa password (`services/api/utils/audit.py`, `user_service.py`). Catatan dapat dilihat di halaman Log Audit (`/config/audit`). Mode oidc: event login dan event admin Keycloak aktif (`eventsEnabled`, `adminEventsEnabled` di realm). Tes: `test_audit_chain_and_org_scoping`. |
| c. | Passwords harus terenkripsi ketika dikirim melalui jaringan. | S | Container `web` melayani HTTP port 80; TLS menjadi tugas reverse proxy publik di depannya dan tidak dapat diverifikasi dari repositori. HSTS disiapkan tetapi dikomentari sampai TLS aktif (`web/security-headers.conf`). Keycloak `sslRequired: external`. Prasyarat deployment: TLS di reverse proxy, lalu HSTS diaktifkan. |
| d. | Passwords tidak boleh tersimpan di dalam memory sistem setelah diproses | S | Backend memakai password hanya sebagai variabel lokal request, tidak menyimpan atau me-log-nya; detail audit membuang kunci yang memuat `password`, `token`, atau `secret` (tes `test_audit_record_never_raises_and_takes_forwarded_ip`). Respons login hanya berisi token. Browser tidak menyimpan password. Penghapusan memori secara eksplisit tidak dapat dijamin di Python. |

## 2. Persyaratan Kerahasiaan Informasi

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Penanganan informasi pada sistem seperti klasifikasi dan pelabelan informasi harus sesuai dengan ketentuan yang berlaku | Y | Skema klasifikasi empat kelas (Publik, Internal, Rahasia, Sangat rahasia) memetakan setiap koleksi data beserta pihak yang boleh membaca (`docs/security-operations.md` bagian 1). Data diberi label organisasi (`org_id`, `org_ids`) dan asal (`source: live/sandbox`). Laporan Log Audit dan Pemakaian 30 hari terakhir menampilkan label "Rahasia", periode, dan waktu tampil; invoice cetak berlabel "Rahasia — hanya untuk organisasi penerima". |
| b. | Database harus diproteksi agar tidak dapat diakses, dilihat, di copy oleh pihak yang tidak berwenang. | S | MongoDB, Redis, Kafka, `fdsn-api`, dan `public-api` tidak membuka port ke host; hanya container `web` yang dipublikasikan (`compose.yaml`). Setiap query API difilter organisasi lewat modul `services/api/auth/`. Kekurangan: MongoDB, Redis, dan Kafka tanpa autentikasi, dan jaringan compose bukan `internal: true`. |
| c. | Informasi sensitif yang dikirimkan melalui jaringan harus diproteksi agar informasi tidak dicuri.  Misal menggunakan password, enkripsi, dsb | S | Token Bearer di header; mode oidc memakai Authorization Code + PKCE S256 (`web/src/auth/index.ts`). API hanya menerima origin sendiri (`CORS_ORIGINS`). CSP, `X-Frame-Options`, dan `nosniff` aktif. Access log WebSocket dimatikan karena URL memuat token. Enkripsi transport bergantung pada TLS reverse proxy; trafik internal (Kafka `PLAINTEXT`, MongoDB, Redis) tidak terenkripsi. |

## 3. Persyaratan Access Control

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Sistem harus merekam tanggal dan waktu terakhir user mengakses sistem. | Y | Mode local: `last_login_at` diperbarui pada setiap login berhasil (`user_service.user_login_service`, tes `test_lock_expires_and_success_resets_counter`). Mode oidc: `last_login_at` diperbarui saat sinkronisasi user (`services/api/auth/oidc.py`). Setiap login juga tercatat di `audit_log`. |
| b. | Sistem secara otomatis harus menginisiasi log off ketika dalam masa idle | S | Dasbor logout otomatis setelah `VITE_IDLE_LOGOUT_MIN` menit (bawaan 30) tanpa input, dengan peringatan 1 menit sebelumnya dan jam aktivitas bersama antartab (`web/src/hooks/use-idle-logout.ts`). Waktu aktivitas terakhir disimpan di browser, sehingga membuka ulang browser setelah melewati batas idle langsung logout. Kekurangan mode local: token tetap berlaku 24 jam di sisi server; token yang tercuri dapat dipakai langsung ke API tanpa batas idle. Mode oidc: SSO idle 30 menit, access token 5 menit (realm). |
| c. | Sistem harus mengunci/mendisable akun user setelah kegagalan logon yang berkali-kali | Y | Mode local: penguncian 15 menit setelah 5 kegagalan (403 `ACCOUNT_LOCKED`), tercatat di `audit_log`. Mode oidc: `bruteForceProtected: true`. Admin juga dapat menonaktifkan akun (`is_active`), dan token akun nonaktif langsung ditolak. Tes: `test_login_warns_then_locks`, `test_oidc_auth.py::test_user_deactivated_in_the_app_is_rejected`. |

## 4. Persyaratan Application Control

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Pengendalian input data dan validasi | Y | Rincian di bawah. |
| | Harus ada cek validasi input data seperti cek format data; tidak ada duplikasi data; ada highlight terhadap nilai (value) data yang tidak ditemukan. | Y | Stasiun divalidasi `_clean` (`station_org_routes.py`); stasiun ganda ditolak 409 `DUPLICATE`. Pratinjau impor mengembalikan `valid[]`, `duplicates[]`, `errors[{row, message}]`. Unggahan melaporkan `unknown_stations[]`. Indeks unik untuk `username`, `invoices.quote_id`, `invoices.number`, dan `audit_log.seq` (`services/api/scripts/ensure_indexes.py`). |
| b. | Authorisation | S | Rincian di bawah. |
| | Sistem harus menerapkan segregasi antara input dan otorisasi di dalam sistem. | Y | Matriks izin empat role (DESIGN §2.2). Quote dan checkout invoice hanya untuk `org_admin` (superadmin ditolak 403); pelunasan hanya oleh superadmin; pembuat invoice tidak dapat menandainya (403 `SELF_APPROVAL`, `billing_service.mark_invoice`). Viewer hanya baca. Tes: `test_invoice_creator_cannot_mark_it`, `test_only_org_admin_can_quote_and_checkout`, `test_org_access.py::test_viewer_is_read_only`. |
| | Rekaman/record harus dikunci selama proses otorisasi. | Y | Quote terikat `catalog_version` dan `expires_at` (`QUOTE_EXPIRED`, `CATALOG_CHANGED`). Invoice tidak dapat diubah lewat API; status berpindah dari `pending` ke `paid`/`void` dalam satu update bersyarat, sehingga dua penandaan serentak tidak memberi kredit dua kali (`billing_service._settle`). Satu quote satu invoice (indeks unik `quote_id`). Tes: `test_concurrent_paid_marks_grant_credits_once`, `test_concurrent_checkout_of_one_quote_is_duplicate`. |
| | Sistem harus memungkinkan untuk memberlakukan otorisasi ganda untuk posting transaksi keuangan. | S | Jalur invoice memakai dua orang: `org_admin` membuat invoice, superadmin lain menandai lunas (`SELF_APPROVAL`). Kekurangan: superadmin dapat menetapkan plan langsung tanpa invoice lewat `PUT /admin/orgs/{id}` dengan `plan_id` (`billing_routes.update_org`, untuk plan kontrak) oleh satu orang; tindakan ini tercatat di `audit_log` (`admin.org_update`). |
| c. | Kelengkapan dan Akurasi | Y | Rincian di bawah. |
| | Pada key field, perlu ada proses validasi dan edit misal, ketika memasukkan tanggal perlu ada proses validasi. | Y | Rentang FDSN, durasi data 30 detik sampai 24 jam, dan snapshot maks. 60 menit divalidasi (`run_service`). Koordinat divalidasi rentang. `ObjectId` tidak valid ditolak. Parameter `before` audit log harus ISO 8601. |
| | Rincian dari rekaman/record lama dan rekaman/record yang baru setelah perubahan harus dijaga dalam sistem. | Y | Profil pipeline lama disimpan sebagai versi; `subscription_events` mencatat `from`/`to`; katalog harga berversi; `credit_ledger` append-only. Edit data stasiun (`station.update`), perubahan anggota (`org.member_update`), pengaturan organisasi (`org.settings_update`), organisasi (`admin.org_update`), dan plan (`admin.plan_update`) menyimpan nilai lama dan baru di `detail.changed` (`{"field": {"from": ..., "to": ...}}`). Tes: `test_audit_coverage.py`. |
| d. | Data Processing Controls | Y | Rincian di bawah. |
| | Setiap transaksi memiliki identifikasi yang unik | Y | `run_id`, `upload_id` (`secrets.token_hex`), `quote_id`, nomor invoice berurutan `INV-YYYY-000123` dari counter atomik (`billing_service.next_invoice_number`), `ref` ledger, `seq` audit log, dan `_id` MongoDB. Tes: `test_invoice_numbers_are_sequential`. |
| | Pada seluruh key fields perlu ada pengecekan limit data. Misal, untuk input data berbentuk nomor perlu ada batasannya (1-999), dsb | Y | Lintang ±90, bujur ±180; 1–50 stasiun per run; unggahan maks. 200 MB dan 2.000 entri zip (`run_service.py`); impor maks. 500 baris; stasiun fallback maks. 5; nama organisasi 2–120 karakter; top-up kelipatan 10.000; `limit` audit log 1–200. Tes: `test_upload_and_invite_limits.py::test_upload_over_the_size_limit_is_rejected`. |

## 5. Persyaratan Audit Trail

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Berdasarkan jejak audit, dimungkinkan untuk merekonstruksi urutan peristiwa aktual, seperti: | Y | Koleksi `audit_log` append-only dan berantai hash (`services/api/utils/audit.py`, DESIGN §3.3), ditambah `credit_ledger`, `subscription_events`, `analysis_runs`, dan `invoices`. Rincian di bawah. |
| | Event ketika entry/input | Y | Field `action` dan `result`: login, ganti/reset password, pendaftaran organisasi, undangan (buat, batal, terima), perubahan anggota dan pengaturan organisasi, perubahan stasiun (termasuk edit data), penerapan dan pengembalian pipeline, koreksi event, buat dan hapus run, checkout dan penandaan invoice, perubahan organisasi/plan/katalog oleh admin, pendaftaran model card, dan penyelesaian alert. Daftar lengkap di DESIGN §3.3. |
| | Tanggal dan waktu terjadinya | Y | Field `at` (UTC) pada `audit_log`; `created_at`, `marked_at`, `finished_at` pada catatan transaksi. |
| | Program aplikasi / modul yang bersangkutan | Y | Awalan `action` menunjukkan modul (`auth.`, `org.`, `station.`, `pipeline.`, `billing.`, `admin.`, `run.`); `object_type` menunjukkan jenis objek. |
| | Nomor urut transaksi | Y | `seq` unik dan naik satu per entri; `verify_chain` melaporkan celah urutan. Nomor invoice berurutan per tahun. |
| | Pengguna yang terlibat | Y | `actor_id` dan `actor_username`. Pemakaian kredit live dicatat sebagai proses sistem di `credit_ledger`. |
| | Nama objek data yang bersangkutan | Y | `object_type` dan `object_id` (mis. `invoice`, `user`, `station`, `pipeline_profile`). |
| | Terminal ID dimana event terjadi | Y | Field `ip`: IP klien yang diteruskan nginx (`X-Forwarded-For` ditimpa dengan `$remote_addr` setelah `real_ip` dari jaringan privat, `web/nginx.conf`). Tes: `test_audit_record_never_raises_and_takes_forwarded_ip`. |
| b. | Semua akses ke sistem, termasuk Administrator Sistem harus di rekam/logged. | S | Tindakan admin (`admin.*`, `billing.invoice_mark`) dan semua login tercatat di `audit_log`. Setiap request HTTP tercatat di access log nginx dan uvicorn (container `api`, rotasi 3 × 50 MB), tetapi tanpa identitas user. Setiap akses yang ditolak (403) tercatat di `audit_log` sebagai `access.denied` lengkap dengan pengguna dan endpoint. Log container `web` dirotasi 3 × 50 MB seperti layanan lain. Kekurangan: akses baca yang berhasil tidak dicatat per user; access log WebSocket sengaja dimatikan karena URL memuat token. |
| c. | Informasi yang ditangkap dalam log harus mencakup: | Y | Rincian di bawah. |
| | User ID | Y | `actor_id`/`actor_username` di `audit_log`; `created_by`, `marked_by`, `updated_by` di catatan transaksi. |
| | Semua transaksi dibuat / diubah / dihapus | Y | Lihat 5.a. Setiap endpoint yang membuat, mengubah, atau menghapus data tercatat di `audit_log`: endpoint utama dengan aksi sendiri (mis. `station.update`, `event.commit`, `run.create`, `admin.model_register`, `admin.alert_resolve`), dan penulisan lewat router lama sebagai `data.write` beserta metode dan path, tanpa isi request (`utils.audit.AuditedRoute`). Tes: `test_audit_coverage.py`. |
| | Tanggal dan waktu pembuatan / amandemen / penghapusan | Y | `at` (UTC) pada setiap entri audit, termasuk `run.delete` dan `station.delete`. |
| | Perubahan dibuat ke sistem | Y | Perubahan katalog harga (`admin.catalog_update`, versi katalog naik), plan (`admin.plan_update`), organisasi (`admin.org_update`), dan pipeline (`pipeline.apply`, profil berversi) tercatat. |
| d. | Semua file jejak audit harus dilindungi untuk memastikan bahwa amandemen atau penghapusan tidak diperbolehkan. | S | API tidak memiliki endpoint ubah atau hapus untuk `audit_log`, `credit_ledger`, dan `subscription_events`. Setiap entri audit menyimpan `prev_hash` dan `hash` (SHA-256), sehingga entri yang diubah atau dihapus terdeteksi oleh `verify_chain` (tes `test_audit_chain_and_org_scoping`). Superadmin dapat menjalankan pemeriksaan ini dari halaman Log Audit (tombol **Periksa integritas**, `GET /admin/audit/verify`, tes `test_superadmin_can_verify_the_audit_chain`). Kekurangan: perlindungan belum ditegakkan di level database (MongoDB tanpa autentikasi dan tanpa role khusus insert). |
| e. | Sistem harus menangkap dan melaporkan semua: | Y | Rincian di bawah. |
| | Akses tidak sah ke file dan perintah (commands) yang dilindungi | Y | Permintaan tanpa hak ditolak 401/403. Setiap penolakan 403 tercatat di `audit_log` sebagai `access.denied` (pengguna, organisasi, IP, metode dan endpoint, kode galat) dan dilaporkan di halaman Log Audit dengan filter **Akses ditolak** (tes `test_access_denied_audit.py`). Penolakan pada transaksi keuangan (`SELF_APPROVAL`, checkout gagal) juga tercatat dengan `result: failure`. |
| | Logon tidak valid yang mencoba mengakses sistem | Y | Login gagal dan login saat terkunci tercatat sebagai `auth.login` `result: failure` beserta alasannya, dan dapat difilter di halaman Log Audit (`/config/audit`; superadmin semua organisasi, org_admin organisasinya). Mode oidc: event login Keycloak. |
| f. | Audit Trail tidak dapat dimodifikasi/dihapus bahkan oleh administrator sekalipun. | S | Administrator aplikasi (superadmin, org_admin) tidak dapat mengubah atau menghapus entri karena tidak ada endpoint untuk itu. Administrator database masih dapat mengubah koleksi MongoDB: tidak ada penyimpanan WORM, dan rantai hash tanpa kunci rahasia dapat dihitung ulang seluruhnya oleh pihak yang memiliki akses tulis. Rantai hash membuat perubahan sebagian terdeteksi oleh pemeriksaan integritas di halaman Log Audit (`verify_chain`). |

## 6. Persyaratan Documentation

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Panduan pengguna harus tersedia untuk referensi pengguna aplikasi. | Y | User Manual v1.0 per role (`docs/deliverables/UserManual.md`, `User-Manual-Seisra-v1.0.docx`). Alur demo di `docs/DEMO.md`. |
| b. | Manual administrasi harus tersedia untuk administrator aplikasi. | Y | Operasi stack, backup, dan pemulihan: `docs/local-development.md`. Integrasi Keycloak: `docs/keycloak-integration.md`. Konfigurasi organisasi dan fungsi superadmin: User Manual §5–6. Parameter lingkungan: komentar `.env.example`. |
| c. | Manual Sistem Spesifikasi harus tersedia untuk pemilik aplikasi / sistem. | Y | `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN.md`, BRD v1.0 (`docs/deliverables/BRD.md`), dan FSD v1.0 (`docs/deliverables/FSD.md`). |
| d. | Prosedur Operasi yang Didokumentasikan harus tersedia. | Y | Menjalankan dan men-deploy stack, backup harian, uji pemulihan, dan pemulihan penuh (`docs/local-development.md` bagian Backup & restore), retensi data (`scripts/prune.sh`), serta prosedur penanganan insiden keamanan: deteksi, penahanan, pemulihan, dan pelaporan (`docs/security-operations.md` bagian 2). |

## 7. Persyaratan Report/Laporan

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Laporan dan formulir diberi nomor dengan benar dan urutannya diperhitungkan. | Y | Invoice bernomor berurutan `INV-YYYY-000123` dari counter atomik dengan indeks unik, sehingga nomor tidak berulang dan celah dapat diperiksa (tes `test_invoice_numbers_are_sequential`). Dokumen rilis bernomor versi. |
| b. | Semua laporan dan formulir harus diklasifikasikan dan di katalogkan dengan benar sehingga tidak ada keraguan mengenai isi, periode, asal, tujuan dan tingkat kerahasiaannya. | Y | Invoice cetak (`/config/billing/print/:id`) memuat nomor, organisasi penerima, rincian, label "Rahasia — hanya untuk organisasi penerima", dan waktu cetak. Dokumen rilis memuat Informasi Dokumen (nama file, tanggal, versi, klasifikasi). Laporan layar Log Audit dan Pemakaian 30 hari terakhir menampilkan label "Rahasia — hanya untuk ..." beserta periode data dan waktu tampil. Kelas setiap data tercatat di `docs/security-operations.md`. |
| c. | Waktu dan tanggal berikut ini harus tersedia dalam laporan: | Y | Rincian di bawah. |
| | Transaksi dikonfirmasi | Y | Invoice `marked_at`, run `finished_at`, ledger `at`, dan `at` pada Log Audit. |
| | Pencetakan laporan | Y | Invoice cetak menampilkan "Dicetak: <waktu> oleh <user>" (`web/src/domain/config-view/invoice-print-page/invoice-print-page.vue`). |
| d. | Terdapat laporan perubahan / penghapusan transaksi / catatan. | Y | Halaman Log Audit (`/config/audit`, `GET /admin/audit`) menampilkan perubahan dan penghapusan (anggota, stasiun, pipeline, invoice, hapus run) dengan filter aksi. Riwayat pemakaian kredit (`GET /billing/usage`) dan daftar invoice juga tersedia. |

## 8. Persyaratan Backup dan Recovery

| No | Persyaratan | R | Remarks |
|---|---|---|---|
| a. | Harus ada penjadwalan backup and recovery dari sistem. | S | Layanan compose `backup` (profile `backup`) menjalankan `scripts/backup.sh` saat start lalu setiap 24 jam: `mongodump --archive --gzip` ke `BACKUP_PATH/mongo` dengan retensi `BACKUP_KEEP_DAYS` (bawaan 14) dan salinan arsip waveform ke `BACKUP_PATH/archive`. Prosedur pemulihan ada di `docs/local-development.md`. Menunggu eksekusi di server: layanan belum diaktifkan di server rilis (`docker compose --profile backup up -d backup`). |
| b. | Pemulihan data harus diuji untuk memastikan ketersediaan data untuk sistem. | Y | Diuji di server rilis riset-01 pada 11 Desember 2026: `scripts/backup.sh` membuat dump MongoDB, lalu `scripts/restore_test.sh` memulihkannya ke database sementara dan membandingkan jumlah dokumen per koleksi. Hasil: LULUS, semua koleksi terpulihkan (`tests/results/20261211-084630/restore.txt`). |
| c. | Backup yang dilakukan pada disk, kaset atau media portabel harus disimpan. Akses ke backup ini harus dikontrol dan dibatasi hanya untuk staf yang berwenang. | S | Backup ditulis ke `BACKUP_PATH` (bawaan `./backups`, di-ignore git) sebagai milik root, sehingga hanya akun root/grup docker di host yang dapat membacanya. Kekurangan: lokasi bawaan berada di host yang sama, belum ada salinan ke media terpisah, dan backup tidak dienkripsi. |

# Hasil Pemindaian Otomatis

Pemindaian dijalankan lokal pada 5 Desember 2026 (Windows, commit `fed04b6`). Berkas dependensi (`requirement*.txt`, `web/package.json`, `web/package-lock.json`) tidak berubah sejak commit tersebut (`git log fed04b6..efbd145` pada berkas itu kosong), sehingga hasil pip-audit dan npm audit tetap berlaku. Temuan bandit di bawah diperiksa ulang pada commit `efbd145`; B201 dan B307 sudah diperbaiki.

| Alat | Versi | Cakupan | Hasil | Tindak Lanjut |
|---|---|---|---|---|
| pip-audit | Rilis terbaru via uvx 0.12.15 | `services/archiver`, `fdsn`, `public-api`, `record-stream` | Masing-masing 8 kerentanan unik di 4 paket: `starlette` 0.50.0 (5, perbaikan ≥ 1.3.1), `pydantic` 1.10.10 (CVE-2024-3772, perbaikan 1.10.13), `python-jose` 3.5.0 (1) dan `ecdsa` 0.19.2 (1), keduanya belum punya versi perbaikan. | Naikkan `pydantic` ke ≥ 1.10.13 dan `fastapi`/`starlette`. Ganti `python-jose` dengan PyJWT. |
| pip-audit | Rilis terbaru via uvx 0.12.15 | `services/flusher` | 4 kerentanan unik: `kafka-python` 2.0.2 (2, perbaikan 2.3.2), `python-dotenv` 1.0.1 (1, perbaikan 1.2.2), `pydantic` 1.10.10 (1). | Naikkan ketiga paket. |
| pip-audit | — | `services/api`, `services/runner`, `services/seedlink`, `ai/*` | Tidak selesai di Windows: `uvloop` tidak dapat di-build dan memori host habis. `services/api` memakai paket yang sama (`pydantic` 1.10.10, `python-jose`, `fastapi`), sehingga temuan di atas kemungkinan berlaku. | Dijadwalkan pada server rilis (perintah di bagian Pemindaian yang Dijalankan di Server). |
| bandit | 1.9.4 | `services/`, `ai/` (159 file, 12.640 baris) | Non-tes: 1 high, 9 medium, 12 low. File tes: 285 low (`assert`). | Lihat rincian di bawah. |
| npm audit `--omit=dev` | npm 11.16.0 (Node 24.18.0) | `web/` dependensi produksi | 3 high (`socket.io-client` → `engine.io-client` → `ws` 8.0.0–8.22.2, DoS pong). | Naikkan `socket.io-client`; perbaikan tersedia. |
| npm audit (penuh) | npm 11.16.0 (Node 24.18.0) | `web/` semua dependensi (602 paket) | 20: 1 critical (`cross-spawn`), 4 high (`vite`, `ws`, dll.), 15 moderate (`eslint`, `minimatch`, dll.). | Dependensi build/dev; tidak masuk image produksi. Jalankan `npm audit fix`. |
| detect-secrets | 1.5.0 | Repo tanpa `node_modules`, `AI-TEWS`, `tews-ui-vue`, `audit-*`, `samples` | 20 temuan; tidak ada rahasia nyata di file ter-commit. | File `.env*` yang terdeteksi di-ignore git. Sisanya placeholder, contoh kode, dan nilai tes. |

Rincian bandit (kode non-tes):

| Temuan | Lokasi | Penilaian |
|---|---|---|
| B201 Flask `debug=True` (high) | `ai/p-pick/service/pick_service.py` | Hanya di blok `__main__`; image memakai gunicorn. Diperbaiki pada commit `efbd145`: `debug=True` dihapus. |
| B307 `eval` (medium) | `services/fdsn/fdsn_scheduler.py` | Mengevaluasi `str(list)` dari dokumen stasiun. Diperbaiki pada commit `efbd145`: diganti `ast.literal_eval`. |
| B310 `urlopen` (medium) | `services/api/routes/station_org_routes.py` (uji koneksi stasiun) | Skema dibatasi http/https dan host privat diblokir (`_public_host`). Redirect ke host privat belum dicegah. |
| B104 bind `0.0.0.0` (medium, 6) | Server API, WebSocket, FDSN, public-api, record-stream | Wajar di dalam container. |
| B105/B110/B311/B405 (low, 12) | Berbagai | Nama variabel mirip password, `try/except/pass`, `random`, dan impor XML. Tidak berisiko langsung. |

# Pengujian Keamanan Fungsional

Bukti pytest dijalankan lokal pada 6 Desember 2026 (Python 3.10): `services/api/tests/` 138 tes lulus (`.venv/Scripts/python -m pytest services/api -q`) dan `services/public-api/tests/` 5 tes lulus. Bukti e2e berasal dari `tests/server/e2e_check.py` yang dijalankan di server pada 5 Desember 2026. Skenario yang membutuhkan nginx di server ditandai "Menunggu eksekusi di server".

| ID | Skenario | Hasil yang Diharapkan | Bukti | Status |
|---|---|---|---|---|
| ST-01 | Endpoint API dipanggil tanpa token | 401 | `test_route_auth.py::test_every_route_requires_auth`, `::test_open_endpoints_reject_anonymous`; e2e "API without token answers 401" | Lulus |
| ST-02 | Membuka run Workbench milik organisasi lain | 403/404 | e2e "other organization cannot open a run" | Lulus |
| ST-03 | Viewer mengubah pipeline atau data | 403 | `test_org_access.py::test_viewer_is_read_only`; `test_pricing_pipeline.py::test_apply_rejects_tier_above_plan_and_operator`; e2e "viewer cannot change the pipeline" | Lulus |
| ST-04 | WebSocket tanpa token | Koneksi ditutup 4401 | `test_websocket_access.py::test_socket_without_token_is_closed_with_4401` | Lulus |
| ST-05 | Waveform dan event stasiun organisasi lain | Tidak dikirim | `test_oidc_auth.py::test_waveform_socket_sees_only_enabled_org_stations`; `test_websocket_access.py::test_socket_streams_only_visible_messages` | Lulus |
| ST-06 | Zip berisi path traversal atau symlink | 400 `VALIDATION_ERROR` | `test_lanes_jobs_runs.py::test_zip_path_traversal_is_rejected`; `test_upload_and_invite_limits.py::test_zip_with_a_symlink_is_rejected`; `test_samples.py::test_broken_and_unsafe_zips_are_rejected` | Lulus |
| ST-07 | Unggahan format salah atau rusak | 400 | `test_samples.py::test_broken_and_unsafe_zips_are_rejected` | Lulus |
| ST-08 | Unggahan melebihi batas ukuran API | Ditolak | `test_upload_and_invite_limits.py::test_upload_over_the_size_limit_is_rejected` | Lulus |
| ST-09 | Username tidak ada vs password salah | Pesan dan kode sama (401 `INVALID_CREDENTIALS`) | `test_user_auth.py::test_login_rejects_wrong_password`, `::test_login_rejects_unknown_user_and_disabled_account` | Lulus |
| ST-10 | Token OIDC dengan `aud`/`iss` salah, `alg` HS256 atau `none` | 401 | `test_oidc_auth.py::test_wrong_audience_issuer_or_expired_token_is_rejected`, `::test_hs256_and_unsigned_tokens_are_rejected` | Lulus |
| ST-11 | Token kedaluwarsa (mode oidc dan local) | 401 | `test_oidc_auth.py::test_wrong_audience_issuer_or_expired_token_is_rejected`; `test_security_controls.py::test_expired_local_token_is_rejected` | Lulus |
| ST-12 | Akun dinonaktifkan atau organisasi dibekukan | 401/403 | `test_oidc_auth.py::test_user_deactivated_in_the_app_is_rejected`; `test_org_access.py::test_frozen_org_is_locked_out` | Lulus |
| ST-13 | Uji koneksi stasiun ke host internal (SSRF) | Ditolak | `test_billing_stations.py::test_connection_test_blocks_internal_hosts` | Lulus |
| ST-14 | Hasil sandbox tampil di tampilan live | Tidak tampil | `test_lanes_jobs_runs.py::test_sandbox_results_stay_out_of_live_views` | Lulus |
| ST-15 | Feed publik `/autogempa`, `/gempaterkini` dengan event sandbox lebih baru | Hanya event live | `services/public-api/tests/test_live_only.py::test_feeds_skip_sandbox_events` | Lulus |
| ST-16 | Error tak tertangani dan kegagalan layanan | 500 `INTERNAL_ERROR` atau pesan generik, tanpa detail internal | `test_security_hardening.py::test_unhandled_error_hides_internal_detail`, `::test_reset_password_failure_hides_internal_detail`; `test_security_controls.py::test_service_errors_hide_exception_text` | Lulus |
| ST-17 | Permintaan dari origin lain | Tanpa header `Access-Control-Allow-Origin` | `test_security_hardening.py::test_cross_origin_requests_get_no_cors_grant` | Lulus |
| ST-18 | Login gagal berulang (mode local) | Peringatan sisa percobaan mulai kegagalan ke-3; 403 `ACCOUNT_LOCKED` 15 menit setelah 5 kegagalan; login berhasil mengosongkan penghitung | `test_security_controls.py::test_login_warns_then_locks`, `::test_lock_expires_and_success_resets_counter` | Lulus |
| ST-19 | Password lemah saat ganti password dan pendaftaran | 400 `VALIDATION_ERROR` | `test_security_controls.py::test_password_policy`, `::test_signup_uses_the_policy` | Lulus |
| ST-20 | Memakai ulang password saat ini atau 3 password terakhir | Ditolak | `test_security_controls.py::test_password_change_enforces_policy_and_history` | Lulus |
| ST-21 | Integritas dan cakupan audit log | `seq` berurutan, entri yang diubah terdeteksi `verify_chain`, org_admin hanya melihat organisasinya, operator 403, password/token tidak tersimpan, IP dari `X-Forwarded-For` | `test_security_controls.py::test_audit_chain_and_org_scoping`, `::test_audit_record_never_raises_and_takes_forwarded_ip` | Lulus |
| ST-22 | Pembuat invoice menandai invoicenya sendiri; superadmin membuat quote/checkout | 403 `SELF_APPROVAL`; 403 | `test_security_controls.py::test_invoice_creator_cannot_mark_it`, `::test_only_org_admin_can_quote_and_checkout` | Lulus |
| ST-23 | Penandaan lunas serentak dan checkout ganda satu quote | Kredit diberikan sekali (409 `INVOICE_NOT_PENDING`); invoice kedua ditolak `DUPLICATE`; nomor invoice berurutan | `test_security_controls.py::test_concurrent_paid_marks_grant_credits_once`, `::test_concurrent_checkout_of_one_quote_is_duplicate`, `::test_invoice_numbers_are_sequential` | Lulus |
| ST-24 | Admin awal dari `.env` dan restart layanan | Admin baru wajib ganti password; password yang diganti di aplikasi tidak di-reset saat restart (kecuali `FORCE_SEED_ADMIN=true`) | `test_seed_admin.py::test_new_admin_must_change_the_seeded_password`, `::test_restart_keeps_a_password_changed_in_the_app` | Lulus |
| ST-25 | Menerima undangan yang kedaluwarsa (72 jam) | Ditolak | `test_upload_and_invite_limits.py::test_expired_invite_cannot_be_accepted` | Lulus |
| ST-26 | Klien WebSocket memutus koneksi | Consumer Kafka untuk klien itu berhenti (tidak bocor sumber daya) | `test_websocket_access.py::test_kafka_consumer_stops_when_client_disconnects` | Lulus |
| ST-27 | Login berulang dari satu IP lewat nginx | 429 setelah 10/menit + burst 5 | Konfigurasi `web/nginx.conf`; `sh tests/server/http_checks.sh` (FT-SEC-05) | Menunggu eksekusi di server |
| ST-28 | Header keamanan dan versi server | `nosniff`, `X-Frame-Options`, CSP, `Referrer-Policy`, `Permissions-Policy` ada; versi nginx tidak tampil | `sh tests/server/http_checks.sh` (FT-SEC-06) | Menunggu eksekusi di server |
| ST-29 | `/record-api/` tanpa token lewat nginx | 401/403 | `sh tests/server/http_checks.sh` (FT-SEC-07) | Menunggu eksekusi di server |
| ST-30 | Unggahan 30 MB lewat nginx | Tidak ditolak 413 oleh nginx (batas 210 MB) | `sh tests/server/http_checks.sh` (FT-WB-08) | Menunggu eksekusi di server |
| ST-31 | Kelengkapan audit transaksi | Edit stasiun, perubahan anggota/plan/pengaturan menyimpan nilai lama dan baru; batal undangan, revert pipeline, buat run, model card, alert, dan penulisan lewat router lama tercatat tanpa isi request | `test_audit_coverage.py` (5 tes); `test_lanes_jobs_runs.py::test_upload_estimate_and_run_reserve_credits` | Lulus |

# Pemindaian yang Dijalankan di Server

Pemindaian berikut membutuhkan Docker dan Linux, dan dijalankan dari root repositori di server rilis oleh pihak yang berwenang. `<WEB_URL>` adalah URL web Seisra.

| Alat | Perintah | Status |
|---|---|---|
| Uji HTTP lewat nginx (ST-27 sampai ST-30) | `sh tests/server/http_checks.sh <WEB_URL>` | Dijadwalkan pada server rilis |
| pip-audit (image Python yang belum teraudit) | `for s in api runner seedlink p-pick p-pick-consumer phase-arrival association locmag; do docker compose --profile all run --rm --no-deps --entrypoint "" $s sh -c "pip install -q pip-audit && pip-audit" > pip-audit-$s.txt 2>&1; done` | Dijadwalkan pada server rilis |
| OWASP ZAP baseline | `docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t <WEB_URL> -r zap-baseline.html` | Dijadwalkan pada server rilis |
| Trivy (image) | Untuk setiap image dari `docker compose config --images`: `docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:latest image --severity HIGH,CRITICAL <image>` | Dijadwalkan pada server rilis |
| gitleaks (riwayat git) | `docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest detect --source /repo --redact` | Dijadwalkan pada server rilis |
| Uji pemulihan backup (8.b) | `docker compose --profile backup run --rm backup sh /scripts/backup.sh` lalu `docker compose --profile backup run --rm backup sh /scripts/restore_test.sh` | Dijadwalkan pada server rilis |

# Perbaikan yang Telah Dilakukan

Temuan berikut berasal dari penilaian 5 Desember 2026 dan telah diperbaiki pada commit `43c7481`, `c50e1f5`, `9b1179d`, `3e27435`, dan `e6b61a4`.

| No | Temuan Awal | Perbaikan | Bukti |
|---|---|---|---|
| 1 | Feed publik `/autogempa` dan `/gempaterkini` ikut membaca event `source: sandbox` | Kedua feed hanya membaca event live; port `public-api` (38007) dan `fdsn-api` (38002) tidak lagi dipublikasikan ke host | `services/public-api/repositories/`, `compose.yaml`, tes `test_live_only.py::test_feeds_skip_sandbox_events` |
| 2 | Handler 500 dan beberapa layanan mengembalikan teks exception | Pesan generik `INTERNAL_ERROR`; detail hanya di log server, termasuk `fdsn-api` dan `record-stream` | `services/api/controller_api.py`, `services/fdsn/fdsn_api.py`, `services/record-stream/record_stream_api.py`, tes ST-16 |
| 3 | CORS `allow_origins=["*"]` dengan kredensial | API hanya menerima origin sendiri; origin tambahan lewat `CORS_ORIGINS` | `controller_api.py`, tes ST-17 |
| 4 | Admin awal di-reset ke password `.env` setiap restart | Password tidak disentuh kecuali `FORCE_SEED_ADMIN=true`; admin baru wajib ganti password dan dasbor memaksa ke `/config/account` | `services/api/seed_admin_user.py`, `account-banners.vue`, tes ST-24 |
| 5 | Tidak ada aturan kompleksitas dan riwayat password | Aturan password dan riwayat 3 password (local); `passwordPolicy` dan `passwordHistory(3)` di realm Keycloak | `user_service.py`, `deploy/keycloak/realm-seisra.json`, tes ST-19, ST-20 |
| 6 | Mode local tanpa penghitung kegagalan login | Peringatan sisa percobaan, penguncian 15 menit, `last_login_at` | `user_service.py`, tes ST-18 |
| 7 | Tidak ada log audit sign-on dan perubahan anggota | `audit_log` append-only berantai hash, `GET /admin/audit`, halaman Log Audit; event Keycloak diaktifkan | `services/api/utils/audit.py`, `audit-view-page.vue`, tes ST-21 |
| 8 | Pelunasan invoice tanpa pemisahan tugas; nomor invoice acak; risiko kredit ganda | `SELF_APPROVAL`, quote/checkout hanya org_admin, transisi status atomik, indeks unik, nomor berurutan | `billing_service.py`, `ensure_indexes.py`, tes ST-22, ST-23 |
| 9 | Laporan cetak tanpa waktu cetak dan label kerahasiaan | Halaman cetak invoice dengan label "Rahasia" dan "Dicetak: <waktu> oleh <user>" | `invoice-print-page.vue` |
| 10 | Tidak ada logout saat idle di mode local | Logout otomatis dasbor setelah 30 menit tanpa input | `web/src/hooks/use-idle-logout.ts` |
| 11 | Tidak ada backup MongoDB dan arsip | Layanan `backup` harian, skrip `backup.sh` dan `restore_test.sh`, prosedur pemulihan | `compose.yaml`, `scripts/`, `docs/local-development.md` |
| 12 | `client_max_body_size 20m` lebih kecil dari batas unggahan API 200 MB | `location = /api/v1/runs/upload` dengan batas 210 MB | `web/nginx.conf` |
| 13 | IP klien di log dapat dipalsukan lewat `X-Forwarded-For`; token WebSocket tercatat di access log | `real_ip` hanya dari jaringan privat, `X-Forwarded-For` ditimpa nginx; access log WebSocket dimatikan di nginx dan `ws-general` | `web/nginx.conf`, `services/api/Dockerfile_general` |
| 14 | Consumer Kafka WebSocket tetap berjalan setelah klien putus | Consumer berhenti saat klien memutus koneksi | `services/api/module_websockets/kafka_stream.py`, tes ST-26 |
| 15 | Sebagian transaksi belum masuk `audit_log` (edit stasiun, koreksi event, run, model card, alert, pengaturan organisasi, endpoint lama); perubahan anggota dan plan hanya memuat nilai baru | Semua penulisan data tercatat; aksi pengubah menyimpan nilai lama dan baru di `detail.changed` | `services/api/utils/audit.py` (`AuditedRoute`), `routes/*`, tes `test_audit_coverage.py` |
| 16 | Membuka ulang browser dalam masa berlaku token melanjutkan sesi yang sudah idle | Waktu aktivitas terakhir disimpan di browser; sesi yang melewati batas idle langsung logout saat dibuka | `web/src/hooks/use-idle-logout.ts`, `web/src/auth/index.ts` |

# Risiko Residual dan Rekomendasi

| No | Risiko | Dampak | Rekomendasi |
|---|---|---|---|
| 1 | Container `web` hanya HTTP; TLS dan HSTS bergantung pada reverse proxy publik yang tidak ada di repositori | Password dan token terbaca bila TLS tidak dipasang | Prasyarat deployment: pasang TLS di reverse proxy, lalu aktifkan HSTS di `web/security-headers.conf`. |
| 2 | Mode local: token di cookie yang dapat dibaca JavaScript, tanpa `Secure`, berlaku 24 jam di server; logout idle ditegakkan browser | Token yang dicuri lewat XSS tetap dapat dipakai ke API sampai kedaluwarsa | Pakai mode oidc di produksi, atau perpendek umur token dan tambahkan pencabutan token di server. |
| 3 | MongoDB, Redis, dan Kafka satu node tanpa autentikasi; jaringan compose bukan `internal: true`; trafik internal tidak terenkripsi | Container yang disusupi dapat membaca atau mengubah semua data, termasuk `audit_log` | Aktifkan autentikasi MongoDB dengan role terpisah (role aplikasi hanya insert pada koleksi audit), auth Redis, SASL Kafka, dan jaringan internal. |
| 4 | Rantai hash `audit_log` tanpa kunci rahasia dan tanpa penyimpanan WORM | Administrator database dapat menulis ulang seluruh rantai tanpa terdeteksi | Kirim hash entri terakhir secara berkala ke lokasi terpisah (mis. log server atau email), atau ekspor audit ke penyimpanan WORM. |
| 5 | `/var/run/docker.sock` dipasang ke `seedlink` dan `archiver`; flag `:ro` tidak membatasi Docker API | Penyusupan container berarti kendali penuh atas host | Ganti dengan variabel replika atau proxy socket yang dibatasi. |
| 6 | Superadmin dapat menetapkan plan tanpa invoice lewat `PUT /admin/orgs/{id}` (satu orang) | Kredit plan dapat diberikan tanpa otorisasi kedua | Batasi ke plan kontrak (`institusi`) atau wajibkan persetujuan superadmin kedua; tindakan saat ini tercatat di `audit_log`. |
| 7 | Penulisan lewat router lama dicatat sebagai `data.write` dengan path saja, tanpa nilai lama dan baru | Perubahan lewat endpoint lama diketahui pelaku dan waktunya, tetapi tidak isinya | Pindahkan endpoint lama yang masih dipakai ke router baru dengan aksi audit sendiri, lalu nonaktifkan sisanya. |
| 8 | Backup belum aktif di server, lokasi bawaan di host yang sama, tanpa enkripsi; uji pemulihan belum dijalankan | Data hilang bila disk host rusak | Aktifkan layanan `backup`, arahkan `BACKUP_PATH` ke disk atau media terpisah, jalankan `restore_test.sh` terjadwal. |
| 9 | Dependensi Python tidak di-pin (`services/api/requirement.txt`); paket rentan `pydantic`, `starlette`, `python-jose`, `kafka-python`, dan `socket.io-client` | Build tidak dapat diulang; versi rentan masuk image | Pin versi, naikkan paket rentan, dan audit ulang tiap rilis. |
| 10 | nginx mempercayai `X-Forwarded-For` dari seluruh rentang jaringan privat | Klien di LAN dapat memalsukan IP di audit log dan menghindari rate limit | Persempit `set_real_ip_from` ke alamat reverse proxy di server yang LAN-nya tidak tepercaya. |
| 11 | Container `web` belum diberi batas rotasi log; access log tidak memuat identitas user | Disk dapat penuh; akses baca tidak dapat dikaitkan ke user | Tambahkan opsi `logging` ke layanan `web` di `compose.yaml`. |
| 12 | Keycloak compose memakai `start-dev` | Tidak layak produksi | Hanya untuk uji; produksi memakai Keycloak divisi terkait dengan TLS. |
| 13 | Belum ada SOP penanganan insiden keamanan | Respons insiden tidak seragam | Susun SOP insiden (deteksi, eskalasi, pemulihan, pelaporan). |
| 14 | Kewajiban ganti password (`must_change_password`) hanya ditegakkan dasbor; API tetap menerima token akun tersebut | Akun dengan password sementara dapat dipakai langsung lewat API | Tolak request selain ganti password dan `/user/me` selama `must_change_password` aktif. |
