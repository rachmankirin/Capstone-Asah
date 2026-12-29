# API Contract — Madani POS & Stok (A26-CS177)

Referensi ringkas seluruh endpoint backend. Spesifikasi lengkap (keputusan, alasan, skema
detail, spec endpoint internal, dan skema AI service) ada di
[`docs/system-design.md`](system-design.md) bagian **Kontrak API** — dokumen itu yang
menjadi sumber kebenaran bila ada perbedaan dengan halaman ini.

## Konvensi

- Semua path backend diawali `/api/v1`; JSON `snake_case`; body maksimum 1 MB.
- Timestamp UTC ISO-8601; tanggal operasional memakai `business_date` WIB.
- Envelope respons: `{ "success": true, "data": ... }` atau
  `{ "success": false, "error": { "code", "message", "details" } }`.
- Autentikasi: `Authorization: Bearer <access_token>` (Supabase Auth); role dibaca
  dari tabel `profiles` oleh backend. Endpoint `/internal/*` memakai
  `Bearer <INTERNAL_SERVICE_TOKEN>` (khusus AI service, bukan frontend).

## Endpoint backend

| Method | Path | Role | Fungsi | FS |
| --- | --- | --- | --- | --- |
| GET | /health | — | Status backend + koneksi DB | 04 |
| POST | /auth/login | publik | Login, kembalikan token + profil | 05 |
| POST | /auth/refresh | publik | Perbarui access token | 05 |
| POST | /auth/logout | publik (Bearer/cookie opsional) | Cabut sesi refresh Supabase + hapus cookie; idempoten | 05 |
| GET | /auth/me | semua | Profil + role aktif | 05 |
| PATCH | /auth/password | semua | Ubah kata sandi sendiri, wajib kata sandi lama | 05 |
| POST | /users | owner | Buat akun staf | 05 |
| GET | /users | owner | Daftar akun dan role | 05 |
| PATCH | /users/:id | owner | Ubah nama/role/nonaktifkan | 05 |
| PATCH | /users/:id/password | owner | Reset kata sandi karyawan | 05 |
| DELETE | /users/:id | owner | Hapus karyawan tanpa riwayat aktivitas | 05 |
| GET | /products?include_inactive=true | semua (flag hanya owner) | Menu, harga, ambang, komposisi paket, ketersediaan; owner dapat menyertakan produk nonaktif | 06 |
| POST | /products | owner | Tambah menu/bahan (`harga_ojol` opsional, null = sama dengan `harga`) | 06 |
| PUT | /products/:id | owner | Ubah menu/bahan | 06 |
| DELETE | /products/:id | owner | Hapus fisik (ditolak bila berjejak) | 06 |
| POST | /products/:id/image | owner | Unggah/ganti gambar produk opsional (`multipart/form-data`, field `image`, JPEG/PNG/WebP maks. 4 MB) | 06 |
| DELETE | /products/:id/image | owner | Hapus gambar produk opsional | 06 |
| PUT | /paket/:id/items | owner | Ganti seluruh resep paket | 06 |
| GET | /stock?location= | semua | Saldo per produk per lokasi + status menipis | 06 |
| POST | /stock/in | staf dapur, owner | Stok masuk freezer/gudang + alokasi perkedel | 06 |
| POST | /stock/fry | staf dapur, owner | Mutasi goreng freezer → etalase | 06 |
| POST | /stock/perkedel-production | staf dapur, owner | Pakai bahan perkedel dan catat hasil ke gudang | 06 |
| GET | /stock/production-balance | staf dapur, owner | Saldo bahan perkedel lintas hari | 06 |
| GET | /stock/production-allocations | staf dapur, owner | Ringkasan alokasi bahan hari ini (WIB) | 06 |
| GET | /stock/movements?from=&to=&type= | owner | Riwayat ledger | 06 |
| PUT | /stock/thresholds | owner | Atur ambang menipis per produk per lokasi | 13 |
| POST | /stock/corrections | owner | Koreksi stok beralasan (movement `koreksi`) | 09 |
| POST | /stock/corrections-batch | owner | Koreksi stok produk berdasarkan saldo sistem dan hasil hitung fisik | 06 |
| GET | /paket-availability | semua | Jumlah paket yang bisa dijual + komponen penghambat | 07/13 |
| POST | /transactions | kasir, owner | Simpan transaksi + potong stok (idempoten `client_ref`) | 07 |
| POST | /transactions/:id/void | kasir (miliknya, hanya `salah_input`), owner | Batalkan, kerugian sesuai kode alasan | 07 |
| PATCH | /transactions/:id/payment | kasir, owner | Lunasi/gagalkan QR, atau ganti tunai; body `{ result, switch_to_cash? }` | 15 |
| PATCH | /transactions/:id/loss-settled | owner | Tandai kerugian kasir lunas | 07 |
| POST | /transactions/:id/cancel-ojol | kasir, owner | Batalkan pesanan ojol (kerugian toko); body `{ reason, platform? }` | 07 |
| GET | /transactions?date= | kasir (hari ini), owner | Daftar transaksi + item | 07 |
| GET | /preorders | kasir, owner | Pesanan terjadwal yang masih menunggu beserta `payments`, urut waktu ambil | 18 |
| POST | /preorders | kasir, owner | Catat pesanan (idempoten `client_ref`); stok tidak berubah. Body `{ client_ref, label, pickup_at, items, channel?, order_type?, surcharge?, delivery_fee?, note? }`, `qty` 1–999 | 18 |
| PUT | /preorders/:id | kasir, owner | Ganti isi pesanan yang masih menunggu; body sama tanpa `client_ref` | 18 |
| POST | /preorders/:id/cancel | kasir, owner | Batalkan; body `{ reason, refund_amount?, refund_method? }`. Kalau sudah ada pembayaran, `refund_amount` wajib sama dengan jumlahnya dan `refund_method` diisi `tunai` atau `transfer` | 18/22 |
| GET | /preorders/refunds | kasir, owner | Pengembalian DP 30 hari terakhir, terbaru di atas: `label`, `refund_amount`, `refund_method`, `cancel_reason`, `refunded_at`, `staff.nama` | 22 |
| POST | /preorders/:id/payments | kasir, owner | Catat DP atau pelunasan (idempoten `client_ref`); body `{ client_ref, amount, payment_method }` | 22 |
| POST | /preorders/:id/process | kasir, owner | Jadikan transaksi dan potong stok; body `{ payment_method, total_confirm }`, respons sama dengan `POST /transactions` | 18 |
| POST | /store/open | kasir, owner | Buka hari operasional | 06 |
| POST | /store/close | kasir, owner | Tutup toko: sisa → perkedel, kunci penjualan | 06 |
| POST | /store/reopen | kasir, owner | Buka ulang, alasan wajib (≥5 karakter) | 06 |
| GET | /store/current | kasir, owner | Status buka/tutup hari ini | 06 |
| GET | /store/closing-items | kasir, owner | Ayam bersaldo etalase (termasuk nonaktif) untuk form tutup toko | 06 |
| GET | /notifications | semua role | Notifikasi ringan: stok perlu perhatian dan status sesi toko sesuai role | 13 |
| GET | /reports/daily?date= | owner | Omzet, item terlaris, kerugian | 08 |
| GET | /reports/hourly?from=&to= | owner | Penjualan + penggorengan per jam | 08 |
| GET | /reports/losses?from=&to= | owner | Kerugian kasir vs toko per kode alasan | 08 |
| GET | /reports/cancellations?from=&to= | kasir (hari ini), owner | Buku kas pembatalan | 07/08 |
| POST | /opname | owner | Buka sesi opname (salin semua saldo) | 09 |
| GET | /opname/:id | owner | Isi opname + akurasi per kategori | 09 |
| PUT | /opname/:id | owner | Isi jumlah fisik (ditolak bila terkunci) | 09 |
| POST | /opname/:id/lock | owner | Kunci sesi; selisih jadi koreksi | 09 |
| POST | /chat | owner | Tanya chatbot (proxy AI service, simpan `chat_logs`) | 10 |
| POST | /telegram/webhook | server Telegram | Chatbot owner lewat bot Telegram | 16 |
| GET | /chat-logs?from=&to=&source=&intent= | owner | Riwayat chatbot | 10 |
| POST | /reviews | kasir, owner | Simpan ulasan + minta label sentimen | 08/AI-10 |
| GET | /reviews?from=&to=&sentiment= | kasir (hari ini), owner | Daftar ulasan berlabel | 08/AI-10 |
| GET | /forecasts?date= | owner | Prediksi kebutuhan stok dari DS | 11 |
| GET | /internal/stock-summary | AI service | Data stok real-time untuk chatbot | AI-06 |
| GET | /internal/sales-summary?date= | AI service | Omzet real-time untuk chatbot | AI-06 |

