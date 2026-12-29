# Madani POS — Frontend

Frontend aplikasi POS dan manajemen persediaan Madani Fried Chicken. Aplikasi dirancang mobile-first untuk Owner, Kasir, dan Staf Dapur.

## Teknologi

- React, TypeScript, dan Vite
- Tailwind CSS
- React Router
- Axios
- Lucide React
- ESLint
- Font Plus Jakarta Sans, Inter, dan Fraunces

## Menjalankan frontend

Pastikan Node.js dan npm tersedia serta backend telah dikonfigurasi sesuai dokumentasinya. Dari root repository, jalankan:

```powershell
cd frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Sesuaikan `.env` dengan alamat backend:

```env
VITE_API_BASE_URL=http://localhost:3000/api/v1
```

Tombol Asisten AI disembunyikan secara bawaan. Isi `VITE_SHOW_ASSISTANT=true` untuk menampilkannya; di Vercel, perubahan ini baru berlaku setelah deploy ulang.

Jalankan backend pada terminal terpisah, kemudian:

```powershell
npm run dev
```

Buka alamat yang ditampilkan Vite (biasanya `http://localhost:5173`). Jangan memasukkan kunci Supabase atau token internal ke environment frontend.

## Fitur

### FS-04 — Setup Frontend

- Konfigurasi React, TypeScript, Vite, Tailwind CSS, dan ESLint.
- Struktur folder berbasis fitur, routing, dan klien Axios.

### FS-05 — Authentication

- Login dan logout melalui aplikasi. Logout memanggil `POST /auth/logout` tanpa menunggu refresh token; header `Authorization` dikirim dari sesi bila ada dan cookie HttpOnly menjadi fallback. Server mencabut sesi refresh dan menghapus cookie, lalu frontend membersihkan sesi lokal dan menyinkronkan logout ke tab lain melalui `BroadcastChannel`.
- Pengelolaan sesi dan proteksi halaman berdasarkan role.
- Dashboard dasar, sidebar, dan navbar responsif.
- Penyimpanan sesi dan pembaruan access token otomatis melalui backend.
- Pengaturan profil Owner dan perubahan kata sandi sendiri.
- Manajemen pengguna oleh Owner: tambah, edit, nonaktifkan, reset kata sandi, dan hapus akun yang memenuhi aturan keamanan.
- Konfirmasi penghapusan serta feedback proses, sukses, atau gagal.

### Dashboard per role (FS-08)

- Halaman awal setelah login: `/owner/dashboard`, `/kasir/dashboard`, dan `/staf-dapur/dashboard`.
- Owner melihat status toko, omzet/transaksi/kerugian hari ini, stok perlu perhatian, produk terlaris, dan tombol cepat ke Pesanan/Persediaan/Laporan.
- Kasir melihat status toko, transaksi selesai, omzet hari ini, pesanan yang perlu ditindaklanjuti, stok etalase perlu perhatian, dan tombol Buat pesanan.
- Staf Dapur melihat ayam freezer/etalase, stok perlu perhatian, alokasi/sisa bahan perkedel hari ini, dan saldo bahan lintas hari.
- Tombol **Muat ulang** mengambil data terbaru; label **Data contoh** mengikuti metadata backend. Detail: `docs/user-guide.md` §9 dan `docs/testing/FS-08/README.md`.

### FS-06 — Menu Makanan

- Katalog menu dan paket pada `/owner/menu`.
- Tambah, edit, dan hapus menu serta paket beserta komposisinya.
- Gambar menu atau paket opsional di form Tambah/Edit Menu dan Tambah/Edit Paket: unggah/ganti/hapus JPEG/PNG/WebP maksimal 4 MB, preview lokal, dan tampilan placeholder bila kosong. Upload memakai `POST /products/:id/image` multipart dan gambar diproses server menjadi WebP + thumbnail. Form paket memakai alur yang sama dengan menu, termasuk validasi 4 MB dan tombol Hapus gambar.
- Statistik ketersediaan, pencarian, filter kategori dan status.
- Pengaturan minimum stok jual.
- Sorting nama A–Z (default), Z–A, harga terendah dan tertinggi.
- Pagination menu (5/10/20) dan paket (3/5/10).
- Konfirmasi penghapusan dan feedback aksi.
- Tampilan desktop dan mobile.

