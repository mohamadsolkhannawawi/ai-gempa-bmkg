# Panduan Demo Seisra

Panduan ini untuk demo ke pemilik aplikasi dan pengujian lewat tampilan di server
`riset-01` (`http://152.118.31.54:38006`). Isinya: persiapan, akun, alur presentasi, daftar
uji per halaman, dan cara memulihkan keadaan setelah demo.

Status per 2026-12-05: uji end-to-end di server lulus 70/70 (`tests/server/e2e_check.py`).
Tampilan belum dicek menyeluruh di browser; panduan ini sekaligus menjadi daftar cek itu.

---

## 1. Yang perlu diketahui sebelum demo

| Hal | Penjelasan untuk audiens |
|---|---|
| **Fase pipeline** | P-Pick → Phase Arrival → Association → LocMag. Fase bisa dimatikan; aplikasi menjelaskan akibatnya (mis. tanpa Phase Arrival tidak ada fase S). |
| **Tier** | Low, Medium, High, Extra High per fase. Tier lebih tinggi = field hasil lebih lengkap dan bobot kredit lebih besar. |
| **Preset** | Hemat (semua Low), Standard (semua Medium, default), Presisi (semua High). Custom = pilih sendiri per fase. |
| **Plan** | Gratis (5 stasiun, s.d. Medium), Basic (15, s.d. High), Pro (40, s.d. Extra High), Institusi (kontrak). |
| **Kredit** | jam-stasiun × bobot tier fase aktif. Habis → pipeline live turun ke Low (fallback), Workbench berhenti. |
| **Badge "Preview"** | Model khusus tier itu belum lulus benchmark; kredit dihitung seperti tier di bawahnya. |
| **Badge "n tak dihitung"** | Field tier yang tidak bisa dihitung untuk data itu (mis. tanpa kanal horizontal), dengan alasannya di tooltip (PRD D10). Tidak ada angka simulasi. |
| **Mesin** | Tooltip chip tier dan halaman run menyebut algoritma bawaan atau model terdaftar yang dipakai tiap fase. |
| **Workbench vs live** | Workbench = analisis data unggahan (sandbox). Hasilnya **tidak** muncul di halaman live (Beranda, Gempa, Locator). |

Sampaikan terus terang: tier saat ini dibedakan oleh algoritma klasik; model AI per tier
menyusul lewat registry (docs/PLAN_MODEL.md) tanpa mengubah tampilan.

---

## 2. Persiapan (sehari sebelum demo)

### 2.1 Konfigurasi server

Di `~/GEMPA/ai-gempa-bmkg/.env` pastikan:

| Variabel | Nilai demo |
|---|---|
| `SEED_DEMO_PASSWORD` | password akun demo (min. 8 karakter) |
| `ALLOW_SELF_SIGNUP` | `true` (untuk demo daftar organisasi baru) |

Setelah mengubah `.env`:

```sh
cd ~/GEMPA/ai-gempa-bmkg
docker compose --profile all up -d --force-recreate
```

### 2.2 Cek kesehatan

```sh
docker compose ps                                   # semua "Up", api/jobs "(healthy)"
docker compose logs api | grep -E "seed-demo|migrate"
sh tests/server/run_server_tests.sh e2e             # harus "N passed, 0 failed"
```

`e2e` membuat organisasi uji `e2e-A-…`/`e2e-B-…`. Org itu akan terlihat di Katalog platform;
jelaskan sebagai data uji otomatis atau jalankan e2e sebelum reset (§8).

### 2.3 File data untuk Workbench

Pakai paket resmi di [`samples/`](../samples/README.md) (ikut di repo, tanpa internet):
`palu-2018-mseed.zip` untuk bandingkan tier, `single-station.mseed`, `vertical-only.mseed`,
dan `noise-only.mseed` untuk alasan "tak dihitung" dan fase kosong, serta
`stations-import.csv` untuk impor stasiun. Daftar server FDSN uji ada di README yang sama.

### 2.4 Siapkan run contoh

Agar tidak menunggu saat presentasi, jalankan satu run bandingkan sehari sebelumnya (§4.5)
dan catat URL halaman hasilnya. Saat demo, jalankan run baru sambil menunjukkan run yang
sudah jadi.

### 2.5 Peramban

