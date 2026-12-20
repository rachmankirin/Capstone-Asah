# Usulan: Otentikasi Bot Telegram Owner Tanpa `TELEGRAM_OWNER_LINKS`

Status: **rencana lanjutan — Opsi A dipilih ketua; implementasi dikerjakan setelah pengumpulan** · 20 Desember 2026 · Issue usulan: #107

Dokumen ini hanya rancangan. Belum ada perubahan kode, kontrak API, skema database, atau UI yang dikerjakan.

## Ringkasan

Bot Telegram owner (`FS-16`) saat ini menentukan siapa yang boleh memakai bot melalui environment variable `TELEGRAM_OWNER_LINKS` yang berisi pasangan manual `chat ID:profile ID`. Cara itu tidak cocok untuk serah terima karena setiap perubahan akses membutuhkan programmer untuk mengubah env Vercel dan redeploy.

Usulan ini mengganti daftar statis tersebut dengan autentikasi mandiri owner di Telegram:

- **Opsi A (dipilih ketua):** kode pairing sekali pakai yang dibuat owner dari halaman web yang sudah login, lalu dikirim ke bot. Sesi bot berlaku 2 jam dan dapat dicabut dari web atau `/logout`. Tidak ada password yang diketik di chat Telegram.
- **Opsi B:** kata sandi khusus bot yang dibuat owner dari web lalu diketik di Telegram. Sesi berlaku 2 jam dengan rate limit/lockout, hash Argon2id/scrypt, dan pencabutan. Opsi ini menjawab permintaan literal “memasukkan password di Telegram”, tetapi password tetap dikirim ke chat dan berisiko tersimpan di perangkat/riwayat meskipun bot dapat mencoba menghapus pesan masuk di chat pribadi lewat `deleteMessage`.

Keduanya menghapus ketergantungan pada `TELEGRAM_OWNER_LINKS`, sehingga owner bisa menautkan dan mencabut akses secara mandiri setelah serah terima.

## Masalah

- Mapping `chat ID → profile ID` di env Vercel harus diisi manual; owner tidak bisa menambah atau mencabut akses sendiri.
- Tidak ada masa berlaku sesi, pencabutan mandiri, atau audit kapan sebuah chat ditautkan.
- Salah memasukkan chat ID dapat memberi akses owner ke orang yang salah. Pada demo, chat yang dipakai saat pengujian dipetakan ke profil owner demo; itu bukan verifikasi identitas sebenarnya.
- Bot sudah membatasi chat pribadi, memverifikasi secret webhook, mengecek `role = owner` dan `is_active` tiap pesan, serta membatasi laju pesan. Yang belum tersedia adalah cara owner membuktikan kepemilikan akunnya tanpa intervensi programmer.

## Tujuan dan non-tujuan

**Tujuan**

- Owner dapat mengaktifkan akses bot dari Telegram tanpa programmer, lalu sesi berlaku sekitar 2 jam.
- Hanya profil dengan `role = owner` dan `is_active = true` yang bisa memiliki sesi bot.
- Owner dapat mencabut sesi kapan saja dari web atau `/logout`; perubahan role/nonaktif akun langsung memutus akses pada pesan berikutnya.
- `TELEGRAM_OWNER_LINKS` tidak lagi diperlukan untuk operasi normal.
- Password/kode tidak boleh tersimpan atau tercatat dalam bentuk terbuka di database, log, atau dokumen.

**Non-tujuan**

- Tidak membuka bot untuk role `kasir` atau `staf_dapur`; chatbot web memang owner-only. Perubahan itu adalah fitur terpisah.
- Tidak mengganti autentikasi web/Supabase Auth.
- Tidak menjamin sistem bebas dari seluruh kerentanan. Keamanan diukur melalui desain, kontrol OWASP Top 10, threat model, dan bukti pengujian.
- Tidak menggunakan password akun utama owner di chat Telegram.

## Perbandingan opsi