Produk yang memiliki riwayat atau masih digunakan sebagai komponen paket dapat ditolak penghapusannya oleh backend. Nonaktifkan produk jika penghapusan tidak diizinkan.

### FS-06 — Persediaan

- Halaman Persediaan untuk Owner dan Staf Dapur.
- Stok ayam freezer dan etalase, serta produk lain yang dilacak di gudang.
- Pencatatan stok masuk, alokasi bahan perkedel, penggorengan dan produksi perkedel.
- Koreksi stok dan riwayat mutasi beserta nama petugas khusus Owner.
- Statistik, pencarian, filter kategori/status dan pagination.
- Validasi input dan feedback aksi.

### FS-09 — Stock Opname (Owner)

- Mulai hitung baru atau lanjutkan draf yang tersimpan dengan pilihan yang terpisah dan jelas.
- ID dari perangkat lain dimasukkan melalui bagian lanjutan agar tidak tercampur dengan tombol mulai.
- Bandingkan jumlah di sistem dengan jumlah fisik; selisih terlihat otomatis.
- Tampilan menyesuaikan layar: tabel pada desktop dan kartu per produk pada HP. Modal di HP dibatasi tinggi dan dapat digulir tanpa menutupi layar penuh.
- Ikon bantuan menjelaskan fungsi serta dampak saat hitungan diselesaikan.
- Menyimpan hitungan sementara secara bertahap; baris kosong tidak menghapus nilai yang sudah tersimpan.
- Dialog aplikasi mengonfirmasi sebelum muat ulang atau menutup modal jika ada perubahan yang belum disimpan.
- Jika draf tersimpan tidak lagi ditemukan di server, ID lama dibersihkan dan Owner dapat memulai sesi baru.

### FS-07 — POS dan transaksi

- Halaman Pesanan untuk Owner dan Kasir (`/owner/orders` dan `/kasir/orders`).
- Katalog menu dan paket, pencarian, keranjang, jumlah item, catatan dan konfirmasi total. Jumlah bisa diatur langsung di kartu menu; di layar kecil, tab dan total belanja menempel di atas.
- Jumlah bisa diketik (`QtyInput.tsx`), pesanan paket minimal 2, dan HP bergetar saat stok menipis (`utils/vibrate.ts`).
- Paket Besar dan Paket Hemat masing-masing tampil sebagai satu menu (`packageGroups.ts`). Potongan ayam dibagi otomatis ke produk paket yang sudah ada, jadi `POST /transactions`, stok, dan laporan tidak berubah.
- Kartu katalog dan keranjang menu/paket memakai `thumbnail_url`/`image_url` dari backend dengan placeholder yang sama ukurannya; setelah **Proses pesanan**, modal pembayaran menampilkan ringkasan menu/paket yang dipesan beserta gambar/thumbnail, jumlah, harga satuan, dan subtotal.
- Di layar <640 px, katalog dan keranjang **tidak merender elemen `<img>`** (bukan sekadar `display:none`) sehingga gambar produk tidak diunduh di mobile; thumbnail kecil (dari `thumbnail_url`) tetap tampil di ringkasan **Proses pesanan**. Di ≥640 px, thumbnail katalog/keranjang tampil. Aturan ini berlaku untuk menu maupun paket.
- Jenis pesanan, pajak resto 10%, surcharge 5%, dan biaya antar (FS-17). Rumusnya ada di `calculateFees` dan harus sama dengan `fn_create_transaction`.
- Tab **Terjadwal** untuk pesanan tanggal lain (FS-18): catat, ubah, batal, dan proses di hari pengambilan lewat `/preorders`.
- DP, Lunas, dan nota (FS-22): status dihitung di `preorders.utils.ts`, nota eceran dan pesanan di `NotaModal.tsx`. Pesanan ber-DP yang dibatalkan meminta cara pengembalian, dan catatannya tampil di bawah daftar (`/preorders/refunds`).
- Harga khusus ojol dan pembayaran Transfer serta Debit (FS-21). Harga per channel dihitung `pricedCatalog`.
- Pembayaran tunai, QRIS, transfer, dan debit dengan verifikasi manual; tidak terintegrasi dengan payment gateway.
- Riwayat transaksi, detail, status pembayaran, pembatalan beralasan dan pelunasan kerugian oleh Owner.
- Buka toko, tutup toko, buka ulang dengan alasan dan recovery sesi lama.
- Tutup toko memerlukan penyelesaian transaksi draft dan pencocokan stok fisik ayam etalase. Form tutup toko membaca `/store/closing-items` sehingga produk ayam nonaktif yang masih bersaldo etalase tetap tampil dengan label **Nonaktif**. Selisih dikoreksi oleh Owner melalui Persediaan sebelum penutupan.
- Menu Makanan Owner memuat produk nonaktif (`include_inactive=true`) agar dapat diaktifkan kembali; produk yang masih memiliki stok ditolak untuk dinonaktifkan.
- Sisa ayam dicatat sebagai bahan perkedel; hasil produksi aktual dicatat terpisah oleh Owner atau Staf Dapur. Ringkasan alokasi berdasarkan tanggal WIB bukan saldo bahan baku.
- Tampilan responsif dan feedback aksi.