Owner dapat menambahkan `?include_dummy=true|false` pada `/reports/*` untuk menimpa default `INCLUDE_DUMMY_DATA`; `/internal/sales-summary` selalu mengikuti env.

## Kode error

| HTTP | Kode | Kapan |
| --- | --- | --- |
| 400 | VALIDATION_ERROR | Input gagal validasi Joi di backend |
| 401 | UNAUTHORIZED | Token tidak ada/kedaluwarsa, atau token internal salah |
| 403 | FORBIDDEN | Role tidak berhak atas endpoint |
| 404 | NOT_FOUND | Data tidak ditemukan |
| 409 | STOCK_INSUFFICIENT | Aksi akan membuat saldo negatif |
| 409 | TOTAL_MISMATCH | Total database ≠ total dikonfirmasi kasir |
| 409 | OPNAME_LOCKED | Mengubah sesi opname yang sudah terkunci |
| 409 | STORE_CLOSED | Transaksi baru untuk tanggal yang sudah ditutup; **void/cancel-ojol transaksi milik sesi tanggal yang sudah ditutup** |
| 409 | STORE_NOT_OPEN | Membuka opname di luar kondisi yang sah |
| 409 | STORE_ALREADY_OPEN | Membuka toko padahal masih ada sesi `open` |
| 409 | STORE_ALREADY_CLOSED | Menutup toko yang sesinya sudah `closed` |
| 409 | STORE_OPEN | Membuka opname padahal toko sedang melayani |
| 409 | OPNAME_ALREADY_OPEN | Sesi opname `draft` masih ada |
| 409 | TRANSACTION_CANCELLED | Membatalkan transaksi yang sudah dibatalkan |
| 409 | USER_HAS_HISTORY | Menghapus pengguna yang punya referensi riwayat aktivitas |
| 409 | PRODUCT_HAS_HISTORY | Menghapus/ubah produk yang sudah berjejak |
| 409 | PRODUCT_HAS_STOCK | Menonaktifkan produk yang masih memiliki stok lebih dari 0 |
| 400 | VALIDATION_ERROR | Gambar produk tidak ada, salah format/dimensi, atau melebihi 4 MB |
| 401/403 | UNAUTHORIZED / FORBIDDEN | Unggah/hapus gambar hanya untuk owner terautentikasi |
| 429 | RATE_LIMITED | Terlalu banyak unggahan gambar dari akun yang sama (40/15 menit) |
| 422 | (Pydantic) | Input ditolak AI service → dipetakan `VALIDATION_ERROR` |
| 429 | RATE_LIMITED | Terlalu banyak permintaan: login/refresh/ubah password per IP (20/15 menit), akun terkunci 15 menit setelah 5 login gagal berturut-turut, atau `/chat`/`/reviews` per IP (30/15 menit) |
| 500 | INTERNAL_ERROR | Kesalahan internal backend yang tidak terpetakan |
| 502 | AI_ERROR | AI service gagal memproses atau respons tidak sesuai kontrak |
| 503 | AI_UNAVAILABLE | AI service tidak bisa dihubungi / timeout; `/chat` yang membalas 503 dengan `detail.code` `BACKEND_UNAVAILABLE` atau `CHAT_UNAVAILABLE` dipetakan ke 503 `AI_UNAVAILABLE` |

