# Hasil uji rilis 20261211-102120

```
commit: f3d36339da04efd3c7d7ca730ab40fcc9a417928 (2026-12-11 10:15:59 +0000)
branch: main
local changes: 52 file(s)
time (UTC): 2026-12-11T10:21:20Z
```

## Langkah

| Langkah | Kode keluar | Durasi (detik) | Hasil |
|---|---|---|---|
| info | 0 | 1 | LULUS |
| e2e | 1 | 15394 | GAGAL |
| perf | 0 | 450 | LULUS |

## Pemeriksaan

44 lulus, 33 gagal.

### Gagal

- [e2e] run hemat finished  (timeout)
- [e2e] run standard finished  (timeout)
- [e2e] run presisi finished  (timeout)
- [e2e] run ekstra finished  (timeout)
- [e2e] run custom finished  (timeout)
- [e2e] hemat: events have fixed depth
- [e2e] presisi: events report erh_km
- [e2e] standard: no uncertainty fields on events
- [e2e] medium picks report SNR, low picks do not
- [e2e] pick counts differ between low and medium  ({'hemat': 0, 'standard': 0, 'presisi': 0, 'ekstra': 0, 'custom': 0})
- [e2e] standard produced at least one event  (no event: check the AI logs)
- [e2e] presisi produced at least one event  (no event: check the AI logs)
- [e2e] ekstra produced at least one event  (no event: check the AI logs)
- [e2e] hemat: p_pick has output or a reason
- [e2e] hemat: phase_arrival has output or a reason
- [e2e] hemat: association has output or a reason
- [e2e] hemat: locmag has output or a reason
- [e2e] standard: p_pick has output or a reason
- [e2e] standard: phase_arrival has output or a reason
- [e2e] standard: association has output or a reason
- [e2e] standard: locmag has output or a reason
- [e2e] presisi: p_pick has output or a reason  ({'phase_arrival': 'no_arrival', 'association': 'no_cluster', 'locmag': 'no_cluster'})
- [e2e] ekstra: p_pick has output or a reason  ({'phase_arrival': 'no_arrival'})
- [e2e] ekstra: association has output or a reason  ({'phase_arrival': 'no_arrival'})
- [e2e] ekstra: locmag has output or a reason  ({'phase_arrival': 'no_arrival'})
- [e2e] custom: p_pick has output or a reason
- [e2e] custom: association has output or a reason
- [e2e] presisi: picks report confidence and pick_quality
- [e2e] ekstra: picks report uncertainty_sec (or why not)
- [e2e] ekstra: events report an error ellipse (or why not)
- [e2e] ekstra: clusters report association_score
- [e2e] FT-LIVE-01 at least one live station is online (waveform within its expiry)  (10 checked, none online)
- [perf] PT-01/PT-02 (k6 run or threshold)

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
| e2e | FAIL | run hemat finished  (timeout) |
| e2e | FAIL | run standard finished  (timeout) |
| e2e | FAIL | run presisi finished  (timeout) |
| e2e | FAIL | run ekstra finished  (timeout) |
| e2e | FAIL | run custom finished  (timeout) |
| e2e | PASS | hemat: execution_meta tiers match the chosen pipeline |
| e2e | PASS | standard: execution_meta tiers match the chosen pipeline |
| e2e | PASS | presisi: execution_meta tiers match the chosen pipeline |
| e2e | PASS | ekstra: execution_meta tiers match the chosen pipeline |
| e2e | PASS | custom: execution_meta tiers match the chosen pipeline |
| e2e | PASS | hemat: no S arrivals (Phase Arrival low = P only) |
| e2e | PASS | custom: no arrivals and no events (stages off) |
| e2e | FAIL | hemat: events have fixed depth |
| e2e | FAIL | presisi: events report erh_km |
| e2e | FAIL | standard: no uncertainty fields on events |
| e2e | FAIL | medium picks report SNR, low picks do not |
| e2e | FAIL | pick counts differ between low and medium  ({'hemat': 0, 'standard': 0, 'presisi': 0, 'ekstra': 0, 'custom': 0}) |
| e2e | FAIL | standard produced at least one event  (no event: check the AI logs) |
| e2e | FAIL | presisi produced at least one event  (no event: check the AI logs) |
| e2e | FAIL | ekstra produced at least one event  (no event: check the AI logs) |
| e2e | FAIL | hemat: p_pick has output or a reason |
| e2e | FAIL | hemat: phase_arrival has output or a reason |
| e2e | FAIL | hemat: association has output or a reason |
| e2e | FAIL | hemat: locmag has output or a reason |
| e2e | PASS | hemat: nothing simulated or scenario |
| e2e | PASS | hemat: worker results carry latency_ms |
| e2e | FAIL | standard: p_pick has output or a reason |
| e2e | FAIL | standard: phase_arrival has output or a reason |
| e2e | FAIL | standard: association has output or a reason |
| e2e | FAIL | standard: locmag has output or a reason |
| e2e | PASS | standard: nothing simulated or scenario |
| e2e | PASS | standard: worker results carry latency_ms |
| e2e | FAIL | presisi: p_pick has output or a reason  ({'phase_arrival': 'no_arrival', 'association': 'no_cluster', 'locmag': 'no_cluster'}) |
| e2e | PASS | presisi: phase_arrival has output or a reason |
| e2e | PASS | presisi: association has output or a reason |
| e2e | PASS | presisi: locmag has output or a reason |
| e2e | PASS | presisi: nothing simulated or scenario |
| e2e | PASS | presisi: worker results carry latency_ms |
| e2e | FAIL | ekstra: p_pick has output or a reason  ({'phase_arrival': 'no_arrival'}) |
| e2e | PASS | ekstra: phase_arrival has output or a reason |
| e2e | FAIL | ekstra: association has output or a reason  ({'phase_arrival': 'no_arrival'}) |
| e2e | FAIL | ekstra: locmag has output or a reason  ({'phase_arrival': 'no_arrival'}) |
| e2e | PASS | ekstra: nothing simulated or scenario |
| e2e | PASS | ekstra: worker results carry latency_ms |
| e2e | FAIL | custom: p_pick has output or a reason |
| e2e | FAIL | custom: association has output or a reason |
| e2e | PASS | custom: nothing simulated or scenario |
| e2e | PASS | custom: worker results carry latency_ms |
| e2e | FAIL | presisi: picks report confidence and pick_quality |
| e2e | FAIL | ekstra: picks report uncertainty_sec (or why not) |
| e2e | FAIL | ekstra: events report an error ellipse (or why not) |
| e2e | FAIL | ekstra: clusters report association_score |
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

## Performa

Lihat `perf/summary.md`.

Rahasia disensor di 2 file.
