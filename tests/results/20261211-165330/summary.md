# Hasil uji rilis 20261211-165330

```
commit: ca6ad16423dfa7429208d4cff09fddc6416010b2 (2026-12-11 23:51:52 +0700)
branch: main
local changes: 52 file(s)
time (UTC): 2026-12-11T16:53:30Z
```

## Langkah

| Langkah | Kode keluar | Durasi (detik) | Hasil |
|---|---|---|---|
| info | 0 | 0 | LULUS |
| perf | 0 | 452 | LULUS |
| sso | 1 | 8 | GAGAL |

## Pemeriksaan

0 lulus, 2 gagal.

### Gagal

- [perf] PT-01/PT-02 (k6 run or threshold)
- [perf] PT-03 (k6 run or threshold)

| Langkah | Hasil | Pemeriksaan |
|---|---|---|
| perf | FAIL | PT-01/PT-02 (k6 run or threshold) |
| perf | FAIL | PT-03 (k6 run or threshold) |

## Performa

Lihat `perf/summary.md`.

Rahasia disensor di 3 file.
