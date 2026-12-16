# Uji jaringan global Seisra Default · 16 Desember 2026

## Keputusan demo dan rencana lanjutan

1. Tunjukkan Stasiun dan Trace live. Cari CX.PB09, CX.PB02 dan CX.PB03. Periksa usia kanal, waktu UTC dan kemajuan sampel sebelum menjelaskan pick.
2. Buka Workbench → FDSN. Cari CX., pilih PB01, PB02, PB03, PB06, PB09 dan PB20. Pilih server tiap stasiun, Standard, 5 Desember 2026 12.45–12.49 UTC. Untuk pencarian alternatif, pilih stasiun pertama, radius 200 km lalu tambah tetangga. Periksa kode hasilnya karena jaringan lain juga bisa terpilih.
3. Perlihatkan [hasil 5 Desember](https://seisra.multihazard.site/workbench/runs/run_d2329d3ef4322d32). Rekaman asli menghasilkan 44 pick, 82 arrival dan satu cluster. Pick PB02 12:47:02.769, PB03 12:47:04.719 dan PB09 12:47:07.800 UTC berselisih 5,031 detik. LocMag menghasilkan NORTHERN CHILE. Hasil sandbox tidak masuk Locator live.
4. Bandingkan [Standard 21 November](https://seisra.multihazard.site/workbench/runs/run_a7682b629e5a066e) dan [Presisi](https://seisra.multihazard.site/workbench/runs/run_5a450bdfb13538df) pada 01.23–01.27 UTC. Standard memberi 45 pick, 86 arrival, satu asosiasi PB20/PB09/PB06 dan satu event. Presisi memberi enam pick dan 12 arrival tanpa cluster. Preset juga mengubah picker sehingga perbandingan ini tidak mengisolasi efek asosiasi.
5. Di Locator, cari WESTERN AUSTRALIA. API daftar event live mengembalikan nama kawasan untuk 88 dari 88 event tujuh hari terakhir. Label Flinn–Engdahl mengikuti koordinat estimasi, bukan lokasi administratif atau konfirmasi seismolog. Halaman publik meminta login saat pemeriksaan. Uji dilakukan melalui layanan aplikasi dan pengujian komponen.
6. Lanjutkan pengamatan 24–72 jam. Ukur waktu aktif ketiga komponen, keterlambatan p95, pick unik, asosiasi benar, duplikat dan event tanpa pasangan katalog. Prioritaskan Chile tengah, Aleutian, El Salvador dan kanal GeoNet setelah validasi akses. Cek ulang feed Indonesia bersama penyedia. Bandingkan variasi radius dan waktu di lingkungan uji sebelum mengubah lane bersama.

## Survei dan batas bukti

Empat katalog stasiun FDSN EarthScope, GEOFON, AusPass dan GeoNet menghasilkan 10.207 kode NET.STA unik. Filter tanggal operasional dan metadata stasiun tidak menjamin akses waveform. INFO SeedLink tiga server pertama mencantumkan 2.874 kode dengan tiga komponen BH, HH atau SH berumur maksimal 180 detik. Kolom streams menyatakan host, lokasi, band dan komponen. Pemetaan negara menggunakan poligon Natural Earth 1:50m sehingga titik lepas pantai dan batas negara bisa tidak terpetakan. Ini tidak mencakup semua jaringan nasional atau privat.

Peringkat awal memakai jumlah gempa M≥4 dalam 200 km dari setiap kandidat pada [feed bulanan USGS](https://earthquake.usgs.gov/earthquakes/feed/v1.0/csv.php) dan jarak antartetangga. Periode sampel 16 November–16 Desember 2026. Jumlah ini tidak memprediksi gempa berikutnya. Kandidat baru harus lolos pengamatan paket yang berubah, laju sama minimal 20 Hz, tiga komponen satu instrumen dan sampel segar ≤60 detik. Tambahan 44 stasiun meliputi Chile 7, Ekuador 4, Alaska 6, California 5, Jepang 6, Taiwan 2, Papua Nugini 2, Selandia Baru 5, Botswana 4 dan Antarktika 3.

Audit 08:41:49 UTC menemukan 146/150 online, TW.YULB terlambat, II.KAPI, PS.JAY dan PS.PSI offline. Dari 450 kanal, 421 segar dan 413 sekaligus maju selama pengamatan 35 detik. Ketujuh benua punya stasiun online. Biaya bertambah 352 menjadi 1.200 kredit/jam. Tiga pengujian Workbench memesan 12 kredit. Belum ada bukti asosiasi live dari penambahan ini saat pemeriksaan.

Selisih horizontal perkiraan terhadap katalog USGS [us6000ucg8](https://earthquake.usgs.gov/earthquakes/eventpage/us6000ucg8) sekitar 82 km dan [us6000ufx5](https://earthquake.usgs.gov/earthquakes/eventpage/us6000ufx5) sekitar 72 km. Keduanya kandidat dalam jendela rekaman, belum tervalidasi sebagai solusi akurat. Validasi juga kedalaman, selisih origin, model kecepatan dan sebaran azimut sebelum penggunaan operasional.

## Parameter asosiasi

- Hemat membuat satu cluster per pick. Hindari untuk pembuktian multistasiun.
- Standard memakai minimal 3 stasiun unik dalam 30 detik, radius 500 km dari stasiun pick pertama, penggabungan pick per stasiun 2 detik.
- Presisi memakai grid lokal dan DBSCAN waktu asal. Minimal 3 stasiun, radius 600 km dari kandidat sumber, jendela 60 detik ditambah waktu tempuh untuk pencarian kandidat, Vp 7,7 km/detik, eps dan merge 2 detik. Extra High berstatus preview dengan eps dan merge 1,5 detik.
- Salin hanya variabel ASSOC_ yang diperlukan dari .env.example ke .env. Misalnya ASSOC_MEDIUM_MAX_DISTANCE_KM=300 dan ASSOC_MEDIUM_WINDOW_SEC=25 untuk percobaan yang lebih ketat. Nilai kosong memakai shared/tier-profiles.json. Jalankan `docker compose --profile all up -d --no-deps --force-recreate association` dari direktori proyek dan cek log. Berlaku untuk seluruh organisasi dan Workbench pada tier tersebut. Nilai tidak valid menghentikan startup. Kembalikan nilai kosong dan buat ulang layanan untuk pemulihan. Server demo masih memakai nilai default.
- Pencarian Presisi memisahkan jaringan jauh sebelum grid dan memperhitungkan garis tanggal. Penyaringan duplikat memakai jendela waktu dan dua kali radius terhadap pusat kelompok atau perkiraan sumber. Dua kejadian dekat dalam jendela yang sama masih berpotensi tergabung.
