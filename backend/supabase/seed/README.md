# Seed akun

Akun yang dibutuhkan agar impor seed DS-03 punya nilai sah untuk `kasir_id`, `created_by`, dan `opened_by`/`closed_by` (lihat `docs/database-schema.md` §9.6):

| Email | Role |
| --- | --- |
| `kasir-seed@madani.local` | `kasir` |
| `staf_dapur-seed@madani.local` | `staf_dapur` |
| `owner-seed@madani.local` | `owner` |

Cara menjalankan (setelah FS-04 menyiapkan backend dan `@supabase/supabase-js` terpasang):

```bash
SUPABASE_URL=... SUPABASE_SERVICE_KEY=... SEED_PASSWORD=... node backend/supabase/seed/seed_users.mjs
```

Script memakai Supabase Admin API (`auth.admin.createUser`) lalu `upsert` baris `profiles` dengan `id = auth.users.id`. Kalau akun sudah ada, script memakai akun itu dan memperbarui `profiles`-nya.

Aturan:

- `SEED_PASSWORD` dan `SUPABASE_SERVICE_KEY` **tidak boleh** di-commit; pakai environment.
- Nonaktifkan (`is_active = false`) atau hapus akun seed sebelum demo ke mitra.
- Jalankan **sebelum** impor DS-03, bukan sesudah.

## Impor data demo November

`seed_demo_november.mjs` mengimpor `data-science/datasets/transactions_202611_month.csv` dan `stock_movements_202611_month.csv` ke project demo.

```bash
# dari root repo; butuh SUPABASE_URL dan SUPABASE_SERVICE_KEY (backend/.env)
node backend/supabase/seed/seed_demo_november.mjs            # dry-run
node backend/supabase/seed/seed_demo_november.mjs --apply    # tulis
node backend/supabase/seed/seed_demo_november.mjs --apply --force
```

- Jalankan `seed_users.mjs` lebih dulu; importer memetakan `kasir-seed`, `staf_dapur-seed`, dan `owner-seed` ke profil.
- `--force` hanya menghapus baris bertanda `seed:202611` (movement dulu, lalu transaksi, lalu closing session).
- Importer tidak memanggil fungsi saldo. `stock_balances` dibandingkan sebelum/sesudah dan harus tetap sama.
- Hasil 14 Des 2026: 10.541 transaksi, 20.130 item, 19.780 movement, 30 closing session, omzet November Rp206.933.250.
- `v_hourly_sales` November berisi 4.370 baris (>1.000), jadi endpoint laporan rentang 30 hari perlu pagination/agregasi di backend (menyusul setelah #49).
