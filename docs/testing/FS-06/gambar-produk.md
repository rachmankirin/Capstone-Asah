# Pengujian gambar produk opsional — 20 Desember 2026

Cakupan: FS-06 (menu) dan tampilan gambar di FS-07 (ringkasan pesanan). Gambar produk bersifat opsional; file disimpan di Supabase Storage `product-images`, bukan di PostgreSQL.

## Pemeriksaan otomatis

| Pemeriksaan | Hasil |
| --- | --- |
| Backend `npm run typecheck` | Lulus |
| Backend `npm test` | 173 tes lulus (27 file), termasuk 4 tes validasi/normalisasi gambar (batas upload 4 MB) |
| Frontend `npx tsc -b`, `npx eslint src`, `npm run build` | Lulus (hanya peringatan ukuran chunk yang sudah ada) |
| Migrasi `0025_product_images.sql` di Supabase demo | Diterapkan: kolom `image_path`, `image_thumb_path`, `image_updated_at`; bucket `product-images` publik, batas 5 MB, hanya `image/webp` |

Tes backend memeriksa: magic bytes JPEG/PNG/WebP dan penolakan teks/SVG, ukuran maksimal 4 MB (di bawah batas body Vercel 4,5 MB; bucket Supabase tetap 5 MB), konversi PNG 1600×1000 menjadi WebP ≤1200 px + thumbnail ≤320 px, hash SHA-256, path object aman (menolak path traversal), dan pembentukan URL publik. Ekspektasi tes produk lama diperbarui untuk field nullable `image_url`/`thumbnail_url`.

## Uji live backend + Supabase demo

Backend lokal dijalankan dengan konfigurasi `.env` demo, membuat produk uji sementara (`track_stock=false`), lalu menghapusnya di akhir pengujian. Tidak ada data bisnis yang diubah.

- Tanpa token: `POST /products/:id/image` → **401**; login Kasir Seed lalu upload → **403 FORBIDDEN**.
- Upload PNG 1600×1000 → **200**, `image_url` WebP **1200×750** (1.688 byte), `thumbnail_url` WebP **320×200** (206 byte), `Content-Type: image/webp`.
- Ganti dengan PNG 800×800 → **200**, URL berubah; produk di `GET /products` memuat `image_url` dan `thumbnail_url`.
- SVG berisi `<script>` → **400 VALIDATION_ERROR** "Format gambar harus JPEG, PNG, atau WebP"; request tanpa file → **400**.
- `DELETE /products/:id/image` → **200**, `image_url`/`thumbnail_url` menjadi `null`; `products.image_path` dan `image_thumb_path` dikosongkan.
- Upload ulang lalu `DELETE /products/:id` → **200**, produk dan object Storage dibersihkan.
- Pemeriksaan akhir: jumlah produk uji = **0**, jumlah object di bucket `product-images` = **0**.
- Catatan cache: URL publik lama dapat tetap dilayani CDN untuk sementara karena cache immutable; object sudah tidak ada di bucket dan API tidak lagi memberikan URL lama.

## Uji browser HP 375×812

Frontend hasil build dijalankan dengan backend lokal + Supabase demo (Edge headless, viewport 375×812):

- Login Owner → `/owner/menu` → Edit produk uji → field **Gambar Menu (opsional)** ada, preview lokal tampil, klik Simpan Perubahan → notifikasi "Menu ... berhasil diperbarui." dan `image_url`/`thumbnail_url` tersimpan di API.
- `/owner/orders`: kartu katalog produk uji menampilkan `<img>` dengan alt `Gambar <nama menu>`; tambah ke keranjang berhasil.
- Klik **Proses pesanan** → modal pembayaran menampilkan section **Ringkasan pesanan** berisi nama menu, `1 × Rp 5.000`, subtotal, dan gambar thumbnail yang berhasil dimuat (`naturalWidth=320`).
- Tidak ada overflow horizontal (`scrollWidth` = viewport) dan tidak ada error console.

### Perilaku mobile vs desktop (20 Desember 2026)

- **Mobile 375×812:** katalog dan keranjang tidak merender `<img>` gambar produk (`img_count = 0`) dan **0 request** ke bucket `product-images` sebelum modal dibuka; thumbnail baru diunduh saat **Proses pesanan** ditekan (1 request, WebP `naturalWidth=320`), tanpa overflow horizontal. Implementasi memakai `matchMedia('(min-width: 640px)')` sehingga gambar tidak sekadar disembunyikan CSS.
- **Desktop 1024×800:** thumbnail katalog dan keranjang dirender dan berhasil dimuat; seluruh request gambar hanya ke `product-images`.
- Produk uji dan object Storage dibersihkan setelah pengujian; tidak ada error console.

![Ringkasan pesanan dengan gambar produk di HP 375×812](screenshots/gambar-produk-375.png)

## Catatan deploy

1. Terapkan migrasi `0025_product_images.sql` (kolom + bucket `product-images`) sebelum backend naik. Project demo sudah diterapkan; database testing lain harus menyusul.
2. Deploy **backend dulu**, lalu langsung cek `GET /api/v1/health`, login, dan `GET /api/v1/products` karena `sharp` dimuat saat server menyala. Jika backend gagal start di Vercel, rollback ke deployment sebelumnya.
3. Setelah backend sehat, deploy frontend. Lalu coba upload satu foto asli dari HP di web online untuk memastikan batas ukuran, konversi WebP, dan tampilan pesanan berjalan.

## Batasan

- Uji ini memakai produk sementara yang dihapus setelah selesai; tidak menguji unggahan massal atau batas kuota Storage produksi.
- Browser tidak dapat menghapus pesan/gambar dari cache CDN; perubahan/penghapusan gambar berlaku untuk URL baru dan API.
- Panel detail transaksi lama belum menampilkan gambar produk; gambar ditampilkan pada katalog, keranjang, dan ringkasan pesanan saat **Proses pesanan** sesuai kebutuhan fitur.
