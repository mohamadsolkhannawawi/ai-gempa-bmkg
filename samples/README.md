# Data contoh Seisra

Paket data resmi untuk uji fungsional, dokumen pengujian, dan user manual (PRD D12). Semua
file berasal dari server FDSN publik dan bisa dibuat ulang:

```sh
python scripts/make_samples.py     # butuh obspy dan internet; menulis ulang folder ini
```

`manifest.json` mencatat sumber, gempa, jendela waktu, stasiun, ukuran, dan sha256 tiap file.
Waveform sudah di-resample ke 20 Hz (laju yang dipakai pipeline). Uji otomatis:
`services/api/tests/test_samples.py`.

## File

| File | Isi | Dipakai untuk | Hasil yang diharapkan |
|---|---|---|---|
| `palu-2018-mseed.zip` | Mw 7,5 Palu 28-09-2018 (USGS `us1000h3p4`), 5 stasiun GE (BKB, LUWI, SANI, TNTI, TOLI2), 3 komponen, −60 s s.d. +300 s, + `stations.csv` | Workbench → Unggah; bandingkan Hemat vs Presisi | Pick, arrival P/S, cluster, event; tier lebih tinggi memberi field lebih lengkap |
| `palu-2018-sac.zip` | Data yang sama dalam SAC (koordinat stasiun dan gempa di header) | Format SAC | Sama dengan versi miniSEED |
| `regional-live-stations.zip` | M 6,4 Laut Maluku/Halmahera 09-04-2024 (USGS `us7000maxr`) dari stasiun live Seisra (AU.KDU, MY.IPM, MY.KOM, PS.JAY, PS.KOR), −60 s s.d. +540 s | Uji dengan stasiun produksi | Event regional |
| `single-station.mseed` | GE.BKB saja, 3 komponen | Tier low; batas multi-stasiun | Association/LocMag: alasan `min_stations` |
| `vertical-only.mseed` | Kelima stasiun Palu, kanal Z saja | Field yang tidak bisa dihitung | Phase Arrival tanpa S; field S tercatat "tak dihitung" |
| `noise-only.mseed` | GE.BKB, 5 menit seminggu sebelum gempa | Empty state | Run selesai dengan alasan fase kosong (`no_pick` dst.) |
| `picks.csv`, `clusters.csv` | Waktu P/S teoretis iasp91 untuk stasiun Palu | Alur E: zip berisi waveform Palu + CSV ini | Workbench memakai pick/cluster dari CSV |
| `stations-import.csv` | 3 stasiun GE dengan kanal, SeedLink dan FDSN GEOFON | Konfigurasi → Stasiun → Impor (CSV) | Pratinjau valid |
| `stations.xml` | StationXML GE.BKB dan GE.LUWI (level channel) | Impor StationXML | Pratinjau valid |
| `invalid.zip` | File `.mseed` berisi teks | Validasi unggahan | Ditolak: tidak dapat dibaca |
| `traversal.zip` | Entri `../../evil.mseed` | Keamanan unggahan | Ditolak: nama file tidak aman |

## Server FDSN untuk uji

| Server | URL dasar | Catatan |
|---|---|---|
| Arsip Seisra (lokal) | `http://fdsn-api:8002/fdsnws/` (internal) | Data dari stasiun live yang di-ingest |
| GEOFON (GFZ) | `https://geofon.gfz.de/fdsnws/` | Jaringan GE, termasuk stasiun GE di Indonesia (historis) |
| EarthScope | `https://service.earthscope.org/fdsnws/` | II, IU, PS, MY, MS, AU |
| AusPass | `http://auspass.edu.au/fdsnws/` | S1, AU |
| USGS (event) | `https://earthquake.usgs.gov/fdsnws/event/1/` | Katalog gempa untuk memilih jendela waktu |

Contoh Workbench sumber FDSN: stasiun `PS.JAY`, `MY.KOM`, server EarthScope, 2024-04-09
09:47–09:57 UTC (gempa `us7000maxr`).
