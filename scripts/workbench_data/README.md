# Uji cakupan stasiun dan Workbench

Jalankan dari akar repositori dengan lingkungan Python pengujian. Pilih direktori hasil di luar checkout. Skrip tidak mengaktifkan stasiun dan tidak membuat run berbayar.

```powershell
.\.venv\Scripts\python.exe scripts\workbench_data\stations.py ..\survei-baru --seconds 120
.\.venv\Scripts\python.exe scripts\workbench_data\prepare.py ..\bahan-workbench
.\.venv\Scripts\python.exe scripts\workbench_data\validate.py ..\bahan-workbench
```

## Stasiun

`stations.py` meminta metadata FDSN regional, memeriksa daftar kanal SeedLink dan menerima paket tanpa menyimpan isi waveform. Gunakan koneksi yang dapat menjangkau SeedLink publik pada port 18000. Proses memerlukan waktu negosiasi dan sedikitnya durasi yang diminta setelah paket pertama. Periksa `errors` dan `starts` dalam `observation.json`. Kegagalan penyedia dapat membuat daftar tidak lengkap.

Gunakan `--from-json ../survei-baru/observation.json` untuk membaca ulang satu pengamatan tanpa koneksi. Gunakan `--baseline` dengan CSV berkolom `network,code` sesuai instalasi untuk mengecualikan kode yang sudah ada. Nilai bawaan adalah daftar 23 stasiun awal proyek. CSV hasil impor hanya berisi calon yang belum ada di daftar pembanding. Paket demo yang dibagikan terpisah menggabungkan bukti dua pengamatan dan hasil verifikasi aplikasi.

Satu stasiun harus menyumbang tiga kanal Z/N/E dari penyedia, lokasi, kelompok BH/HH/SH dan laju sampel yang sama, minimal 20 Hz. Setiap kanal perlu sedikitnya dua paket dengan waktu maju, dua paket bervariasi dan dua paket yang segar saat diterima. Sampel terbaru pada akhir pengamatan harus berusia paling lama 60 detik dengan toleransi jam maju tiga detik. Ini kriteria penyaringan untuk demo. Aturan asosiasi tetap berasal dari profil aplikasi.

Di aplikasi pilih **Konfigurasi → Stasiun → Import → CSV → Pratinjau**. Periksa semua duplikat dan sumber sebelum menyimpan. Setiap baris yang diaktifkan menambah pemakaian sesuai profil organisasi. Saat memakai API superadmin untuk satu organisasi, kirim `for_org: true` saat konfirmasi impor. Pastikan waktu sampel di Trace maju setelah SeedLink memuat ulang. Hindari mengganti seluruh daftar stasiun saat hanya menambahkan beberapa kode.

## Workbench

`prepare.py` memeriksa checksum rekaman Palu di repositori dan memakai QuakeML GEOFON untuk pick katalog. `validate.py` menguji delapan berkas Palu lewat parser unggahan, kompilasi profil, runner, P-Pick dan Association dengan layanan pesan serta basis data di memori. Inferensi Phase Arrival dan LocMag diverifikasi terpisah melalui aplikasi.

| Sumber | Cara menjalankan | Pemeriksaan |
|---|---|---|
| Upload | ZIP 08, Standard | Tiga stasiun GE dengan komponen Z/N/E. Cek pick dan anggota kelompok. |
| Pick katalog | ZIP 02, P-Pick mati, tiga tahap lain Medium | Lima pick katalog masuk dan asosiasi dihitung. |
| Cluster katalog | ZIP 03, hanya LocMag Medium | Satu kelompok dan lima pick unik, meski dua CSV menyebut waktu yang sama. |
| FDSN per stasiun | AU.DRS, AU.MTN, AU.KDU, 9 April 2024 09:51–09:52 UTC, Standard | Arsip EarthScope untuk Tobelo. AU.DRS menggunakan SH dalam periode ini. |
| FDSN lokal | AU.KIM08, S1.AUBRM, AU.KIM05, 15 Desember 2026 15:48–15:50 UTC | Memerlukan arsip kampus yang sesuai. Rekaman ulang dapat memberi hasil berbeda dari live. |
| Snapshot | Pilih stasiun dengan sampel baru, 5 menit | Periksa jendela aktual arsip sebelum menilai hasil. |

Uji terbatas 15 Desember 2026 mencatat asosiasi live di tiga stasiun baru dengan rentang 18,57 detik dan jarak maksimum 281,88 km dari stasiun pertama. Mengolah ulang potongan dua menit dari arsip hanya menghasilkan pick di dua stasiun. Memasukkan tiga waktu pick live sebagai `picks.csv` menghasilkan kembali satu asosiasi. Laporan membedakan tiga jalur itu agar kelompok impor dan deteksi baru dapat ditelusuri.
