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
| `/config/billing/print/:id` | Invoice siap cetak (label "Rahasia", waktu dan nama pencetak) | org_admin, superadmin | — |
| `/config/audit` | Log audit (`GET /admin/audit`); org_admin hanya organisasinya; superadmin juga melihat status integritas rantai hash (`GET /admin/audit/verify`); label kerahasiaan dan periode di bawah tabel | org_admin, superadmin | — |
| `/config/account` | Profil pribadi, ganti password; dibuka paksa selama `must_change_password` | semua | diri sendiri |
| `/admin/catalog` | Plan, bobot tier, status & model card | superadmin | superadmin |
| `/workbench` | Data Workbench | operator+ | operator+ |
| `/workbench/runs/:id` | Detail / compare run | operator+ | operator+ |
| `/accept-invite` | Terima undangan (publik) | — | — |
| `/verify-email` | Verifikasi email self-signup (publik) | — | — |
| `/signup` | Daftar organisasi baru (publik, hanya jika `ALLOW_SELF_SIGNUP=true`) | — | — |

- Setiap route diberi `meta.roles`. Guard `beforeEach` membaca profil dari `useGetProfile`;
  jika ditolak, kembali ke `/` dengan toast "Anda tidak punya akses ke halaman ini".
- Menu **Workbench** ditambahkan di `web/src/constants/navbar.ts`. Bottom menu
  (`admin-bottom-menu.vue`) berubah dari 6 menjadi 7 kolom; di < 420 px hanya ikon.
- Logout otomatis setelah `VITE_IDLE_LOGOUT_MIN` menit tanpa input (default 30, nilai build;
  `0` mematikan untuk layar pemantauan). Peringatan tampil 1 menit sebelumnya; aktivitas
  dibagi antar-tab.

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

Ada di setiap dokumen hasil (`pick`, `arrival`, `cluster`, `event`), pesan Kafka/WebSocket
hasil, dan respons endpoint hasil. Dibuat oleh `ai/shared/seisra_pipeline/meta.py`.

```json
{
  "source": "live",
  "lane_id": "std-4be1a2",
  "run_id": null,
  "profile_version": 3,
  "profile_versions": {"<org_id>": 7},
  "mode": "default",
  "preset": "standard",
  "stages_executed": ["p_pick", "phase_arrival", "association", "locmag"],
  "stages_skipped": [],
  "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"},
  "tier_status": {"p_pick": "available", "phase_arrival": "available", "association": "available", "locmag": "available"},
  "model_variants": {"p_pick": "aic[medium]", "locmag": "cnn_scaled[medium]"},
  "metrics": {"stations_used": 3},
  "credits": {"weight_per_station_hour": 8, "billing_weight": 8},
  "degraded": null,
  "latency_ms": {"p_pick": 41.2, "phase_arrival": 180.5},
  "unavailable": {"locmag": {"erh_km": "min_stations", "erz_km": "min_stations"}}
}
```

- `model_variants[stage]` = nama model terdaftar (§5.4) atau `<algoritma>[<tier>]` bawaan.
- `latency_ms` = waktu proses per fase (diukur di worker) untuk fase sampai dokumen ini.
- `unavailable` (PRD D10) = field tambahan tier (daftar `fields` di `tier-profiles.json`)
  yang tidak bisa dihitung untuk dokumen ini, dengan kode alasan: `no_window`, `short_window`,
  `no_horizontal`, `p_from_pick`, `s_single_band`, `min_stations`, `not_computed`. Field itu
  tidak dikirim di dokumen. Tidak ada nilai simulasi atau skenario.

- `stages_executed` = fase aktif sampai fase yang membuat dokumen itu; `stages_skipped` = fase
  yang mati di pipeline. `profile_version` = versi lane; `profile_versions` = versi profil
  tiap organisasi di lane itu.
- `degraded` = `{"reason": "quota_exhausted"}` saat lane fallback; `billing_weight` lane
  fallback = 0.
- **Kepatuhan:** `tiers` harus sama dengan profil aktif tiap organisasi saat hasil dibuat,
  kecuali `degraded` (dicek job `compliance_audit`).

**Field bertingkat:** field yang tidak dihitung **tidak dikirim** (bukan `null`, bukan
angka karangan). Nama field event mengikuti event lama (`longitude`, `latitude`, `depth`).

```json
// event, locmag low
{ "latitude": -8.41, "longitude": 116.32, "depth": 10, "depth_fixed": true, "arrival_source": "p_pick" }
// event, locmag extra_high
{ "latitude": -8.437, "longitude": 116.305, "depth": 14.2, "mag_uncertainty": 0.12,
  "erh_km": 3.1, "erz_km": 5.4, "confidence_level": 0.9,
  "error_ellipse": {"major_km": 3.8, "minor_km": 2.2, "azimuth_deg": 41},
  "station_residuals": [{"station": "IA.MNAI", "residual_km": 2.1}], "arrival_source": "phase_arrival" }
```

Magnitudo tetap di koleksi `magnitude` (`type`, `value`, dan `uncertainty` bila dihitung).

### 3.3 Koleksi MongoDB

Koleksi yang sudah ada dan berubah:

| Koleksi | Perubahan |
|---|---|
| `user` | + `org_id`, `role: superadmin\|org_admin\|operator\|viewer`, `is_active`, `must_change_password`, `email`, `email_verified`, `invited_by`, `legacy_role` (migrasi), `last_login_at` (login sukses), `password_history[]` (3 hash password sebelumnya, mode `local`). `stations[]` dimigrasikan ke `org_stations`. |
| `station` | + `owner_org_id` (null = katalog bersama), `seeded` (dibuat seed CSV). Seed hanya menghapus dokumen `seeded`. |
| `pick`, `arrival`, `cluster`, `event`, `magnitude` | + `org_ids[]`, `source: live\|sandbox`, `run_id`, `lane_id`, `execution_meta`, field bertingkat §5.2. Data lama di-backfill ke org Default (`migrate_orgs.py`). |
| `pipeline_config` | Tidak dipakai lagi (digantikan `pipeline_profiles`). |

Koleksi baru:

