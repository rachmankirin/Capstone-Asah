import { Router } from 'express';
import type { Request } from 'express';
import { rateLimit } from 'express-rate-limit';
import { getEnv } from '../config/env.js';
import { aiFetch } from '../lib/aiClient.js';
import * as chatService from '../services/chat.service.js';
import {
  answerMessage,
  assertWebhookSecret,
  buildReply,
  isActiveOwner,
  parseOwnerLinks,
  readPrivateMessage,
} from '../services/telegram.service.js';

const router = Router();

// Semua pesan datang dari server Telegram, jadi batasnya per chat, bukan per IP.
// Angkanya sama dengan POST /chat.
const telegramLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 30,
  standardHeaders: false,
  legacyHeaders: false,
  keyGenerator: (req: Request) => `tg:${readPrivateMessage(req.body)?.chatId ?? 'lain'}`,
  handler: (req, res) => {
    const message = readPrivateMessage(req.body);
    res.status(200).json(message
      ? buildReply(message.chatId, 'Terlalu banyak pertanyaan. Coba lagi beberapa menit lagi.')
      : {});
  },
});

router.post(
  '/telegram/webhook',
  (req, _res, next) => {
    assertWebhookSecret(getEnv().TELEGRAM_WEBHOOK_SECRET, req.get('x-telegram-bot-api-secret-token'));
    next();
  },
  telegramLimiter,
  async (req, res) => {
    const message = readPrivateMessage(req.body);
    if (!message) {
      res.status(200).json({});
      return;
    }
    // Body respons dibaca Telegram sebagai pemanggilan sendMessage, jadi
    // endpoint ini sengaja tidak memakai envelope { success, data }.
    res.status(200).json(await answerMessage(message, {
      links: parseOwnerLinks(getEnv().TELEGRAM_OWNER_LINKS),
      isActiveOwner,
      ask: (profileId, text) => chatService.ask(profileId, text, aiFetch),
      onError: (err) => req.log?.error({ message: err instanceof Error ? err.message : 'tidak diketahui' }, 'balasan Telegram gagal'),
    }));
  },
);

export default router;