| Kriteria | Opsi A — kode pairing dari web (dipilih ketua) | Opsi B — password khusus bot di Telegram |
| --- | --- | --- |
| Ramah owner setelah serah terima | Tinggi: login web → buat kode → kirim ke bot; cabut dari web | Tinggi: atur password bot di web, lalu `/login` di bot |
| Password di riwayat Telegram | Tidak ada | Ada; bot dapat menghapus pesan masuk di chat pribadi lewat `deleteMessage` (hanya pesan berumur <48 jam), tetapi penghapusan best-effort dan salinan di perangkat/notifikasi/backup tetap berisiko |
| Risiko utama | Kode deep link dapat terlihat sebelum kedaluwarsa (dimitigasi TTL pendek, sekali pakai, hash) | Password dikirim ke chat dan berisiko tersimpan di perangkat/notifikasi/backup; risiko shoulder-surfing |
| Verifikasi identitas | Sesi web owner + profil owner aktif | Password bot + profil owner aktif |
| Kompleksitas | Menengah: tabel kode, tabel sesi, UI web, perintah bot | Menengah–tinggi: tabel password, tabel sesi, state percakapan login, rate limit/lockout |
| Rekomendasi | **Dipilih ketua, dikerjakan setelah pengumpulan** | Tidak dipilih; cadangan bila ketua menghendaki password diketik di Telegram |

## Opsi A — kode pairing sekali pakai (dipilih ketua)

### Alur owner

1. Owner login ke web (Supabase Auth) dan membuka **Pengaturan → Telegram**.
2. Owner menekan **Hubungkan Telegram**. Backend membuat token acak (minimal 128-bit), menyimpan hash-nya, memberi masa berlaku 5–10 menit, dan mengembalikan deep link `https://t.me/<bot>?start=login_<token>`.
3. Owner membuka deep link atau mengirim `/login <token>` ke bot dari chat pribadi.
4. Backend memverifikasi token (hash cocok, belum dipakai, belum kedaluwarsa), memastikan profil `role = owner` dan `is_active = true`, lalu membuat sesi bot: `chat_id ↔ profile_id`, berlaku 2 jam. Token ditandai terpakai dan tidak bisa dipakai ulang.
5. Setiap pesan berikutnya memeriksa sesi aktif (`revoked_at IS NULL`, `expires_at > now()`) dan mengecek ulang profil `role = owner` serta `is_active` dari tabel `profiles`.
6. Owner dapat memutuskan tautan dari web, atau mengirim `/logout` untuk mencabut sesi chat tersebut. Setelah 2 jam sesi kedaluwarsa dan owner membuat kode baru dari web.

### Endpoint web (draft, butuh persetujuan kontrak)

| Metode | Endpoint | Akses | Fungsi |
| --- | --- | --- | --- |
| `POST` | `/api/v1/telegram/link-codes` | owner | Buat kode sekali pakai + deep link + `expires_at` |
| `GET` | `/api/v1/telegram/status` | owner | Lihat status tautan dan waktu kedaluwarsa tanpa menampilkan token |
| `DELETE` | `/api/v1/telegram/link` | owner | Cabut sesi dan kode aktif milik profil tersebut |

Perintah bot: `/start login_<token>` (deep link), `/login <token>`, `/logout`, `/status`. Semua respons webhook tetap memakai `{ method: "sendMessage", ... }`; pesan non-teks dan chat grup tetap diabaikan.

### Data (draft)

- `telegram_link_codes`: `id`, `profile_id`, `code_hash`, `expires_at`, `used_at`, `created_at`. Hanya satu kode aktif per profil; kode disimpan sebagai hash.
- `telegram_bot_sessions`: `chat_id` (primary key), `profile_id`, `created_at`, `last_used_at`, `expires_at`, `revoked_at`. Satu chat hanya untuk satu sesi aktif; indeks pada `profile_id` dan `expires_at`.

Kedua tabel hanya diakses `service_role` (backend), dengan RLS mengaktifkan penolakan untuk `anon`/`authenticated` langsung.

## Opsi B — password khusus bot yang diketik di Telegram

### Alur owner

