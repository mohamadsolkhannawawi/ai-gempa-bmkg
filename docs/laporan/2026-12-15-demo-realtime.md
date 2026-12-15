# AI-Gempa · Laporan perbaikan dan uji demo realtime

**15 Desember 2026 · Seisra · Pengujian skala terbatas**

**Pada 22:49:03 WIB, Seisra berhasil mengasosiasikan tiga pick P dari tiga stasiun yang baru diaktifkan.** Ketiganya mengirim waveform melalui SeedLink. Rentang waktunya 18,57 detik dan jarak terjauh dari stasiun pertama 281,88 km. Locator menyimpan satu kandidat otomatis pada 22:49:24 WIB. Analis masih perlu memeriksa apakah sinyal ini berasal dari gempa yang sama.

Pengujian berlangsung dalam dua tahap. Tim memulihkan penerusan paket yang sempat berhenti, lalu memperluas pemantauan organisasi dari **23 menjadi 36 stasiun**. Pada pemeriksaan terakhir pukul 22:59:12 WIB, 34 stasiun online. PS.JAY dan TM.SKLT belum mengirim sampel baru.

## Apa yang berubah

| Bagian | Sebelum | Sesudah |
| --- | --- | --- |
| Penerimaan sinyal | SeedLink mencoba menyerahkan paket ke proses yang sudah berhenti. Koneksi yang masih terbuka menyulitkan pendeteksian gangguan. | Setiap sumber memproses paket secara berurutan dan mencoba terhubung kembali saat putus. Pemeriksaan kesehatan replika memakai bukti pengiriman sampel baru ke Kafka dan Redis. |
| Dasbor dan peta | Dasbor menghitung stasiun aktif di katalog. Status koneksi mengacu pada masa berlaku paket dari berbagai kanal. | Dasbor menghitung stasiun yang dipantau organisasi. Peta memperbarui status setiap lima detik berdasarkan waktu akhir sampel kanal vertikal. Operator dapat membuka Trace dari detail stasiun. |
| Trace | Klien meminta ulang riwayat gelombang. Grafik dapat kosong saat tab berada di latar belakang. Pencarian penanda dalam rentang waktu hanya mengembalikan satu deteksi awal. | Klien menerima riwayat hingga 30 menit, lalu paket baru per kanal. Setelah tersambung kembali, klien memuat ulang riwayat dan menggabungkan paket tanpa duplikasi. Operator dapat memilih kode stasiun, rentang waktu, serta melihat penanda fase P dan S. |
| Akses stasiun | Daftar stasiun yang boleh diakses pengguna dibaca saat koneksi dibuka. | Server memeriksa izin saat pengguna berlangganan dan setiap 10 detik selama langganan aktif. Jika pemeriksaan gagal, pengiriman dijeda sampai izin dapat dipastikan. |
| Arsip | Penulisan berkas mengikuti hari pemrosesan. Sampel terlambat bisa masuk ke tanggal yang keliru. Potongan arsip lama masih bisa dipakai untuk analisis terbaru. | Berkas mengikuti tanggal UTC setiap sampel, termasuk saat paket melewati tengah malam. Sistem menyimpan berkas asal sebelum koreksi dan menolak potongan terbaru bila umur sampel terakhir melebihi 30 menit. |
| Rekaman kandidat | Kode lokasi kosong pada konfigurasi dapat menggagalkan permintaan atau membuat instrumen berkode `00` tidak terbaca. | Pembaca mencocokkan berkas dengan satu instrumen. Bila ada beberapa kemungkinan, rekaman tidak digabung. Grafik mengikuti waktu UTC dan membiarkan celah data tetap kosong. |
| Peta kandidat dan Locator | Nama wilayah yang belum tersedia dapat menghasilkan label kosong. Panel analisis menampilkan pemberitahuan bahwa grafik belum tersedia. | Peta menampilkan koordinat bila nama wilayah belum ada. Locator menunjukkan waktu tiba P dan S per stasiun relatif terhadap waktu asal. Jika hanya ada satu nilai magnitudo, panel menampilkan nilai tersebut. |
| Pembaruan aplikasi | Setelah pemasangan versi baru, peramban masih bisa membuka dasbor lama dari cache. | Saat halaman dibuka, peramban memeriksa ulang versi halaman utama. Berkas aset yang namanya mengikuti isi berkas tetap dapat disimpan di cache. |
| Cakupan stasiun | Organisasi memantau 23 stasiun. Entri katalog saja belum menunjukkan apakah kanal mengirim sampel baru. | Dua pengamatan SeedLink mengidentifikasi 230 kanal unik dari 37 stasiun. Superadmin mengaktifkan 13 stasiun tambahan dengan 39 kanal yang lolos pemeriksaan. |
| Penambahan kanal | Operator harus mencocokkan sendiri penyedia, kode lokasi dan komponen instrumen. | Skrip survei memeriksa paket dan menyiapkan CSV untuk pratinjau impor. Setiap baris memakai tiga komponen dari satu penyedia, lokasi, kelompok kanal dan laju sampel. |
| P-Pick | Setiap paket memicu pembersihan memori penuh. Pemroses juga membaca ulang waktu ratusan paket lama. | Python mengatur pembersihan normal. Pemroses membandingkan waktu UTC yang sudah seragam dan mengambil data yang diperlukan untuk jendela deteksi. Ambang deteksi tetap sama. |
| Identitas stasiun | Unggahan dengan jaringan dan kode stasiun yang sama dapat merujuk ke entri organisasi lain. Koordinat lama bisa tetap tersimpan di memori. | Workbench memakai ID stasiun yang dipilih atau metadata unggahan organisasi. Association dan LocMag memeriksa ID, jaringan, kode, dan hak akses, lalu membaca koordinat terkini. |
| FDSN | Versi ObsPy di server belum mengenali `EARTHSCOPE`. Satu respons tanpa data dapat menghentikan analisis. Instrumen berbeda dapat tercampur dan satu sampel terakhir bisa gagal diproses. | Runner mengenali penyedia, memilih satu instrumen per stasiun, mempertahankan celah, dan mengikutkan satu sampel sisa pada potongan sebelumnya. Analisis dapat berlanjut bila stasiun lain menyediakan data. |
| Impor pick dan kelompok | Pick yang sama di `picks.csv` dan `clusters.csv` bisa tercatat dua kali. | Dalam satu analisis, pasangan ID stasiun dan waktu UTC yang sama merujuk ke satu pick P. Jumlah stasiun dihitung dari ID yang berbeda. |

