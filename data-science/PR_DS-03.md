# Draf Deskripsi Pull Request — [DS-03]

> **Judul PR:** `[DS-03] Generator dan dataset seed 22 Nov 2026 (penyempurnaan review Ketua)`  
> **Base branch:** `main` ← **Compare branch:** `ds/DS-03-data-wrangling`  
> **Pembuat PR:** Anggun Ramadayanti (`@anggun`)  
> **Reviewer wajib:** Abdur (`@abdur` — DS), Fawwaz/Raditya (`@fawwaz` / `@raditya` — FS), Ketua (`@rachmankirin`)

---

## Tugas
Kode tugas PRD: `DS-03` (Data wrangling & dataset seed 22 Nov)  
Issue usulan: — (fitur dalam cakupan PRD)

## Apa yang berubah
Menyempurnakan dataset seed dan script generator sesuai lembar Review Ketua (27 Nov 2026):
1. **Sisa etalase saat tutup toko (Butir 3.1):** Seluruh sisa ayam di etalase (total 19 potong: Dada Atas 5, Paha Bawah 4, Sayap 5, Dada Bawah 5) dialihkan ke `sisa_ke_perkedel` pada 20:30 WIB (saldo etalase malam bersih 0).
2. **Alur perkedel lengkap (Butir 3.2):** Menambahkan `alokasi_perkedel` pagi (15), `produksi_perkedel` pagi (25) & malam (30), dan transaksi penjualan 15 perkedel (`v_perkedel_ratio` dapat dihitung untuk pertanyaan Q3).
3. **Stok awal produk lain (Butir 3.3):** Memberikan mutasi `masuk` supplier pagi hari untuk seluruh produk `track_stock = true` (Nasi, nugget, sosis, fries, es krim, botol minuman) agar saldo awal tidak 0 dan demo FS/AI aman.
4. **Sampel transaksi paket (Butir 3.6):** Menambahkan 20 transaksi paket (Paket Besar & Paket Hemat) untuk menguji `parent_item_kode` dan pemecahan resep anak komponen kasir FS-07.
5. **Kloter goreng pertama:** Disesuaikan mulai 07:30 WIB sesuai PRD dan Catatan DS.
6. **Dokumentasi simulasi dummy:** Menjelaskan di README dan `docs/data-dictionary.md` §5 bahwa yang disamakan dengan rekap Mas Fawad adalah angka total penjualan (796 ayam + 51 minuman).

## Cara menguji
Jalankan script generator & validator dari root repositori:
```bash
python data-science/scripts/generate_seed_20261122.py
```

**Hasil Pengujian (100% Lolos / Pass):**
- Total daun ayam terjual tepat 796 potong (Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218).
- Total minuman terjual tepat 51 buah.
- 20 transaksi paket teruji (`parent_item_kode` valid).
- Seluruh saldo fisik non-negatif sepanjang hari (07:15–20:35 WIB).
- Seluruh sisa etalase saat tutup toko bersih 0.
- `v_stock_reconciliation = 0` (selisih nol untuk seluruh produk & lokasi).

## Dokumentasi yang diperbarui
- `docs/data-dictionary.md`
- `docs/CHANGELOG.md`
- `data-science/README.md`
- `README.md`

## Checklist
- [x] Memenuhi kolom "Selesai jika" di PRD
- [x] Menyempurnakan butir 1, 2, 3, dan 6 dari lembar review Ketua (27 Nov)
- [x] Dokumentasi diperbarui sesuai review
- [x] Satu baris ditambahkan di docs/CHANGELOG.md
- [x] Tidak ada .env, key, token, atau data mentah yang ikut ter-commit
- [x] Reviewer path terkait sudah ditandai (DS & FS)

## Membuka tugas berikutnya
- `H-05` / `FS-06` (Full-Stack seed database Supabase)
- `DS-05` (Dataset intent chatbot untuk Meiza AI-04)
- `DS-07` (EDA jam sibuk & rasio perkedel)
