# Dokumen rilis (isi langsung di template .docx)

Template resmi ada di `docs/laporan/Template Terbaru/` dan tidak pernah diubah. Setiap skrip membuka
template itu, mengisi slot yang sudah ada (teks placeholder, sel tabel, baris tambahan hasil salinan
baris template, gambar pengganti), lalu menyimpan hasilnya ke `docs/rilis/out/`.

```sh
pip install python-docx
python scripts/rilis/fill_fsd.py        # FSD
python scripts/rilis/fill_brd.py        # BRD
python scripts/rilis/fill_um.py         # User Manual
python scripts/rilis/fill_security.py   # Security Requirement Checklist
python scripts/rilis/check_layout.py FSD docs/rilis/out/FSD-Seisra-v1.0.docx   # cek struktur vs template
```

- `docs/rilis/meta.json`: nama sistem, versi, tanggal, penyetuju, histori, nama file.
- `docs/rilis/img/`: gambar yang dimasukkan (screenshot dan diagram).
- `check_layout.py` gagal bila heading, urutan, tabel, kolom, header tabel, atau ukuran halaman
  berbeda dari template, atau bila masih ada placeholder (Lorem, [TOPIK], "…", teks proyek lain).
- Setelah membuka di Word: Daftar Isi ter-update otomatis (updateFields); bila tidak, klik kanan
  Daftar Isi → Update Field → Update entire table.