| Koleksi | Field utama |
|---|---|
| `organizations` | `name, slug, created_at, status: active\|frozen, credits_exhausted, settings{workbench_max_credits_per_run, fallback_station_ids[]}` |
| `org_stations` | `org_id, station_id, enabled, added_at` |
| `invites` | `org_id, email_or_username, role, token_hash, invited_by, expires_at, accepted_at` |
| `plans` | `plan_id, name, price_idr, monthly_credits, station_quota, max_tier, is_default, is_free, purchasable, contact_only, active, sort` (+ baris `topup`: `price_idr_per_10k`) |
| `pricing_catalog` | `stage, tier, weight, status: available\|preview\|planned, version, updated_by, updated_at` |
| `model_registry` | `stage, tier, model_id, version, metrics{}, benchmark_version, status, released_at, registered_by` |
| `subscriptions` | `org_id, plan_id, pending_plan_id, renewal: contract\|prepaid, period_start, period_end, status, provider, price_snapshot_idr, migrated`. `renewal` kosong = `contract` |
| `pipeline_profiles` | `org_id, mode: default\|custom, preset, spec, spec_hash, version, weight, billing_weight, active, draft_spec, created_by, created_at` |
| `pipeline_lanes` | `lane_id, source: live, spec, spec_hash, mode, preset, weight, billing_weight, tier_status, degraded, stations[], org_ids[], profile_versions{}, version, updated_at` — dibaca worker AI |
| `credit_ledger` | `org_id, period, bucket: plan\|topup, type: grant\|usage\|topup\|reservation\|release\|adjustment, millicredits (±), kind: live\|workbench, ref, at` (append-only) |
| `usage_minutes` | `org_id, hour, minutes{MM: bobot × stasiun}, charged` — pengukuran live per menit; jam yang tertutup menjadi satu entri ledger `meter:<jam>` |
| `subscription_events` | `org_id, type, from, to, actor_id, at` |
| `quotes` | `quote_id, org_id, items[], total_idr, credits_before, credits_after, catalog_version, expires_at`. Item plan: `action, list_price_idr, discount_idr, amount_idr, monthly_credits, period_start, period_end`; item top-up: `credits, amount_idr, expires_at` |
| `invoices` | `number` (`INV-YYYY-000123`, unik), `org_id, quote_id` (unik), `items[], amount_idr, status: pending\|paid\|void, provider, provider_ref, snap_url? (internal sampai lunas atau batal), created_by, created_at, marked_by, marked_at`. Status hanya berpindah dari `pending` lewat satu update bersyarat; `marked_by` ≠ `created_by` |
| `counters` | `_id` (`invoice:{tahun}`), `seq` — dinaikkan atomik (`$inc`) untuk nomor invoice |
| `uploads` | `upload_id, org_id, created_by, dir, summary{stations[], start, end, station_hours, *_csv}` |
| `analysis_runs` | `run_id, org_id, created_by, source_type: upload\|fdsn\|snapshot, inputs{}, spec, spec_hash, tier_status, weight, billing_weight, compare_group_id, status: queued\|running\|done\|failed, progress{}, station_hours, processed_station_hours, credits_reserved, credits_charged, settled, refunded, error, created_at, finished_at, label` |
| `station_imports` | `preview_id, org_id, rows[], created_by, expires_at` |
| `notifications` | `org_id, type: credits_80\|credits_100\|fallback_on\|fallback_off, period, read_by[], at` |
| `alerts` | `type: compliance_mismatch\|ledger_duplicate\|ledger_negative_plan\|invoice_not_fulfilled\|plan_paid_twice, …, resolved` |
| `login_attempts` | `_id` (username yang dicoba, ada atau tidak), `failed`, `locked_until`, `updated_at` (TTL 1 hari). Mode `local` |
| `audit_log` | `seq` (unik, +1), `at, actor_id, actor_username, org_id, action, object_type, object_id, ip` (hop pertama `X-Forwarded-For`, atau IP klien), `result: success\|failure, detail{}` (tanpa password/token), `prev_hash`, `hash` = sha256(`prev_hash` + JSON kanonik entri). Append-only: tidak ada endpoint ubah/hapus; `utils/audit.py` `verify_chain` mendeteksi entri yang diubah. Entri genesis `prev_hash` = 64 × `0` |

Index dibuat oleh `services/api/scripts/ensure_indexes.py`.

Nilai `audit_log.action`: `auth.login` (`detail.reason` saat gagal: `invalid_credentials`,
`locked`, `disabled`, `email_not_verified`), `auth.password_change`, `auth.password_reset`,
`org.signup`, `org.invite_create`, `org.invite_revoke`, `org.invite_accept`,
`org.member_update`, `org.member_deactivate`, `org.settings_update`, `station.enable`,
`station.disable`, `station.create`, `station.update`, `station.delete`, `station.import`,
`pipeline.apply`, `pipeline.revert_default`, `event.commit` (koreksi event), `billing.checkout`,
`billing.invoice_mark`, `admin.org_create`, `admin.org_update`, `admin.plan_update`,
`admin.catalog_update`, `admin.model_register`, `admin.alert_resolve`, `run.create`, `run.delete`.
Penulisan lewat router lama (`/user`, `/station`, `/event`, `/mapview`, `/arrival`,
`/cluster`, `/pick`, `/config`, `/origin`) yang tidak punya aksi sendiri dicatat sebagai
`data.write` dengan `detail.method` dan `detail.path`, tanpa isi request
(`utils.audit.AuditedRoute`). Aksi pengubah (`station.update`, `org.member_update`, `org.settings_update`,
`admin.org_update`, `admin.plan_update`) menyimpan nilai lama dan baru di `detail.changed`.
Setiap respons 403 (kecuali login, yang mencatat dirinya sendiri) dicatat sebagai `access.denied`
dengan `object_type: "endpoint"`, `object_id: "<METHOD> <path>"`, `result: "failure"`, dan
`detail.code` (handler 403 di `controller_api.py`).

**Aturan nilai:**
- Uang = integer Rupiah. Kredit = integer **mili-kredit** (1 kredit = 1000); API
  menampilkan kredit (desimal maks. 3 digit).
- Waktu = UTC.

### 3.4 Key Redis

Key pipeline AI ada di `redis-ai` (tanpa eviksi, wajib TTL). `*_history` ada di Redis utama.
Profil lane **tidak** di Redis: worker membaca koleksi `pipeline_lanes` (cache 10 detik).

