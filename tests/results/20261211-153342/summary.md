# Hasil uji rilis 20261211-153342

```
commit: 511a15d03f5f8eb17639e232e5adf69aa5ff1181 (2026-12-11 15:33:24 +0000)
branch: main
local changes: 52 file(s)
time (UTC): 2026-12-11T15:33:42Z
```

## Langkah

| Langkah | Kode keluar | Durasi (detik) | Hasil |
|---|---|---|---|
| info | 0 | 1 | LULUS |
| e2e | 1 | 1391 | GAGAL |
| perf | 0 | 462 | LULUS |

## Pemeriksaan

73 lulus, 5 gagal.

### Gagal

- [e2e] presisi: events report erh_km
- [e2e] presisi produced at least one event  (no event: check the AI logs)
- [e2e] FT-LIVE-01 at least one live station is online (waveform within its expiry)  (10 checked, none online)
- [perf] PT-01/PT-02 (k6 run or threshold)
- [perf] PT-03 (k6 run or threshold)

| Langkah | Hasil | Pemeriksaan |
|---|---|---|
| e2e | PASS | API answers and admin can log in |
| e2e | PASS | upload accepted |
| e2e | PASS | upload stations are known (stations.csv) |
| e2e | PASS | estimate answers |
| e2e | PASS | medium costs twice low (weights 1 vs 2) |
| e2e | PASS | run hemat accepted |
| e2e | PASS | run standard accepted |
| e2e | PASS | run presisi accepted |
| e2e | PASS | run ekstra accepted |
| e2e | PASS | run custom accepted |
| e2e | PASS | run hemat finished |
| e2e | PASS | run standard finished |
| e2e | PASS | run presisi finished |
| e2e | PASS | run ekstra finished |
| e2e | PASS | run custom finished |
| e2e | PASS | hemat: execution_meta tiers match the chosen pipeline |
| e2e | PASS | standard: execution_meta tiers match the chosen pipeline |
| e2e | PASS | presisi: execution_meta tiers match the chosen pipeline |
| e2e | PASS | ekstra: execution_meta tiers match the chosen pipeline |
| e2e | PASS | custom: execution_meta tiers match the chosen pipeline |
| e2e | PASS | hemat: no S arrivals (Phase Arrival low = P only) |
| e2e | PASS | custom: no arrivals and no events (stages off) |
| e2e | PASS | hemat: events have fixed depth |
| e2e | FAIL | presisi: events report erh_km |
| e2e | PASS | standard: no uncertainty fields on events |
| e2e | PASS | medium picks report SNR, low picks do not |
| e2e | PASS | pick counts differ between low and medium |
| e2e | PASS | standard produced at least one event |
| e2e | FAIL | presisi produced at least one event  (no event: check the AI logs) |
| e2e | PASS | ekstra produced at least one event |
| e2e | PASS | hemat: p_pick has output or a reason |
| e2e | PASS | hemat: phase_arrival has output or a reason |
| e2e | PASS | hemat: association has output or a reason |
| e2e | PASS | hemat: locmag has output or a reason |
| e2e | PASS | hemat: nothing simulated or scenario |
| e2e | PASS | hemat: worker results carry latency_ms |
| e2e | PASS | standard: p_pick has output or a reason |
| e2e | PASS | standard: phase_arrival has output or a reason |
| e2e | PASS | standard: association has output or a reason |
| e2e | PASS | standard: locmag has output or a reason |
| e2e | PASS | standard: nothing simulated or scenario |
| e2e | PASS | standard: worker results carry latency_ms |
| e2e | PASS | presisi: p_pick has output or a reason |
| e2e | PASS | presisi: phase_arrival has output or a reason |
| e2e | PASS | presisi: association has output or a reason |
| e2e | PASS | presisi: locmag has output or a reason |
| e2e | PASS | presisi: nothing simulated or scenario |
| e2e | PASS | presisi: worker results carry latency_ms |
| e2e | PASS | ekstra: p_pick has output or a reason |
| e2e | PASS | ekstra: phase_arrival has output or a reason |
| e2e | PASS | ekstra: association has output or a reason |
| e2e | PASS | ekstra: locmag has output or a reason |
| e2e | PASS | ekstra: nothing simulated or scenario |
| e2e | PASS | ekstra: worker results carry latency_ms |
| e2e | PASS | custom: p_pick has output or a reason |
| e2e | PASS | custom: association has output or a reason |
| e2e | PASS | custom: nothing simulated or scenario |
| e2e | PASS | custom: worker results carry latency_ms |
| e2e | PASS | presisi: picks report confidence and pick_quality |
| e2e | PASS | ekstra: picks report uncertainty_sec (or why not) |
| e2e | PASS | ekstra: events report an error ellipse (or why not) |
| e2e | PASS | ekstra: clusters report association_score |
| e2e | PASS | run waveform answers with Z traces |
| e2e | PASS | enable station COEN for the organization |
| e2e | PASS | enable station DPH for the organization |
| e2e | PASS | exhausted organization runs on a fallback lane |
| e2e | PASS | /user/me reports credits exhausted |
| e2e | PASS | top-up restores the chosen pipeline |
| e2e | PASS | other organization cannot open a run |
| e2e | PASS | viewer cannot change the pipeline |
| e2e | PASS | API without token answers 401 |
| e2e | PASS | FT-WB-02 five GEOFON stations added for the organization |
| e2e | PASS | FT-WB-02 FDSN run accepted (GEOFON, Palu 2018, -60 s .. +300 s) |
| e2e | PASS | FT-WB-02 FDSN run finished |
| e2e | PASS | FT-WB-02 FDSN run produced picks from the downloaded waveforms |
| e2e | FAIL | FT-LIVE-01 at least one live station is online (waveform within its expiry)  (10 checked, none online) |
| perf | FAIL | PT-01/PT-02 (k6 run or threshold) |
| perf | FAIL | PT-03 (k6 run or threshold) |

## Performa

Lihat `perf/summary.md`.

Rahasia disensor di 2 file.
