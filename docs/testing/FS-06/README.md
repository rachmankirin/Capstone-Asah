# Pengujian FS-06 — Menu dan Persediaan

## Lingkungan

Postman, backend lokal dan database pengujian terisolasi. Jangan menjalankan skenario mutasi pada database operasional.

## Hasil pengujian API

| Tahap | Assertions | Lulus | Gagal |
| --- | ---: | ---: | ---: |
| Sebelum perbaikan | 247 | 241 | 6 |
| Setelah perbaikan | 247 | 247 | 0 |

Hasil akhir yang dilaporkan: 0 skipped, 0 errors, durasi 37,978 detik, rata-rata respons 442 ms.

## Temuan dan perbaikan

- Produksi perkedel sebelumnya menerima produk kategori minuman; validasi kategori diperbaiki.
- Batch stok masuk dan penggorengan sebelumnya dapat menyimpan sebagian perubahan saat item berikutnya gagal; migration 0016 dan service stok memperbaiki atomicity.
- Pengujian ulang menghasilkan 247 assertions lulus, termasuk penolakan akses role yang tidak berwenang.

## Verifikasi frontend

CRUD menu/paket, persediaan, sorting dan pagination dilaporkan berjalan normal. Catat hasil pemeriksaan akhir lokal:

- `npx tsc --noEmit -p tsconfig.app.json`
- `npm run lint`
- `npm run build`
- Tampilan desktop/HP, hak akses dan konsistensi stok setelah mutasi.

## Bukti pengujian

- Bukti Postman: [postman-result.png](postman-result.png)
- Penyempurnaan persediaan: [inventory-enhancement.md](inventory-enhancement.md) dan [inventory-enhancement-result.png](inventory-enhancement-result.png)
- Tutup toko produk nonaktif: [tutup-toko-produk-nonaktif.md](tutup-toko-produk-nonaktif.md) dan [screenshot HP](tutup-toko-produk-nonaktif-hp-375.png)
- Gambar produk opsional (menu dan paket) serta ringkasan pesanan: [gambar-produk.md](gambar-produk.md) dan screenshot di `screenshots/`

Stock opname (FS-09) dan transaksi POS (FS-07) tidak dinyatakan selesai berdasarkan pengujian ini.