1. Owner login ke web dan membuka **Pengaturan → Telegram**.
2. Owner membuat **kata sandi bot** (bukan password akun utama), minimal 12 karakter. Backend menyimpan hash Argon2id (atau scrypt dengan parameter OWASP bila Argon2id tidak tersedia di runtime) dan mencabut semua sesi bot lama saat password diubah.
3. Di bot, owner menjalankan `/login <email>`; bot membalas meminta password. Pesan password berikutnya diproses sebagai kredensial login lalu dibuang dari memori setelah verifikasi; bot segera mencoba menghapus pesan password tersebut dengan `deleteMessage`.
4. Backend memverifikasi password dengan fungsi verifikasi hash yang constant-time, mengecek profil owner aktif, lalu membuat sesi `chat_id ↔ profile_id` 2 jam. Password yang salah menghasilkan pesan generik, tidak membocorkan apakah email terdaftar, dan menambah penghitung gagal.
5. Owner dapat `/logout`; perubahan password dari web atau penonaktifan profil langsung membatalkan sesi. Setelah 2 jam owner harus login ulang.

Di chat pribadi, bot dapat menghapus pesan masuk lewat metode [`deleteMessage`](https://core.telegram.org/bots/api#deletemessage) selama pesan dikirim kurang dari 48 jam yang lalu. Meski begitu, penghapusan bersifat best-effort: salinan yang sudah tampil di notifikasi, backup, atau perangkat lain tidak dapat dijamin ikut hilang, dan kegagalan panggilan API tidak bisa dihilangkan. Karena itu Opsi A tetap lebih direkomendasikan: password tidak pernah dikirim ke chat Telegram.

### Data (draft)

- `telegram_bot_passwords`: `profile_id` (primary key), `password_hash`, `updated_at`.
- `telegram_bot_sessions`: sama seperti Opsi A.
- `telegram_login_attempts`: penghitung kegagalan per chat/profil, `locked_until`, untuk lockout yang tahan restart serverless (bukan hanya memori instance).

### Kontrol tambahan Opsi B

- Rate limit per chat dan per profil + lockout bertahap setelah percobaan gagal berulang.
- Tidak ada password di log, URL, pesan error, atau respons API; body webhook tidak boleh dilog.
- Password bot tidak boleh sama dengan password akun utama (tidak bisa dijamin secara kriptografis tanpa memegang password utama; dicek saat verifikasi bila memungkinkan, atau setidaknya dilarang di UI/ kebijakan).
- Password hanya dapat dibuat/diubah dari sesi web owner yang terautentikasi; pertimbangkan verifikasi ulang password akun untuk perubahan sensitif.

## Pemetaan kontrol OWASP Top 10

| Kategori | Kontrol yang diterapkan |
| --- | --- |
| A01 Broken Access Control | Profil diturunkan dari verifikasi kode/password di server, bukan dari input `profileId`; cek `role = owner` dan `is_active` tiap pesan; sesi terikat `chat_id`; expiry 2 jam; `/logout` dan pencabutan web; gagal tertutup (fail closed); hanya chat pribadi; tabel hanya untuk `service_role`. |
| A02 Cryptographic Failures | Token pairing/sesi acak minimal 128–256-bit; token dan kode disimpan hash; password (Opsi B) di-hash Argon2id/scrypt dengan salt; TLS wajib; tidak ada secret di kode/repo/log. |
| A03 Injection | Validasi input dengan Joi/skema panjang & format; akses database lewat query parameterized Supabase; tidak ada SQL dinamis; batasi panjang pesan dan token. |
| A04 Insecure Design | Threat model alur login/pairing; TTL 2 jam; satu sesi aktif per chat; rate limit/lockout; tidak ada fallback ke `TELEGRAM_OWNER_LINKS` setelah migrasi selesai; pemulihan akses lewat login web owner. |
| A05 Security Misconfiguration | Secret hanya di env (sensitive/encrypted), webhook wajib header secret, matikan mode grup bot, pesan error generik, header keamanan Express/helmet, pisahkan env demo/production. |
| A06 Vulnerable Components | Dependensi minimal; cek `npm audit`/lockfile; hindari library native yang tidak didukung Vercel; perbarui dependensi keamanan secara berkala. |
| A07 Identification & Authentication Failures | Password khusus bot (bukan password utama) untuk Opsi B; verifikasi kode/password constant-time; pesan gagal generik untuk mencegah enumerasi; rate limit + lockout; sesi acak dan dapat dicabut; cek status akun tiap pesan; edukasi 2FA Telegram untuk owner. |
| A08 Software & Data Integrity Failures | Review PR + CI; lockfile commit; migration teruji; tidak menerima perintah yang mengubah konfigurasi dari pesan Telegram; audit perubahan kode. |
| A09 Logging & Monitoring Failures | Log keberhasilan/kegagalan autentikasi, pembuatan/pencabutan sesi, dan rate limit tanpa menyimpan password, kode, token, atau body update; redaksi header; pantau lonjakan login gagal. |
| A10 SSRF | Tidak ada URL yang dikendalikan pengguna di server; panggilan Telegram hanya ke host tetap; tidak fetch URL dari pesan. |

**Catatan:** tabel ini adalah kontrol rancangan, bukan jaminan nol kerentanan. Sebelum rilis perlu threat model, review keamanan, dan pengujian negatif.

## Rencana pengujian

- Unit: pembuatan/verifikasi kode sekali pakai, TTL 5–10 menit, penolakan kode kedaluwarsa/terpakai/hash salah; hash dan verifikasi password (Opsi B), lockout dan rate limit; pemeriksaan `role`/`is_active`; pencabutan sesi; tidak ada password/token di log; validasi input.
- Integrasi: fake Telegram update + Supabase Auth tiruan/server lokal; sesi tetap ada setelah restart server (database), kedaluwarsa setelah 2 jam (waktu diinjeksi), `/logout`, perubahan role/nonaktif, dua owner bersamaan, sesi satu chat tidak bisa menimpa chat lain.
- Manual di demo: owner membuat kode dari web → `/login` di bot → tanya stok/omzet/SOP → `/logout` → pesan berikutnya ditolak; owner kedua; akun dinonaktifkan; percobaan brute-force; tidak ada `TELEGRAM_OWNER_LINKS`.
- Keamanan: secret webhook salah, chat grup, pesan edited/non-teks, body rusak, replay kode, akses langsung tabel dengan anon key, dan pemeriksaan log.

## Dampak dokumentasi dan rollout

Karena Opsi A sudah dipilih ketua dan implementasi dikerjakan setelah pengumpulan, PR implementasi nanti akan memperbarui: `docs/system-design.md` (keputusan, kontrak, env), `docs/api-contract.md` (endpoint baru), `docs/database-schema.md` + migration baru, `docs/user-guide.md`, `backend/README.md`, `frontend/README.md`, `docs/testing/FS-16/README.md`, dan status di `README.md`. Baris CHANGELOG ditulis di deskripsi PR (bukan mengubah `docs/CHANGELOG.md`).

Rollout: deploy backend baru → verifikasi endpoint & migrasi → deploy frontend/UI → tautkan owner lewat kode pairing (Opsi A) → setelah lolos, hapus `TELEGRAM_OWNER_LINKS` dari Vercel dan dokumentasi. Jangan menghapus fallback lama sebelum uji live baru lolos.

## Keputusan ketua

Diputuskan pada review PR #108 (20 Desember 2026):

1. **Opsi A dipilih** (kode sekali pakai dari web); owner tidak perlu mengetik password di Telegram.
2. **Implementasi dikerjakan setelah pengumpulan, bukan hari ini.** Untuk demo, `TELEGRAM_OWNER_LINKS` masih cukup.
3. Kode tugas tetap **FS-16**. Perubahan skema (dua tabel), tiga endpoint, halaman pengaturan, dan alur login bot diimplementasikan di **PR terpisah** setelah pengumpulan. Issue #107 menjadi catatan persetujuan.
