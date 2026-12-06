# Rencana Rilis Laporan (F7)

> Target: aplikasi yang **bisa dipakai penuh tanpa simulasi**, setiap pilihan pipeline
> memberi output berbeda dari perhitungan nyata, model mudah didaftarkan nanti
> ([PLAN_MODEL.md](PLAN_MODEL.md)), dan auth/user management **siap diintegrasikan dengan
> Keycloak** oleh tim divisi lain. Dokumen BRD, FSD, user manual, dan dokumen pengujian
> dibuat dari aplikasi hasil rilis ini. Tugas yang dicentang ada di
> [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) bagian F7.

## 1. Keputusan (PRD §4)

| # | Keputusan |
|---|---|
| D10 | **Tanpa simulasi.** Mode demo D9 (nilai `simulation` dan skenario runner) dihapus. Setiap tier berbeda karena algoritmanya berbeda (DESIGN §5.2). Field yang tidak bisa dihitung **dihilangkan beserta alasannya** (`execution_meta.unavailable`), tidak diisi angka. Status model tetap jujur: label mesin (algoritma bawaan atau `model_id`) dan badge `Preview` untuk tier yang belum tervalidasi. |
| D11 | **Siap Keycloak.** Autentikasi lewat penyedia yang bisa diganti: `AUTH_PROVIDER=local` (sekarang) atau `oidc` (Keycloak). Dalam mode `oidc`, Keycloak adalah sumber identitas, role aplikasi, dan keanggotaan organisasi. Aplikasi menyimpan cerminan user (JIT) untuk relasi data. Satu build frontend melayani kedua mode. |
| D12 | **Data contoh resmi.** Uji fungsional, pengujian, dan user manual memakai paket data contoh yang ber-versi di `samples/`, ditambah server FDSN yang terdokumentasi. |

## 2. Kondisi saat ini (temuan 2026-12-05)

| Area | Fakta | Dampak ke rilis |
|---|---|---|
| Token | JWT HS256 (`python-jose`), dibuat hanya di `services/user_service.py:38-67`, berlaku 24 jam, tanpa `iss`/`aud`/refresh | Perlu verifier kedua (RS256 + JWKS) untuk Keycloak |
| Verifikasi | Satu titik: `services/api/auth/__init__.py:36-82`. Role dan org selalu dibaca dari DB | Titik yang tepat untuk *provider* |
| Boilerplate | `SECRET_KEY`/`oauth2_scheme`/`create_access_token` mati di ±15 file route/service | Dihapus agar hanya satu jalur auth |
| WebSocket | ws-general memakai `?token=` + `user_from_token`. **ws-waveform (Socket.IO 8004) tanpa auth** | Celah keamanan, wajib ditutup |
| Layanan lain | `record-stream` lewat nginx tanpa auth; `fdsn-api`/`public-api` tidak memverifikasi token | Lindungi lewat nginx `auth_request` |
| Frontend | Token di cookie `access_token` yang bisa dibaca JS (`js-cookie`); gerbang login di `App.vue`; 401 → reload; logout tanpa panggilan server; socket waveform tanpa token | Perlu lapisan `src/auth/` agar mode `oidc` bisa dipasang |
| User mgmt | Login, undangan, signup, verifikasi email, reset password sementara, anggota org, superadmin admin | Dalam mode `oidc` didelegasikan ke Keycloak lewat *port* `UserDirectory` |
| Simulasi | `registry.simulate`, `simulation` di `tier-profiles.json`, `services/runner/scenario.py`, badge Simulasi/Skenario, banner demo, `simulate_live` | Dihapus (D10) |
| Field tanpa algoritma | Hanya `association_probability` (extra_high) | Diganti skor nyata (§3.1) |
| Login error | HTTP 200 + `status:false` | Diselaraskan ke kode DESIGN §4.8 |

## 3. Workstream A — Output nyata dan berbeda per pilihan

1. **Skor association nyata.** Tier extra_high menghitung `association_score` (0–1). Skor ini
   adalah proporsi pick yang residual travel-time-nya ≤ eps DBSCAN terhadap waktu asal cluster.
   `association_probability` hanya muncul bila model probabilistik (GaMMA/PyOcto) didaftarkan.
2. **Alasan field yang tidak dihitung.** `execution_meta.unavailable = {field: reason}`.
   Contoh kode alasan: `min_stations`, `no_horizontal`, `stage_off`, `low_snr`, `no_event`.
   UI menampilkan "Tidak dihitung: butuh ≥ 3 stasiun", bukan angka.
3. **Hapus simulasi dan skenario** di semua tempat: registry, `tier-profiles.json`, runner,
   API (`simulate_live`), UI (badge, banner), preview (`?demo=1`), env (`SIMULATE_TIERS`,
   `RUNNER_SCENARIO`), test, docs (PRD D9 → digantikan D10, pengecualian di AGENTS.md
   dihapus, DESIGN §5.4).