## Bentuk payload utama

```jsonc
// POST /auth/login
{ "email": "owner-seed@madani.local", "password": "..." }
// → { "success": true, "data": { "access_token", "expires_in",
//      "token_type": "bearer", "user": { "id", "nama", "role" } } }
//   + Set-Cookie: madani_rt=<refresh token> (HttpOnly, SameSite=Lax, Secure di produksi,
//     path /api/v1/auth). Refresh token TIDAK dikirim di body — frontend tidak menyimpannya.

// POST /auth/refresh
{} // body kosong; refresh token dibaca dari cookie HttpOnly (body refresh_token masih
   // diterima untuk kompatibilitas klien lama)
// → { "success": true, "data": { "access_token", "expires_in", "token_type": "bearer" } }
//   + Set-Cookie: madani_rt=<refresh token baru (rotasi)>

// POST /auth/logout
// Body tidak wajib. Access token dibaca dari Authorization Bearer bila ada dan
// refresh token dari cookie HttpOnly madani_rt. Backend mencabut sesi Supabase
// (scope local), termasuk fallback lewat refresh cookie bila access token sudah
// kedaluwarsa, lalu selalu menghapus cookie dengan atribut yang sama saat dibuat.
// Endpoint idempoten: tetap 200 meski sesi sudah tidak aktif / Supabase gagal.
// → { "success": true, "data": { "logged_out": true } }
//   + Set-Cookie: madani_rt=; Path=/api/v1/auth; Expires=Thu, 01 Jan 1970 00:00:00 GMT;
//     HttpOnly; SameSite=Lax (Secure di produksi)

// POST /transactions (kasir)
{
  "client_ref": "<uuid v4, dibuat frontend saat keranjang dibuka>",
  "total_confirm": 38000,
  "channel": "offline",
  "payment_method": "tunai",
  "items": [
    { "product_id": "<uuid Paket Besar Dada Atas>", "qty": 2 },
    { "product_id": "<uuid Nasi>", "qty": 1 }
  ],
  // payment_method: tunai | qr | transfer | debit. Selain tunai, dimulai sebagai draft.
  // channel ojol memakai products.harga_ojol kalau diisi.
  "order_type": "bawa_pulang",  // opsional: bawa_pulang | makan_di_tempat (pajak 10%) | antar
  "surcharge": false,           // opsional: true = tambah 5% (di luar 07.00–20.00)
  "delivery_fee": 0             // opsional: rupiah bulat, hanya untuk antar
}
// total_confirm = harga menu + pajak + surcharge + biaya antar.
// Transaksi memuat order_type, tax_amount, surcharge_amount, delivery_fee,
// sales_type (eceran | pesanan), dan prepaid_amount.
// → { "success": true, "data": { "transaction", "items", "low_stock",
//      "available_paket", "deduplicated": false } }

// PATCH /transactions/:id/payment (kasir/owner)
{ "result": "paid" | "failed", "switch_to_cash": false }
// POST /transactions/:id/void (kasir/owner; kasir hanya alasan salah_input)
{ "reason_code": "salah_input", "reason": "Salah pilih menu" }
// POST /transactions/:id/cancel-ojol (kasir/owner)
{ "reason": "Pesanan dibatalkan kurir", "platform": "Grab" } // platform opsional, maks. 50 karakter

// POST /stock/in (staf dapur) — invariant: qty + alokasi_perkedel = total_potong
// client_ref WAJIB: retry dengan ref sama → deduplicated: true (stok tidak dobel).
{ "client_ref": "<uuid v4, baru per submit>",
  "items": [ { "product_id": "<uuid>", "qty": 400, "alokasi_perkedel": 100, "total_potong": 500 } ], "note": "belanja pagi" }

// POST /stock/fry — client_ref wajib dan product_id unik dalam items.
{ "client_ref": "<uuid v4>", "items": [ { "product_id": "<uuid>", "qty": 10 } ] }

// POST /stock/perkedel-production (owner, staf dapur)
{ "client_ref": "<uuid v4>", "used_cut": 5, "used_left": 2,
  "items": [ { "product_id": "<uuid produk perkedel>", "qty": 10 } ] }

// POST /stock/corrections-batch (owner)
{ "client_ref": "<uuid v4>", "reason": "Hasil hitung fisik",
  "items": [ { "product_id": "<uuid>", "location": "freezer", "expected_qty": 10, "actual_qty": 8 } ] }

// POST /store/close (kasir)
{ "sisa_etalase": [ { "product_id": "<uuid>", "qty_sisa": 3 } ],
  "hasil_perkedel": [] }

// POST /chat (owner)
{ "text": "Paha atas di freezer sisa berapa?" }
// → { "success": true, "data": { "intent", "confidence", "answer", "source", "fallback", "latency_ms", "chat_log_id", "clarification" } }
//   clarification: null, atau { "options": [{ "label", "text" }] } saat chatbot bertanya balik (AI-13)
```

