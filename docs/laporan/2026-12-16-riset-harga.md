# Riset Harga Pembanding untuk Seisra

**Tanggal akses & penyusunan:** 16 Desember 2026  
**Cakupan:** Produk pemantauan seismik/struktural/geoteknik global (Kategori A), SaaS IoT/sensor/API/komputasi AI berbasis penggunaan & kredit (Kategori B), serta platform IoT, SaaS berlangganan/kredit, dan tarif resmi PNBP BMKG di Indonesia (Kategori C).  
**Dataset lengkap (UTF-8 CSV):** [2026-12-16-riset-harga.csv](file:///D:/Home/Sandbox/ai-gempa-bmkg/realtime/docs/laporan/2026-12-16-riset-harga.csv)

---

## 1. Kurs Konversi & Metodologi

Seluruh konversi mata uang asing ke Rupiah (IDR) menggunakan **kurs acuan resmi European Central Bank (ECB)** melalui endpoint [Frankfurter API](https://api.frankfurter.dev/v1/latest?base=USD&symbols=IDR,EUR,GBP) yang diakses langsung pada **16 Desember 2026** (data efektif **15 Desember 2026**):

| Pasangan Mata Uang | Kurs (Efektif 2026-12-15) | Sumber Langsung |
| :--- | ---: | :--- |
| **1 USD → IDR** | **Rp 18.416,00** | `https://api.frankfurter.dev/v1/latest?base=USD&symbols=IDR,EUR,GBP` |
| **1 EUR → IDR** | **Rp 19.765,89** | `https://api.frankfurter.dev/v1/latest?base=EUR&symbols=IDR,USD` |
| **1 GBP → IDR** | **Rp 23.620,00** | `https://api.frankfurter.dev/v1/latest?base=GBP&symbols=IDR` |

*Catatan silang:* JISDOR Bank Indonesia per 15 Desember 2026 berada di sekitar Rp 18.438/USD (selisih ~0,12%), namun halaman `bi.go.id` gagal dibuka stabil secara otomatis akibat kesalahan rantai sertifikat TLS dan pemutusan koneksi remote sehingga seluruh angka konversi konsisten memakai kurs ECB/Frankfurter di atas.

**Prinsip verifikasi:** Setiap harga berstatus `terverifikasi` diperoleh dengan membuka langsung halaman harga resmi atau dokumen regulasi resmi (termasuk PDF resmi PP No. 47 Tahun 2018 dari JDIH BPK). Produk tanpa daftar harga publik dicatat eksplisit sebagai `tidak dipublikasikan`; halaman yang memblokir akses otomatis (HTTP 403) dicatat sebagai `tidak terverifikasi`. Tidak ada harga yang diperkirakan atau dikarang.

---

## 2. Normalisasi Harga Seisra Saat Ini (Baseline)

Periode tagihan 30 hari (720 jam). **1 kredit** = 1 stasiun-jam × 1 fase AI pada tier *low* (bobot tier: low 1, medium 2, high 4, extra high 7; 4 fase AI). Menjalankan **1 stasiun 24/7 selama 30 hari pada preset Standard (semua medium)** = `720 × 4 × 2 = 5.760 kredit` (`8 kredit/stasiun-jam`).

| Paket Seisra | Harga / 30 Hari | Batas Stasiun & Kredit | IDR / Stasiun / Bln (Kapasitas Penuh) | IDR / Kredit Implisit | Biaya 1 Stasiun 24/7 Standard (5.760 kredit) |
| :--- | ---: | :--- | ---: | ---: | ---: |
| **Gratis** | Rp 0 | 5 stasiun, 30.000 kredit *(cukup untuk 5 stasiun Standard = 28.800 kredit)* | Rp 0 | Rp 0,00 | Rp 0 |
| **Basic** | Rp 750.000 | 15 stasiun, 120.000 kredit *(15 stasiun Standard = 86.400 kredit; sisa 33.600 kredit)* | **Rp 50.000** | **Rp 6,25** | **Rp 36.000** |
| **Pro** | Rp 2.000.000 | 40 stasiun, 500.000 kredit *(40 stasiun Standard = 230.400 kredit; cukup untuk 40 stasiun High = 460.800 kredit)* | **Rp 50.000** | **Rp 4,00** | **Rp 23.040** |
| **Top-up Kredit** | Rp 100.000 / 10.000 kredit | Tambahan kredit prabayar | — | **Rp 10,00** | **Rp 57.600** *(Rp 80/stasiun-jam Standard)* |
| **Institusi** | Sesuai kontrak | Kustom | — | — | — |

---

## 3. Tabel Perbandingan Ringkas Produk Terverifikasi (Berharga Publik)

Total **20 produk/sumber berharga publik terverifikasi** (termasuk **5 sumber Indonesia**, serta 2 proyek open-source/publik Rp 0: SeisComP Core dan USGS API), di luar 12 vendor tambahan yang terverifikasi tidak memublikasikan harga atau memblokir akses.

### Kategori A — Pemantauan Seismik, Struktural & Geoteknik (Luar Negeri)

| Produk (Negara) | Paket Utama | Harga Asli | Harga IDR | Batas & Status Pajak | IDR / Perangkat / Bln | Overage / Add-on | Kemiripan & Alasan | Sumber |
| :--- | :--- | :--- | ---: | :--- | ---: | :--- | :--- | :--- |
| **Grillo Cloud** (Inggris/AS) | **Seismic** (contoh 15 st / 40 st) | $1.000/bln + $25/dev/bln | Rp 25.322.000 *(15 st)* / Rp 36.832.000 *(40 st)* | Data kontinu, katalog gempa otomatis, EEW, miniSEED/CSV, 1 datalink push, retensi 12 bln; min. 12 bln; **belum termasuk pajak** | **Rp 1.688.133** *(15 st)* / **Rp 920.800** *(40 st)* | Band 50+: $18/dev/bln (Rp 331.488); extra datalink $100/bln (Rp 1.841.600); retensi +$5/dev/bln/thn (Rp 92.080) | **Tinggi** — pembanding cloud langsung terdekat (waveform kontinu + katalog gempa otomatis + alert) | [grillo.io/pricing](https://grillo.io/pricing) |
| **Grillo Cloud** (Inggris/AS) | **Network** (10–49 dev) | $45/dev/bln *(1–9: $59; 50+: $32)* | Rp 828.720 /dev | Data kontinu tanpa pemrosesan katalog (jaringan olah sendiri), retensi 12 bln; **belum termasuk pajak** | **Rp 828.720** *(1–9: Rp 1.086.544; 50+: Rp 589.312)* | Retensi ekstra +$5/dev/bln/thn (Rp 92.080) | **Tinggi** — cloud streaming seismik kontinu per stasiun | [grillo.io/pricing](https://grillo.io/pricing) |
| **Grillo Cloud** (Inggris/AS) | **Structural** (10–49 dev) | $29/dev/bln *(1–9: $39; 50+: $19)* | Rp 534.064 /dev | Triggered (buffer pra-event 60 dtk), retensi 12 bln, API; **belum termasuk pajak** | **Rp 534.064** *(1–9: Rp 718.224; 50+: Rp 349.904)* | Retensi ekstra +$5/dev/bln/thn (Rp 92.080) | **Tinggi** — monitoring struktural/gempa berbasis cloud per perangkat | [grillo.io/pricing](https://grillo.io/pricing) |
| **SeisComP / gempa GmbH** (Jerman) | Core v4+ (Open Source) | €0 | Rp 0 | Self-hosted, GNU AGPLv3; server & operasi mandiri | Rp 0 *(infra sendiri)* | Modul komersial (`dlpick`, `scanloc`, `QuakeLink`): *quotation* | **Tinggi** — standar industri akuisisi SeedLink & pemrosesan gempa, tetapi *self-hosted* | [seiscomp.de/license](https://www.seiscomp.de/license) |
| **SeisComP / gempa GmbH** (Jerman) | Basic / Advanced AI Training (bundel lisensi) | €2.720 / €3.820 per peserta | Rp 53.763.221 / Rp 75.505.700 | Basic: 1 thn `dlpick` (AI picker) + lifetime `QuakeLink`; Advanced: + 1 thn `scanloc` (+ S-picker); **termasuk pajak Jerman** | — | Diskon €1.100 (Rp 21.742.479) jika sudah punya lisensi `scanloc` | **Tinggi** — indikasi lantai harga modul AI picking & asosiasi seismik komersial | [Basic](https://www.gempa.de/events/2027/03/basic-training/) · [Advanced](https://www.gempa.de/events/2027/04/advanced-training/) |
| **Raspberry Shake** (Panama) | Komunitas (`ShakeNet`/`DataView`/SeedLink lokal) | $0 *(HW: $584,99–$1.134,99)* | Rp 0 *(HW Rp 10,8–20,9 jt)* | Gratis hanya untuk non-komersial/citizen science; integrasi komersial dilarang | Rp 0 *(non-komersial)* | Streaming CAPS berbayar (institusi/komersial): *quotation* | **Sedang** — ekosistem seismograf terjangkau, layanan data komersial via kuotasi | [License](https://raspberryshake.org/license/) · [Pricing](https://raspberryshake.org/pricing) |
| **USGS Earthquake API** (AS) | FDSNWS Event / GeoJSON | $0 | Rp 0 | Katalog gempa publik global, tanpa ingest SeedLink privat | — | Tidak ada | **Rendah** — feed katalog publik gratis, bukan SaaS pemrosesan stasiun privat | [earthquake.usgs.gov](https://earthquake.usgs.gov/fdsnws/event/1/) |

### Kategori B — SaaS IoT, Sensor, Weather API & Komputasi AI Berbasis Penggunaan/Kredit

| Produk (Negara) | Paket Pembanding | Harga Asli | Harga IDR | Batas & Status Pajak | IDR / Perangkat / Bln | Overage / Kredit | Kemiripan & Alasan | Sumber |
| :--- | :--- | :--- | ---: | :--- | ---: | :--- | :--- | :--- |
| **ThingsBoard Cloud** (AS/UE) | Prototype / Pilot / Business | $49 / $149 / $749 /bln *(Free: $0, 5 dev)* | Rp 902.384 / Rp 2.743.984 / Rp 13.793.584 | 50 dev (10M dp) / 100 dev (100M dp) / 1.000 dev (1B dp); **net of tax (belum pajak lokal)** | **Rp 18.048** *(Proto)* / **Rp 27.440** *(Pilot)* / **Rp 13.794** *(Biz)* | Business: $0,30/extra dev/bln (**Rp 5.525**); add-on Trendz mulai $29/bln; AI Credits Pack (+1M) tersedia | **Sedang** — IoT cloud terkelola berbasis kuota perangkat + data point, tanpa AI seismik | [thingsboard.io/pricing](https://thingsboard.io/pricing/) |
| **Datacake** (Jerman) | Hobby / Light / Standard | €25 / €159 / €399 /bln *(Free: 5 dev)* | Rp 494.147 / Rp 3.142.777 / Rp 7.886.590 | 25 dev / 50 dev (incl. White Label €79) / 200 dev; retensi 1 thn; **belum termasuk VAT** | **Rp 19.766** *(Hobby)* / **Rp 62.856** *(Light)* / **Rp 39.433** *(Std)* | Di luar White Label, Light = €1,60/dev/bln (**Rp 31.625**); Plus 1.000 dev €659/bln (Rp 13.026/dev) | **Sedang** — SaaS monitoring sensor per tier perangkat, tanpa pemrosesan gelombang AI | [datacake.co/pricing](https://datacake.co/pricing) |
| **Ubidots** (AS/Kolombia) | Professional | $99 /bln *(STEM gratis non-komersial)* | Rp 1.823.184 | 50 perangkat, 10M dots/bln, retensi 6 bln, 5 org, 5 user; pajak tidak disebutkan | **Rp 36.464** | +$2/extra dev/bln (**Rp 36.832**); $5/1M dots in (**Rp 92.080**); $10/1M event ekstra | **Sedang** — model hibrida langganan + overage perangkat & konsumsi sangat mirip Seisra | [ubidots.com/pricing](https://ubidots.com/pricing/) |
| **Blynk** (AS) | Starter / Prototype / Production | $29 / $99 / $199–$1.099 /bln *(Free: 5 dev)* | Rp 534.064 / Rp 1.823.184 / Rp 3.664.784+ | 10 dev (10M msg) / 50 dev (unlimited msg) / 100–1.000 dev; pajak tidak disebutkan | **Rp 53.406** *(Starter)* / **Rp 36.464** *(Proto)* / **Rp 36.648** *(Prod 100)* | Naik tier per rentang jumlah perangkat | **Sedang** — SaaS IoT komersial berbasis perangkat & pesan | [blynk.io/pricing](https://www.blynk.io/pricing) |
| **ThingSpeak (MathWorks)** (AS) | Standard / Academic *(Home: $95, Student: $79)* | $794 / $330 /thn per unit *(Free: 4 ch)* | Rp 14.622.304 / Rp 6.077.280 /thn | 250 channel, 33M pesan/thn (~90 rb/hari), MATLAB timeout 60 dtk; sebelum pajak lokal | **Rp 4.874** *(Std 250 ch)* / **Rp 2.026** *(Acad 250 ch)* — *jika dipakai 15 stasiun: Rp 81.235/st/bln* | Standard qty 2+: $526/unit/thn; qty 6+: $456; qty 50+: $396 | **Sedang** — cloud analitik sensor ilmiah dengan pembedaan tarif Komersial vs Akademik (-58%) | [Standard](https://thingspeak.mathworks.com/prices/thingspeak_standard) · [Academic](https://thingspeak.mathworks.com/prices/thingspeak_academic) |
| **Arduino Cloud** (Italia/AS) | Team *(Maker: $72/thn, 25 Things)* | $1.000 /thn *(Free: 2 Things)* | Rp 18.416.000 /thn *(Rp 1.534.667/bln)* | 100 Things, 50 user, retensi 1 thn, white-label; **belum termasuk pajak** | **Rp 15.347** *(Maker: Rp 4.420)* | Promo Prototyping 6 bln $240 (Rp 736.640/bln) | **Rendah** — IoT cloud umum maker/SMB, bukan analitik seismik | [cloud.arduino.cc/plans](https://cloud.arduino.cc/plans) |
| **Roboflow** (AS) | Core (AI Credit Packs) | $39–$1.399 /bln *(Free: $0, 10 kredit)* | Rp 718.224 – Rp 25.763.984 | 20 s/d 500 total kredit/bln; 1 kredit = 1–4 jam cloud compute atau ~8.000 inferensi serverless | — | **$3,90/kredit** (Rp 71.822) turun ke **$2,86/kredit** (Rp 52.670); Prepaid & Flex on-demand tersedia | **Sedang** — tolok ukur langsung mekanisme langganan + kredit AI + top-up prabayar/flex | [Pricing](https://roboflow.com/pricing) · [Credits](https://roboflow.com/credits) |
| **Modal** (AS) | Serverless AI Compute | $0 (Starter) / $250/bln (Team) + compute | Rp 0 / Rp 4.604.000 + compute | Starter dapat $30 kredit/bln, Team $100 kredit/bln; bayar per detik komputasi aktif | — | GPU T4 **$0,54/jam** (Rp 9.945/jam); L4 $0,74/jam (Rp 13.657); CPU **$0,0472/core-jam** (Rp 868/core-jam) | **Rendah** — acuan lantai biaya infrastruktur komputasi AI mentah | [modal.com/pricing](https://modal.com/pricing) |
| **AWS IoT Core** (AS) | Pay-as-you-go | $0,08/1M mnt + $1,00/1M pesan | Rp 1.473/1M mnt + Rp 18.416/1M msg | Broker MQTT/HTTP murni (kelipatan 5 KB), tanpa dashboard/storage/AI; **belum pajak** | **Rp 64** *(hanya koneksi 24/7 30 hari, belum pesan/storage/AI)* | Rules Engine $0,15/1M rule + $0,15/1M aksi (Rp 5.525) | **Rendah** — broker konektivitas mentah (lantai biaya transport saja) | [aws.amazon.com/iot-core](https://aws.amazon.com/iot-core/pricing/) |
| **OpenWeather** (Inggris) | One Call v4.0 / Startup–Expert | $40 / $180 / $470 / $1.200 /bln | Rp 736.640 – Rp 22.099.200 | 10M s/d 3B call/bln; One Call gratis 1.000 call/hari | — | One Call overage: **$0,0015/call** (**Rp 27,62/call**) | **Rendah** — API data cuaca berbasis jumlah panggilan | [openweathermap.org/price](https://openweathermap.org/price) |
| **WeatherAPI** (Inggris) | Starter / Pro+ / Business | $7 / $25 / $65 /bln *(Free: 100K call)* | Rp 128.912 / Rp 460.400 / Rp 1.197.040 | 3M / 5M / 10M call/bln; tahunan hemat 10% | — | Upgrade paket | **Rendah** — API data cuaca komersial kelas terjangkau | [weatherapi.com/pricing](https://www.weatherapi.com/pricing) |

### Kategori C — Produk & Regulasi Resmi Indonesia

| Produk / Instansi | Paket / Jenis Tarif | Harga Asli (IDR) | Periode | Batas & Status Pajak | IDR / Perangkat / Bln | Overage / Add-on | Kemiripan & Alasan | Sumber |
| :--- | :--- | ---: | :--- | :--- | ---: | :--- | :--- | :--- |
| **INCLUDE** (PT Inteligensi Teknologi Indonesia) | **Pro** *(promo / normal)* | **Rp 99.000** *(normal Rp 330.000)* | bulanan *(thn Rp 950.400)* | 30 perangkat, 10 user, retensi 60 hari, 100 msg/dtk, AI deteksi anomali; Community Rp 0 (3 dev); PPN tidak disebutkan eksplisit | **Rp 3.300** *(normal Rp 11.000)* | Add-on Device **Rp 6.000/unit/bln**, User Rp 12.000, Retensi Rp 4.000 | **Tinggi** — platform AIoT lokal Indonesia, harga IDR bulanan, kuota perangkat + add-on + AI | [include.co.id/id/pricing](https://include.co.id/id/pricing) |
| **INCLUDE** (PT Inteligensi Teknologi Indonesia) | **Business** *(promo / normal)* | **Rp 799.000** *(normal Rp 1.990.000)* | bulanan *(thn Rp 7.670.400)* | 75 perangkat, 50 user, retensi 90 hari, 500 msg/dtk, AI anomaly + forecasting, white-label, SLA, termasuk InAsset (getaran ISO 10816) | **Rp 10.653** *(normal Rp 26.533)* | Add-on Device **Rp 7.000/unit/bln**, User Rp 10.000, Retensi Rp 3.000 | **Tinggi** — tolok ukur terkuat daya beli B2B/industri lokal Indonesia untuk monitoring + AI (non-SeedLink) | [include.co.id/id/pricing](https://include.co.id/id/pricing) |
| **Iotera** (PT Iotera Sinergi Digital) | **Gateway Basic** / **Gateway Pro** | **Rp 750.000** / **Rp 1.650.000** *(Sensor Std S: Rp 1.590.000)* | tahunan *(Rp 62.500 / Rp 137.500 /bln)* | 1–50 sensor (Basic) / 101–200 sensor (Pro), Basic Dashboard & Open API; pajak tidak disebutkan | **Rp 1.250** *(Basic 50)* / **Rp 688** *(Pro 200)* | Beli paket tier lebih tinggi | **Sedang** — platform IoT industrial Indonesia berharga publik IDR, tanpa pemrosesan AI seismik | [Gateway Basic](https://www.iotera.io/product-page/iotera-platform-iot-dashboard-api-annual-subcription-gateway-basic) · [Gateway Pro](https://www.iotera.io/product-page/iotera-platform-iot-dashboard-api-annual-subcription-gateway-pro) |
| **BMKG — PNBP (PP No. 47 Tahun 2018)** | Peta Kegempaan / Percepatan Tanah; Klaim Asuransi; Konsultasi & Alat | **Rp 250.000** *(peta/prov/thn)*; **Rp 185.000** *(info geofisika/lok/hari)*; **Rp 12.300.000** *(konsultasi/lok)* | satuan layanan PNBP | Kalibrasi Digital Broadband Seismograph/Accelerograph 3-komp **Rp 1.750.000/unit**; Sewa Portable Digital Short Period Seismograph **Rp 640.000/hari/unit** (Broadband Accelerograph **Rp 735.000/hari/unit**); Computing Server **Rp 300.000/core/bln**. **Rp 0** untuk pendidikan/riset nonkomersial & penanggulangan bencana (Pasal 5). PNBP non-PPN. | — | Layanan khusus di luar Lampiran (termasuk kerja sama data kontinu): berdasarkan kontrak kerja sama (Pasal 2) | **Sedang** — acuan resmi anggaran & kesediaan bayar lembaga/industri geofisika Indonesia | [JDIH BPK PP 47/2018](https://peraturan.bpk.go.id/Details/94829/pp-no-47-tahun-2018) · [PDF Resmi](https://peraturan.bpk.go.id/Download/85317/PP%20Nomor%2047%20Tahun%202018.pdf) |
| **RuangAPI** (Indonesia) | Pro / Ultra / Max (30 hari prabayar) | **Rp 49.000** / **Rp 149.000** / **Rp 249.000** *(normal Rp 99rb / Rp 249rb / Rp 499rb)* | bulanan (30 hari) | 25 rb / 200 rb / 1 jt req/bln; Free Rp 0 (150 req); mencakup API gempa BMKG real-time; faktur pajak resmi tersedia | — | Top-up saldo kredit PAYG: **Rp 10 – Rp 25 / request** (otomatis jalan saat kuota paket habis) | **Rendah** — pembanding mekanisme billing SaaS lokal (prabayar 30 hari + top-up kredit + QRIS/VA) | [ruangapi.id/pricing](https://ruangapi.id/pricing) |
| **Fonnte** (Indonesia) | Lite / Regular / Regular Pro | **Rp 25.000** / **Rp 66.000** / **Rp 110.000** *(Free Rp 0)* | per perangkat/bulan | 1.000 / 10.000 / 25.000 pesan/bln per device | **Rp 25.000 – Rp 110.000** *(Regular: Rp 66.000)* | Upgrade tier kuota per device hingga Rp 355.000/bln | **Rendah** — acuan daya beli SaaS lokal berbasis device + kuota bulanan | [fonnte.com](https://fonnte.com/) |

---

## 4. Produk Tanpa Harga Publik (*By Quotation*) & Tidak Terverifikasi

Sebagian besar vendor instrumentasi & software seismik profesional global serta dua platform IoT lokal tidak memublikasikan daftar harga secara terbuka:

- **Kategori A (Seismik/Struktural/Geoteknik — `tidak dipublikasikan`, harus lewat kuotasi/sales):**
  - **Worldsensing CMT Cloud** ([worldsensing.com/product/cmt-cloud](https://www.worldsensing.com/product/cmt-cloud/)) — harga tergantung jumlah perangkat & skala jaringan.
  - **Campbell Scientific — CampbellON (eks-CampbellCloud)** ([campbellsci.com/campbellon](https://www.campbellsci.com/campbellon)) — uji coba gratis 90 hari, harga via sales.
  - **QuakeLogic** ([quakelogic.net](https://quakelogic.net/)) — seluruh langganan/perangkat melalui *Request a Demo* & kuotasi.
  - **Nanometrics** ([nanometrics.ca/industries](https://nanometrics.ca/industries)) — solusi *turnkey* via Contact Sales.
  - **Güralp Systems — Discovery** ([guralp.com/products/data-management](https://www.guralp.com/products/data-management)) — melalui inquiry ke `sales@guralp.com`.
  - **Kinemetrics — Aspen / Antelope** ([kinemetrics.com/post_products/aspen](https://kinemetrics.com/post_products/aspen/)) — kontrak institusional/enterprise.
  - **GeoSIG — GeoDAS / GeoSMART** ([geosig.com/Software](https://www.geosig.com/Software)) — melalui *Contact Us*.
  - **gempa GmbH (modul komersial standalone `dlpick`, `scanloc`, `QuakeLink`)** — hanya harga kursus pelatihan + bundel lisensi yang dipublikasikan.
  - **Raspberry Shake (streaming CAPS komersial/institusi)** ([raspberryshake.org/license](https://raspberryshake.org/license/)) — *"Email sales@raspberryshake.org for a quote"*.
- **Kategori B (`tidak dipublikasikan`):** **Losant** ([losant.com/pricing](https://www.losant.com/pricing)), **Tomorrow.io** paket berbayar ([tomorrow.io/weather-api](https://www.tomorrow.io/weather-api/)), **Meteomatics** API komersial ([meteomatics.com/en/api/overview](https://www.meteomatics.com/en/api/overview/)).
- **Kategori C Indonesia (`tidak dipublikasikan`):**
  - **Antares (PT Telkom Indonesia Tbk)** ([antares.id/product/platform](https://antares.id/product/platform), [docs.antares.id](https://docs.antares.id/subscription-and-payment/platform/tata-cara-pembelian-layanan-platform.md)) — halaman publik mengarahkan ke *Contact Sales*; tarif paket Platform & Connectivity hanya muncul di dalam *Antares Console* setelah login dan verifikasi nomor telepon.
  - **AIOTKU (PT Sarana Energi Investama)** ([aiotku.id/pricing](https://aiotku.id/pricing)) — hanya menyebut indikasi *"mulai dari ratusan ribu rupiah per bulan untuk setup kecil"*, harga pasti via konsultasi/kuotasi.
- **Tidak terverifikasi (akses halaman ditolak server):**
  - **Bentley iTwin IoT (eks-sensemetrics)** ([bentley.com/software/itwin-iot](https://www.bentley.com/software/itwin-iot/)) — HTTP 403 Forbidden.
  - **InfluxDB Cloud** (`influxdata.com/influxdb-pricing/`) — HTTP 403 Forbidden.
  - **PTSP BMKG Katalog Web** (`ptsp.bmkg.go.id/katalog_pelayanan`) & `bmkg.go.id/layanan/pelayanan-data-informasi` — HTTP 403 Forbidden (teratasi sepenuhnya dengan verifikasi langsung ke PDF resmi PP No. 47 Tahun 2018 di JDIH BPK).

---

## 5. Posisi Harga Seisra Saat Ini vs Rentang & Median Pasar

### A. Perbandingan Harga per Perangkat / Stasiun per Bulan

Untuk menghindari bias multi-paket dari satu vendor yang sama, kohor pembanding utama mengambil **8 vendor SaaS monitoring perangkat berbayar yang terverifikasi dan sebanding (kemiripan tinggi & sedang)**, masing-masing 1 paket komersial representatif (skala 15–75 perangkat, atau unit komersial dasar):

1. **Iotera (ID)** — Gateway Basic (50 sensor, Rp 750.000/thn): **Rp 1.250** / perangkat / bln *(pada 15 stasiun: Rp 4.167)*
2. **ThingSpeak (AS)** — Standard (250 ch, $794/thn): **Rp 4.874** / channel / bln *(pada 15 stasiun: Rp 81.235)*
3. **INCLUDE (ID)** — Business promo (75 dev, Rp 799.000/bln; normal Rp 26.533): **Rp 10.653** / perangkat / bln *(Pro promo 15 stasiun: Rp 6.600)*
4. **ThingsBoard Cloud (AS/UE)** — Prototype (50 dev, $49/bln): **Rp 18.048** / perangkat / bln *(pada 15 stasiun: Rp 60.159)*
5. **Ubidots (AS/Kolombia)** — Professional (50 dev, $99/bln): **Rp 36.464** / perangkat / bln *(pada 15 stasiun: Rp 121.546)*
6. **Blynk (AS)** — Prototype (50 dev, $99/bln): **Rp 36.464** / perangkat / bln *(pada 15 stasiun: Rp 121.546)*
7. **Datacake (Jerman)** — Light (50 dev, €159/bln): **Rp 62.856** / perangkat / bln *(Hobby €25/bln pada 15 stasiun: Rp 32.943)*
8. **Grillo Cloud (Inggris/AS)** — Network continuous (10–49 dev, $45/dev/bln): **Rp 828.720** / perangkat / bln *(Grillo Seismic 15 stasiun = Rp 1.688.133/st/bln; 40 stasiun = Rp 920.800/st/bln)*

| Metrik Perbandingan | Rentang (Min – Maks) | Median Kohor 8 Vendor | Posisi Seisra Saat Ini (Basic & Pro) |
| :--- | :--- | ---: | :--- |
| **Harga per perangkat/bln (pada kapasitas penuh paket)** | Rp 1.250 – Rp 828.720 *(hingga Rp 1.688.133 utk Grillo Seismic 15 st)* | **Rp 27.256** | **Rp 50.000 / stasiun / bln** *(1,83× median kapasitas penuh IoT umum, namun 94%–97% lebih murah daripada Grillo Cloud seismik!)* |
| **Biaya efektif aktual per stasiun/bln untuk organisasi 15 stasiun** *(paket termurah yang menampung 15 stasiun)* | Rp 4.167 – Rp 1.688.133 *(Grillo Seismic)* | **Rp 70.697** *(titik tengah ThingsBoard Rp 60.159 & ThingSpeak Rp 81.235)* | **Rp 50.000 / stasiun / bln** *(Rp 750.000/bln — **29% lebih murah dari median 15 stasiun**, lebih murah daripada semua SaaS global kecuali Datacake Hobby)* |
| **Khusus pembanding seismik cloud langsung (Grillo Cloud)** | Rp 534.064 (Structural) – Rp 1.688.133 (Seismic 15 st) | **Rp 828.720** *(Network)* | **Rp 50.000 / stasiun / bln** *(~16×–34× lebih murah dibanding Grillo Cloud)* |
| **Khusus platform IoT lokal Indonesia (INCLUDE & Iotera)** | Rp 1.250 – Rp 26.533 *(INCLUDE Business normal)* | **Rp 6.977** *(promo)* / **Rp 11.000** *(Pro normal)* | **Rp 50.000 / stasiun / bln** *(2×–4,5× di atas harga normal INCLUDE, mencerminkan beban pemrosesan AI seismik 24/7 yang tidak ada di IoT umum)* |

*Catatan sensitivitas:* Jika **Arduino Cloud Team** (Rp 15.347/Thing/bln) turut dimasukkan (9 vendor), median kapasitas penuh menjadi **Rp 18.048/perangkat/bln**, sedangkan median biaya efektif untuk organisasi 15 stasiun menjadi **Rp 81.235/stasiun/bln**.

### B. Perbandingan Harga Kredit / Pemrosesan AI & Overage

- **Seisra:**
  - Bundel **Pro**: `Rp 4,00/kredit` → 1 stasiun-jam 4 fase Standard (8 kredit) = **Rp 32/stasiun-jam** (**Rp 23.040/stasiun-bulan**).
  - Bundel **Basic**: `Rp 6,25/kredit` → **Rp 50/stasiun-jam** (**Rp 36.000/stasiun-bulan**).
  - **Top-up**: `Rp 10,00/kredit` → **Rp 80/stasiun-jam** (**Rp 57.600/stasiun-bulan**).
- **Perbandingan terhadap alternatif AI & overage:**
  - **Roboflow Core** (SaaS AI berbasis kredit): Rp 52.670 – Rp 71.822 per kredit (1 kredit = 1–4 jam komputasi cloud → kisaran **Rp 13.167 – Rp 71.822/jam komputasi**).
  - **Modal** (lantai infrastruktur serverless): 1 *physical core* CPU = **Rp 868/core-jam** (Rp 625.249/core-bulan 24/7); 1 GPU T4 = **Rp 9.945/jam**. Artinya, biaya Seisra Rp 32–Rp 80/stasiun-jam hanya ekonomis jika banyak stasiun berbagi satu worker CPU/GPU secara efisien (*multi-tenant batching*).
  - **Overage perangkat IoT:** INCLUDE Rp 6.000–Rp 7.000/dev/bln, ThingsBoard Business Rp 5.525/dev/bln, Ubidots Rp 36.832/dev/bln (+ Rp 92.080/1 juta dots masuk). Di Seisra, biaya kredit top-up untuk 1 stasiun Standard 24/7 (Rp 57.600/bln) berada di atas overage IoT umum tanpa AI, tetapi jauh di bawah tarif per stasiun Grillo Cloud (Rp 331.488–Rp 1.086.544/stasiun/bln).

---

## 6. Catatan Kritis & Caveats untuk Pengambil Keputusan Harga

1. **Dua pasar dengan jangkar harga sangat berbeda:** Di pasar **seismik global** (Grillo Cloud, gempa GmbH), Seisra saat ini **sangat murah** (16×–34× di bawah Grillo Cloud). Namun di pasar **domestik Indonesia**, jangkar anggaran universitas/peneliti sangat dipengaruhi oleh **SeisComP open-source (Rp 0)**, **tarif PNBP BMKG Pasal 5 (Rp 0 untuk riset/pendidikan/bencana)**, serta platform IoT lokal seperti **INCLUDE** (Rp 99 rb–Rp 799 rb/bln promo; Rp 330 rb–Rp 1,99 jt normal).
2. **Pembedaan segmen Akademik vs Komersial lazim di industri ilmiah:** MathWorks **ThingSpeak** memberi diskon ~58% untuk lisensi Academic ($330/thn vs $794/thn Standard), dan BMKG memberi tarif Rp 0 untuk pendidikan/riset nonkomersial. Struktur Seisra saat ini belum memisahkan tier universitas/akademik dari korporasi/industri.
3. **Kelebihan kuota kredit pada paket Basic & Pro:** Pada preset Standard 24/7 (5.760 kredit/stasiun/bln), batas stasiun habis lebih dulu daripada kredit (Basic: 15 stasiun hanya memakai 86.400 dari 120.000 kredit = 72%; Pro: 40 stasiun hanya memakai 230.400 dari 500.000 kredit = 46%). Sebaliknya, pada tier *High*/*Extra High* atau kebutuhan *reprocessing*, kredit baru menjadi pembatas nyata.
4. **Keterbukaan pajak (PPN):** Sebagian besar vendor global mencantumkan harga **belum termasuk pajak/VAT** (Grillo, Datacake, ThingsBoard, Arduino Cloud), sedangkan di Indonesia pelanggan institusi/B2B membutuhkan kejelasan apakah harga sudah/belum termasuk **PPN 11%/12%** dan faktur pajak resmi.
5. **Kurs & biaya infrastruktur:** Nilai tukar USD/IDR per 15 Des 2026 cukup tinggi (**Rp 18.416/USD**), yang membuat seluruh SaaS global terasa makin mahal bagi pembeli Indonesia—sekaligus membuka ruang kompetitif besar bagi SaaS lokal berharga IDR asalkan biaya komputasi server/GPU tetap terkendali.
6. **Tidak semua kompetitor langsung memublikasikan harga:** Mayoritas vendor seismik papan atas (Nanometrics, Güralp, Kinemetrics, GeoSIG, QuakeLogic, Worldsensing, CampbellON, Antares Telkom) bersifat *quote-only*, sehingga posisi harga Seisra di segmen *enterprise/Institusi* tetap memerlukan validasi langsung melalui proses penawaran (*discovery*) dengan calon klien.