4. **Label mesin di semua hasil.** Ambil dari `execution_meta.model_variants`
   (`ar_pick[medium]`, `ppick-cnn-v2[high]`). Tampilkan di halaman run, Events, dan Origin Locator.
5. **Empty state yang menjelaskan.** Bila run tidak menghasilkan apa pun, tampilkan alasannya
   (SNR rendah, stasiun < 3, durasi kurang), bukan hasil contoh.
6. **Bukti diferensiasi.** `tests/server/e2e_check.py` dengan sampel multi-stasiun: lima
   konfigurasi (Hemat, Standard, Presisi, Ekstra, Custom) berbeda dalam jumlah pick, S,
   event, field ketidakpastian, dan kredit, **tanpa** satu pun field `simulated`.

## 4. Workstream B — Siap Keycloak

### 4.1 Arsitektur

```
Browser ──(Authorization Code + PKCE)──▶ Keycloak (realm seisra)
   │ access token (RS256, aud=seisra-api)
   ▼
nginx ──auth_request──▶ api /api/v1/auth/check   (record-stream, socket.io)
   │
   ▼
api: auth.provider (local | oidc) ─▶ Principal{sub, username, email, role, org_slug}
        └─▶ JIT sync ke Mongo `user` (idp, idp_sub) ─▶ get_current_user (tidak berubah bagi route)
api: UserDirectory (local | keycloak-admin) ─▶ undang, nonaktifkan, ubah role, reset password
```

### 4.2 Kontrak token (mode `oidc`)

| Klaim | Isi | Konfigurasi |
|---|---|---|
| `iss` | `https://<host>/realms/seisra` | `OIDC_ISSUER` |
| `aud` | `seisra-api` (audience mapper) | `OIDC_AUDIENCE` |
| `sub`, `preferred_username`, `email`, `email_verified` | identitas | — |
| Role | `resource_access.seisra-api.roles` berisi `superadmin` / `org_admin` / `operator` / `viewer` | `OIDC_ROLE_CLAIM`, `OIDC_ROLE_MAP` (JSON, untuk nama role milik tim Keycloak) |
| Organisasi | `groups` dengan path `/orgs/<org_slug>` (group membership mapper) | `OIDC_ORG_CLAIM`, `OIDC_ORG_GROUP_PREFIX` |

Aturan verifikasi:
- `alg` RS256 dari JWKS, di-cache dan di-refresh saat `kid` tidak dikenal.
- `exp`/`nbf` dengan toleransi 60 s; `iss` dan `aud` wajib cocok; `alg=none` dan HS* ditolak.
- Akun Keycloak yang dinonaktifkan tidak lagi mendapat token. User yang di-cerminkan dengan
  `is_active=false` di aplikasi tetap ditolak.

### 4.3 Backend

- `services/api/auth/__init__.py`: kode HS256 yang ada tetap (mode `local`), ditambah
  pemilih `AUTH_PROVIDER`.
- `services/api/auth/oidc.py`: verifikasi RS256 dengan `python-jose` (sudah terpasang, tidak
  perlu dependency baru) dan JWKS lewat HTTP.
- JIT: upsert `user` berdasarkan `idp_sub`. Field `idp`, `idp_sub`, `email`, `username`, `role`,
  dan `org_id` disinkronkan dari klaim setiap login (cache 60 s). Org dicari lewat
  `organizations.slug`. Tanpa org → 403 `NO_ORG`, atau onboarding bila `ALLOW_SELF_SIGNUP`.
- `GET /api/v1/auth/config` (publik): `{provider, issuer, client_id, scopes}`, agar frontend
  memilih alur saat runtime.
- `GET /api/v1/auth/check` (internal): untuk nginx `auth_request`.
- Port `UserDirectory`:
  - `local`: perilaku sekarang (undangan, reset password sementara).
  - `keycloak`: Admin REST API dengan service account (`KEYCLOAK_ADMIN_CLIENT_ID`/`_SECRET`,
    hak minimum `manage-users` di realm). Membuat user, menambah ke group org, memberi role,
    `execute-actions-email` (VERIFY_EMAIL, UPDATE_PASSWORD), dan menonaktifkan user.
- Mode `oidc` menonaktifkan endpoint password lokal: `/user/login`, `/updatepassword`,
  `/resetpassword`, `/auth/signup`, `/auth/verify-email`, `/auth/accept-invite`
  (404 `AUTH_PROVIDER_OIDC`).
- `superadmin` dari realm role, bukan dari `INITIAL_ADMIN_*`.
- Satu jalur auth: hapus boilerplate JWT mati di route/service, serta import `jose` yang tidak
  dipakai di `record-stream`, `fdsn`, dan `public-api`.

