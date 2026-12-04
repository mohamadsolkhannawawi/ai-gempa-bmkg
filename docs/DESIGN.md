# Desain Sistem & UI Seisra

> Standar yang harus diikuti setiap implementasi: design system UI, halaman, skema data,
> kontrak API, dan spesifikasi tier. Alasan produk ada di [PRD.md](PRD.md); struktur
> sistem ada di [ARCHITECTURE.md](ARCHITECTURE.md).
>
> Angka plan, harga, dan bobot di dokumen ini adalah **nilai seed awal**. Nilai sebenarnya
> diatur superadmin di database.

---

## 1. Design system UI

### 1.1 Token tema (`web/tailwind.config.js`)

| Token | `seisra` (light) | `seisra-dark` |
|---|---|---|
| primary | `#2f4e7e` | `#7aa2e3` |
| secondary | `#0f766e` | `#2dd4bf` |
| accent | `#b45309` | `#fbbf24` |
| base-100 / 200 / 300 | `#ffffff` / `#f6f7f9` / `#e4e7ec` | `#10151d` / `#161c26` / `#222b38` |
| base-content | `#0f172a` | `#e2e8f0` |
| info / success / warning / error | `#2563eb` / `#15803d` / `#b45309` / `#dc2626` | `#60a5fa` / `#4ade80` / `#fbbf24` / `#f87171` |
| radius | box 0.75rem, btn 0.5rem | sama |

Warna canvas (`web/src/style.css:304-322`, dibaca oleh `utils/theme-colors.ts`):
`--wave-stroke`, `--wave-grid`, `--wave-label`, `--pick-p`, `--pick-s`, `--pick-generic`.

**Aturan:**
- Jangan menulis warna hex di komponen. Pakai kelas DaisyUI (`text-primary`, `badge-warning`, …) atau variabel di atas.
- Token baru ditambahkan ke **kedua** tema sekaligus.

### 1.2 Tipografi

- **Inter** untuk UI.
- **JetBrains Mono** dengan `tabular-nums` untuk koordinat, waktu, kredit, harga, metrik, dan hash.

### 1.3 Kelas & komponen bersama

| Kebutuhan | Pakai |
|---|---|
| Halaman | `.app-page` (max-w-7xl) + `PageHeader` (judul, deskripsi, breadcrumb, slot `#actions`) |
| Kartu | `.app-card`; versi redup/empty `.app-card-muted` |
| Pilihan segmen (mode, tier) | `.app-segmented` + `.app-segment` / `.app-segment-active` / `.app-segment-disabled` |
| Chip/badge | `.app-chip`, `.app-chip-primary`; status pakai `badge badge-{warning,success,error} badge-outline` |
| Tabel | `.app-table` + `Pagination` |
| Daftar label–nilai | `.app-dl` |
| Modal | `<dialog>` + `.app-modal-box` |
| Kosong / terkunci | `EmptyState` (title, description, icon, loading) |
| Form | `Input` (label, error, type, icon) |
| Tombol ikon | `.app-icon-btn`, `.app-icon-btn-danger` |

### 1.4 Konvensi frontend

- Folder: `web/src/domain/<fitur>/<komponen-kebab>/<komponen-kebab>.vue` + `index.ts` barrel.
  Komponen bersama ada di `web/src/components/`.
- Import memakai alias `@src`. Ikon `oh-vue-icons` (`<v-icon name="ri-…">`) wajib
  didaftarkan di `web/src/main.ts`.
- **HTTP:** semua lewat instance `api` (`web/src/utils/api.ts`), dibungkus di
  `web/src/api-service/<fitur>/index.ts` + `types.ts`. Data server memakai TanStack Vue
  Query (`web/src/hooks/use-*.ts`).
- **Bahasa:** semua teks UI berbahasa Indonesia, termasuk label menu yang masih Inggris
  saat menyentuh file terkait.
- **Gaya kode:** Prettier (`web/.prettierrc.cjs`: 2 spasi, tanpa titik koma, single quote,
  lebar 120) dan ESLint (`npm run lint`).
- **Responsif:** desktop (navbar atas) dan < md (bottom menu). Setiap halaman baru dicek
  di light, dark, dan lebar ponsel (≈ 375 px).
- **Angka dari API:** frontend tidak menghitung kredit atau harga; angka selalu dari API.

## 2. Navigasi & akses

### 2.1 Route

Route yang sudah ada tetap: `/`, `/eq-view`, `/station-view`, `/trace-view`,
`/origin-locator-view/...`, `/config/user`, `/config/station`, `/config/pipeline`.

Route baru:

| Route | Halaman | Lihat | Ubah |
|---|---|---|---|
| `/config/plan` | Plan & Kredit | semua | org_admin |
| `/config/pipeline` | AI Pipeline (dirombak) | semua | org_admin |
| `/config/station` | Stasiun (katalog, form, import) | semua | org_admin |
| `/config/user` | Anggota org (role, undangan) | org_admin | org_admin |
| `/config/organization` | Profil org, batas kredit per run, stasiun prioritas fallback | org_admin | org_admin |
| `/config/billing` | Invoice | org_admin, superadmin | superadmin (tandai lunas) |
| `/config/account` | Profil pribadi, ganti password | semua | diri sendiri |
| `/admin/catalog` | Plan, bobot tier, status & model card | superadmin | superadmin |
| `/workbench` | Data Workbench | operator+ | operator+ |
| `/workbench/runs/:id` | Detail / compare run | operator+ | operator+ |
| `/accept-invite` | Terima undangan (publik) | — | — |

- Setiap route diberi `meta.roles`. Guard `beforeEach` membaca profil dari `useGetProfile`;
  jika ditolak, kembali ke `/` dengan toast "Anda tidak punya akses ke halaman ini".
- Menu **Workbench** ditambahkan di `web/src/constants/navbar.ts`. Bottom menu
  (`admin-bottom-menu.vue`) berubah dari 6 menjadi 7 kolom; di < 380 px hanya ikon.

### 2.2 Matriks izin

| Aksi | superadmin | org_admin | operator | viewer |
|---|:-:|:-:|:-:|:-:|
| Kelola semua org, plan, bobot tier, status model, tandai invoice lunas | ✓ | | | |
| Kelola anggota org (undang, role, nonaktifkan) | ✓ | ✓ | | |
| Ganti plan, top-up, ubah pipeline live | ✓ | ✓ | | |
| Kelola stasiun org | ✓ | ✓ | | |
| Jalankan & bandingkan run Workbench | ✓ | ✓ | ✓ | |
| Koreksi pick / commit event | ✓ | ✓ | ✓ | |
| Lihat peta, event, trace, Origin Locator | ✓ | ✓ | ✓ | ✓ |
| Lihat sisa kredit & pemakaian org | ✓ | ✓ | ✓ | ✓ |

## 3. Skema data

### 3.1 `pipeline_ctx`

Ada di setiap pesan Kafka setelah ingest.

```json
{
  "lane_id": "std-9f2c",
  "org_ids": ["org_a", "org_b"],
  "run_id": null,
  "source": "live",
  "profile_version": 7,
  "stages": ["p_pick", "phase_arrival", "association", "locmag"],
  "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"}
}
```

Untuk Workbench: `source: "sandbox"`, `run_id: "run_…"`, `lane_id` sama dengan `run_id`,
dan `org_ids` hanya berisi org peminta.

### 3.2 `execution_meta`

Ada di setiap dokumen hasil, respons endpoint hasil, dan pesan WebSocket.

```json
{
  "source": "live",
  "lane_id": "std-9f2c",
  "run_id": null,
  "profile_version": 7,
  "mode": "default",
  "preset": "standard",
  "stages_executed": ["p_pick", "phase_arrival", "association", "locmag"],
  "stages_skipped": [],
  "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"},
  "tier_status": {"p_pick": "available", "phase_arrival": "available", "association": "available", "locmag": "available"},
  "model_variants": {"p_pick": "aic_v1[medium]", "locmag": "cnnset_locmag_new[medium]"},
  "metrics": {"latency_ms": 412, "picks_detected": 14, "clusters_formed": 2},
  "credits": {"weight_per_station_hour": 8, "billing_weight": 8},
  "degraded": null
}
```

- `degraded` = `{"reason": "quota_exhausted", "requested_profile_version": 7}` saat
  fallback berjalan.
- **Kepatuhan:** `tiers` dan `profile_version` harus sama dengan profil aktif org, kecuali
  saat `degraded`.

**Field bertingkat:** field yang tidak dihitung **tidak dikirim** (bukan `null`, bukan
angka karangan).

```json
// locmag low
{ "lat": -8.41, "lon": 116.32, "depth_km": 10, "depth_fixed": true, "mag": 4.6 }
// locmag extra_high
{ "lat": -8.437, "lon": 116.305, "depth_km": 14.2, "mag": 4.71, "mag_uncertainty": 0.12,
  "erh_km": 3.1, "erz_km": 5.4, "confidence_level": 0.9,
  "error_ellipse": {"major_km": 3.8, "minor_km": 2.2, "azimuth_deg": 41},
  "station_residuals": [{"station": "IA.MNAI", "residual_s": 0.21}] }
```

### 3.3 Koleksi MongoDB

Koleksi yang sudah ada dan berubah:

| Koleksi | Perubahan |
|---|---|
| `user` | + `org_id`, `role: superadmin\|org_admin\|operator\|viewer`, `must_change_password`, `email`, `email_verified`, `invited_by`. Field `stations[]`/`disable_stations[]` digantikan `org_stations`. |
| `station` | + `owner_org_id` (null = katalog bersama). Seed tidak menghapus stasiun ber-`owner_org_id`. |
| `pick`, `arrival`, `cluster`, `event`, `magnitude` | + `org_ids[]`, `source: live\|sandbox`, `run_id`, `execution_meta`, field bertingkat §3.2. |
| `pipeline_config` | Digantikan `pipeline_profiles`; dibaca sekali untuk migrasi lalu dibiarkan. |

Koleksi baru:

| Koleksi | Field utama | Index |
|---|---|---|
| `organizations` | `name, slug, created_at, status: active\|frozen, settings{workbench_max_credits_per_run, fallback_station_ids[]}` | `slug` unik |
| `org_stations` | `org_id, station_id, enabled, added_at` | (`org_id`,`station_id`) unik |
| `invites` | `org_id, email_or_username, role, token_hash, expires_at, accepted_at` | `token_hash` unik |
| `plans` | `plan_id, name, price_idr, monthly_credits, station_quota, max_tier, is_default, is_free, active` | `plan_id` unik |
| `pricing_catalog` | `stage, tier, weight, status: available\|preview\|planned, version, updated_by, updated_at` | (`stage`,`tier`) unik |
| `model_registry` | `stage, tier, model_id, version, metrics{}, benchmark_version, status, released_at` | (`stage`,`tier`,`version`) |
| `subscriptions` | `org_id, plan_id, period_start, period_end, status: active\|past_due\|canceled, provider, price_snapshot_idr` | `org_id` |
| `pipeline_profiles` | `org_id, mode: default\|custom, preset, spec, spec_hash, version, billing_weight, active, lane_id, draft_spec` | (`org_id`,`active`) |
| `credit_ledger` | `org_id, period, type: grant\|usage\|topup\|reservation\|release\|adjustment, millicredits (±), ref, at` | (`org_id`,`period`,`at`) |
| `subscription_events` | `org_id, type, from, to, actor_id, at` | (`org_id`,`at`) |
| `quotes` | `quote_id, org_id, items[], total_idr, catalog_version, expires_at` | `quote_id` unik, TTL `expires_at` |
| `invoices` | `org_id, quote_id, amount_idr, status: pending\|paid\|void, provider, provider_ref, paid_at, marked_by` | (`org_id`,`status`) |
| `analysis_runs` | `run_id, org_id, created_by, source_type: upload\|fdsn\|snapshot, inputs{}, spec, compare_group_id, status, progress{}, credits_reserved, credits_charged, execution_meta, created_at, finished_at` | (`org_id`,`created_at`) |
| `notifications` | `org_id, type: credits_80\|credits_100\|fallback_on\|fallback_off, read_by[], at` | (`org_id`,`at`) |

Index koleksi hasil: (`org_ids`,`source`,`timestamp`) dan (`run_id`).

**Aturan nilai:**
- Uang = integer Rupiah. Kredit = integer **mili-kredit** (1 kredit = 1000).
- Waktu = UTC ISO-8601.

### 3.4 Key Redis

Key pipeline AI ada di `redis-ai` (tanpa eviksi, wajib TTL). `credits:*` dan `*_history`
ada di Redis utama.

| Key | Isi | TTL |
|---|---|---|
| `pipeline:lane:{lane_id}` | `{version, spec, stations[], org_ids[]}` | tanpa TTL; dihapus saat lane tidak dipakai |
| `{lane_id}:ai_pick_{N.S.L.C}` | Buffer pick per lane (menggantikan `ai_pick_*`) | 600 s |
| `{lane_id}:arrival_pick:{pick_id}` | Arrival per lane | 60 s |
| `{lane_id}:cluster:{id}` | Cluster per lane | 60 s |
| `picked_station` | Set stasiun yang baru di-pick (sudah ada; nanti per lane) | tanpa TTL; ukurannya dibatasi jumlah stasiun |
| `credits:{org_id}` | Saldo mili-kredit (cache ledger) | 5 menit |
| `{N.S.L.C}_history` | Waveform terbaru (sudah ada) | dikelola flusher |

### 3.5 Profil tier bersama (`shared/tier-profiles.json`)

Satu sumber untuk worker, API, dan fixture preview.

```json
{
  "version": 1,
  "weights": {"low": 1, "medium": 2, "high": 4, "extra_high": 7},
  "stages": {
    "p_pick": {
      "low":    {"algorithm": "aic", "channels": ["Z"], "aic_threshold": 800, "ncheck": 6},
      "medium": {"algorithm": "aic", "channels": ["Z","N","E"], "aic_threshold": 500, "ncheck": 4},
      "high":   {"algorithm": "cnn", "model": "cnnset_8s_20hz_0", "prob_threshold": 0.5, "overlap": 0.75},
      "extra_high": {"algorithm": "aic+cnn", "prob_threshold": 0.5, "require_components": 3}
    }
  }
}
```