| Key | Isi | TTL |
|---|---|---|
| `{lane_id}:ai_pick_{N.S.L.C}` | Stream buffer detektor AIC per lane | 600 s |
| `buf:{scope}:{N.S}:{Z\|N\|E}` | Waveform 20 Hz terakhir per stasiun (`scope` = `live` atau run id); ditulis P-Pick, dibaca P-Pick & Phase Arrival | 600 s; isi 60 s (live) / 300 s (run) |
| `pa:pending:{scope}:{N.S}` | Hash pick yang menunggu jendela Phase Arrival | 300 s |
| `arrival_pick:{pick_id}` | Hasil Phase Arrival untuk LocMag (pick id sudah unik per lane) | 60 s |
| `{lane_id}:assoc:picks` | Sorted set pick yang menunggu asosiasi (medium/high); dipangkas menurut waktu data (900 s; stasiun di partisi lain bisa tertinggal beberapa menit); kandidat = pick dalam ± `window_sec` dari pick baru | 900 s |
| `{lane_id}:assoc:emitted` | Sorted set cluster yang sudah dikirim lane ini (member = cluster id, skor = waktu asal); grup baru yang waktu asalnya dalam ± `window_sec` dari salah satunya diserap, tidak dikirim lagi (medium/high) | 900 s |
| `{N.S.L.C}_history` | Gelombang Trace. RPUSH, EXPIRE dan PUBLISH ke kanal `N.S.L.C` dalam satu transaksi | 1.800 dtk sejak paket terakhir + flusher |
| `ori_{N.S.L.C}` | Antrean sampel asli ke SDS berdasarkan lokasi konfigurasi. Kode lokasi instrumen tetap ada dalam paket | dipangkas setelah arsip berhasil ditulis |

### 3.5 Profil tier bersama (`shared/tier-profiles.json`)

Satu sumber untuk worker, API (`PricingService`, compiler), dan fixture preview. Isinya:
`stages`, `tiers`, `weights`, `default_status` (status awal saat seed katalog), `presets`
(`hemat`/`standard`/`presisi`), `fallback` (`tier: low`, `max_stations: 5`), dan `params`
per fase × tier (lihat §5.2). Parameter `ar_pick` disetel untuk data 20 Hz. Tambahan:
`models` (model terlatih terdaftar per fase × tier, awalnya kosong, §5.4) dan `fields`
(field tambahan yang diharapkan per fase × tier; yang tidak terhitung masuk
`execution_meta.unavailable`).

## 4. Kontrak API

Prefix `/api/v1`. Envelope sukses `{status: true, message, data}`. Error lihat §4.8.
Semua endpoint butuh token kecuali yang ditandai **publik**.

### 4.1 Pipeline

| Method & path | Role | Request → Response (`data`) |
|---|---|---|
| `GET /pipeline/catalog` | semua | `{stages: {p_pick: {low: {weight, status, algorithm, fields[], model_card?, model?}, …}}, presets[]}`. `algorithm` = algoritma bawaan tier, `fields` = field tambahan tier. `model` = `model_id`/`file`/`entry` yang terdaftar di `models` (API tidak memeriksa file; worker yang tidak menemukan file kembali ke algoritma bawaan dan mencatat log); tanpa `model` = algoritma bawaan. |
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
| `GET /billing/summary` | semua | Plan aktif (`auto_renew`, `can_renew`, `next_plan{id,name,paid}`), saldo (`plan_left`, `topup`, `accrued` = jam berjalan, `left`), `available`, `used_pct` = terpakai ÷ tersedia, perkiraan habis, `lasts_period`, `exhausted` |
| `GET /billing/usage?from&to&group=day` | semua | Seri pemakaian live vs Workbench |
| `GET /billing/plans` | semua | Daftar plan aktif dengan `action: current\|renew\|upgrade\|downgrade\|unavailable` untuk organisasi pemanggil |
| `GET /billing/topup` | semua | `{price_idr_per_step, step, packages[], max, validity_days}` |
| `POST /billing/quote` | org_admin (bukan superadmin) | `{plan_id}` atau `{topup_credits}` → `{quote_id, items[], total_idr, credits_before, credits_after, expires_at}` (15 menit). Periode berikutnya sudah dibayar → 409 `NEXT_PERIOD_ALREADY_PAID` |
| `POST /billing/checkout` | org_admin (bukan superadmin) | `{quote_id}` dengan `midtrans_sandbox` otomatis untuk transaksi berbayar organisasi demo → invoice `pending` lewat `PaymentProvider`. Quote yang sama dua kali → 409 `DUPLICATE`; masih ada invoice plan terbuka → 409 `PLAN_INVOICE_PENDING` |
| `GET /billing/invoices` | org_admin, superadmin | Daftar invoice |
| `GET /billing/notifications`, `POST /billing/notifications/{id}/read` | semua | Notifikasi kredit periode ini |
| `POST /billing/invoices/{id}/mark` | superadmin | `{status: paid\|void}` → terapkan plan/top-up jika `paid`. Sudah diproses → 409 `INVOICE_NOT_PENDING`; penanda = pembuat invoice → 403 `SELF_APPROVAL` |
| `POST /billing/invoices/{id}/pay` | org_admin sendiri | Membuka atau melanjutkan Snap Redirect sandbox, mengembalikan redirect_url |
| `POST /billing/invoices/{id}/sync` | org_admin sendiri | Memeriksa GET Status Midtrans lalu mengembalikan invoice |
| `POST /billing/webhook/midtrans` | publik dengan verifikasi SHA-512 | Server memeriksa ulang status, order, IDR, nominal dan fraud sebelum menyelesaikan invoice |

### 4.3 Organisasi, user & auth

