/**
 * Entry point Vercel Functions untuk backend Express.
 *
 * Project memakai rootDirectory `backend/` dan rewrite di `vercel.json`:
 * setiap request /api/* diteruskan ke fungsi ini dengan path asli dibawa
 * lewat query `original=/api/...`. Vercel Functions di repo ini tidak
 * mendukung catch-all multi-segmen (`[...path]` hanya cocok satu segmen),
 * jadi pola rewrite ini yang dipakai.
 *
 * Catatan perilaku Vercel Node runtime:
 * - Body JSON sudah di-parse oleh runtime; set `_body` agar `express.json()`
 *   tidak membaca ulang stream yang sudah habis.
 * - URL dinormalisasi ke prefix `/api/v1` bila runtime/pemanggil tidak
 *   membawanya, supaya router Express tetap sama dengan `app.ts`.
 */
import type { IncomingMessage, ServerResponse } from 'node:http';

import { createApp } from '../src/app.js';

const app = createApp();

type VercelRequest = IncomingMessage & { body?: unknown; _body?: boolean };

export default function handler(req: VercelRequest, res: ServerResponse): void {
  if (req.body !== undefined) req._body = true;

  const raw = req.url ?? '/';
  const queryIndex = raw.indexOf('?');
  const params = new URLSearchParams(queryIndex >= 0 ? raw.slice(queryIndex + 1) : '');
  const original = params.get('original');

  if (original) {
    req.url = original;
  } else if (!raw.startsWith('/api/v1')) {
    req.url = `/api/v1${raw.startsWith('/') ? raw : `/${raw}`}`;
  }

  (app as unknown as (request: IncomingMessage, response: ServerResponse) => void)(req, res);
}