### FS-20 — Yang Baru

- Halaman `/<peran>/changelog` untuk semua peran, isinya dari `src/features/changelog/changelog.data.ts`.
- **Setiap ada fitur yang terasa oleh pengguna, tambahkan di file itu** dengan tanggal naik ke web, bahasa sehari-hari, dan peran yang terdampak. Catatan teknis tetap di `docs/CHANGELOG.md`.

### FS-08 — Laporan penjualan

- Halaman laporan Owner pada `/owner/reports` dengan pilihan periode 7 atau 30 hari.
- Empat kartu ringkasan, tren omzet harian, aktivitas penjualan/penggorengan per jam, rincian harian, buku pembatalan, dan ekspor CSV.
- Peringkat semua produk aktif sepanjang periode dengan tab **Paling laris** / **Kurang diminati** dan pagination lima produk per halaman.
- Label **Data contoh** mengikuti metadata sumber API; data laporan tetap dimuat melalui backend.

### FS-11 — Hasil Data Science dan ringkasan Owner

- Tab Prediksi membaca keluaran model DS-08 per tanggal dari backend. Hasil `ridge-v1` diberi penanda sumber data simulasi dan bukan saldo aktual.
- Rekomendasi jadwal goreng merangkum EDA DS-07 dan diberi konteks bahwa hasilnya berbasis simulasi.
- Kartu **Dasbor analisis data** di akhir tab Prediksi membuka dasbor Streamlit tim DS (DS-09, keputusan D6) di tab baru. Alamatnya konstanta `DS_DASHBOARD_URL` di `ReportsInsightsPanels.tsx`.
- Tab Ulasan merangkum sentimen positif/negatif dan menampilkan ulasan yang tersimpan di backend, termasuk ulasan yang belum berhasil dianalisis.
- Form **Tambah ulasan** di tab yang sama mengirim `POST /reviews` (maksimal 1.000 karakter) dan menampilkan label dari AI service. Batas waktunya 35 detik karena backend menunggu AI sampai 25 detik. Kalau label gagal atau koneksi putus, form meminta owner tidak mengirim ulang supaya ulasan tidak tercatat dua kali.
- Tab Riwayat Asisten menampilkan pertanyaan, jawaban, sumber, intent, keyakinan, waktu respons, dan waktu catatan dari riwayat Owner.

### Notifikasi ringan

- Lonceng di Navbar memuat notifikasi dari `GET /api/v1/notifications` saat sesi dibuka dan selalu memuat ulang saat panel dibuka, dengan badge jumlah item `critical`/`warning` (item `info` tetap tampil di panel), status memuat/gagal, dan tombol muat ulang.
- Owner melihat stok seluruh lokasi dan status sesi toko; Kasir melihat stok etalase dan status sesi toko; Staf Dapur melihat stok saja.
- Notifikasi stok selalu menghitung item habis (`qty = 0`) meskipun threshold kosong, serta item menipis bila `is_below_min` true.