| Method & path | Role | Fungsi |
|---|---|---|
| `GET /auth/config` | **publik** | `{provider: local, allow_signup}` atau `{provider: oidc, issuer, client_id, scopes}`; frontend memilih alur login saat runtime (PRD D11). Mode `local` dengan `SSO_LOGIN=true` menambah `sso: {issuer, client_id}` (PRD D14) |
| `POST /auth/sso/exchange` | **publik**, mode `local` + `SSO_LOGIN=true` | `{access_token}` (access token Keycloak dari client `seisra-web`) → respons sama dengan `/user/login`. Token diverifikasi RS256 lewat JWKS realm `OIDC_ISSUER` (`iss`, `aud` = `OIDC_AUDIENCE`, `exp`, `azp` = `OIDC_CLIENT_ID`). `preferred_username` (atau email) dicocokkan tanpa membedakan huruf besar/kecil dengan satu akun lokal; akun tidak pernah dibuat di sini dan role/org tetap dari Seisra. Gagal: 404 `SSO_DISABLED`, 400 `VALIDATION_ERROR`, 401 `SSO_TOKEN_INVALID`, 403 `SSO_NO_ACCOUNT`, 403 `ACCOUNT_DISABLED`, 403 `EMAIL_NOT_VERIFIED`, 503 `SSO_UNAVAILABLE`. Tidak memakai penghitung kunci login password. Audit `auth.login` dengan `detail.method = sso` (gagal: `reason` `no_account`, `disabled`, `email_not_verified`, `invalid_token`). nginx: rate limit sama dengan `/user/login` |
| `GET /auth/check` | token | 204 bila token valid; target nginx `auth_request` untuk `/record-api/` |
| `POST /user/login` | **publik**, mode `local` | JSON → `access_token`. Gagal: 401 `INVALID_CREDENTIALS` (user tidak ada atau password salah, pesan sama), 403 `ACCOUNT_DISABLED`, 403 `EMAIL_NOT_VERIFIED`. Penghitung gagal per username: gagal ke-3 dan ke-4 menambahkan sisa percobaan ke pesan; gagal ke-5 → 403 `ACCOUNT_LOCKED` selama 15 menit (juga untuk username yang tidak ada). Sukses mereset penghitung dan mengisi `last_login_at`. nginx: maks. 10/menit per IP (429) |
| `GET /user/me` | semua | Lihat contoh di bawah |
| `PUT /user/updatepassword` | semua | Ganti password; menghapus `must_change_password`. Aturan password (mode `local`, juga signup, terima undangan, `/user/register`): min. 8 karakter, ada huruf dan angka, tidak memuat username, bukan password saat ini atau 3 sebelumnya → selain itu 400 `VALIDATION_ERROR` |
| `POST /auth/signup` | **publik**, jika `ALLOW_SELF_SIGNUP=true` | `{org_name, username, email, password}` → org + org_admin + plan Gratis; email verifikasi |
| `POST /auth/verify-email` | **publik** | `{token}` |
| `POST /org/invites` | org_admin | `{email_or_username, role}` → link undangan (72 jam). Mode `oidc`: email wajib, akun langsung dibuat di Keycloak (group org + role + email aktivasi) dan dicerminkan; respons = anggota |
| `POST /auth/accept-invite` | **publik** | `{token, username, password}` |
| `GET /org/members`, `PUT /org/members/{id}`, `DELETE /org/members/{id}` | org_admin | Kelola anggota & role |
| `POST /org/members/{id}/reset-password` | org_admin | Password sementara (tampil sekali) + `must_change_password`. Mode `oidc`: email `UPDATE_PASSWORD` dari Keycloak, tanpa password di respons |

**Mode `oidc` (PRD D11, [keycloak-integration.md](keycloak-integration.md)):** `/user/login`,
`/user/register`, `/user/updatepassword`, `/user/resetpassword`, `/auth/signup`,
`/auth/verify-email`, `/auth/accept-invite` → 404 `AUTH_PROVIDER_OIDC`. Ubah role dan
aktif/nonaktif anggota diteruskan ke Keycloak (`UserDirectory`, `services/user_directory.py`)
lalu ke cermin lokal. Token tanpa role Seisra → 403 `NO_ROLE`; tanpa group org yang dikenal
(selain superadmin) → 403 `NO_ORG`.
| `GET/PUT /org/settings` | org_admin | `settings` organisasi |
| `GET/POST /admin/orgs`, `PUT /admin/orgs/{id}` (`status` dan/atau `plan_id` kontrak) | superadmin | Kelola organisasi |
| `GET /admin/plans`, `PUT /admin/plans/{plan_id}` | superadmin | Harga, kredit, kuota, `max_tier` |
| `GET /admin/catalog`, `PUT /admin/catalog/{stage}/{tier}` | superadmin | Bobot & status tier; naik ke `available` butuh model card `available` |
| `GET/POST /admin/models` | superadmin | Model card (§5.3) |
| `GET /admin/alerts`, `PUT /admin/alerts/{id}` | superadmin | Temuan audit kepatuhan & ledger |
| `GET /admin/audit?limit=50&before=<iso>&action=<str>` | superadmin (semua org), org_admin (org sendiri) | Audit log terbaru dulu. `limit` 1–200. `data` = `{items: [{_id, seq, at, actor_id, actor_username, org_id, action, object_type, object_id, ip, result, detail, prev_hash, hash}], next_before}`; `next_before` = `at` item terakhir bila halaman penuh, selain itu `null`. `before` bukan ISO 8601 → 400 |
| `GET /admin/audit/verify` | superadmin | Hitung ulang seluruh rantai hash `audit_log` (`verify_chain`). `data` = `{intact, broken_seq, entries, checked_at}`; `broken_seq` = `seq` entri pertama yang rusak, atau `null` |

Contoh `GET /user/me`. Field user tetap di level atas, sehingga frontend lama tidak rusak.
`org`, `plan`, `credits`, dan `pipeline` ditambahkan di sebelahnya; isi `plan`/`credits`/`pipeline`
sama dengan `GET /billing/summary`.

```json
{ "_id": "…", "username": "…", "role": "org_admin", "region": "…", "org_id": "…",
  "must_change_password": false,
  "org": {"id": "org_a", "name": "…", "slug": "…"},
  "plan": {"id": "free", "name": "Gratis", "price_idr": 0, "max_tier": "medium", "station_quota": 5,
           "stations_used": 5, "period_start": "…", "period_end": "2027-01-04", "pending_plan_id": null},
  "credits": {"monthly": 30000, "topup": 0, "used": 21400, "left": 8600, "used_pct": 71,
              "rate_per_hour": 40, "exhaust_date_estimate": "2026-12-29", "exhausted": false},
  "pipeline": {"mode": "default", "preset": "standard", "version": 7,
               "spec": {"p_pick": {"enabled": true, "tier": "medium"}, "…": {}},
               "tiers": {"p_pick": "medium", "phase_arrival": "medium", "association": "medium", "locmag": "medium"},
               "weight_per_station_hour": 8, "billing_weight": 8, "draft_spec": null},
}
```

Kredit di respons API ditampilkan dalam satuan kredit (desimal maks. 3 digit). Ledger
menyimpan mili-kredit.

### 4.4 Stasiun

