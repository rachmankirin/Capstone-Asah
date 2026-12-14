# Bukti FS-14 — deploy, token internal, dan data demo

## Data demo November

Importer: `backend/supabase/seed/seed_demo_november.mjs` (dry-run default).

| Langkah | Hasil |
| --- | --- |
| Dry-run CSV | 10.541 transaksi, 20.130 item, 19.780 movement, 30 closing, omzet Rp206.933.250 |
| Apply ke Supabase demo | transaksi 10.541/10.541, movement 19.780/19.780, closing 30/30, omzet 206.933.250 |
| Verifikasi SQL | `transaction_items` 20.130; November Rp206.933.250; Desember Rp64.000 tetap ada |
| Saldo stok | 24 baris, total qty 59 — **sama sebelum dan sesudah impor** |
| View jam sibuk | `v_hourly_sales` November 4.370 baris (**>1.000**), `v_hourly_frying` 750 baris |

Catatan: 4.370 baris > batas 1.000 Supabase PostgREST. Endpoint `/reports/hourly` untuk rentang 30 hari perlu pagination/agregasi di backend; perbaikannya dikoordinasikan setelah #49 (FS-08) masuk agar tidak konflik.

## Token internal

- Sebelum perbaikan: `GET /api/v1/internal/stock-summary` tanpa env token = **500** (TypeError `undefined.length`).
- Perbaikan kode di PR #57: token opsional default `''`; tanpa/salah token → 401, env kosong → 503 `AI_UNAVAILABLE`.
- Live setelah merge + env Vercel diset: diisi pada PR #57.
