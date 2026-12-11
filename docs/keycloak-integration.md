# Integrasi Keycloak

Panduan untuk tim yang mengelola Keycloak. Seisra sudah mendukung Keycloak sebagai sumber
identitas, role, dan keanggotaan organisasi (PRD D11). Yang perlu disiapkan di sisi Keycloak
adalah satu realm (atau client di realm yang ada) sesuai kontrak di bawah, lalu Seisra
dijalankan dengan `AUTH_PROVIDER=oidc`. Bila Keycloak hanya dipakai untuk login dan akun
tetap di Seisra, pakai mode hibrid (§3.1).

## 1. Alur

```
Browser (seisra-web, public client)
   │  Authorization Code + PKCE S256 (keycloak-js), token disimpan di memori
   ▼
Keycloak ──access token (aud=seisra-api, roles, groups)──▶ Seisra API
                                                             │ verifikasi RS256 lewat JWKS realm
                                                             │ cermin user di Mongo (idp_sub = sub)
                                                             ▼
                                              route, filter org, audit (tidak berubah)
Seisra API ──client_credentials (seisra-admin)──▶ Keycloak Admin REST API
             (undang anggota, ubah role, nonaktifkan, kirim email reset password)
```

- Login, logout, ganti password, dan sesi dikelola Keycloak. Halaman login dan ganti password
  Seisra tidak dipakai dalam mode ini.
- Seisra tetap menyimpan data organisasi, plan, kredit, stasiun, dan pipeline.

## 2. Yang dibutuhkan di Keycloak

Contoh lengkap dan siap impor: [`deploy/keycloak/realm-seisra.json`](../deploy/keycloak/realm-seisra.json).

### 2.1 Client

| Client | Jenis | Pengaturan |
|---|---|---|
| `seisra-web` | Public, Standard Flow | PKCE `S256` wajib. Direct Access Grants dan Implicit **mati**. Redirect URI `https://<seisra>/*`, Web Origins `https://<seisra>`, Post Logout Redirect `https://<seisra>/*` |
| `seisra-api` | Bearer-only (tanpa flow) | Pemilik client role Seisra; menjadi `aud` token |
| `seisra-admin` | Confidential, Service Account | Hanya untuk API Seisra. Role service account (`realm-management`): `manage-users`, `view-users`, `query-groups`, `view-clients` |
| `synerra-web` | Confidential, Standard Flow | Login Synerra (platform cuaca) di realm yang sama, sehingga satu sesi Keycloak berlaku di dua aplikasi. PKCE `S256`. Redirect URI `https://<synerra>/api/governance/sso/callback`, Web Origins `https://<synerra>`, Post Logout Redirect `https://<synerra>/*`. Secret disimpan di `.env` Synerra. Tanpa client role: role dan akun dikelola di Synerra, user dicocokkan lewat `preferred_username` |

### 2.2 Mapper di `seisra-web`

| Mapper | Jenis | Konfigurasi |
|---|---|---|
| Audience | Audience | Included Client Audience `seisra-api`, Add to access token **on** |
| Groups | Group Membership | Token claim name `groups`, Full group path **on**, Add to access token **on** |

Client role `seisra-api` sudah masuk access token lewat client scope bawaan `roles`
(`resource_access.seisra-api.roles`).

### 2.3 Role dan organisasi

| Hal | Bentuk di Keycloak | Contoh |
|---|---|---|
| Role | Client role di `seisra-api`: `superadmin`, `org_admin`, `operator`, `viewer`. Satu role per user | `org_admin` |
| Organisasi | Group `/orgs/<slug>`. `<slug>` sama dengan slug organisasi di Seisra (menu Platform → Organisasi) | `/orgs/bmkg-demo` |

- Nama role lain bisa dipetakan tanpa mengubah Keycloak: `OIDC_ROLE_MAP={"seismo-admin":"org_admin"}`.
- Lokasi klaim bisa diubah: `OIDC_ROLE_CLAIM`, `OIDC_ORG_CLAIM`, `OIDC_ORG_GROUP_PREFIX`.
- `superadmin` tidak wajib punya group. Role lain tanpa group org yang dikenal ditolak (403 `NO_ORG`).
- Organisasi baru dibuat di Seisra dulu (superadmin), lalu group dengan slug yang sama dibuat
  di Keycloak.