| Method & path | Role | Fungsi |
|---|---|---|
| `GET /station/catalog?q&network&page&limit` | semua | Katalog bersama + stasiun milik org |
| `GET /station/org` | semua | Stasiun org, `enabled`, `status` dan bila tersedia `sample_channel`, `last_sample_at` (UTC), `sample_age_sec` |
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
| `POST /runs/upload` | operator+ | multipart `file` (`.mseed/.miniseed/.sac/.zip`) → `{upload_id, summary{stations[], start, end, station_hours, *_csv}, unknown_stations[]}` |
| `POST /runs/estimate` | operator+ | `{source_type, inputs{upload_id \| stations[]+start+end+server \| stations[]+minutes}, spec \| specs[2]}` → `{runs[{valid, errors, warnings, station_hours, credits}], credits_left}` |
| `POST /runs` | operator+ | sama dengan estimate + `label` → run dibuat (`queued`), kredit dicadangkan. Dua `specs` = mode bandingkan (`compare_group_id` sama). Error: `402 CREDITS_EXHAUSTED`, `400 RUN_TOO_EXPENSIVE`, `400 UNKNOWN_STATIONS` |
| `GET /runs?compare_group&page` | operator+ | Daftar run org |
| `GET /runs/{id}` | operator+ | Status (`queued/running/done/failed`), progres, kredit, `error` |
| `GET /runs/{id}/results` | operator+ | `{pick[], arrival[], cluster[], event[]}` milik run. Pick/arrival diberi `station` (`NET.CODE`), event diberi `magnitudes[]` (dokumen koleksi `magnitude`) |
| `GET /runs/{id}/waveform?station=` | operator+ | `[{station, components: {Z\|N\|E: {start, delta, data[]}}}]` dari `/archive/runs/{id}/input.mseed` (disimpan runner, 20 Hz). Diringkas min/max ke ≤ 1.500 titik, maks. 12 stasiun |
| `DELETE /runs/{id}` | pembuat, org_admin | Hapus run, hasilnya (termasuk magnitudo dan folder run), dan file unggahan bila tidak dipakai run lain |

Run gagal → kredit dikembalikan oleh job `settle_runs`. Run selesai → `credits_charged` =
`credits_reserved` (biaya ditentukan oleh durasi data, bukan jumlah hasil).

**Input yang diterima:**

| Jenis | Format |
|---|---|
| Waveform | `.mseed`, `.miniseed`, `.sac`, `.zip`; kanal `BH*`/`HH*`/`SH*`; 3 komponen disarankan (Z saja hanya untuk P-Pick low); di-resample ke 20 Hz; 30 detik – 24 jam; maks. 200 MB; divalidasi `obspy.read` |
| Stasiun tambahan | `stations.csv` di dalam zip, kolom seperti `services/api/data/station.csv` |
| Pick eksternal | CSV `network,station,phase,time_utc[,uncertainty_s]` |
| Cluster eksternal | CSV `cluster_id,network,station,phase,time_utc` |
| FDSN | `{stations[], start, end, server: local\|station}` |
| Snapshot | `{stations[], minutes}` (maks. 60). Diambil dari arsip SDS: archiver menulis setiap 15 menit, jadi jendela berakhir di sampel terbaru yang sudah diarsipkan (mundur sampai 30 menit) dan dicatat di `progress.window {start, end}` |

Ekstraksi zip menolak path traversal dan symlink.

Untuk FDSN per stasiun, `EARTHSCOPE` dipetakan ke `https://service.earthscope.org`.
Alias `GFZ` dan `AUSPASS` serta URL dasar penyedia tetap didukung. Jendela tanpa data
pada satu stasiun dilewati jika stasiun lain menyediakan rekaman. Jika semua kosong
atau penyedia gagal dihubungi, run gagal. Biaya run parsial yang selesai tetap
mengikuti reservasi untuk semua stasiun pilihan. Saat stasiun mengirim beberapa instrumen,
runner memilih satu kelompok kanal pada satu lokasi per stasiun agar komponen tidak tercampur.
Komponen 1/2 tidak diubah menjadi N/E.

Untuk berkas pelengkap yang menyertakan `picks.csv` dan `clusters.csv`, satu pick P
diidentifikasi oleh pasangan stasiun dan waktu UTC dalam satu run. Jumlah anggota
stasiun cluster berdasarkan ID stasiun unik. Dua organisasi dapat mengunggah
kode jaringan dan stasiun yang sama tanpa memakai ID privat organisasi lain.

### 4.6 Hasil

Endpoint hasil yang ada (`/pick/*`, `/arrival/*`, `/cluster/*`, `/event/*`, `/origin/*`)
mendapat:
- filter otomatis `org_ids ∋ org user` dan `source ≠ sandbox` lewat `auth.scope.scoped(db, user)`
  (superadmin melihat semua organisasi); hasil Workbench hanya lewat `/runs/{id}/results`;
- commit event memeriksa event itu terlihat oleh user;
- field `execution_meta` di setiap item;
- auth wajib, termasuk `GET /pick/getbystation`.

Event dibaca dalam bentuk datar yang ditulis LocMag (`longitude`, `latitude`, `depth`,
`origin_time`, field tier §5.2, `arrival_source`, `execution_meta`). Event lama yang menyimpan
lokasi di `origin` (`preferred_origin_id`) diratakan: field origin hanya mengisi yang tidak ada di event.
- `GET /event/getall?page&total_per_page&start_date&end_date` → `{status, message, data[], total}`.
  Filter `created_at`, urut terbaru. Item = dokumen event + `magnitudes[]` (dokumen `magnitude`
  dari `magnitude_ids`) + `cluster_detail: [{_id, origin_time}]`. Event otomatis yang sudah
  dikoreksi user (`event_auto_ref_id` milik event `modified_by` user) disembunyikan.
- `GET /event/getdetail?event_id` → item yang sama, `arrivals[]` diganti arrival lengkap
  `{_id, pick_source_id, pick_details, station_id, station_details, timestamp, phase_type, …}`
  (dari `arrival_ids`; bila Phase Arrival mati, dari pick P yang disematkan). Arrival tanpa
  stasiun dilewati. Event tak terlihat → 404 `NOT_FOUND`.
- Feed publik (`/autogempa`, `/gempaterkini`) memakai event live yang sama; magnitudo yang
  tampil MLv bila ada, selain itu magnitudo pertama. `gempaterkini`: 15 event terbaru dengan
  magnitudo tampil > 5,0 (tipe apa pun). Tanpa data: `autogempa` → `{status: false}`,
  `gempaterkini` → daftar kosong.

### 4.7 WebSocket

- `ws-general` (`/wsevent`, `/wspicking`, `/wsarrivalpick`, `/wscluster`): token lewat
  `?token=`. Tanpa token valid, koneksi ditutup (kode 4401).
- Pesan hanya diteruskan jika `pipeline_ctx.org_ids` memuat org user dan `source=live`.
- Payload: pesan asli + `execution_meta`.
- `ws-waveform` (Socket.IO `/socket.io/`): token di paket connect (`auth: {token}`), ditolak
  tanpa token valid. Event `waveform` hanya untuk kanal stasiun yang aktif di org user
  (superadmin semua). Saat berlangganan dan tiap 10 detik selama aktif, server memeriksa
  ulang izin stasiun. Bila izin tidak dapat dibaca, pengiriman berhenti sementara.
- Klien mengirim `waveform` berisi kode kanal `N.S.L.C`. Server mengirim `data-{kanal}`
  untuk riwayat maksimum 30 menit dan `delta-{kanal}` untuk paket baru. Payload keduanya
  berupa larik paket. Klien menggabungkan paket berdasarkan waktu awal, menyambung ulang
  dan meminta riwayat fase lagi jika koneksi terputus. `unwatch_waveform` melepas kanal.
