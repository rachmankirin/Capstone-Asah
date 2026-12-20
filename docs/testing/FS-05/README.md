# Hasil Pengujian FS-05

Tanggal: 2 Desember 2026. Lingkungan: lokal. Hasil berdasarkan laporan dan konfirmasi pengembang, bukan eksekusi ulang independen.

| Pengujian | Hasil |
| --- | --- |
| Postman Automated | 80 assertion passed, 0 failed, 0 skipped, 0 errors; 1 iterasi |
| TypeScript (`npx tsc --noEmit -p tsconfig.app.json`) | Passed |
| Frontend build | Passed (3,88 detik) |
| Frontend lint | Passed (konfirmasi pengembang) |
| Backend build dan unit test | Passed (konfirmasi pengembang; jumlah tes belum dicatat) |
| Refresh token otomatis | Passed (uji manual, refresh HTTP 200) |
| Hapus karyawan dengan riwayat | Pending fixture; ekspektasi 409 USER_HAS_HISTORY |
| Hapus akun owner lain | Pending fixture; ekspektasi 403 FORBIDDEN |

Dua skenario manual belum dinyatakan lulus. Gunakan akun fixture pada database testing terpisah; jangan membuat riwayat palsu pada database operasional. Verifikasi kembali hardening refresh FS-12 setelah integrasi.

Simpan collection dan bukti pengujian yang sudah disanitasi jika diperlukan. Jangan commit environment berisi password, access token, refresh token atau data pribadi. Screenshot dan hasil ekspor mentah tidak disertakan dalam paket dokumentasi ini.

## Logout server-side (18 Desember 2026)

Perbaikan menambahkan `POST /api/v1/auth/logout`: backend mencabut sesi Supabase (`auth.admin.signOut(jwt, 'local')`) dari access token dan/atau refresh cookie (fallback refresh cookie bila access token kedaluwarsa), mencatat peringatan server tanpa token bila pencabutan gagal, lalu selalu menghapus cookie `madani_rt` dengan atribut yang sama saat dibuat. Frontend memanggil endpoint tersebut sebelum membersihkan sesi lokal dan menyinkronkan logout ke tab lain melalui `BroadcastChannel`; `auth/logout` dikecualikan dari auto-refresh interceptor dan mengirim `Authorization` dari sesi bila ada sehingga logout tetap terkirim saat refresh gagal.

### Pemeriksaan otomatis

| Pemeriksaan | Hasil |
| --- | --- |
| Backend `npm run typecheck` | Lulus |
| Backend `npm test` | 145 tes lulus (23 file), termasuk tes service dan route logout |
| Frontend `npx tsc -b`, `npx eslint src`, `npm run build` | Lulus (hanya peringatan ukuran chunk yang sudah ada) |

Tes logout mencakup: pencabutan sesi bearer, pencabutan sesi dari refresh cookie, idempotensi saat sesi sudah tidak aktif/Supabase gagal, penghapusan cookie dengan Path/HttpOnly/SameSite yang benar, dan respons 200 tanpa token.

### Verifikasi live lokal (Supabase demo)

Backend lokal dijalankan dengan konfigurasi `.env` demo, lalu diuji tanpa menulis data bisnis:

- Login → refresh cookie **200** → `GET /auth/me` **200**.
- `POST /auth/logout` dengan Bearer + cookie → **200** `{ "logged_out": true }`; `Set-Cookie` mengosongkan `madani_rt` (`Path=/api/v1/auth`, `Expires=Thu, 01 Jan 1970 00:00:00 GMT`, `HttpOnly`, `SameSite=Lax`).
- Refresh memakai cookie lama setelah logout → **401**; `GET /auth/me` memakai access token lama → **401**.
- Logout hanya dengan cookie (tanpa Bearer) → **200**; refresh cookie lama → **401**.
- Logout tanpa token/cookie → **200** (idempoten); login ulang setelah logout → **200**.
- Uji tombol logout UI lokal (Edge headless, 390 × 844): `/owner/dashboard` → klik Keluar → `/login`, `madani_session` hilang, cookie `madani_rt` hilang, refresh dengan cookie lama **401**, akses token lama **401**; satu-satunya respons gagal adalah `/favicon.ico` (404, sudah ada sebelumnya).
- Uji browser saat access token masuk ambang refresh (≤30 detik) dan `/auth/refresh` disimulasikan gagal **429**: selama logout terjadi **0** panggilan refresh; `POST /api/v1/auth/logout` tetap terkirim dengan `Authorization: Bearer` dari sesi + cookie, cookie `madani_rt` terhapus, dan pengguna diarahkan ke `/login`.
- Tes unit backend mencakup bearer kedaluwarsa + fallback cookie serta memastikan log peringatan tidak memuat access/refresh token.