Bentuk lengkap endpoint internal dan skema AI service: `system-design.md` bagian
**Endpoint internal backend** dan **AI service (FastAPI)**.


### FS-06 — Gambar produk (opsional)

- Respons produk di `GET /products` (produk dan daftar `paket`) serta respons `POST/PUT/DELETE /products(/:id/image)` menambahkan `image_url` dan `thumbnail_url` (nullable). Field tersebut berisi URL publik Supabase Storage `product-images`; tidak ada binary/base64 di JSON.
- `POST /products/:id/image` menerima `multipart/form-data` dengan satu field `image`. File divalidasi magic bytes (JPEG/PNG/WebP), diproses server menjadi WebP maksimal 1200 px dan thumbnail 320 px, lalu disimpan ke Storage. Format lain, SVG, gambar animasi, file kosong, atau ukuran > 4 MB ditolak 400 `VALIDATION_ERROR`. Endpoint gambar berlaku sama untuk menu dan paket karena paket juga disimpan sebagai baris `products`; `id` pada endpoint adalah id produk paket.
- `DELETE /products/:id/image` menghapus gambar dan object Storage secara best-effort; produk tetap ada tanpa gambar. Mengganti gambar memakai path content-hash baru dan membersihkan object lama; objek publik yang sudah di-cache CDN dapat tetap terlihat sementara di URL lama.
- `GET /products/:id/image` bukan endpoint unduhan; URL gambar dilayani langsung oleh Storage/CDN publik. Frontend hanya memakai `image_url`/`thumbnail_url` yang diberikan backend.