- Pakai dua jendela: biasa untuk `admin`, incognito untuk akun lain (sesi tidak bercampur).
- Zoom 100%, layar ≥ 1366 px. Uji ponsel lewat DevTools (lebar 390 px) atau ponsel asli.

---

## 3. Akun

| Username | Password | Role | Organisasi | Plan | Untuk menunjukkan |
|---|---|---|---|---|---|
| `admin` | `INITIAL_ADMIN_PASSWORD` (atau password admin lama) | superadmin | Seisra Default | Institusi | katalog platform, semua org, tandai invoice lunas |
| `demo_admin` | `SEED_DEMO_PASSWORD` | org_admin | BMKG Demo (5 stasiun) | Pro | atur pipeline, stasiun, anggota, top-up |
| `demo_operator` | `SEED_DEMO_PASSWORD` | operator | BMKG Demo | Pro | Workbench, pantau data |
| `demo_viewer` | `SEED_DEMO_PASSWORD` | viewer | BMKG Demo | Pro | hanya melihat, semua aksi ubah terkunci |
| `gratis_admin` | `SEED_DEMO_PASSWORD` | org_admin | Org Gratis (3 stasiun) | Gratis | batas plan Gratis, kredit habis → fallback |

Akun `demo_*` dan `gratis_admin` dibuat `scripts/seed_demo.py` saat `api` start, hanya bila
`SEED_DEMO_PASSWORD` terisi. Akun baru lain dibuat lewat undangan (§5.3) atau daftar (§5.4).

**Hak akses ringkas**

| Aksi | superadmin | org_admin | operator | viewer |
|---|---|---|---|---|
| Lihat data live org | semua org | ✓ | ✓ | ✓ |
| Workbench | ✓ | ✓ | ✓ | ✗ (menu tidak tampil) |
| Ubah pipeline live, stasiun, anggota, top-up | ✓ | ✓ | ✗ | ✗ |
| Katalog platform, tandai invoice lunas | ✓ | ✗ | ✗ | ✗ |

---

## 4. Alur presentasi (±25 menit)

Urutan ini bercerita dari bisnis → konfigurasi → hasil. Kolom "Tunjukkan" adalah hal yang
harus terlihat; centang di §6 bila sesuai.

### 4.1 Pembuka: dashboard live (`demo_operator`, 3 menit)

1. Login `demo_operator`.
2. **Beranda (`/`)**: kartu **Plan & Kredit** (plan Pro, sisa kredit, perkiraan habis, tier
   pipeline aktif) dan kartu gempa terbaru dengan chip tier.
3. **Trace (`/trace-view`)**: waveform live stasiun; di header ada chip tier pipeline
   organisasi (`P-Pick · Medium`, dst.).

> Data live bergantung pada stasiun yang online dan gempa nyata. Jika Beranda/Gempa masih
> kosong, katakan bahwa pipeline live menunggu event dan lanjutkan ke Workbench.

### 4.2 Model bisnis: plan & kredit (`demo_admin`, 3 menit)

1. Login `demo_admin` → **Pengaturan → Plan & Kredit (`/config/plan`)**.
2. Tunjukkan saldo (bar progres, % terpakai, laju per jam, perkiraan habis), empat kartu plan
   dengan kuota stasiun dan tier maksimum, grafik pemakaian (live vs Workbench).
3. Klik **Top-up kredit** → pilih jumlah → tabel penawaran → **Buat invoice** (status
   Menunggu). Jelaskan pembayaran masih manual; pelunasan oleh superadmin (§4.7).

### 4.3 Pipeline Default vs Custom (`demo_admin`, 5 menit)

1. **Pengaturan → AI Pipeline (`/config/pipeline`)**.
2. Mode **Default**: tiga kartu preset dengan bobot kredit per jam-stasiun. Bila ada tier
   Preview, bobot normal tampil dicoret.
3. Pilih **Presisi** → profil berubah, label "Aktif" ikut berubah.
4. Pindah ke **Custom**:
   - matikan **Phase Arrival** → muncul peringatan bahwa fase S tidak dihitung;
   - matikan **Association** → LocMag ikut tidak bisa jalan (pesan validasi);
   - nyalakan lagi, pilih tier per fase; tiap kartu menampilkan status (Tersedia/Preview/Segera)
     dan "Algoritma bawaan" atau "Model terdaftar: …";
   - panel biaya menghitung ulang estimasi kredit bulanan.
