# Hasil uji rilis 20261211-080518

```
commit: 0054846a67d65033de1b2e03b5bcb1a258a5b82e (2026-12-11 14:59:16 +0700)
branch: main
local changes: 52 file(s)
time (UTC): 2026-12-11T08:05:18Z
```

## Langkah

| Langkah | Kode keluar | Durasi (detik) | Hasil |
|---|---|---|---|
| info | 0 | 1 | LULUS |
| unit | 1 | 319 | GAGAL |
| http | 0 | 1 | LULUS |
| e2e | 1 | 967 | GAGAL |

## Unit test (JUnit)

| Suite | Total | Lulus | Gagal | Dilewati | Yang gagal |
|---|---|---|---|---|---|
| ai | 52 | 52 | 0 | 0 |  |
| public-api | 5 | 5 | 0 | 0 |  |
| runner | 8 | 8 | 0 | 0 |  |

## Pemeriksaan

76 lulus, 12 gagal.

### Gagal

- [e2e] presisi: events report erh_km
- [e2e] standard: no uncertainty fields on events
- [e2e] standard produced at least one event  (no event: check the AI logs)
- [e2e] presisi produced at least one event  (no event: check the AI logs)
- [e2e] ekstra produced at least one event  (no event: check the AI logs)
- [e2e] presisi: picks report confidence and pick_quality
- [e2e] ekstra: picks report uncertainty_sec (or why not)
- [e2e] ekstra: events report an error ellipse (or why not)
- [e2e] ekstra: clusters report association_score
- [e2e] FT-WB-02 five GEOFON stations added for the organization
- [e2e] FT-WB-02 FDSN run accepted (GEOFON, Palu 2018, -60 s .. +300 s)  ({'status': False, 'success': False, 'code': 'VALIDATION_ERROR', 'message': 'Pilih 1-50 stasiun'})
- [e2e] FT-WB-03 snapshot run finished (results or a reason per stage)  (no waveform data for the requested stations and time)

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
| e2e | FAIL | standard: no uncertainty fields on events |
| e2e | PASS | medium picks report SNR, low picks do not |
| e2e | PASS | pick counts differ between low and medium |
| e2e | FAIL | standard produced at least one event  (no event: check the AI logs) |
| e2e | FAIL | presisi produced at least one event  (no event: check the AI logs) |
| e2e | FAIL | ekstra produced at least one event  (no event: check the AI logs) |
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
| e2e | FAIL | FT-WB-02 five GEOFON stations added for the organization |
| e2e | FAIL | FT-WB-02 FDSN run accepted (GEOFON, Palu 2018, -60 s .. +300 s)  ({'status': False, 'success': False, 'code': 'VALIDATION_ERROR', 'message': 'Pilih 1-50 stasiun'}) |
| e2e | PASS | FT-LIVE-01 at least one live station is online (waveform within its expiry) |
| e2e | PASS | FT-WB-03 snapshot run accepted (last 5 minutes, live stations) |
| e2e | FAIL | FT-WB-03 snapshot run finished (results or a reason per stage)  (no waveform data for the requested stations and time) |
| http | PASS | FT-SEC-06 header X-Content-Type-Options: nosniff |
| http | PASS | FT-SEC-06 header X-Frame-Options: SAMEORIGIN |
| http | PASS | FT-SEC-06 header Content-Security-Policy: |
| http | PASS | FT-SEC-06 header Referrer-Policy: |
| http | PASS | FT-SEC-06 header Permissions-Policy: |
| http | PASS | FT-SEC-06 server version hidden |
| http | PASS | FT-SEC-07 record-api without token refused |
| http | PASS | FT-SEC-05 login rate limit answers 429 |
| http | PASS | FT-AUTH-01 wrong credentials answer 401 |
| http | PASS | FT-AUTH lockout: 5th failure answers 403 ACCOUNT_LOCKED |
| http | PASS | FT-WB-08 30 MB upload reaches the API (not 413 from nginx) |
| unit | PASS | web typecheck and build (no preview code in dist) |

Rahasia disensor di 0 file.
