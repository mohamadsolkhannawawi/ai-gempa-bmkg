# Keamanan operasional Seisra

Dokumen ini melengkapi `local-development.md` (menjalankan stack, backup, pemulihan) dengan
klasifikasi data dan prosedur penanganan insiden keamanan. Rujukan butir Security Requirement
Checklist: 2.a (klasifikasi), 5.d (prosedur operasi), 6.b (label laporan).

## 1. Klasifikasi data

| Kelas | Arti | Data (koleksi MongoDB / berkas) | Siapa yang boleh membaca |
|---|---|---|---|
| Publik | Boleh dibuka tanpa login | Ringkasan gempa terkini dari `public-api` (`gempa_terkini`, `auto_gempa`) | Siapa saja |
| Internal | Data operasional organisasi | `event`, `origin`, `magnitude`, `arrival`, `pick`, `station`, `org_stations`, `analysis_runs`, `uploads`, `pipeline_lanes`, `pipeline_profiles`, `notifications`, arsip waveform | Anggota organisasi pemilik (`org_id` / `org_ids`), superadmin |
| Rahasia | Data akun, tagihan, dan jejak keamanan | `user`, `invites`, `login_attempts`, `organizations`, `subscriptions`, `subscription_events`, `credit_ledger`, `invoices`, `quotes`, `audit_log` | Pemilik akun; `org_admin` untuk organisasinya; superadmin |
| Sangat rahasia | Kunci dan kredensial sistem | `.env` (`JWT_SECRET_KEY`, kredensial Keycloak), isi `BACKUP_PATH` | Administrator server saja; tidak pernah masuk git |

Aturan penanganan:

- Setiap dokumen data Internal dan Rahasia membawa `org_id` (atau `org_ids`) dan, untuk hasil
  analisis, `source: live/sandbox`; API selalu memfilter dengan organisasi pengguna.
- Klasifikasi laporan layar (Log Audit, Pemakaian 30 hari terakhir) dinyatakan di halaman
  Ketentuan Layanan (`/terms`), tidak diulang di tiap halaman. Invoice cetak tetap memuat label
  "Rahasia — hanya untuk organisasi penerima" karena keluar dari aplikasi.
- Data Sangat rahasia tidak boleh dicetak ke log, dikirim lewat chat, atau disalin ke laptop.
- Dokumen rilis berklasifikasi "Rahasia" pada bagian Informasi Dokumen.

## 2. Prosedur penanganan insiden keamanan

### 2.1 Deteksi

Periksa setiap hari kerja (superadmin dan `org_admin`):

1. **Pengaturan → Log Audit**, filter **Akses ditolak**: banyak entri dari satu pengguna atau IP
   menandakan percobaan akses di luar hak.
2. Filter **Masuk** dengan hasil **Gagal** dan keterangan "akun dikunci": tanda tebak password.
3. Superadmin: klik **Periksa integritas**. Status "Rantai hash rusak mulai entri #N" berarti
   isi `audit_log` diubah langsung di database.
4. Peringatan di **Katalog platform → Alert** (pemakaian kredit, fallback, kepatuhan).

### 2.2 Penahanan (segera, paling lama 1 jam sejak terdeteksi)

| Kejadian | Tindakan |
|---|---|
| Akun pengguna disalahgunakan | `org_admin`: **Anggota** → nonaktifkan akun. Akun nonaktif ditolak pada request berikutnya. |
| Satu organisasi disalahgunakan | Superadmin: **Katalog platform → Organisasi** → status **frozen**; semua request anggota dijawab `ORG_FROZEN`. |
| `JWT_SECRET_KEY` atau `.env` bocor | Administrator server: ganti nilai di `.env`, lalu `docker compose up -d api ws-general ws-waveform`. Semua token lama langsung tidak berlaku. Mode oidc: cabut sesi di Keycloak. |
| Rantai hash audit rusak | Jangan menulis ulang `audit_log`. Catat nomor entri, salin dump terbaru dari `BACKUP_PATH/mongo` untuk pembanding, batasi akses ke host server. |

### 2.3 Pemulihan

1. Bandingkan data dengan backup terakhir (`scripts/restore_test.sh` memulihkan ke database
   sementara dan membandingkan jumlah dokumen per koleksi).
2. Bila data rusak atau hilang, pulihkan penuh mengikuti `local-development.md` bagian
   Backup & restore.
3. Aktifkan kembali akun atau organisasi setelah penyebab ditutup, dan minta pengguna terkait
   mengganti password.

### 2.4 Pelaporan

1. Dalam 1 hari kerja, penanggung jawab sistem menulis laporan singkat: waktu deteksi, data dan
   organisasi terdampak, tindakan, serta bukti (ekspor entri Log Audit, nomor entri rantai hash).
2. Bila data pribadi pengguna terdampak, pemberitahuan kepada pemilik data dan instansi
   mengikuti UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (paling lambat 3 x 24 jam).
3. Simpan laporan bersama dokumen rilis; tinjau ulang prosedur ini setelah setiap insiden.