Angka di atas adalah titik awal untuk dikalibrasi pada replay F0. Struktur lengkap untuk
keempat fase mengikuti §5.

## 4. Kontrak API

Prefix `/api/v1`. Envelope sukses `{status: true, message, data}`. Error lihat §4.8.
Semua endpoint butuh token kecuali yang ditandai **publik**.

### 4.1 Pipeline

| Method & path | Role | Request → Response (`data`) |
|---|---|---|
| `GET /pipeline/catalog` | semua | `{stages: {p_pick: {low: {weight, status, model_card?}, …}}, presets[]}` |
| `GET /pipeline/profile` | semua | Profil aktif org + `draft_spec` |
| `POST /pipeline/compile` | semua | `{stages, context: live\|workbench}` → `{valid, errors[], warnings[], spec_hash, tier_status}` |
| `POST /pipeline/estimate` | semua | `{stages}` → `{weight_per_station_hour, lines[], monthly_credits_estimate, credits_left, exhaust_date_estimate}` |
| `POST /pipeline/apply` | org_admin | `{mode, preset?, stages?}` → profil baru (versi +1). Compile ulang + cek `max_tier` & kuota. |
| `POST /pipeline/revert-default` | org_admin | — → profil Standard; draft custom disimpan. |

Contoh `compile`:

```json
// request
{ "stages": { "p_pick": {"enabled": true, "tier": "high"},
              "phase_arrival": {"enabled": false},
              "association": {"enabled": true, "tier": "medium"},
              "locmag": {"enabled": true, "tier": "medium"} },
  "context": "live" }
// data
{ "valid": true, "errors": [],
  "warnings": [{"code": "NO_S_PHASE", "message": "Phase Arrival mati: LocMag memakai waktu P dari P-Pick, tanpa fase S."}],
  "spec_hash": "sha256:4be1…",
  "tier_status": {"p_pick": "preview", "association": "available", "locmag": "available"} }
```

**Aturan validasi compile:**

| Kode | Jenis | Kondisi |
|---|---|---|
| `PPICK_REQUIRED_LIVE` | error | `context=live` dan `p_pick` mati |
| `LOCMAG_NEEDS_ASSOCIATION` | error | `locmag` aktif, `association` mati, dan tidak ada input cluster (Workbench) |
| `PICKS_INPUT_REQUIRED` | error | Workbench: `p_pick` mati tanpa CSV pick |
| `TIER_ABOVE_PLAN` | error | tier > `max_tier` plan |
| `TIER_PLANNED` | error | tier berstatus `planned` |
| `LOCMAG_HIGH_NEEDS_MULTI_STATION` | error | `locmag ≥ high` dengan `association = low` |
| `NO_S_PHASE` | warning | `phase_arrival` mati dan `locmag` aktif |
| `TIER_PREVIEW` | warning | ada tier `preview` (ditagih bobot lebih rendah) |
| `CREDITS_INSUFFICIENT` | warning | estimasi bulanan > sisa kredit periode |

### 4.2 Plan, kredit & billing

| Method & path | Role | Fungsi |
|---|---|---|
| `GET /billing/summary` | semua | Plan aktif, saldo (plan/top-up), pemakaian, perkiraan habis, `exhausted` |
| `GET /billing/usage?from&to&group=day` | semua | Seri pemakaian live vs Workbench |
| `GET /billing/plans` | semua | Daftar plan aktif |
| `POST /billing/quote` | org_admin | `{plan_id}` atau `{topup_credits}` → `{quote_id, items[], total_idr, expires_at}` (15 menit) |
| `POST /billing/checkout` | org_admin | `{quote_id}` → invoice `pending` lewat `PaymentProvider` |
| `GET /billing/invoices` | org_admin, superadmin | Daftar invoice |
| `POST /billing/invoices/{id}/mark` | superadmin | `{status: paid\|void}` → terapkan plan/top-up jika `paid` |
| `POST /billing/webhook/{provider}` | **publik** (verifikasi signature) | Disiapkan untuk gateway; belum aktif |

### 4.3 Organisasi, user & auth