Perubahan diterapkan di direktori aplikasi yang sudah ada pada server pengujian. Salinan kode dan image layanan disiapkan untuk pemulihan sebelum penggantian. Pengujian memakai sinyal langsung dan riwayat yang tersimpan. Tidak ada pelatihan ulang model atau penambahan kejadian simulasi.

## Tahap 1 — Pemulihan aliran data

Pada **20:42:38–21:12:38 WIB**, pencatat membaca kanal vertikal BHZ di lima stasiun sebanyak 61 kali dengan selang 27–31 detik. Usia sampel dihitung dari selisih jam server dan waktu akhir paket terakhir di Redis. Ambang *online* adalah 60 detik.

| Stasiun | Pemeriksaan dalam ambang | Median (detik) | P95 (detik) | Tertua (detik) |
| --- | ---: | ---: | ---: | ---: |
| AU.COEN | 61/61 | 8,7 | 13,0 | 13,8 |
| AU.DPH | 61/61 | 6,9 | 10,6 | 13,1 |
| AU.DRS | 61/61 | 7,8 | 12,9 | 13,0 |
| AU.KDU | 61/61 | 9,3 | 13,5 | 13,6 |
| AU.MTN | 61/61 | 7,9 | 13,1 | 13,4 |

Seluruh **305 pengukuran** berada dalam ambang. Persentil ke-95 (P95) untuk kelima stasiun adalah **13,0 detik**. Artinya, setidaknya 95% sampel yang diperiksa berusia paling lama 13,0 detik. Waktu akhir sampel maju pada 300 dari 300 perbandingan berurutan. Uji berkala ini belum mengukur kehilangan paket di antara pemeriksaan maupun waktu yang diperlukan untuk mendeteksi gempa.

Sebelum pengamatan utama, satu sumber sempat terputus. Pada 20:42:00 WIB, usia sampel tertua mencapai 166,6 detik. Sumber pulih otomatis dan pada 20:42:30 WIB usia sampel di kelima stasiun sudah di bawah 14 detik.

### Deteksi selama uji awal

Selama 30 menit tersebut, seluruh jaringan mencatat **90 deteksi awal (*pick*) dan 130 waktu tiba fase**. Lima stasiun demo menyumbang 15 dari 90 deteksi awal. Satu deteksi dapat menghasilkan lebih dari satu waktu tiba fase. **Tidak ada klaster atau kandidat gempa baru** selama periode pengamatan.