## Isolasi klien refresh/logout dan uji race (19 Desember 2026)

`refresh()` dan `logout()` sekarang memakai `createIsolatedAuth()` agar setiap pemanggilan punya instance `supabase-js` sendiri (sama seperti `changePassword()`), bukan client `supabaseAuth()` bersama. Mock `createIsolatedAuth` ditambahkan di `auth.service.test.ts` dan `auth-logout.test.ts`, dan tes baru `backend/tests/auth.refresh-concurrency.test.ts` memakai `@supabase/supabase-js` asli dengan server Auth tiruan: dua refresh bersamaan untuk token berbeda menghasilkan dua sesi berbeda dan dua request token terpisah. Tes ini gagal pada kode lama (kedua pemanggil menerima sesi yang sama) dan lulus setelah perbaikan.

### Pemeriksaan otomatis (setelah merge `upstream/main`)

| Pemeriksaan | Hasil |
| --- | --- |
| Backend `npm run typecheck` | Lulus |
| Backend `npm test` | 150 tes lulus (25 file), termasuk tes konkurensi refresh |
| Frontend `npx tsc -b`, `npx eslint src`, `npm run build` | Lulus (hanya peringatan ukuran chunk yang sudah ada) |

### Uji race `/auth/refresh` + `/auth/logout` di Supabase demo

Backend lokal dengan kode perbaikan dijalankan memakai konfigurasi `.env` demo dan akun uji demo, tanpa menulis data bisnis dan tanpa mencatat token. Setiap iterasi login untuk mendapat cookie `madani_rt`, lalu `/auth/refresh` dan `/auth/logout` dikirim hampir bersamaan dengan cookie yang sama; bila refresh berhasil, cookie barunya dipakai untuk `/auth/refresh` sekali lagi. Total 7 iterasi: 3 serentak tanpa Bearer, 2 serentak dengan Bearer, dan 2 dengan refresh didahulukan 5 ms tanpa Bearer.

| Skenario | Iterasi | Refresh | Logout | Refresh cookie baru sesudah logout | Refresh cookie lama sesudah logout |
| --- | --- | --- | --- | --- | --- |
| Serentak, cookie saja | 3 | 200 + cookie baru (3/3) | 200 (3/3) | 401 (3/3) | 401 (3/3) |
| Serentak, Bearer + cookie | 2 | 200 + cookie baru (2/2) | 200 (2/2) | 401 (2/2) | 401 (2/2) |
| Refresh didahulukan 5 ms, cookie saja | 2 | 200 + cookie baru (2/2) | 200 (2/2) | 401 (2/2) | 401 (2/2) |

Hasil ini menjawab pertanyaan lanjutan review AI: meskipun respons refresh yang terlambat membawa `Set-Cookie` baru, refresh token hasil rotasi itu sudah tidak berlaku setelah logout server-side dan ditolak **401**; cookie lama juga **401**. Tidak ada sesi yang bisa dipulihkan dari cookie tersebut.

## Akses halaman per role (20 Desember 2026)

Daftar rute aplikasi (`frontend/src/routes/AppRoutes.tsx`) dirender dengan sesi tiruan untuk tiap role, tanpa backend. Yang dicek: 10 alamat halaman untuk owner, kasir, staf dapur, dan pengguna yang belum login.

| Role | Halaman yang terbuka |
| --- | --- |
| Owner | Dashboard, Pesanan, Menu, Persediaan, Laporan, dan Pengaturan milik owner |
| Kasir | Dashboard dan Pesanan milik kasir |
| Staf dapur | Dashboard dan Persediaan milik staf dapur |
| Belum login | Tidak ada |

Hasil: 40 dari 40 kombinasi sesuai. Halaman Pengaturan milik kasir dan staf dapur tidak ikut dicek. Uji ini hanya membuktikan pembatasan halaman di web; pembatasan API dicek terpisah di [FS-06](../FS-06/inventory-enhancement.md).