| Method & path | Role | Fungsi |
|---|---|---|
| `POST /user/login` | **publik** | Tetap seperti sekarang (JSON) → `access_token` |
| `GET /user/me` | semua | Lihat contoh di bawah |
| `PUT /user/updatepassword` | semua | Ganti password; menghapus `must_change_password` |
| `POST /auth/signup` | **publik**, jika `ALLOW_SELF_SIGNUP=true` | `{org_name, username, email, password}` → org + org_admin + plan Gratis; email verifikasi |
| `POST /auth/verify-email` | **publik** | `{token}` |
| `POST /org/invites` | org_admin | `{email_or_username, role}` → link undangan (72 jam) |
| `POST /auth/accept-invite` | **publik** | `{token, username, password}` |
| `GET /org/members`, `PUT /org/members/{id}`, `DELETE /org/members/{id}` | org_admin | Kelola anggota & role |
| `POST /org/members/{id}/reset-password` | org_admin | Password sementara (tampil sekali) + `must_change_password` |
| `GET/PUT /org/settings` | org_admin | `settings` organisasi |
| `GET/POST/PUT /admin/orgs`, `/admin/plans`, `/admin/catalog`, `/admin/models` | superadmin | Kelola katalog |

Contoh `GET /user/me`:

```json
{ "user": {"username": "…", "role": "org_admin", "must_change_password": false},
  "org": {"id": "org_a", "name": "…"},
  "plan": {"id": "free", "name": "Gratis", "max_tier": "medium", "station_quota": 5,
           "stations_used": 5, "period_end": "2027-01-04"},
  "credits": {"monthly": 30000, "topup": 0, "used": 21400, "left": 8600,
              "exhaust_date_estimate": "2026-12-29", "exhausted": false},
  "pipeline": {"mode": "default", "preset": "standard", "version": 7,
               "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"},
               "weight_per_station_hour": 8} }
```

Kredit di respons API ditampilkan dalam satuan kredit (desimal maks. 3 digit). Ledger
menyimpan mili-kredit.

### 4.4 Stasiun

| Method & path | Role | Fungsi |
|---|---|---|
| `GET /station/catalog?q&network&page&limit` | semua | Katalog bersama + stasiun milik org |
| `GET /station/org` | semua | Stasiun org + `enabled` + status koneksi |
| `PUT /station/org/{station_id}` | org_admin | `{enabled}`; cek kuota (`STATION_QUOTA_EXCEEDED`) |
| `POST /station` / `PUT /station/{id}` / `DELETE /station/{id}` | org_admin (milik org), superadmin (katalog) | Field: `name, code, network, location, channel[], latitude, longitude, elevation, server_seedlink, server_fdsn` |
| `POST /station/test-connection` | org_admin | `{server_seedlink?, server_fdsn?, network, code}` → `{seedlink: ok\|timeout\|error, fdsn: …, channels[]}` (timeout 5 s) |
| `POST /station/import/preview` | org_admin | CSV / StationXML / URL FDSN → `{valid[], duplicates[], errors[{row, message}]}` (maks. 500 baris) |
| `POST /station/import/commit` | org_admin | `{preview_id}` → simpan baris valid |

Endpoint lama (`/station/getall`, `/station/add`, …) dipertahankan sampai frontend pindah,
lalu dihapus.

### 4.5 Workbench

| Method & path | Role | Fungsi |
|---|---|---|
| `POST /runs/estimate` | operator+ | `{source, inputs, spec}` → `{station_hours, weight, credits, credits_left}` |
| `POST /runs` | operator+ | multipart (file + JSON) atau JSON (FDSN/snapshot) → `{run_id, status: queued}`; kredit dicadangkan; saldo kurang → `402 CREDITS_EXHAUSTED` |
| `GET /runs?compare_group&page` | operator+ | Daftar run org |
| `GET /runs/{id}` | operator+ | Status, progres per fase, `execution_meta`, kredit |
| `GET /runs/{id}/results` | operator+ | Pick/arrival/cluster/event milik run |
| `DELETE /runs/{id}` | pembuat, org_admin | Hapus run + file |

**Input yang diterima:**

| Jenis | Format |
|---|---|
| Waveform | `.mseed`, `.miniseed`, `.sac`, `.zip`; kanal `BH*`/`HH*`/`SH*`; 3 komponen disarankan (Z saja hanya untuk P-Pick low); di-resample ke 20 Hz; 30 detik – 24 jam; maks. 200 MB; divalidasi `obspy.read` |
| Stasiun tambahan | `stations.csv` di dalam zip, kolom seperti `services/api/data/station.csv` |
| Pick eksternal | CSV `network,station,phase,time_utc[,uncertainty_s]` |
| Cluster eksternal | CSV `cluster_id,network,station,phase,time_utc` |
| FDSN | `{stations[], start, end, server: local\|station}` |
| Snapshot | `{stations[], minutes}` (maks. 60) |

Ekstraksi zip menolak path traversal dan symlink.

### 4.6 Hasil

Endpoint hasil yang ada (`/pick/*`, `/arrival/*`, `/cluster/*`, `/event/*`, `/origin/*`)
mendapat:
- filter otomatis `org_ids ∋ org user` dan `source=live` (kecuali diberi `run_id`);
- field `execution_meta` di setiap item;
- auth wajib, termasuk `GET /pick/getbystation`.

### 4.7 WebSocket