Untuk memperlihatkan hasil analisis, gunakan kandidat dengan waktu asal **20:28:43 WIB (13:28:43 UTC)** pada 15 Desember. Sistem menyimpannya setelah pemulihan awal, sebelum pemasangan versi akhir. Rekaman AU.DRS, S1.AUKAT, dan S1.AUDHS berhasil dibuka. Locator menampilkan tiga fase P, dua fase S, dan estimasi Mw 2,8. Kandidat otomatis ini masih memerlukan verifikasi analis.

### Pemeriksaan tambahan pada tahap pertama

- Login admin melalui HTTPS dan login operator berhasil. Uji operator menerima riwayat serta paket baru di kelima kanal. Setelah koneksi AU.COEN dibuka ulang, paket baru kembali diterima.
- Dalam uji WebSocket terpisah, klien menerima dua deteksi awal dan sepuluh waktu tiba fase. Koneksi untuk klaster dan kandidat berhasil dibuka, tetapi pengiriman notifikasi baru untuk kedua jenis itu belum teramati.
- Pembacaan arsip lima menit berhasil untuk 15 kanal dari lima stasiun. Tampilan desktop, ponsel, tema terang, dan tema gelap diperiksa.
- **314 pengujian otomatis lulus** meliputi API (184), pemrosesan AI (80), SeedLink (10), pengarsipan (7), runner (15), pembacaan rekaman (5), dan antarmuka (13). Seluruh rangkaian AI dijalankan di Linux karena empat pengujian memerlukan `fork`.
- Bukti internal meliputi 12 tangkapan layar, laporan PDF, grafik interaktif, dan catatan pengukuran. Berkas tersebut disimpan terpisah dari repositori.

## Tahap 2 — Perluasan jaringan dan asosiasi langsung

Dua survei dari server kampus berakhir pada 22:23:42 dan 22:32:45 WIB. Wilayah pencarian meliputi 18° LS–12° LU dan 90°–146° BT. Identitas kanal terdiri dari jaringan, stasiun, lokasi instrumen dan kode kanal. Satu kanal yang diterima dari dua penyedia hanya dihitung sekali. Angka **230 kanal** mencakup semua kanal yang teramati, termasuk kanal di luar kelompok yang diproses Workbench.

| Wilayah | Stasiun tambahan | Komponen dan lokasi instrumen |
| --- | --- | --- |
| Parapat, Sumatera Utara | PS.PSI | BHE, BHN, BHZ dengan lokasi kosong |
| Thailand selatan | TM.SKLT, TM.SRIT, TM.SURA | HHE, HHN, HHZ dengan lokasi `00` |
| Kimberley dan Broome, Australia | AU.BMEBF, AU.DERBY, AU.KIM04, AU.KIM05, AU.KIM08, AU.KIM09, S1.AUBRM | HHE, HHN, HHZ dengan lokasi kosong |
| Cairns, Australia | AU.CN2S dan S1.AUCSH | AU.CN2S memakai BHE, BHN, BHZ di `00`. S1.AUCSH memakai HHE, HHN, HHZ dengan lokasi kosong. |

Satu tambahan berada di Indonesia dan 12 lainnya memperluas cakupan regional. AU.KIM10 belum dipilih karena komponen HHE datar pada kedua survei. MS.KAPK menyediakan kanal EH yang belum didukung Trace dan Workbench.

Superadmin mengaktifkan 13 stasiun pada 22:33:23 WIB. Pada 22:35:11–22:38:12 WIB, waktu sampel terus maju pada seluruh 39 kanal tambahan. **624 dari 624 pemeriksaan** memenuhi ambang 60 detik. Usia maksimum 54,114 detik. Dalam pemeriksaan terpisah, selisih offset pada partisi Kafka tersibuk turun dari 1.839 pesan pada 22:39:36 menjadi 20 pada 22:47:40. Kedua angka itu hanya menunjukkan kondisi pada saat pengukuran.

### Bukti asosiasi fase

Selama 22:33:44–22:51:56 WIB, organisasi mencatat **85 pick, 112 waktu tiba, satu asosiasi, dan satu kandidat** pada jalur live. Tujuh stasiun tambahan menyumbang 52 pick. Tiga pick berikut membentuk satu kelompok tanpa unggahan atau impor pick.

| Stasiun dan kanal | Waktu pick WIB | Selisih dari pick pertama | Jarak dari AU.KIM08 |
| --- | --- | ---: | ---: |
| AU.KIM08 · HHN | 22:48:33,760 | 0,00 detik | 0,00 km |
| S1.AUBRM · HHZ | 22:48:49,630 | 15,87 detik | 281,88 km |
| AU.KIM05 · HHN | 22:48:52,330 | 18,57 detik | 99,11 km |

