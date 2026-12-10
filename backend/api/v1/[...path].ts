/**
 * Entry point Vercel Functions untuk backend Express.
 *
 * Vercel memasang project ini dengan rootDirectory `backend/`, sehingga file
 * catch-all ini menangkap seluruh request `/api/v1/*` dan meneruskannya ke
 * aplikasi Express yang sama dengan server lokal (`createApp`).
 *
 * Catatan perilaku Vercel Node runtime:
 * - Body JSON sudah di-parse oleh runtime; set `_body` agar `express.json()`
 *   tidak membaca ulang stream yang sudah habis.
 * - URL dinormalisasi ke prefix `/api/v1` bila runtime memberikannya tanpa
 *   prefix, supaya router Express tetap sama dengan `app.ts`.
 */
import type { IncomingMessage, ServerResponse } from 'node:http';

import { createApp } from '../../src/app.js';

const app = createApp();

type VercelRequest = IncomingMessage & { body?: unknown; _body?: boolean };

export default function handler(req: VercelRequest, res: ServerResponse): void {
  if (req.body !== undefined) req._body = true;

  if (!req.url?.startsWith('/api/v1')) {
    req.url = `/api/v1${req.url ?? '/'}`;
  }

  (app as unknown as (request: IncomingMessage, response: ServerResponse) => void)(req, res);
}