### 4.4 Frontend

- Lapisan `src/auth/` dengan antarmuka `getAccessToken()`, `login()`, `logout()`, dan
  `onTokenChange()`:
  - `local`: form login sekarang.
  - `oidc`: `keycloak-js` (adapter resmi yang direkomendasikan Keycloak; Authorization Code +
    PKCE S256, token di memori, `updateToken()` sebelum `exp`, `logout({redirectUri})`).
- `utils/api.ts`, `utils/socket-url.ts`, dan `utils/waveform-socket.ts` mengambil token dari
  `getAccessToken()`. Socket.IO mengirim `auth: {token}`.
- Gerbang tetap memakai `/user/me` (role dan org dari backend, sehingga route guard tidak berubah).
- Mode `oidc`: halaman ganti password, signup, accept-invite, dan verify-email disembunyikan,
  diganti tautan "Kelola akun" ke Keycloak Account Console. Halaman Anggota tetap ada dan
  memanggil `UserDirectory`.
- Callback ditangani `keycloak-js` di URL asal (tanpa route khusus); sesi berakhir → kembali
  ke halaman login dengan tombol "Masuk dengan SSO".

### 4.5 Lingkungan uji Keycloak

- Profil compose `keycloak` (image `quay.io/keycloak/keycloak` versi tetap, `start-dev`, port
  internal) dengan import `deploy/keycloak/realm-seisra.json`.
- Isi realm:
  - Client `seisra-web` (public, PKCE, redirect `http://localhost:8080/*`).
  - Client `seisra-api` (bearer, audience mapper, client roles).
  - Client `seisra-admin` (service account).
  - Group `/orgs/seisra-default`, `/orgs/bmkg-demo`.
  - User uji per role. Password dari env, tidak di-commit.
- `docs/keycloak-integration.md` untuk tim Keycloak: klaim wajib, mapper, client, redirect URI,
  web origins, umur token, contoh token, dan langkah uji.

### 4.6 Pengujian

- Pytest dengan pasangan RSA lokal dan JWKS tiruan: token sah, `iss`/`aud` salah,
  kedaluwarsa, `alg` dipalsukan, role/org dipetakan, JIT, user nonaktif, dan WebSocket.
- E2E dengan Keycloak di compose: login, akses per role, isolasi org, dan logout.

## 5. Workstream C — Fungsi lengkap dan celah keamanan

| # | Item |
|---|---|
| C1 | Auth untuk ws-waveform (Socket.IO `auth.token`). Channel dibatasi ke stasiun org pengguna |
| C2 | nginx `auth_request` untuk `/record-api/`. Socket.IO memeriksa `auth.token` sendiri (C1), karena token ada di paket connect yang tidak terlihat nginx |
| C3 | Kode error login sesuai DESIGN §4.8 (401 `INVALID_CREDENTIALS`, 403 `ACCOUNT_DISABLED`/`EMAIL_NOT_VERIFIED`) + penyesuaian frontend |
| C4 | Hapus kode mati: `web/src/api-service/users`, boilerplate JWT |
| C5 | Seedlink memuat ulang daftar stasiun otomatis (tanpa restart) saat `org_stations` berubah |
| C6 | Status stasiun LIVE/STALE di `/config/station` dan Trace (umur sampel terakhir di Redis) |
| C7 | QA visual F5 (light/dark/ponsel) dan penutupan task F5.x/F1.10 |
| C8 | Header keamanan nginx (CSP, `X-Frame-Options`, `Referrer-Policy`, HSTS bila TLS) dan rate limit `/user/login` |

## 6. Workstream D — Data contoh & lingkungan uji

`samples/` (README + `manifest.json` berisi sumber, waktu, stasiun, sha256). Semua file
dihasilkan ulang oleh `scripts/make_samples.py` (ObsPy, FDSN publik). File kecil (< 5 MB total)
di-commit agar uji bisa offline.

| File | Isi | Dipakai untuk |
|---|---|---|
| `palu-2018-mseed.zip` | M7.5 Palu 28-09-2018, stasiun GE/IA terdekat, + `stations.csv` | Workbench upload, diferensiasi tier |
| `palu-2018-sac.zip` | Event yang sama dalam SAC | Format SAC |
| `regional-live-stations.zip` | Event M ≥ 5 di Laut Banda/Maluku yang terekam stasiun live kita (dipilih skrip, lalu dibekukan) | Uji dengan konfigurasi stasiun produksi |
| `single-station.mseed` | 1 stasiun 3 komponen | Tier low; alasan `min_stations` |
| `vertical-only.mseed` | Hanya kanal Z | Alasan `no_horizontal` (S tidak dihitung) |
| `noise-only.mseed` | Tanpa gempa | Empty state yang menjelaskan |
| `invalid.zip`, `traversal.zip` | File rusak dan path `../` | Uji validasi & keamanan upload |
| `stations-import.csv`, `stations.xml` | Contoh import stasiun | `/config/station` impor |
| `picks.csv`, `clusters.csv` | Alur E (Workbench dari CSV) | FR-W alur E |