- `ws-general` (`/wsevent`, `/wspicking`, `/wsarrivalpick`, `/wscluster`): token lewat
  `?token=`. Tanpa token valid, koneksi ditutup (kode 4401).
- Pesan hanya diteruskan jika `pipeline_ctx.org_ids` memuat org user dan `source=live`.
- Payload: pesan asli + `execution_meta`.

### 4.8 Error

```json
{ "status": false, "code": "TIER_ABOVE_PLAN", "message": "Tier High tidak tersedia di plan Gratis.", "detail": {"stage": "p_pick"} }
```

| HTTP | Kode |
|---|---|
| 400 | `VALIDATION_ERROR`, kode compile §4.1 |
| 401 | `UNAUTHENTICATED` |
| 403 | `FORBIDDEN`, `ORG_FROZEN` |
| 402 | `CREDITS_EXHAUSTED` |
| 404 | `NOT_FOUND` |
| 409 | `STATION_QUOTA_EXCEEDED`, `QUOTE_EXPIRED`, `CATALOG_CHANGED`, `DUPLICATE` |
| 413 | `UPLOAD_TOO_LARGE` |

Exception handler global diperbaiki agar mengembalikan status HTTP yang sebenarnya.

## 5. Spesifikasi tier

### 5.1 Status

| Status | Bisa dipilih | Bobot kredit | UI |
|---|---|---|---|
| `available` | Ya | penuh | label "Tersedia" (tanpa badge) |
| `preview` | Ya | bobot tier `available` terdekat di bawahnya | badge `Preview` + bobot penuh dicoret |
| `planned` | Tidak | — | tombol disabled + tooltip "Segera" |

### 5.2 Matriks per fase

Kolom **Target** = status setelah F3. Model khusus per tier (F6) menggantikan baris ini
lewat registry tanpa mengubah kontrak.

**P-Pick**

| Tier | Algoritma & parameter | Field tambahan | Target |
|---|---|---|---|
| low | AIC, threshold dinaikkan, kanal Z saja, `ncheck` lebih besar | — | available |
| medium | AIC parameter saat ini, 3 kanal | `snr_db` | available |
| high | CNN `cnnset_8s_20hz_0`, ambang probabilitas, overlap 75% | `confidence`, `pick_quality` (A/B/C) | preview |
| extra_high | Konsensus AIC + CNN + cek 3 komponen | + `uncertainty_sec` | preview |

**Phase Arrival**

| Tier | Algoritma & parameter | Field tambahan | Target |
|---|---|---|---|
| low | Konfirmasi P dari pick; S tidak dihitung | `p_time` | available |
| medium | `obspy.signal.trigger.ar_pick` (P+S) pada Z/N/E | `s_time` | available |
| high | `ar_pick` jendela rapat + cek konsistensi S−P dan Vp/Vs | + `sp_interval`, `vpvs_ratio` | available |
| extra_high | high + refinement korelasi silang sub-sampel | + `dt_p`, `dt_s` | preview |

**Association**

| Tier | Algoritma & parameter | Field tambahan | Target |
|---|---|---|---|
| low | Per-pick (perilaku saat ini): event 1 stasiun | `n_stations` = 1 | available |
| medium | Grouping jendela waktu + jarak stasiun, `min_stations=3` | `n_stations`, `station_ids` | available |
| high | DBSCAN ruang-waktu dengan travel-time 1D, `min_stations=3` | + `azimuth_gap`, `rms_residual` | available |
| extra_high | Probabilistik (GaMMA/PyOcto) + pruning outlier | + `association_score` | planned |

**LocMag**

| Tier | Algoritma & parameter | Field tambahan | Target |
|---|---|---|---|
| low | CNN single-pass, kedalaman tetap 10 km | `depth_fixed: true` | available |
| medium | CNN + `minmax_scaler_new` (perilaku saat ini setelah perbaikan) | `station_magnitude` | available |
| high | CNN per stasiun dalam cluster → rata-rata berbobot | + `erh_km`, `erz_km`, `mag_uncertainty` | available |
| extra_high | Bootstrap perturbasi waktu pick → elips error | + `error_ellipse`, `confidence_level`, `station_residuals[]` | preview |

### 5.3 Model card & benchmark

```json
{ "stage": "p_pick", "tier": "high", "model_id": "cnnset_8s_20hz_0", "version": "1.0.0",
  "metrics": {"precision": 0.93, "recall": 0.89, "f1": 0.91, "time_error_s": 0.12},
  "benchmark_version": "bmkg-2026.1", "status": "available", "released_at": "…" }
```

| Fase | Metrik utama |
|---|---|
| P-Pick | F1 pick, galat waktu (s) |
| Phase Arrival | F1 & galat waktu P dan S |
| Association | event recall, false association rate |
| LocMag | galat episenter (km), galat kedalaman (km), MAE magnitudo |

