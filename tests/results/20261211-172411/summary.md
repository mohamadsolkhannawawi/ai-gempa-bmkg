# Hasil uji rilis 20261211-172411

```
commit: 5e8d451a6ee93650c449bffbd6d09d6ca05d1cd5 (2026-12-11 17:22:42 +0000)
branch: main
local changes: 52 file(s)
time (UTC): 2026-12-11T17:24:11Z
```

## Langkah

| Langkah | Kode keluar | Durasi (detik) | Hasil |
|---|---|---|---|
| info | 0 | 0 | LULUS |
| perf | 0 | 462 | LULUS |
| sso | 0 | 51 | LULUS |

## Pemeriksaan

22 lulus, 1 gagal.

### Gagal

- [perf] PT-01/PT-02 (k6 run or threshold)

| Langkah | Hasil | Pemeriksaan |
|---|---|---|
| perf | FAIL | PT-01/PT-02 (k6 run or threshold) |
| sso | PASS | FT-AUTH-04 API runs in SSO mode (/auth/config provider oidc) |
| sso | PASS | FT-AUTH-04 kc_superadmin logs in on the Keycloak page (Authorization Code + PKCE) |
| sso | PASS | FT-AUTH-04 kc_superadmin opens Seisra as superadmin |
| sso | PASS | FT-AUTH-04 kc_org_admin logs in on the Keycloak page (Authorization Code + PKCE) |
| sso | PASS | FT-AUTH-04 kc_org_admin opens Seisra as org_admin of bmkg-demo |
| sso | PASS | FT-AUTH-04 kc_operator logs in on the Keycloak page (Authorization Code + PKCE) |
| sso | PASS | FT-AUTH-04 kc_operator opens Seisra as operator of bmkg-demo |
| sso | PASS | FT-AUTH-04 kc_viewer logs in on the Keycloak page (Authorization Code + PKCE) |
| sso | PASS | FT-AUTH-04 kc_viewer opens Seisra as viewer of bmkg-demo |
| sso | PASS | FT-AUTH-04 wrong password is refused by Keycloak |
| sso | PASS | FT-AUTH-04 SSO viewer cannot change the pipeline (403) |
| sso | PASS | FT-AUTH-04 token from another realm/client is refused (401) |
| sso | PASS | FT-ORG-05 invite creates the account (HTTP 200) |
| sso | PASS | FT-ORG-05 invited user exists in Keycloak |
| sso | PASS | FT-ORG-05 invited user is in group /orgs/bmkg-demo with role operator |
| sso | PASS | FT-ORG-05 activation email sent (Keycloak -> SMTP) |
| sso | PASS | FT-ORG-05 invited member logs in as operator |
| sso | PASS | FT-ORG-05 role change in Seisra applies in Keycloak |
| sso | PASS | FT-ORG-05 next login carries the new role (viewer) |
| sso | PASS | FT-ORG-05 deactivating in Seisra disables the Keycloak user |
| sso | PASS | FT-ORG-05 deactivated member can no longer log in |
| sso | PASS | FT-AUTH-05 Keycloak account without a Seisra role is refused (403 NO_ROLE) |

## Performa

Lihat `perf/summary.md`.

Rahasia disensor di 3 file.
