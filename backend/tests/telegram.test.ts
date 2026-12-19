import request from 'supertest';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const SECRET = 'rahasia-webhook-khusus-test-123';
const OWNER_ID = '11111111-2222-4333-8444-555555555555';

const state = vi.hoisted(() => ({
  ask: vi.fn(),
  maybeSingle: vi.fn(),
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({
    from: () => ({ select: () => ({ eq: () => ({ maybeSingle: state.maybeSingle }) }) }),
  }),
  supabaseAuth: () => ({}),
}));
vi.mock('../src/services/chat.service.js', async (original) => ({
  ...(await original<typeof import('../src/services/chat.service.js')>()),
  ask: state.ask,
}));

import { createApp } from '../src/app.js';
import { resetEnvCache } from '../src/config/env.js';
import { AppError } from '../src/lib/errors.js';
import { buildReply, parseOwnerLinks, readPrivateMessage } from '../src/services/telegram.service.js';

const RESULT = {
  intent: 'cek_stok_potongan', confidence: 0.9, answer: '**Paha Atas** di freezer: 3 potong.', source: 'database',
  fallback: false, latency_ms: 10, chat_log_id: 'log', clarification: null,
};

// Chat ID berbeda per test supaya pembatas per chat tidak saling memengaruhi.
let chatId = 1000;

const update = (text: unknown, over: Record<string, unknown> = {}) => ({
  update_id: 1,
  message: { message_id: 1, chat: { id: chatId, type: 'private' }, from: { id: chatId }, text, ...over },
});
const send = (body: unknown, secret: string | null = SECRET) => {
  const req = request(createApp()).post('/api/v1/telegram/webhook');
  if (secret !== null) req.set('X-Telegram-Bot-Api-Secret-Token', secret);
  return req.send(body as object);
};

beforeEach(() => {
  vi.resetAllMocks();
  chatId += 1;
  process.env.LOG_LEVEL = 'fatal';
  process.env.TELEGRAM_WEBHOOK_SECRET = SECRET;
  process.env.TELEGRAM_OWNER_LINKS = `${chatId}:${OWNER_ID}`;
  resetEnvCache();
  state.maybeSingle.mockResolvedValue({ data: { role: 'owner', is_active: true }, error: null });
  state.ask.mockResolvedValue(RESULT);
});

describe('FS-16 webhook Telegram: akses', () => {
  it.each([['salah', 'secret-yang-salah-sekali-123'], ['tidak ada', null]])('menolak secret %s', async (_label, secret) => {
    const res = await send(update('stok paha atas'), secret);
    expect(res.status).toBe(401);
    expect(state.ask).not.toHaveBeenCalled();
  });

  it.each(['', 'pendek'])('bot mati bila secret di server "%s", termasuk untuk header yang sama', async (value) => {
    process.env.TELEGRAM_WEBHOOK_SECRET = value;
    resetEnvCache();
    const res = await send(update('stok paha atas'), value);
    expect(res.status).toBe(503);
    expect(state.ask).not.toHaveBeenCalled();
  });

  it('chat yang belum terdaftar hanya mendapat chat ID miliknya', async () => {
    process.env.TELEGRAM_OWNER_LINKS = '';
    resetEnvCache();
    const res = await send(update('berapa omzet hari ini'));
    expect(res.status).toBe(200);
    expect(res.body.text).toContain(`Chat ID kamu: ${chatId}`);
    expect(state.ask).not.toHaveBeenCalled();
  });

  it.each([
    ['dinonaktifkan', { role: 'owner', is_active: false }],
    ['bukan owner', { role: 'kasir', is_active: true }],
    ['sudah dihapus', null],
  ])('akun yang %s ditolak walau chat terdaftar', async (_label, data) => {
    state.maybeSingle.mockResolvedValue({ data, error: null });
    const res = await send(update('berapa omzet hari ini'));
    expect(res.body.text).toContain('hanya untuk owner');
    expect(state.ask).not.toHaveBeenCalled();
  });

  it('pesan grup dan jenis update lain diabaikan tanpa balasan', async () => {
    const bodies = [
      update('berapa omzet', { chat: { id: -100123, type: 'supergroup' } }),
      update('berapa omzet', { from: { id: chatId + 5000 } }),
      { update_id: 2, edited_message: update('x').message },
      {},
    ];
    for (const body of bodies) {
      const res = await send(body);
      expect(res.status).toBe(200);
      expect(res.body).toEqual({});
    }
    expect(state.ask).not.toHaveBeenCalled();
  });
});

describe('FS-16 webhook Telegram: jawaban', () => {
  it('meneruskan pertanyaan sebagai owner dan membalas lewat body webhook', async () => {
    const res = await send(update('  stok paha atas di freezer  '));
    expect(state.ask).toHaveBeenCalledWith(OWNER_ID, 'stok paha atas di freezer', expect.any(Function));
    expect(res.body).toEqual({
      method: 'sendMessage', chat_id: chatId, text: 'Paha Atas di freezer: 3 potong.', reply_markup: { remove_keyboard: true },
    });
  });

  it('pilihan bertanya balik menjadi tombol berisi kalimat lengkap', async () => {
    state.ask.mockResolvedValue({
      ...RESULT, answer: 'Mau cek stok yang mana?',
      clarification: { options: [{ label: 'Ayam di freezer', text: 'Berapa stok ayam di freezer?' }] },
    });
    const res = await send(update('cek stok dong'));
    expect(res.body.reply_markup.keyboard).toEqual([[{ text: 'Berapa stok ayam di freezer?' }]]);
  });

  it.each([['/start', 'Asisten Madani'], [undefined, 'bentuk teks'], ['a'.repeat(2001), 'terlalu panjang']])(
    'pesan non-pertanyaan tidak memakai kuota AI', async (text, expected) => {
      const res = await send(update(text));
      expect(res.body.text).toContain(expected);
      expect(state.ask).not.toHaveBeenCalled();
    });

  it('AI service mati tetap dibalas 200 agar Telegram tidak mengirim ulang', async () => {
    state.ask.mockRejectedValue(new AppError('AI_UNAVAILABLE', 'detail internal'));
    const res = await send(update('berapa omzet hari ini'));
    expect(res.status).toBe(200);
    expect(res.body.text).toContain('sedang tidak tersedia');
    expect(res.body.text).not.toContain('detail internal');
  });

  it('membatasi 30 pertanyaan per chat', async () => {
    const app = createApp();
    const ask = () => request(app).post('/api/v1/telegram/webhook').set('X-Telegram-Bot-Api-Secret-Token', SECRET).send(update('stok'));
    for (let i = 0; i < 30; i += 1) await ask();
    const res = await ask();
    expect(res.status).toBe(200);
    expect(res.body.text).toContain('Terlalu banyak pertanyaan');
    expect(state.ask).toHaveBeenCalledTimes(30);
  });
});

describe('FS-16 fungsi bantu', () => {
  it('parseOwnerLinks mengabaikan entri yang salah tulis', () => {
    const links = parseOwnerLinks(` 123 : ${OWNER_ID} , abc:${OWNER_ID}, 456:bukan-uuid, 789, -5:${OWNER_ID}`);
    expect([...links]).toEqual([['123', OWNER_ID]]);
  });

  it('balasan dipotong sesuai batas Telegram', () => {
    expect(buildReply(1, 'a'.repeat(5000)).text).toHaveLength(4096);
  });

  it('readPrivateMessage aman untuk body yang rusak', () => {
    for (const body of [null, undefined, 'teks', { message: null }, { message: { chat: { id: '1', type: 'private' } } }]) {
      expect(readPrivateMessage(body)).toBeNull();
    }
  });
});