Status naik ke `available` hanya jika metrik utama lebih baik secara bermakna dari tier
`available` di bawahnya, pada dataset benchmark beku yang sama.

## 6. Desain halaman

### 6.1 Navbar & banner global

- **Pill kredit** di `admin-navbar.vue`, di sebelah `LatestEventChip`: `Gratis · 8.600 kredit`
  + mini progress (`.app-chip-primary`). Warnanya `warning` di ≥ 80% dan `error` saat habis.
  Klik membuka `/config/plan`. Di mobile, pill pindah ke dropdown `admin-menu`.
- **Banner fallback** (`alert alert-warning`, di atas konten semua halaman) saat
  `credits.exhausted`: "Kredit habis — pipeline berjalan di tier Low untuk 5 stasiun.
  [Top-up] [Upgrade plan]".
- **Banner wajib ganti password** saat `must_change_password`, yang mengarahkan ke `/config/account`.

### 6.2 `/config/plan`

```
┌ PageHeader: Plan & Kredit ─────────────────────────────── [Top-up kredit] ┐
│ ┌ Saldo ──────────────────────────────────────────────────────────────┐   │
│ │ 8.600 / 30.000 kredit  ███████████████████░░░░░  72% terpakai       │   │
│ │ Perkiraan habis 29 Des · periode baru 4 Jan · laju 40 kredit/jam    │   │
│ └─────────────────────────────────────────────────────────────────────┘   │
│ ┌ Gratis ✓ Aktif ┐ ┌ Basic ─────────┐ ┌ Pro ───────────┐ ┌ Institusi ┐   │
│ │ Rp 0           │ │ Rp 750rb/bln   │ │ Rp 2jt/bln     │ │ Hubungi   │   │
│ │ 30.000 kredit  │ │ 120.000 kredit │ │ 500.000 kredit │ │ kami      │   │
│ │ 5 stasiun      │ │ 15 stasiun     │ │ 40 stasiun     │ │           │   │
│ │ s.d. Medium    │ │ s.d. High      │ │ s.d. Extra High│ │           │   │
│ │ (dipakai)      │ │ [Upgrade]      │ │ [Upgrade]      │ │           │   │
│ └────────────────┘ └────────────────┘ └────────────────┘ └───────────┘   │
│ Riwayat pemakaian: grafik kredit per hari (live vs Workbench)            │
└───────────────────────────────────────────────────────────────────────────┘
```

- Upgrade/Top-up membuka modal ringkasan quote → "Buat invoice". Invoice `pending` tampil
  di kartu dengan teks "Menunggu konfirmasi pembayaran".
- Grafik pemakaian mengikuti panduan chart yang ada (tema-aware, warna dari token).

### 6.3 `/config/pipeline`

```
┌ PageHeader: AI Pipeline ──────────────────────────── [Default | Custom] ┐
│ Mode Default: kartu "Standard · 4 fase Medium · 8 kredit/jam-stasiun"   │
│ (+ preset Hemat 4 dan Presisi 16 sebagai pilihan cepat)                 │
│                                                                         │
│ Mode Custom:                                         ┌ Ringkasan ─────┐ │
│ (1 P-Pick)──▶(2 Arrival)──▶(3 Association)──▶(4 LocMag)│ P-Pick  High  │ │
│               redup+Skipped                         │  2 (normal 4)  │ │
│ ┌ 1 P-Pick ─────────────────────── [●On] ┐          │ Arrival  off 0 │ │
│ │ [Low 1][Medium 2][High 4·Preview][XH 7]│          │ Assoc.  Med  2 │ │
│ │ F1 0,82 → 0,91 · galat 0,12 s          │          │ LocMag  Med  2 │ │
│ └────────────────────────────────────────┘          │ = 6 kredit/jam │ │
│ ┌ 2 Phase Arrival ─────────────── [○Off] ┐          │ ×5 stasiun ×720│ │
│ │ LocMag akan memakai waktu P saja.      │          │ ≈21.600/bulan ✓│ │
│ └────────────────────────────────────────┘          │ ⚠ Tanpa fase S │ │
│                                                     │ [Validasi &    │ │
│                                                     │  Terapkan]     │ │
└─────────────────────────────────────────────────────└────────────────┘─┘
```

- Pilihan tier memakai `.app-segmented`. Tiap segmen menampilkan bobot kredit; `preview`
  diberi badge, `planned` disabled, dan tier > `max_tier` dikunci dengan ikon gembok +
  tautan "Upgrade plan".
- Metrik model card (§5.3) tampil di bawah segmen untuk tier yang dipilih.
- Setiap perubahan memanggil `compile` + `estimate` (debounce 300 ms). Tombol Terapkan
  nonaktif jika `valid=false`; pesan error tampil di kartu fase terkait.
