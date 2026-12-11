# Hasil uji rilis 20261211-172044

```
commit: fb463619439c9eb6b150d31e6d6d2bd47d680d4f (2026-12-12 00:20:33 +0700)
branch: main
local changes: 52 file(s)
time (UTC): 2026-12-11T17:20:44Z
```

## Langkah

| Langkah | Kode keluar | Durasi (detik) | Hasil |
|---|---|---|---|
| info | 0 | 0 | LULUS |
| perf | 0 | 453 | LULUS |
| sso | 137 | 51 | GAGAL |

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
