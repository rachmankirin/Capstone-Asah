import { createHash, timingSafeEqual } from 'node:crypto';
import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import type { ChatResult } from './chat.service.js';

// FS-16: bot Telegram hanya pintu masuk lain ke chatbot owner yang sudah ada.
// Balasan dikirim sebagai body respons webhook, jadi token bot tidak perlu
// disimpan di server; token hanya dipakai sekali saat mendaftarkan webhook.

const MIN_SECRET_LENGTH = 24;
const MAX_QUESTION_LENGTH = 2000;
const TELEGRAM_TEXT_LIMIT = 4096;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface TelegramReply {
  method: 'sendMessage';
  chat_id: number;
  text: string;
  reply_markup: { remove_keyboard: true } | {
    keyboard: { text: string }[][];
    resize_keyboard: true;
    one_time_keyboard: true;
  };
}

export interface TelegramMessage {
  chatId: number;
  text: string | null;
}

export const HELP_TEXT = [
  'Halo, ini Asisten Madani. Tulis pertanyaan seperti biasa, misalnya:',
  '- Berapa stok dada ayam?',
  '- Berapa omzet hari ini?',
  '- Bagaimana prosedur membuka toko?',
].join('\n');

// "chatId:profileId" dipisah koma. Entri yang salah tulis diabaikan, bukan
// menghentikan server, supaya salah isi env Telegram tidak mematikan POS.
export function parseOwnerLinks(raw: string): Map<string, string> {
  const links = new Map<string, string>();
  for (const entry of raw.split(',')) {
    const [chatId, profileId, ...rest] = entry.split(':').map((part) => part.trim());
    if (rest.length === 0 && chatId && /^\d{1,20}$/.test(chatId) && profileId && UUID.test(profileId)) {
      links.set(chatId, profileId);
    }
  }
  return links;
}

export function assertWebhookSecret(expected: string, provided: string | undefined): void {
  if (expected.length < MIN_SECRET_LENGTH) {
    throw new AppError('AI_UNAVAILABLE', 'Bot Telegram belum dikonfigurasi di backend');
  }
  const hash = (value: string) => createHash('sha256').update(value, 'utf8').digest();
  if (!timingSafeEqual(hash(provided ?? ''), hash(expected))) {
    throw new AppError('UNAUTHORIZED', 'Secret webhook tidak valid');
  }
}

// Hanya chat pribadi yang dilayani. Pesan grup, channel, dan jenis update lain
// menghasilkan null supaya omzet tidak pernah terkirim ke orang lain.
export function readPrivateMessage(update: unknown): TelegramMessage | null {
  const message = (update as { message?: unknown } | null | undefined)?.message as
    | { chat?: { id?: unknown; type?: unknown }; from?: { id?: unknown }; text?: unknown }
    | undefined;
  const chatId = message?.chat?.id;
  if (message?.chat?.type !== 'private' || typeof chatId !== 'number' || !Number.isSafeInteger(chatId)) return null;
  if (message.from?.id !== chatId) return null;
  return { chatId, text: typeof message.text === 'string' ? message.text.trim() : null };
}

export function buildReply(chatId: number, text: string, options: string[] = []): TelegramReply {
  // Jawaban dikirim sebagai teks polos, jadi penanda tebal Markdown dibuang.
  const plain = text.replace(/\*\*/g, '');
  return {
    method: 'sendMessage',
    chat_id: chatId,
    text: plain.length > TELEGRAM_TEXT_LIMIT ? `${plain.slice(0, TELEGRAM_TEXT_LIMIT - 1)}…` : plain,
    reply_markup: options.length > 0
      ? { keyboard: options.map((option) => [{ text: option }]), resize_keyboard: true, one_time_keyboard: true }
      : { remove_keyboard: true },
  };
}

// Sama seperti requireAuth: status akun dan role dibaca dari profiles setiap
// kali, jadi owner yang dinonaktifkan langsung kehilangan akses bot.
export async function isActiveOwner(profileId: string): Promise<boolean> {
  const { data, error } = await supabaseAdmin()
    .from('profiles')
    .select('role, is_active')
    .eq('id', profileId)
    .maybeSingle();
  if (error) throw error;
  const profile = data as { role: string; is_active: boolean } | null;
  return profile?.role === 'owner' && profile.is_active === true;
}

export interface TelegramDeps {
  links: Map<string, string>;
  isActiveOwner: (profileId: string) => Promise<boolean>;
  ask: (profileId: string, text: string) => Promise<ChatResult>;
  onError?: (err: unknown) => void;
}

export async function answerMessage(message: TelegramMessage, deps: TelegramDeps): Promise<TelegramReply> {
  const { chatId, text } = message;
  const profileId = deps.links.get(String(chatId));

  try {
    if (!profileId || !(await deps.isActiveOwner(profileId))) {
      return buildReply(chatId, `Bot ini hanya untuk owner Madani yang terdaftar.\nChat ID kamu: ${chatId}`);
    }
    if (!text) return buildReply(chatId, 'Kirim pertanyaan dalam bentuk teks, ya.');
    if (/^\/(start|help)\b/i.test(text)) return buildReply(chatId, HELP_TEXT);
    if (text.length > MAX_QUESTION_LENGTH) {
      return buildReply(chatId, `Pertanyaannya terlalu panjang. Maksimal ${MAX_QUESTION_LENGTH} karakter.`);
    }

    const result = await deps.ask(profileId, text);
    // Tombol mengirim kalimat lengkap (bukan label) agar langsung bisa dijawab.
    return buildReply(chatId, result.answer, result.clarification?.options.map((option) => option.text));
  } catch (err) {
    // Selalu dibalas 200: status gagal membuat Telegram mengirim ulang pesan
    // yang sama dan menghabiskan kuota AI.
    deps.onError?.(err);
    return buildReply(chatId, 'Asisten sedang tidak tersedia. Coba lagi beberapa saat lagi.');
  }
}