- Panel ringkasan sticky di desktop; di mobile menjadi bar bawah yang bisa dibuka.
- Viewer/operator: semua kontrol disabled + catatan "Hanya admin organisasi yang dapat
  mengubah pipeline".

### 6.4 `/workbench`

```
┌ PageHeader: Data Workbench ─────────────────────────── [Riwayat run] ┐
│ ┌ Input ───────────────────┐ ┌ Hasil ───────────────────────────────┐ │
│ │ [Upload|FDSN|Snapshot]   │ │ Run A: Standard     Run B: Custom    │ │
│ │ ⇪ tarik file .mseed/.zip │ │ ┌ Pick ──┐┌ Arrival ┐┌ Event ──────┐ │ │
│ │ Stasiun: IA.MNAI, +3     │ │ │ 14 | 22││ P | P+S ││ M4.6 | M4.71│ │ │
│ │ Konfigurasi A: Standard ▾│ │ └────────┘└─────────┘│ ERH — | 3.1 │ │ │
│ │ ☑ Bandingkan  B: Custom ▾│ │ Latensi 412 | 1.380 ms└─────────────┘ │ │
│ │ Estimasi: A 32 + B 52 kr │ │ waveform Z/N/E + garis P (--pick-p)   │ │
│ │ (saldo 8.600 kredit)     │ │ dan S (--pick-s) per run              │ │
│ │ [Jalankan analisis]      │ │                                       │ │
│ └──────────────────────────┘ └───────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────┘
```

- Di mobile, panel ditumpuk; hasil menjadi tab per run, dan kartu selisih metrik
  diletakkan di atas waveform.
- Status run (`queued`/`running`/`done`/`failed`) dengan progres per fase. Polling
  `GET /runs/{id}` tiap 3 detik sampai selesai.

### 6.5 Stasiun, anggota, organisasi

| Halaman | Isi |
|---|---|
| `/config/station` | Tab **Katalog** (peta + tabel + filter, centang aktif), **Stasiun Org** (status Online/Terlambat/Mati, toggle aktif), **Import** (upload → tabel pratinjau valid/duplikat/error → konfirmasi). Header berisi progress kuota (`progress progress-primary`, `12 / 15 stasiun`). Form manual memakai `station-form.vue` + tombol "Tes koneksi" yang menampilkan kanal tersedia. |
| `/config/user` | Tabel anggota (username, role, status undangan), tombol "Undang" (modal: email/username + role → link salin), aksi ubah role, nonaktifkan, reset password (password sementara tampil sekali). |
| `/config/organization` | Nama org, batas kredit per run Workbench, urutan stasiun prioritas fallback (drag list maks. 5). |
| Onboarding | Org baru: banner "Plan Gratis aktif · 30.000 kredit/bulan · pipeline Standard" → modal 2 langkah: pilih maks. 5 stasiun (estimasi kredit tampil), lalu selesai. |

### 6.6 Aturan render hasil

| Kondisi `execution_meta` | Tampilan |
|---|---|
| `tiers[stage]` ada | `.app-chip`: `LocMag · High` |
| `tier_status[stage] = preview` | + `badge badge-warning badge-outline`: `Preview` (tooltip: "Model khusus tier ini belum lulus benchmark; kredit dihitung seperti tier di bawahnya.") |
| stage di `stages_skipped` | Panel diganti `EmptyState`: "Fase ini tidak aktif di pipeline organisasi Anda" + tombol ke `/config/pipeline` |
| field opsional tidak ada | Baris `.app-dl` disembunyikan (bukan "—") |
| `degraded` | `badge badge-error badge-outline`: `Fallback Low` |

Perubahan per halaman:
- **Home**: kartu "Plan & Kredit" + badge tier di feed.
- **Events**: badge di `EventDetailDrawer` + elips error di peta bila ada.
- **Trace**: garis S hanya bila dihitung.
- **Origin Locator**: `EmptyState` untuk LocMag yang di-skip.

### 6.7 `dev:preview`

- Fixture baru di `web/src/preview/fixtures.ts`: `plans`, `pricingCatalog`, `billingSummary`,
  `pipelineProfile`, `modelCards`, `runs`, `invites`, `orgMembers`. Rute mock baru
  ditambahkan di `web/src/preview/mock-adapter.ts` untuk setiap endpoint §4.
- `web/src/preview/tier-fixtures.ts` membangkitkan hasil pick/arrival/cluster/event
  secara deterministik dari `shared/tier-profiles.json`, sehingga setiap preset
  menghasilkan angka berbeda sesuai aturan §5.
- Query pengalih: `?role=viewer|operator|org_admin|superadmin`, `plan=free|basic|pro`,
  `credits=0|80|full`, `degraded=1`.
- Build produksi tidak boleh memuat kode preview. CI memeriksa `preview-admin` tidak ada di `dist`.