5. Simpan Custom, lalu kembalikan ke **Standard** agar demo live tetap normal.

### 4.4 Stasiun (`demo_admin`, 2 menit)

1. **Pengaturan → Stasiun (`/config/station`)**: indikator kuota (`5 / 40 stasiun`).
2. Tab **Katalog**: peta + tabel, centang stasiun untuk diaktifkan.
3. Tab **Stasiun org**: status Online/Terlambat/Mati, toggle aktif.
4. Tab **Import**: unggah CSV → pratinjau valid/duplikat/error (boleh dibatalkan).
5. Tombol **Tes koneksi** di form stasiun manual menampilkan kanal yang tersedia.

### 4.5 Inti demo: Workbench bandingkan tier (`demo_operator`, 7 menit)

1. Login `demo_operator` → menu **Workbench (`/workbench`)**.
2. Tab **Upload** → pilih `palu-2018.zip`. Ringkasan file muncul (stasiun, kanal, durasi,
   jam-stasiun).
3. **Konfigurasi A**: preset **Hemat**. Centang **Bandingkan dengan konfigurasi B** →
   **Konfigurasi B**: **Presisi** (atau Custom Extra High).
4. Estimasi kredit A dan B tampil di bawah, berikut sisa kredit. Isi label, klik
   **Jalankan analisis**.
5. Riwayat run: status `queued` → `running` → `done` (±3–5 menit). Buka run (atau run yang
   sudah disiapkan, §2.4).
6. Halaman **Hasil run (`/workbench/runs/:id`)**, tunjukkan:

| Bagian | Yang terlihat (contoh dari uji server) |
|---|---|
| Kartu run | tier per fase, kredit terpakai (Hemat 0,6 vs Presisi 2,1) |
| Tabel per fase A vs B | Pick, confidence rata-rata (hanya B), latensi tiap fase, Arrival P/S (S hanya B), Cluster, stasiun per cluster, Event, Magnitudo, ERH (hanya B) |
| Fase mati | baris bertuliskan "fase mati" |
| Catatan | mesin per fase, field yang tidak dihitung beserta alasan, alasan fase kosong |
| Waveform | pilih stasiun; garis P dan S; run B garis putus-putus |
| Tabel event | waktu asal, posisi, kedalaman (A: tetap 10 km), magnitudo, ketidakpastian (B), badge tier |
| Tabel pick & arrival | per stasiun; "Phase Arrival mati" bila fase dimatikan |

Pesan kunci: file yang sama, konfigurasi berbeda → hasil dan biaya berbeda, dan setiap hasil
membawa bukti tier yang dipakai.

7. Opsional: run Custom dengan Phase Arrival + LocMag mati → hasil berhenti di cluster,
   biaya lebih kecil.

### 4.6 Hak akses (`demo_viewer`, 2 menit)

1. Login `demo_viewer` (incognito).
2. Menu Workbench tidak ada; membuka `/workbench` langsung → toast "Anda tidak punya akses ke
   halaman ini" dan kembali ke Beranda.
3. `/config/pipeline`, `/config/station`, `/config/plan`: tombol ubah tidak ada/terkunci.
4. Menu Anggota, Organisasi, Invoice tidak tampil.

### 4.7 Superadmin & plan Gratis (`admin`, `gratis_admin`, 3 menit)

1. Login `admin` → **Katalog platform (`/admin/catalog`)**: tab Organisasi (BMKG Demo, Org
   Gratis, Seisra Default), Plan, Bobot tier (ubah bobot/status), Model card, Alert.
2. **Invoice (`/config/billing`)**: invoice top-up dari §4.2 → **Tandai lunas** → saldo
   BMKG Demo bertambah (cek di `/config/plan` akun `demo_admin`).