### FS-10 — Chatbot asisten Owner

- Tombolnya hanya tampil kalau `VITE_SHOW_ASSISTANT=true` (keputusan ketua 29 Des). Panel, API, dan bot Telegram tidak berubah.
- Owner membuka Asisten Madani AI melalui tombol robot bulat bertanda **AI** di pojok kanan bawah pada HP, tablet, dan desktop.
- Panel percakapan mengirim pertanyaan melalui backend, menampilkan jawaban atau pesan error, serta memuat riwayat berdasarkan tanggal WIB.
- Jawaban Asisten menampilkan penekanan tebal, daftar bernomor/bullet, dan tautan **Lihat di Persediaan** khusus jawaban terkait stok. Tautan menutup panel saat membuka halaman Persediaan. Pemilih tanggal memuat riwayat percakapan pada panel yang sama.
- Tutup panel melalui tombol **X** atau area di luar panel. Sidebar pada layar tablet dapat dibuka dan ditutup melalui menu hamburger.

## Struktur frontend

```text
src/
├── assets/
├── components/
├── context/
├── features/
├── hooks/
├── layouts/
├── routes/
├── services/
├── types/
└── utils/
```

## Integrasi API

Frontend mengakses backend melalui Axios dengan `VITE_API_BASE_URL`. Frontend tidak mengakses Supabase atau AI service secara langsung. Hak akses tetap divalidasi oleh backend.

Referensi: [Kontrak API](../docs/api-contract.md), [System Design](../docs/system-design.md), dan [Panduan Pengguna](../docs/user-guide.md).

## Pemeriksaan kode

```powershell
npx tsc --noEmit -p tsconfig.app.json
npm run lint
npm run build
```

Lihat [hasil pengujian FS-05](../docs/testing/FS-05/README.md) [FS-06](../docs/testing/FS-06/README.md), dan [FS-07](../docs/testing/FS-07/README.md).

Uji fitur pada layar desktop dan HP sebelum mengajukan Pull Request. Lampirkan screenshot HP untuk perubahan tampilan pengguna.
### Penyempurnaan persediaan (FS-06)

Owner membuka Koreksi Stok, mencari produk atau memilih lokasi, mengisi stok aktual di beberapa halaman, menulis alasan, lalu mengonfirmasi semua perubahan. Staf dapur/owner membuka Produksi Perkedel, memilih sumber bahan, mengisi bahan yang dipakai dan hasil aktual, lalu menyimpan. Gunakan hanya bahan yang layak konsumsi. Jika stok berubah atau permintaan gagal, tutup modal dan muat ulang sebelum mencoba lagi.



### Pembaruan tampilan panel FS-11

Panel Prediksi, Ulasan, dan Riwayat Asisten di halaman Laporan diperbarui untuk layar kecil, dengan status memuat, kosong, dan gagal. Prediksi memilih tanggal/versi model dan mengurutkan produk berdasarkan jumlah perkiraan; model `ridge-v1` menampilkan label Data simulasi dekat judul. Ulasan menyediakan filter sentimen dan pagination. Riwayat Asisten menyediakan filter sumber, pagination, kontrol untuk membuka jawaban panjang, serta metadata intent, keyakinan, dan waktu respons. Hasil uji DB testing dan batas analisis sentimen dicatat di `docs/testing/FS-11/reports-panels.md`.

### Laporan stok owner (FS-08)

Tab Stok pada Laporan menampilkan saldo saat ini, status per lokasi produk, pencarian, filter lokasi, riwayat periode/jenis, dan pagination lima baris. Saldo tidak mengikuti periode historis. Riwayat maksimal 200 catatan dan dapat mencakup simulasi; bukan agregat mutasi lengkap. Menggunakan endpoint yang sudah tersedia, tanpa migrasi. Bukti pengujian: `docs/testing/FS-08/laporan-stok.md`.
