# AI-Gempa · Laporan perbaikan dan uji demo realtime

**15 Desember 2026 · Seisra · Pengujian skala terbatas**

Sebelum perbaikan, paket dari stasiun masih tiba di server, tetapi penerusan data berhenti. Akibatnya, operator bisa melihat stasiun berlabel aktif tanpa melihat gelombang baru. Setelah pemulihan, **lima stasiun demo mengirim sampel baru pada setiap pemeriksaan berurutan selama 30 menit**. Operator juga dapat membuka rekaman kandidat terdahulu dan membandingkan waktu tiba gelombang di tiga stasiun.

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

Perubahan diterapkan di direktori aplikasi yang sudah ada pada server pengujian. Salinan kode dan image layanan disiapkan untuk pemulihan sebelum penggantian. Pengujian memakai sinyal langsung dan riwayat yang tersimpan. Tidak ada pelatihan ulang model atau penambahan kejadian simulasi.

## Hasil pengamatan lima stasiun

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

## Hasil deteksi dan contoh untuk demo

Selama 30 menit tersebut, seluruh jaringan mencatat **90 deteksi awal (*pick*) dan 130 waktu tiba fase**. Lima stasiun demo menyumbang 15 dari 90 deteksi awal. Satu deteksi dapat menghasilkan lebih dari satu waktu tiba fase. **Tidak ada klaster atau kandidat gempa baru** selama periode pengamatan.

Untuk memperlihatkan hasil analisis, gunakan kandidat dengan waktu asal **20:28:43 WIB (13:28:43 UTC)** pada 15 Desember. Sistem menyimpannya setelah pemulihan awal, sebelum pemasangan versi akhir. Rekaman AU.DRS, S1.AUKAT, dan S1.AUDHS berhasil dibuka. Locator menampilkan tiga fase P, dua fase S, dan estimasi Mw 2,8. Kandidat otomatis ini masih memerlukan verifikasi analis.

## Pemeriksaan tambahan

- Login admin melalui HTTPS dan login operator berhasil. Uji operator menerima riwayat serta paket baru di kelima kanal. Setelah koneksi AU.COEN dibuka ulang, paket baru kembali diterima.
- Dalam uji WebSocket terpisah, klien menerima dua deteksi awal dan sepuluh waktu tiba fase. Koneksi untuk klaster dan kandidat berhasil dibuka, tetapi pengiriman notifikasi baru untuk kedua jenis itu belum teramati.
- Pembacaan arsip lima menit berhasil untuk 15 kanal dari lima stasiun. Tampilan desktop, ponsel, tema terang, dan tema gelap diperiksa.
- **314 pengujian otomatis lulus** meliputi API (184), pemrosesan AI (80), SeedLink (10), pengarsipan (7), runner (15), pembacaan rekaman (5), dan antarmuka (13). Seluruh rangkaian AI dijalankan di Linux karena empat pengujian memerlukan `fork`.
- Bukti internal meliputi 12 tangkapan layar, laporan PDF, grafik interaktif, dan catatan pengukuran. Berkas tersebut disimpan terpisah dari repositori.

## Cara menunjukkan hasilnya

1. Buka **Trace**, masukkan `DRS,DPH,KDU,COEN,MTN`, lalu pilih lima menit. Tunggu 20–30 detik dan tunjukkan perubahan waktu sampel serta garis gelombang.
2. Buka **Stasiun**, pilih COEN, lalu perlihatkan tiga komponen BHE, BHN, dan BHZ. Pilih **Buka Trace** untuk mengikuti satu stasiun.
3. Buka **Gempa** dan pilih kandidat 15 Desember pukul 13:28:43 UTC. Pilih **Analisis** untuk membandingkan fase di Locator. Jelaskan bahwa contoh ini berasal dari riwayat.

## Batas pengujian

Lima stasiun demo merupakan bagian dari 23 stasiun yang dipantau admin. Saat pemeriksaan, PS.JAY belum mengirim sampel, MS.BESC sesekali terlambat, dan informasi cuaca Synerra untuk kandidat contoh belum tersedia. Pengujian ini belum mencakup validasi akurasi terhadap katalog resmi, uji beban, ketahanan jangka panjang, atau penetapan tingkat kesiapan teknologi (TKT) secara formal.

Rujukan teknis tersedia di [catatan pekerjaan F9](../IMPLEMENTATION_PLAN.md#f9--demo-terbatas-realtime-15-desember-2026), [arsitektur aliran data](../ARCHITECTURE.md), [kontrak layanan](../DESIGN.md), dan [skrip uji pengiriman langsung](../../tests/server/live_delivery.py).