3. Login `gratis_admin` → `/config/pipeline`: preset Presisi terkunci ("Butuh plan dengan
   tier High"), tier High/Extra High tidak bisa dipilih.

---

## 5. Uji tambahan (di luar presentasi)

### 5.1 Kredit habis → fallback

Kuras kredit Org Gratis dari server:

```sh
docker compose exec -T api python3 - <<'EOF'
import sys; sys.path.insert(0, "/app")
from configuration.database import get_db
from services import billing_service
from jobs.run import credit_guard
db = get_db(); org = db.organizations.find_one({"name": "Org Gratis"})
left = billing_service.balance(db, org["_id"])["left"]
billing_service.charge(db, org["_id"], left + 1000, "live", ref="demo-drain")
credit_guard(db); print("kredit dikuras:", left)
EOF
```

Login `gratis_admin`, lalu cek:

- banner peringatan "Kredit habis — pipeline berjalan di tier Low …" di semua halaman;
- pill kredit di navbar berwarna merah;
- chip tier di Trace menjadi Low + badge **Fallback Low**;
- Workbench menolak run baru (kredit habis).

Pulihkan: `gratis_admin` → Top-up → Buat invoice; `admin` → Invoice → **Tandai lunas**. Dalam
satu siklus job (≤ 1 jam, atau jalankan `credit_guard` lagi) banner hilang.

### 5.2 Isolasi organisasi

- `gratis_admin` tidak melihat run, stasiun, anggota, atau invoice BMKG Demo.
- Salin URL hasil run BMKG Demo, buka sebagai `gratis_admin` → ditolak/tidak ditemukan.

### 5.3 Undangan anggota

1. `demo_admin` → **Anggota (`/config/user`)** → **Undang** → isi username/email + role
   (mis. operator) → salin link.
2. Buka link di incognito → isi password → login sebagai anggota baru.
3. Kembali ke `demo_admin`: ubah role, nonaktifkan, reset password (password sementara tampil
   sekali; anggota wajib mengganti saat login).

### 5.4 Daftar organisasi baru (plan Gratis)

1. Logout → `/signup` → isi data.
2. Tanpa SMTP, link verifikasi ada di log server:
   `docker compose logs api | grep -i verify`
3. Buka link → login → onboarding: banner plan Gratis + modal pilih maks. 5 stasiun.

### 5.5 Akun

- **Pengaturan → Akun (`/config/account`)**: ganti password, login ulang dengan password baru.

### 5.6 Halaman live lainnya

| Halaman | Cek |
|---|---|
| Gempa (`/eq-view`) | daftar event, drawer detail dengan chip tier, baris galat/elips bila tier menghitungnya, elips error di peta |
| Stasiun (`/station-view`) | peta stasiun, status |
| Locator (`/origin-locator-view/events`) | header event dengan chip tier; tab Picking: catatan bila Phase Arrival mati |

---

## 6. Daftar cek tampilan

Centang per baris. Untuk setiap halaman, cek juga tema **terang** dan **gelap** (tombol tema di
navbar) dan lebar **ponsel** (390 px).

| # | Halaman / akun | Yang diharapkan | Terang | Gelap | Ponsel |
|---|---|---|---|---|---|
| 1 | Login | form tampil, salah password → pesan jelas | ☐ | ☐ | ☐ |
| 2 | Beranda / operator | kartu Plan & Kredit, chip tier, banner demo | ☐ | ☐ | ☐ |
| 3 | Navbar | pill kredit, menu sesuai role, bottom menu di ponsel | ☐ | ☐ | ☐ |
| 4 | Trace / operator | waveform, chip tier di header (desktop) | ☐ | ☐ | ☐ |
| 5 | Plan & Kredit / org_admin | saldo, kartu plan, grafik, modal top-up | ☐ | ☐ | ☐ |
| 6 | AI Pipeline / org_admin | preset, custom, peringatan, estimasi biaya | ☐ | ☐ | ☐ |
| 7 | Stasiun / org_admin | kuota, peta katalog, import pratinjau | ☐ | ☐ | ☐ |
| 8 | Anggota / org_admin | tabel, undang, ubah role | ☐ | ☐ | ☐ |
| 9 | Organisasi / org_admin | nama, batas kredit per run, stasiun prioritas fallback | ☐ | ☐ | ☐ |
| 10 | Workbench / operator | upload, ringkasan, A/B, estimasi, riwayat | ☐ | ☐ | ☐ |
| 11 | Hasil run / operator | tabel per fase, waveform P/S, badge, tabel event | ☐ | ☐ | ☐ |
| 12 | Viewer | tidak ada tombol ubah, tidak ada Workbench | ☐ | ☐ | ☐ |
| 13 | Katalog platform / superadmin | 5 tab berfungsi | ☐ | ☐ | ☐ |
| 14 | Invoice / superadmin | Tandai lunas → saldo bertambah | ☐ | ☐ | ☐ |
| 15 | Plan Gratis | preset/tier di atas Medium terkunci | ☐ | ☐ | ☐ |
| 16 | Kredit habis | banner fallback, badge Fallback Low | ☐ | ☐ | ☐ |
| 17 | Gempa / Locator | chip tier, elips error di peta | ☐ | ☐ | ☐ |

Catat temuan dengan format: halaman, akun, tema/lebar, langkah, hasil yang terlihat,
screenshot.

---

## 7. Bila ada masalah saat demo

| Gejala | Tindakan |
|---|---|
| Halaman kosong / error 502 | `docker compose ps`; service yang `Restarting` → `docker compose logs --tail 100 <service>` |
| Login gagal untuk akun demo | `SEED_DEMO_PASSWORD` belum diisi saat `api` start → isi, `docker compose up -d --force-recreate api` |
| Upload: "Tambahkan stasiun ini dulu…" | zip tidak berisi `stations.csv` yang benar → buat ulang file (§2.3) |
| Run lama di `running` | normal ±3–5 menit; cek `docker compose logs --tail 50 runner p-pick phase-arrival` |
| Run `failed` | kredit otomatis dikembalikan; pesan error ada di halaman run |
| Beranda/Gempa kosong | belum ada event live; fokus ke Workbench |
| Trace tanpa waveform (`max: -`) | `docker compose exec -T seedlink python - < scripts/check_seedlink.py` menampilkan stasiun yang LIVE dari IP server. Matikan stasiun yang tidak LIVE di `/config/station`, lalu `docker compose restart seedlink` (seedlink membaca daftar stasiun hanya saat start). |

---

## 8. Setelah demo

- Kembalikan pipeline BMKG Demo ke **Standard** bila diubah.
- Mulai dari database bersih (menghapus semua user, event, run, dan isi Kafka; arsip waveform
  tetap):

  ```sh
  docker compose --profile all down
  docker volume rm seisra_mongo-data seisra_kafka-data
  docker compose --profile all up -d
  ```

  Akun `admin` dan akun demo dibuat ulang otomatis dari `.env`.

---

## 9. Langkah berikutnya setelah demo

1. Latih model per fase × tier, taruh file di `./models/`, daftarkan di `models` pada
   `shared/tier-profiles.json` (format: `models/README.md`, kontrak: DESIGN §5.4), restart
   worker terkait. Label tier di `/config/pipeline` berubah menjadi "Model terdaftar: …".
2. Ukur dengan benchmark (DESIGN §5.3); status tier naik dari Preview ke Tersedia lewat
   Katalog platform → Model card + Bobot tier.

## Demo pembayaran Midtrans Sandbox

Gunakan akun org_admin organisasi uji. Buka Pengaturan → Plan & Kredit → Top-up kredit → 10.000 → Lihat harga → Bayar sekarang → Mandiri Bill Payment di Midtrans Sandbox. Untuk plan pilih Upgrade. Gunakan alat pembayaran uji di simulator Midtrans. Setelah kembali ke Invoice, klik Cek status jika masih menunggu. Lanjut bayar membuka sesi yang sama. Top-up dan plan mengubah saldo dan hak organisasi demo. Jangan menggunakan instrumen pembayaran pribadi.

Untuk instalasi lain, biarkan PAYMENT_PROVIDER=manual. Tambahkan pengaturan berikut pada layanan api di compose.override.yaml. Ganti domain dan daftar ID dengan organisasi demo yang disetujui. Simpan hanya Server Key Sandbox di file privat berizin 0600 di luar repositori, pasang read-only. Buat ulang hanya layanan api.

```yaml
services:
  api:
    environment:
      MIDTRANS_SANDBOX_ORIGIN: https://seisra.multihazard.site
      MIDTRANS_SANDBOX_ORG_IDS: "${MIDTRANS_DEMO_IDS:-}"
    volumes:
      - ${HOME}/.config/seisra/sandbox-key:/run/secrets/midtrans_sandbox_server_key:ro
```

Snap Redirect tidak memerlukan Client Key di aplikasi. Endpoint notifikasi HTTPS /api/v1/billing/webhook/midtrans dipilih per pesanan. GET Status menentukan hasil. Pesanan pending dapat diperiksa lagi. Jika sesi Snap sudah kedaluwarsa, buat penawaran baru. Transaksi uji tidak berlaku sebagai bukti pembayaran riil.
