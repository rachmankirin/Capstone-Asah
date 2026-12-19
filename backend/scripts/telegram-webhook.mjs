// Daftarkan, periksa, atau lepas webhook bot Telegram (FS-16).
// Token dibaca dari backend/.env supaya tidak masuk riwayat terminal.
//
//   node scripts/telegram-webhook.mjs secret   buat nilai TELEGRAM_WEBHOOK_SECRET
//   node scripts/telegram-webhook.mjs set      daftarkan webhook
//   node scripts/telegram-webhook.mjs info     lihat status webhook
//   node scripts/telegram-webhook.mjs delete   lepas webhook
import 'dotenv/config';
import { randomBytes } from 'node:crypto';

const command = process.argv[2];
const { TELEGRAM_BOT_TOKEN: token = '', TELEGRAM_WEBHOOK_SECRET: secret = '', TELEGRAM_WEBHOOK_URL: url = '' } = process.env;

function stop(message) {
  console.error(message);
  process.exit(1);
}

async function call(method, body = {}) {
  let response;
  try {
    response = await fetch(`https://api.telegram.org/bot${token}/${method}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch {
    // Pesan asli bisa memuat URL berisi token, jadi tidak dicetak.
    stop('Tidak bisa menghubungi Telegram. Periksa koneksi.');
  }
  const json = await response.json();
  if (!json.ok) stop(`Telegram menolak: ${json.description}`);
  return json.result;
}

if (command === 'secret') {
  console.log(randomBytes(32).toString('hex'));
} else if (!['set', 'info', 'delete'].includes(command)) {
  stop('Pilih salah satu: secret, set, info, delete');
} else if (!token) {
  stop('TELEGRAM_BOT_TOKEN belum diisi di backend/.env');
} else if (command === 'set') {
  if (!/^[A-Za-z0-9_-]{24,256}$/.test(secret)) stop('TELEGRAM_WEBHOOK_SECRET harus 24-256 karakter: huruf, angka, _ atau -');
  if (!/^https:\/\/.+\/api\/v1\/telegram\/webhook$/.test(url)) stop('TELEGRAM_WEBHOOK_URL harus https://.../api/v1/telegram/webhook');
  await call('setWebhook', { url, secret_token: secret, allowed_updates: ['message'], max_connections: 5, drop_pending_updates: true });
  console.log(`Webhook terpasang: ${url}`);
} else if (command === 'info') {
  const info = await call('getWebhookInfo');
  console.log({ url: info.url, menunggu: info.pending_update_count, error_terakhir: info.last_error_message ?? null });
} else {
  await call('deleteWebhook', { drop_pending_updates: true });
  console.log('Webhook dilepas');
}