### 2.4 Contoh access token (payload)

```json
{
  "iss": "https://sso.example.go.id/realms/seisra",
  "aud": "seisra-api",
  "sub": "5d8e6c1a-…",
  "azp": "seisra-web",
  "exp": 1733390000,
  "preferred_username": "operator1",
  "email": "operator1@example.go.id",
  "email_verified": true,
  "resource_access": { "seisra-api": { "roles": ["operator"] } },
  "groups": ["/orgs/bmkg-demo"]
}
```

Rekomendasi umur: access token 5 menit, SSO idle 30 menit, SSO max 10 jam. Brute-force
protection realm aktif.

## 3. Konfigurasi Seisra (`.env`)

| Variabel | Isi |
|---|---|
| `AUTH_PROVIDER` | `oidc` |
| `OIDC_ISSUER` | Persis sama dengan klaim `iss` (URL yang dilihat browser) |
| `OIDC_INTERNAL_URL` | URL realm yang dijangkau container API, bila berbeda dari issuer (kosong = issuer) |
| `OIDC_AUDIENCE` | `seisra-api` |
| `OIDC_CLIENT_ID` | `seisra-web` |
| `KEYCLOAK_ADMIN_CLIENT_ID`, `KEYCLOAK_ADMIN_CLIENT_SECRET` | Kredensial service account `seisra-admin` (jangan di-commit) |

Setelah mengubah `.env`: `docker compose up -d --force-recreate api ws-waveform ws-general web`.

Aturan verifikasi di API: tanda tangan RS256 dari JWKS (`<issuer>/protocol/openid-connect/certs`,
di-cache), `iss` dan `aud` wajib cocok, toleransi waktu 60 s, `alg` selain RS256 ditolak.
User yang dinonaktifkan di Keycloak tidak mendapat token baru; user yang dinonaktifkan di
Seisra ditolak walau tokennya sah.

User lokal lama dengan username yang sama dihubungkan otomatis ke akun Keycloak pada login
pertama (Keycloak menjadi otoritas).

### 3.1 Mode hibrid: SSO di samping password (PRD D14)

Bila Keycloak hanya dipakai untuk login dan akun tetap dikelola di Seisra (arahan rapat 28 Nov
dan 5 Des 2026), jalankan Seisra dengan `AUTH_PROVIDER=local` dan `SSO_LOGIN=true`. Halaman
login menampilkan form password dan tombol "Masuk dengan SSO" sekaligus.

| Variabel | Isi |
|---|---|
| `AUTH_PROVIDER` | `local` |
| `SSO_LOGIN` | `true` |
| `OIDC_ISSUER` | URL realm yang dilihat browser, misalnya Keycloak bersama `https://sso.multihazard.site/realms/multihazard`. Nama realm hanya diambil dari sini |
| `OIDC_INTERNAL_URL` | URL realm yang dijangkau container API bila berbeda (kosong = issuer) |
| `OIDC_AUDIENCE` | `seisra-api` |
| `OIDC_CLIENT_ID` | `seisra-web` |

Alur: browser login ke Keycloak dengan client `seisra-web` (public, PKCE S256), lalu access
token-nya ditukar sekali di `POST /api/v1/auth/sso/exchange` dengan token Seisra biasa. API
memeriksa tanda tangan RS256, `iss`, `aud` = `seisra-api`, `exp`, dan `azp` = `seisra-web`,
lalu mencari akun Seisra aktif yang username-nya sama dengan `preferred_username` (tanpa
membedakan huruf besar/kecil), atau bila tidak ada, yang email-nya sama dengan klaim `email`.
Akun tidak dibuat otomatis: user Keycloak tanpa akun Seisra ditolak (403 `SSO_NO_ACCOUNT`).
Role, organisasi, aktif/nonaktif, dan reset password tetap diatur di Seisra; role dan group di
Keycloak tidak dibaca. Yang dibutuhkan di Keycloak hanya client `seisra-web` (§2.1) dengan
audience mapper `seisra-api` (§2.2) dan redirect URI ke alamat Seisra.