[Profil Standard](../../shared/tier-profiles.json) mensyaratkan sedikitnya tiga stasiun berbeda dengan koordinat, rentang maksimal 30 detik, dan radius 500 km dari stasiun dengan pick paling awal. Beberapa kanal di satu stasiun tetap dihitung sebagai satu stasiun. Ketiga rekaman selama 22:48:20–22:49:05 WIB masing-masing berisi 4.501 sampel pada 100 Hz tanpa celah. Pembacaan ulang arsip menghasilkan sampel yang sama.

### Hasil Workbench di server

Keempat analisis berikut selesai. Waktu pada masukan FDSN menggunakan UTC. Jumlah pick pada baris terakhir berasal dari impor, sedangkan tiga baris lain memakai detektor otomatis.

| Masukan | Pick P | Waktu tiba | Asosiasi | Kandidat |
| --- | ---: | ---: | ---: | ---: |
| Tobelo, EarthScope, 9 April 2024 09:51–09:52 UTC | 16 | 32 | 1 | 1 |
| Palu, unggahan ZIP 08, 90 detik | 23 | 38 | 1 | 1 |
| Kimberley, arsip FDSN lokal, 15 Desember 2026 15:48–15:50 UTC | 4 | 4 | 0 | 0 |
| Kimberley, ZIP 11 dengan tiga pick live dan tanpa kelompok bawaan | 3 | 4 | 1 | 1 |

Pada Tobelo, tiga pick terpilih berada dalam 6,30 detik dan radius 173,12 km. Pada Palu, rentangnya 19,55 detik dan radiusnya 496,66 km dari GE.TOLI2. GE.BKB dan GE.LUWI berjarak 652,30 km satu sama lain. Keduanya lolos karena masing-masing berada di dalam radius dari GE.TOLI2.

**Pemutaran ulang Kimberley memberikan hasil berbeda dari live.** Detektor hanya menemukan pick pada AU.KIM08 dan AU.KIM05. Tanpa pick dari S1.AUBRM, syarat tiga stasiun tidak terpenuhi. Saat tiga pick asli dimasukkan kembali melalui ZIP 11, Association membentuk satu kelompok dengan rentang 18,57 detik. Perbedaan pemotongan rekaman dan riwayat sinyal sebelum jendela uji belum diukur secara terpisah.

Pada tahap kedua, 189 uji API, 23 uji runner, dan dua uji seleksi stasiun lulus. Sebanyak 83 uji AI lulus di Windows. Empat uji AI yang memerlukan `fork` lulus secara terpisah menggunakan fungsi pemroses di Linux.

## Cara menunjukkan hasilnya

1. Buka **Trace**, pilih `AU.KIM08,S1.AUBRM,AU.KIM05` dan rentang lima menit. Perlihatkan perubahan waktu sampel pada aliran saat ini.
2. Di **Gempa**, cari kandidat 15 Desember dengan estimasi waktu asal **15:47:59 UTC**. Buka **Analisis** dan cocokkan ketiga waktu pick dengan tabel. Waktu asal, waktu pick dan waktu penyimpanan kelompok berbeda.
3. Di **Workbench**, pilih **FDSN → Server FDSN tiap stasiun**, lalu AU.DRS, AU.MTN, AU.KDU dan jendela Tobelo pada tabel. Jalankan Standard. Untuk contoh unggahan, gunakan ZIP 08 pada paket demo.
4. Untuk menguji Association secara terpisah, pilih ZIP 11 dan konfigurasi **Custom**. Matikan P-Pick, aktifkan Phase Arrival, Association dan LocMag pada Medium. Bandingkan hasilnya dengan rekaman Kimberley dari arsip lokal.

## Batas pengujian

Ketersediaan kanal berubah selama pengujian. PS.JAY belum mengirim sampel, MS.BESC sempat terlambat, dan TM.SKLT berhenti memperbarui sampel setelah 22:48:54 WIB. Stasiun yang diaktifkan tetap mengikuti pemakaian kredit organisasi. Pengujian ini belum mencakup validasi akurasi terhadap katalog resmi, uji beban, ketahanan jangka panjang, atau penetapan tingkat kesiapan teknologi (TKT) secara formal.

Rujukan teknis tersedia di [catatan pekerjaan F9 dan F10](../IMPLEMENTATION_PLAN.md#f9--demo-terbatas-realtime-15-desember-2026), [panduan survei dan bahan Workbench](../../scripts/workbench_data/README.md), [arsitektur aliran data](../ARCHITECTURE.md), [kontrak layanan](../DESIGN.md), dan [skrip uji pengiriman langsung](../../tests/server/live_delivery.py). Paket bukti internal, rekaman, dan tangkapan layar disimpan terpisah dari repositori.