Server FDSN untuk sumber Workbench "FDSN" dan uji koneksi stasiun:

| Server | URL dasar | Catatan |
|---|---|---|
| Lokal (arsip Seisra) | `http://fdsn-api:8002/fdsnws/` (internal) | Data dari stasiun live yang di-ingest |
| GEOFON | `https://geofon.gfz.de/fdsnws/` | Arsip GE (termasuk GE-BMKG historis) |
| EarthScope | `https://service.earthscope.org/fdsnws/` | II, IU, PS, MY, MS |
| AusPass | `http://auspass.edu.au/fdsnws/` | S1, AU |

## 7. Workstream E — Dokumen rilis

Disimpan di `docs/deliverables/`. Ditulis dalam Markdown, lalu dibangun ke template `.docx` resmi
(`docs/laporan/`) dengan `.venv/Scripts/python scripts/build_docs.py` (python-docx, alat tulis,
bukan dependency aplikasi). File `.docx` hasil tidak di-commit.

| Dokumen | Isi | Sumber |
|---|---|---|
| BRD | Latar belakang, tujuan & KPI, stakeholder, ruang lingkup, aturan bisnis, model bisnis | PRD §1–6, §9 |
| FSD | Modul, alur per role, kebutuhan fungsional ber-ID, matriks izin, kontrak layar & API, data | PRD §7, DESIGN §2–6 |
| User Manual | Per role (superadmin, org_admin, operator, viewer), per halaman, dengan screenshot light & ponsel dari server rilis | DEMO.md + aplikasi |
| Functional Test | Kasus uji per FR + kriteria penerimaan PRD §10, langkah, data (§6), hasil | pytest, `e2e_check.py`, uji manual UI |
| Security Test & Requirements | OWASP ASVS L2 (bagian relevan), RBAC/IDOR antar-org, JWT, upload, header, rate limit; pemindaian OWASP ZAP baseline, `pip-audit`, `npm audit`, gitleaks, Trivy | §4.6, C1–C8 |
| Performance Test | k6: API baca p95 < 300 ms pada 50 pengguna; 100 klien WebSocket; ingest 23 stasiun stabil 24 jam; latensi waveform→event (NFR5) dari `execution_meta.latency_ms`; durasi run Workbench | `tests/perf/` |
| Matriks keterlacakan | FR → layar → endpoint → kasus uji → bagian manual | semua di atas |

## 8. Urutan kerja

| Sprint | Isi | Hasil |
|---|---|---|
| 1 | A1–A6, C1–C4 | Tanpa simulasi, semua tier nyata, celah WS/record-stream tertutup |
| 2 | B (backend, frontend, realm uji, kontrak) | Login Keycloak di compose lulus E2E, mode `local` tetap lulus |
| 3 | D, C5–C8 | Paket sampel, status stasiun, QA visual selesai |
| 4 | E | BRD, FSD, user manual, dokumen uji + hasil pemindaian dan uji beban |

Satu sprint ±1–2 minggu untuk satu pengembang. Workstream E bisa mulai paralel sejak sprint 2
(BRD dan FSD tidak bergantung pada screenshot).

## 9. Butuh persetujuan sebelum dikerjakan

- Dependency frontend `keycloak-js` (disetujui 2026-12-05).
- Service Keycloak di `compose.yaml` (profil `keycloak`, hanya untuk uji).
- Alat uji eksternal (tidak masuk dependency aplikasi): k6, OWASP ZAP, pip-audit, gitleaks, Trivy, pandoc.
- Penghapusan simulasi/skenario (D10) termasuk data hasil lama yang bertanda `simulated`/`scenario`.
- Opsional: Playwright untuk screenshot user manual otomatis.

## 10. Risiko

| Risiko | Mitigasi |
|---|---|
| Nama role/group dari tim Keycloak berbeda | `OIDC_ROLE_MAP` dan `OIDC_ORG_GROUP_PREFIX` dapat dikonfigurasi; kontrak di `docs/keycloak-integration.md` |
| Event live jarang terdeteksi untuk screenshot (stasiun sedikit) | Workbench dengan sampel §6 menjamin hasil; jalankan live beberapa hari sebelum mengambil screenshot |
| Tanpa simulasi, tier tinggi tampak "kosong" pada data kecil | Alasan `unavailable` + sampel multi-stasiun; empty state yang menjelaskan |
| Token di memori hilang saat reload | Silent renew lewat sesi Keycloak (refresh token rotation) |
| Dua mode auth menambah permukaan uji | Test provider terpisah + E2E kedua mode di CI |