Login password tetap berjalan seperti biasa, termasuk penguncian setelah 5 kali gagal (login
SSO tidak memakai penghitung itu). Logout dari sesi SSO juga mengakhiri sesi Keycloak; Keycloak
dapat menampilkan halaman konfirmasi logout.

## 4. Lingkungan uji (compose)

```sh
# .env: AUTH_PROVIDER=oidc, KEYCLOAK_BOOTSTRAP_PASSWORD, KEYCLOAK_TEST_PASSWORD,
#       KEYCLOAK_ADMIN_CLIENT_SECRET, KEYCLOAK_PUBLIC_URL=http://<host>:38008,
#       OIDC_ISSUER=http://<host>:38008/realms/seisra, OIDC_INTERNAL_URL=http://keycloak:8080/realms/seisra
docker compose --profile keycloak --profile all up -d
```

Realm `seisra` diimpor saat start pertama (`quay.io/keycloak/keycloak:26.6.4`, `start-dev`).
User uji (password = `KEYCLOAK_TEST_PASSWORD`):

| User | Role | Group |
|---|---|---|
| `kc_superadmin` | superadmin | `/orgs/seisra-default` |
| `kc_org_admin` | org_admin | `/orgs/bmkg-demo` |
| `kc_operator` | operator | `/orgs/bmkg-demo` |
| `kc_viewer` | viewer | `/orgs/bmkg-demo` |

Client `synerra-web` ikut diimpor; isi `SYNERRA_WEB_URL` (URL publik Synerra, mis.
`http://<host>:8000`) dan `SYNERRA_OIDC_CLIENT_SECRET` (nilai yang sama dipasang di Synerra)
sebelum start pertama, karena realm hanya diimpor sekali. Agar login Synerra berhasil, buat
akun Synerra dengan username yang sama dengan user Keycloak (mis. `kc_operator`).

`start-dev` hanya untuk uji. Produksi memakai Keycloak tim terkait dengan TLS.

## 5. Daftar uji

| # | Langkah | Hasil yang diharapkan |
|---|---|---|
| 1 | Buka Seisra, klik **Masuk dengan SSO** | Halaman login Keycloak, lalu kembali ke Beranda |
| 2 | Login `kc_viewer`, coba ubah pipeline | Ditolak (403), tombol ubah tidak tersedia |
| 3 | Login `kc_org_admin`, Anggota → Undang email baru | User baru muncul di Keycloak (group + role) dan menerima email aktivasi |
| 4 | Ubah role anggota di Seisra | Role di Keycloak ikut berubah; berlaku pada token berikutnya |
| 5 | Nonaktifkan anggota di Seisra | User Keycloak `enabled=false`, tidak bisa login |
| 6 | Hapus role Seisra user di Keycloak, login | 403 `NO_ROLE` |
| 7 | Biarkan tab terbuka > 5 menit, lalu buka halaman lain | Token diperbarui diam-diam, tidak logout |
| 8 | Keluar | Sesi Keycloak berakhir, kembali ke halaman login |
| 9 | Panggil API dengan token dari realm/client lain | 401 |
| 10 | Trace: buka waveform stasiun org lain lewat Socket.IO | Tidak ada data |

Uji otomatis: `services/api/tests/test_oidc_auth.py` (pasangan RSA lokal dan JWKS tiruan).

## 6. Masalah umum

| Gejala | Penyebab |
|---|---|
| Semua request 401 | `OIDC_ISSUER` tidak sama persis dengan `iss` (http/https, port, slash akhir), atau `aud` tidak memuat `seisra-api` (mapper audience belum ada) |
| 403 `NO_ORG` | Group tidak berawalan `/orgs/`, Full group path mati, atau slug tidak ada di Seisra |
| Undang anggota 503 `DIRECTORY_UNAVAILABLE` | `KEYCLOAK_ADMIN_CLIENT_SECRET` kosong |
| Undang anggota 403/500 dari Keycloak | Service account kurang role `manage-users`/`query-groups`/`view-clients` |
| Login berputar terus | Redirect URI atau Web Origins `seisra-web` tidak memuat URL Seisra |