### FS-16 — Bot Telegram owner

`POST /telegram/webhook` dipanggil server Telegram, bukan frontend.

- Wajib membawa header `X-Telegram-Bot-Api-Secret-Token` yang sama dengan `TELEGRAM_WEBHOOK_SECRET`. Salah atau tidak ada → 401 `UNAUTHORIZED`. Secret di server kosong atau kurang dari 24 karakter → 503 `AI_UNAVAILABLE`.
- Body mengikuti [Update Telegram](https://core.telegram.org/bots/api#update). Hanya `message` berupa teks dari chat pribadi yang diproses; jenis lain dibalas 200 dengan `{}`.
- **Pengecualian envelope:** respons 200 tidak memakai `{ success, data }`, karena body-nya dibaca Telegram sebagai pemanggilan `sendMessage`: `{ "method": "sendMessage", "chat_id", "text", "reply_markup" }`.
- Chat yang belum terdaftar, akun nonaktif, dan role selain owner hanya dibalas chat ID miliknya. Pertanyaannya tidak diteruskan ke AI service.
- Pertanyaan diproses `chat.service` yang sama dengan `POST /chat`, jadi tercatat di `chat_logs`. `clarification.options[].text` menjadi tombol balasan.
- Batas 30 pesan per 15 menit per chat. Kegagalan AI service tetap dibalas 200 dengan pesan maaf.

### FS-06 — Koreksi stok dan saldo bahan perkedel

- `POST /stock/corrections-batch` menerima 1–200 pasangan produk dan lokasi yang unik. `expected_qty` adalah saldo yang dilihat owner (0–2.147.483.647), `actual_qty` hasil hitung fisik (0–9.999), dan selisih absolut wajib 1–999 per baris. Panjang `reason` setelah trim adalah 5–500 karakter. Respons 201 berisi `data: { dikoreksi }`. Jika saldo sudah berbeda dari `expected_qty`, seluruh batch ditolak dengan 409 `STOCK_INSUFFICIENT`.
- `GET /stock/production-balance` mengembalikan 200 dengan `data: { alokasi_perkedel, sisa_ke_perkedel, since }`. Dua angka ini adalah saldo bahan lintas hari yang mengecualikan mutasi `is_dummy = true`. `since` menandai waktu mulai ledger (migrasi 0022).
- `GET /stock/production-allocations` mengembalikan `data: { date, alokasi_perkedel, sisa_ke_perkedel }` dari mutasi alokasi dan sisa pada tanggal WIB tersebut. Jumlah pemakaian dan koreksi bahan tercermin di endpoint saldo.
- `POST /stock/perkedel-production` mewajibkan `used_cut` dan `used_left` berupa integer nonnegatif dengan total 1–999. `items` memuat tepat satu produk perkedel aktif dengan pencatatan stok dan `qty` hasil 1–999. `note` opsional, maksimal 500 karakter. Jumlah hasil dicatat sesuai produksi aktual. Respons 201 berisi `data: { diproduksi: 1, used_cut, used_left }`. Bahan yang kurang pada salah satu sumber membatalkan produksi dengan 409 `STOCK_INSUFFICIENT`.
- Kedua endpoint POST membutuhkan UUID `client_ref` baru per operasi. Pengulangan dengan actor, operasi, dan payload yang sama mengembalikan 201 dengan hasil tersimpan dan `data.deduplicated: true`. Penggunaan ref yang sama untuk permintaan berbeda mengembalikan 400 `VALIDATION_ERROR`.
- Saldo awal hasil hitung fisik dan koreksi bahan dicatat melalui RPC internal `fn_correct_perkedel_material` dengan actor owner aktif. Prosedur dan audit trail dijelaskan di [skema database](database-schema.md#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan).