- Halaman Trace menerima `stasiun=DRS,DPH,KDU,COEN,MTN` atau kode jaringan lengkap,
  serta `menit=1|5|10|30`. Tanda P awal, P dan S mengikuti waktu pengamatan UTC.
- Status stasiun menggunakan waktu akhir terbaru yang valid dari delapan paket terakhir
  kanal vertikal. Tanpa kanal vertikal dipakai kanal pertama. Status `online` berlaku hingga
  60 detik, `late` hingga 300 detik, `offline` jika lebih lama atau kosong, dan `unknown`
  jika pemeriksaan gagal. Peta dan dasbor memeriksa ulang tiap 5 detik.
- Rekaman detail menggabungkan antrean dengan berkas UTC dari nama kanal konfigurasi.
  Lokasi kosong pada nama berkas boleh memuat satu kode instrumen seperti `00`.
  Beberapa instrumen berbeda ditolak. Sampel kosong tetap `null`. Grafik menggunakan
  `time_start`, `delta` dan waktu fase UTC. Locator menampilkan selisih waktu tiba
  terhadap waktu asal. Magnitudo tunggal ditampilkan tanpa distribusi buatan.

### 4.8 Error

```json
{ "status": false, "success": false, "code": "TIER_ABOVE_PLAN", "message": "Tier ini tidak tersedia di plan Anda.", "detail": {"…": "hasil compile"} }
```

Error tanpa kode khusus (mis. dari auth) memakai status HTTP sebagai `code` (`401`, `403`).
`ApiError` (`services/api/utils/errors.py`) membawa kode string. Kode tambahan yang dipakai:
`INVITE_INVALID`, `TOKEN_INVALID`, `MODEL_CARD_REQUIRED`,
`PLAN_NOT_AVAILABLE`, `PLAN_ALREADY_ACTIVE`, `TOPUP_MULTIPLE_OF_10000`, `INVOICE_NOT_PENDING`,
`NOT_IMPLEMENTED`, `ACCOUNT_LOCKED`, `SELF_APPROVAL`.

| HTTP | Kode |
|---|---|
| 400 | `VALIDATION_ERROR`, kode compile §4.1 |
| 401 | `UNAUTHENTICATED`, `INVALID_CREDENTIALS`, `SSO_TOKEN_INVALID` |
| 403 | `FORBIDDEN`, `ORG_FROZEN`, `ACCOUNT_DISABLED`, `EMAIL_NOT_VERIFIED`, `NO_ROLE`, `NO_ORG`, `ACCOUNT_LOCKED`, `SELF_APPROVAL`, `SSO_NO_ACCOUNT` |
| 402 | `CREDITS_EXHAUSTED` |
| 404 | `NOT_FOUND`, `AUTH_PROVIDER_OIDC`, `SSO_DISABLED` |
| 503 | `DIRECTORY_UNAVAILABLE` (service account Keycloak belum diatur), `SSO_UNAVAILABLE` (Keycloak tidak dapat dihubungi saat verifikasi token SSO), `SYNERRA_UNAVAILABLE` (integrasi cuaca belum diatur atau Synerra tidak menjawab) |
| 409 | `STATION_QUOTA_EXCEEDED`, `QUOTE_EXPIRED`, `CATALOG_CHANGED`, `DUPLICATE`, `LANES_FULL`, `RUN_ACTIVE` |
| 413 | `UPLOAD_TOO_LARGE` |
| 500 | `INTERNAL_ERROR` (pesan generik; detail hanya di log server) |

Exception handler global diperbaiki agar mengembalikan status HTTP yang sebenarnya.

### 4.9 Platform mitra (Synerra)

Synerra adalah platform cuaca dan nowcast hujan dari tim yang sama (PRD D13). Seisra hanya
membaca endpoint publik Synerra dari sisi server; alamatnya diatur `SYNERRA_URL` di `.env`.

| Method | Path | Auth | Data |
|---|---|---|---|
| GET | `/api/v1/platform/config` | publik | `{synerra_url}`; `null` bila `SYNERRA_URL` kosong. Dipakai tautan "Cuaca · Synerra" |
| GET | `/api/v1/weather/near?lat=&lon=` | login | Cuaca di sekitar titik, diteruskan dari Synerra `GET /api/weather/near` (timeout 5 s) |

`/weather/near` mengembalikan bentuk kontrak Synerra, hanya field berikut:

```json
{
  "query": {"lat": 1.4, "lon": 124.9},
  "station": {"id": "manado", "name": "Manado", "distance_km": 42.6,
              "observation": {"time": "…", "temperature": 27.4, "humidity": 84, "wind_speed": 2.1,
                              "wind_direction": 230, "rainfall_last_hour": 1.2},
              "forecast_status": "available",
              "forecast": [{"lead_hour": 1, "interval_start": "…", "interval_end": "…",
                            "rainfall": 0.8, "rain_probability": 0.62, "temperature": 27.1}]},
  "nowcast": {"slot": "…", "items": [{"lead_minutes": 30, "rain_mm_h": 6.8}]},
  "url": "https://<synerra>/…"
}
```

- `station` `null` bila stasiun Synerra terdekat lebih dari 300 km; `nowcast` `null` di luar
  cakupan grid nowcast (Jabodetabek). `forecast` paling banyak 6 jam; tiap jam hanya memuat
  keluaran model aktif Synerra.
- `url` hanya diteruskan bila mengarah ke `SYNERRA_URL`; selain itu diganti halaman depan Synerra.
- `lat` di luar −90…90, `lon` di luar −180…180, atau bukan angka: 400 `VALIDATION_ERROR`.
  `SYNERRA_URL` kosong, Synerra tidak menjawab, atau balasannya bukan objek JSON:
  503 `SYNERRA_UNAVAILABLE`.

Feed publik untuk platform mitra (tanpa auth, GET saja, dibatasi 60 permintaan/menit per IP,
lewat nginx `web`): `GET /feed/autogempa` (kejadian live terbaru) dan `GET /feed/gempaterkini`
(kejadian live M ≥ 5). Format `json` (bawaan bila `format` kosong atau tidak dikenal) atau
`xml`; hasil Workbench tidak pernah ikut.

## 5. Spesifikasi tier

### 5.1 Status

| Status | Bisa dipilih | Bobot kredit | UI |
|---|---|---|---|
| `available` | Ya | penuh | label "Tersedia" (tanpa badge) |
| `preview` | Ya | bobot tier `available` terdekat di bawahnya | badge `Preview` + bobot penuh dicoret |
| `planned` | Tidak | — | tombol disabled + tooltip "Segera" |

