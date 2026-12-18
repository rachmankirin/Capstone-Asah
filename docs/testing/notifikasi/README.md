# Verifikasi Notifikasi Ringan

## Cakupan

Endpoint `GET /api/v1/notifications` dan panel lonceng di Navbar:

- Stok perlu perhatian: semua role; Owner melihat seluruh lokasi, Kasir hanya etalase, Staf Dapur melihat persediaan. Item habis (`qty = 0`) selalu dihitung meskipun `min_stock` kosong; item menipis hanya dihitung bila `is_below_min = true`.
- Sesi toko untuk Owner/Kasir: sesi tertunda, toko belum dibuka, toko sedang buka (tanggal/jam buka), dan toko sudah tutup (tanggal/jam buka dan tutup).
- Frontend memuat notifikasi saat sesi halaman dibuka dan saat lonceng dibuka (cache 60 detik), dengan badge jumlah, status memuat/gagal, tombol muat ulang, dan tautan ke halaman terkait.

## Pemeriksaan otomatis

| Pemeriksaan | Hasil |
| --- | --- |
| Backend typecheck | Lulus |
| Backend Vitest | 136/136 tes lulus (22 file), termasuk 13 tes `notifications.service.test.ts` |
| Frontend `tsc -b` + `npm run build` | Lulus (peringatan ukuran chunk JS sudah ada sebelumnya) |
| Frontend ESLint | Lulus |
| `git diff --check` | Lulus |

Tes notifikasi mencakup: scoping role (owner/kasir/staf dapur), fallback stok habis saat ambang kosong, ambang menipis, tidak ada notifikasi saat stok aman, sesi tertunda, toko belum dibuka, toko buka, toko tutup dengan waktu buka/tutup, staf dapur tanpa notifikasi sesi, penggabungan dan pengurutan severity, serta penerusan error query stok.

## Verifikasi UI

Smoke test viewport **375 × 812 CSS px** dengan API mock (session owner, `/notifications`, `/store/current`, `/stock`, `/reports/daily`; tanpa akses DB):

- Badge lonceng: **2** (`Buka notifikasi (2)`).
- Panel menampilkan **Stok perlu perhatian** dan **Toko sedang buka** beserta pesan waktu buka WIB.
- Screenshot: `notifikasi-hp-375.png`.

## Batasan

- Pengujian UI memakai API mock, bukan database produksi; verifikasi otomatis service memakai mock Supabase.
- Belum diuji dengan data DB testing nyata maupun akun kasir/staf dapur di browser.
- Cache notifikasi 60 detik; tombol muat ulang di panel memaksa pengambilan data terbaru.