### 5.2 Matriks per fase

Status = nilai awal di `default_status` (bisa diubah superadmin). Parameter persisnya ada di
`shared/tier-profiles.json`. Model khusus per tier (F6) menggantikan baris ini tanpa mengubah
kontrak. Setiap pick membawa jendela waveform 8 s × 3 komponen ke LocMag lewat Kafka (tidak
disimpan di MongoDB).

**P-Pick** (`ai/p-pick/service`)

| Tier | Algoritma | Field tambahan | Status |
|---|---|---|---|
| low | AIC, ambang 800, `ncheck` 6, kanal Z saja | — | available |
| medium | AIC, ambang 500, `ncheck` 4, 3 kanal (perilaku lama) | `snr_db` | available |
| high | Kandidat AIC (ambang 300) dikonfirmasi CNN `cnnset_8s_20hz_0` (prob ≥ 0,5) | + `confidence`, `pick_quality` (A/B/C) | preview |
| extra_high | Seperti high, prob ≥ 0,7, wajib 3 komponen | + `uncertainty_sec` (sebaran minimum AIC antar komponen) | preview |

**Phase Arrival** (`ai/phase-arrival`)

| Tier | Algoritma | Field tambahan | Status |
|---|---|---|---|
| low | Konfirmasi P dari pick; S tidak dihitung | `p_source` | available |
| medium | `obspy.signal.trigger.ar_pick` (P+S) pada Z/N/E, jendela −5…+25 s; P di luar ±2 s dari pick → P pick dipakai | + S bila terdeteksi | available |
| high | Seperti medium dengan jendela STA/LTA lebih rapat + uji 0,5 ≤ S−P ≤ 60 s | + `sp_interval` | available |
| extra_high | high diulang pada 3 pita frekuensi; median sebagai waktu tiba | + `dt_p`, `dt_s` (sebaran antar pita) | preview |

Tanpa komponen horizontal, semua tier hanya melaporkan P (S tidak dikirim).

**Association** (`ai/association`)

| Tier | Algoritma | Field tambahan | Status |
|---|---|---|---|
| low | Per-pick (perilaku lama): cluster 1 stasiun | `n_stations` = 1 | available |
| medium | Pick dalam 30 s dari stasiun ≤ 500 km dari stasiun pertama (jarak antarstasiun broadband di luar Jawa 300–500 km), min. 3 stasiun | `n_stations`, `station_ids` | available |
| high | Grid search kasar-ke-halus (kotak stasiun kandidat + 2°, 3 level, 4 titik terbaik per level) mencari titik sumber tempat estimasi waktu asal t − d/Vp paling banyak sepakat; DBSCAN pada estimasi dari titik itu (Vp 7,7 km/s, eps 2 s), min. 3 stasiun ≤ 600 km | + `azimuth_gap` (dari titik sumber), `rms_residual` | available |
| extra_high | Sama dengan high, lebih rapat (eps 1,5 s, jendela 60 s, ≤ 600 km). Pengganti sementara model probabilistik (GaMMA/PyOcto, F6) | + `association_score` (fraksi pick dalam eps dari median waktu asal) | preview |

Satu gempa = satu cluster per lane (medium/high/extra_high): pick per kanal (Z/N/E) satu stasiun
yang berjarak ≤ `merge_sec` dari pick stasiun itu yang disimpan digabung sebelum pengelompokan, dan
grup yang waktu asalnya dalam ± `window_sec` dari cluster yang sudah dikirim diserap
(`{lane_id}:assoc:emitted`, §3.4). Akibatnya gempa kedua dalam `window_sec` di lane yang sama ikut
terserap. Vp 7,7 km/s = kecepatan P regional yang paling cocok dengan pick AIC sampel Palu 2018
(M7,5; TOLI2/BKB/LUWI, 177–343 km) dengan waktu asal dan episenter katalog; Vp 6 menyebarkan
estimasi waktu asalnya 7,4 s (> eps).

**LocMag** (`ai/locmag`)

| Tier | Algoritma | Field tambahan | Status |
|---|---|---|---|
| low | CNN satu kali pada stasiun pertama, kedalaman tetap 10 km | `depth_fixed: true` | available |
| medium | CNN + scaler pada stasiun pertama (perilaku lama) | `station_magnitude` | available |
| high | CNN per stasiun → rata-rata berbobot (bobot = `confidence` pick) | + `erh_km`, `erz_km`, `mag_uncertainty` | available |
| extra_high | Bootstrap 20× (stasiun diambil ulang, waktu pick digeser ±0,1 s) | + `error_ellipse`, `confidence_level`, `station_residuals[]` | preview |

Semua event membawa `arrival_source`: `phase_arrival` atau `p_pick` (Phase Arrival mati).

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

### 5.4 Registry model (PRD D10)

`ai/shared/seisra_pipeline/registry.py` memilih eksekusi per (fase, tier):

1. **Model terdaftar** di `models` (`shared/tier-profiles.json`), file-nya ada di
   `MODELS_DIR` (compose: `./models:/models:ro`). File hilang → log + lanjut ke langkah 2.
2. **Algoritma bawaan** (§5.2).

Field tier (`fields[stage][tier]`) yang tidak bisa dihitung tidak diisi; worker mencatatnya
di `execution_meta.unavailable` dengan kode alasan (§3.2). Tidak ada simulasi atau skenario.
Rencana model per tier: `docs/PLAN_MODEL.md`.

Format pendaftaran (detail di `models/README.md`):

```json
"models": {
  "p_pick": {"high": {"file": "p_pick_high_v1.h5"}},
  "association": {"extra_high": {"entry": "gamma_adapter:associate", "model_id": "gamma-v1"}}
}
```

| Fase | `file` (Keras) | `entry` (`modul:fungsi` Python di `MODELS_DIR`) |
|---|---|---|
| P-Pick | input (n, 160, 3) → probabilitas P (n, 1); menggantikan CNN bawaan | — |
| Phase Arrival | — | `fn(pick, params, window, t0) → [(phase, UTCDateTime, fields)]` |
| Association | — | `fn(ctx, params, candidates) → [(picks, origin_time, fields)]` |
| LocMag | input (n, 160, 3) → 5 nilai ter-skala (seperti model bawaan) | `fn(params, picks) → dict` seperti `locate()` |

**Run kosong:** bila sebuah fase aktif tidak menghasilkan dokumen, runner mengisi
`progress.empty[stage]` (`no_pick`, `no_arrival`, `min_stations`, `no_cluster`, `no_event`)
dan UI menampilkan alasannya.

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
- **Terimplementasi (F5.8):** `/workbench` (panel input + riwayat run) dan
  `/workbench/runs/:id` (kartu per run, tabel metrik A|B yang dihitung dari hasil
  tersimpan, tabel event dengan ketidakpastian hanya bila tier menghitungnya).
- **Ditambah (D9):** tabel metrik per fase (jumlah pick, confidence rata-rata, latensi tiap
  fase dari `execution_meta.latency_ms`, arrival P/S, cluster, stasiun per cluster, event,
  magnitudo, ERH); fase mati tampil "fase mati"; field yang tidak dihitung beserta alasan, mesin per fase, dan alasan fase kosong;
  waveform Z/N/E (`RunWaveform`, SVG) per stasiun dengan garis P (`--pick-p`) dan S
  (`--pick-s`), run B putus-putus; tabel event (magnitudo, ketidakpastian, `TierBadges`);
  tabel pick & arrival per stasiun.

### 6.5 Stasiun, anggota, organisasi

| Halaman | Isi |
|---|---|
| `/config/station` | Tab **Katalog** (peta + tabel + filter, centang aktif), **Stasiun Org** (status Online/Terlambat/Mati, toggle aktif), **Import** (upload → tabel pratinjau valid/duplikat/error → konfirmasi). Header berisi progress kuota (`progress progress-primary`, `12 / 15 stasiun`). Form manual (modal di halaman yang sama; `station-form.vue` lama dihapus) + tombol "Tes koneksi" yang menampilkan kanal tersedia. |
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
| `unavailable[stage]` ada | `badge badge-ghost`: `n tak dihitung` (tooltip: field + alasan, `REASON_LABEL`) |
| `model_variants[stage]` | tooltip chip: `Mesin: <model_id atau algoritma[tier]>`; halaman run menulisnya per fase |
| run `progress.empty[stage]` | halaman run: "<Fase> tidak menghasilkan data: <alasan>" (`no_pick`, `no_arrival`, `min_stations`, `no_cluster`, `no_event`) |

`TierBadges` (`compact`, `hideSkipped`) juga menampilkan fase mati sebagai chip coret
"· mati".

Perubahan per halaman (status F5.9):
- **Home**: kartu "Plan & Kredit" (plan, sisa kredit, perkiraan habis, tier pipeline aktif)
  + `TierBadges` di kartu gempa terbaru.
- **Events**: `TierBadges` + baris galat/elips/sumber arrival di `EventDetailDrawer` bila
  ada. Elips error digambar di peta event (`createErrorEllipseFeature`) bila tier
  menghitungnya.
- **Trace**: chip tier pipeline live org di header (dari `/user/me`; tier low + Fallback
  saat kredit habis; disembunyikan di ponsel). Garis S hanya muncul bila ada arrival S.
- **Picking**: `TierBadges` event + catatan "Phase Arrival tidak aktif: waktu tiba P diambil
  dari P-Pick dan fase S tidak dihitung" + link `/config/pipeline` bila fase itu mati.
- **Stasiun**: peta katalog (`catalog-station-map`) di tab Katalog.
- **Origin Locator**: `TierBadges` di header event. Jika LocMag di-skip, event tidak
  pernah dibuat, sehingga halaman ini tidak terjangkau; `EmptyState` khusus tidak perlu.

### 6.7 `dev:preview`

- `web/src/preview/platform.ts` adalah backend tiruan untuk semua endpoint §4 (org,
  billing, pipeline, stasiun org, Workbench, admin). Bobot dan status tier dibaca dari
  `shared/tier-profiles.json` lewat `import.meta.glob` (konteks build Docker `web/` tidak
  berisi `../shared`, jadi glob kosong tidak memecahkan build). Aturan compile/estimasi/
  billing ditiru agar semua status UI bisa dicoba; ini bukan implementasi kedua.
- Hasil run Workbench dibangkitkan deterministik dari tier per fase: tier lebih tinggi →
  lebih banyak pick, S muncul mulai Phase Arrival Medium, `erh_km/erz_km` mulai LocMag High,
  elips mulai Extra High (field sesuai `fields` di tier-profiles); dokumen membawa `station`,
  `latency_ms`, `model_variants`, dan event membawa
  `magnitudes`. `GET /runs/:id/waveform` mengembalikan trace sintetis Z/N/E. Event live di
  preview membawa `execution_meta` lane org.
- `mock-adapter.ts` memasang rute `platform.ts` sebelum rute lama; mock `/pipeline/config`
  lama dihapus. Dev server mode preview mengizinkan `../shared` lewat `server.fs.allow`.
- Query pengalih (diingat per tab di `sessionStorage`): `?role=viewer|operator|org_admin|superadmin`,
  `plan=free|basic|pro|institusi`, `credits=<sisa kredit, mis. 0>`, `degraded=1`,
  `synerra=station|nowcast|none|error|off` (kartu cuaca dan tautan Synerra, §6.8).
- Build produksi tidak boleh memuat kode preview. CI memeriksa `preview-admin` tidak ada di `dist`.

### 6.8 Integrasi Synerra

- Tautan **Cuaca · Synerra** (ikon `ri-cloudy-line`, tab yang sama) tampil di navbar (label
  disembunyikan di bawah `lg`), halaman login, dan halaman publik, hanya bila
  `/platform/config` memberi `synerra_url`.
- Detail kejadian di `/eq-view` memuat bagian **Cuaca di sekitar lokasi** setelah badge tier:
  stasiun terdekat (nama, jarak dari episenter, suhu, kelembapan, hujan 1 jam terakhir,
  kecepatan angin, waktu observasi), prakiraan per jam (maks. 6 chip), nowcast hujan di
  episenter (chip per lead time), dan tautan "Buka di Synerra". Nilai yang tidak dikirim
  Synerra tidak ditampilkan.
- Keduanya kosong: "Tidak ada data cuaca di sekitar lokasi ini." Gagal: "Data cuaca belum dapat
  diambil." Bagian ini tidak dirender bila integrasi tidak diatur.

### Pemilihan global dan nama kawasan

Workbench FDSN dan Snapshot menggunakan ID organisasi yang sama di daftar centang. Radius pencarian dihitung dari pilihan pertama, hanya untuk menambah tetangga. Maksimum 50 stasiun. Radius UI tidak mengganti parameter worker. Respons estimasi lama diabaikan. LocMag mengisi region Flinn–Engdahl dari koordinat valid. API melengkapi event lama yang tidak mempunyai nama kawasan tanpa menimpa wilayah manual. Nama ini kawasan seismik, bukan batas administratif.
