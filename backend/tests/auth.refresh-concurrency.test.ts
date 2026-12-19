import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { createClient } from '@supabase/supabase-js';

const state = vi.hoisted(() => ({
  url: '',
  sharedClient: null as ReturnType<typeof createClient> | null,
  admin: null as unknown,
  refreshRequests: [] as string[],
}));

vi.mock('../src/lib/supabase.js', async () => {
  const { createClient: create } = await import('@supabase/supabase-js');
  return {
    supabaseAuth: () => state.sharedClient,
    supabaseAdmin: () => state.admin,
    createIsolatedAuth: () => create(state.url, 'anon-key', {
      auth: { persistSession: false, autoRefreshToken: false },
    }),
  };
});

import * as authService from '../src/services/auth.service.js';

let server: Server;

beforeAll(async () => {
  server = createServer((req, res) => {
    const url = new URL(req.url ?? '/', 'http://127.0.0.1');
    if (req.method !== 'POST' || url.pathname !== '/auth/v1/token' || url.searchParams.get('grant_type') !== 'refresh_token') {
      res.writeHead(404, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ msg: 'not found' }));
      return;
    }

    const chunks: Buffer[] = [];
    req.on('data', (chunk: Buffer) => chunks.push(chunk));
    req.on('end', () => {
      const body = JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}') as { refresh_token?: string };
      const token = String(body.refresh_token ?? '');
      state.refreshRequests.push(token);
      const isOwner = token === 'rt-owner';
      const id = isOwner ? 'owner-id' : 'kasir-id';
      const delay = isOwner ? 80 : 120;
      setTimeout(() => {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          access_token: isOwner ? 'at-owner' : 'at-kasir',
          refresh_token: isOwner ? 'rt-owner-baru' : 'rt-kasir-baru',
          expires_in: 3600,
          token_type: 'bearer',
          user: {
            id,
            aud: 'authenticated',
            role: 'authenticated',
            email: `${id}@madani.local`,
            app_metadata: {},
            user_metadata: {},
            created_at: '2026-01-01T00:00:00Z',
          },
        }));
      }, delay);
    });
  });

  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  const address = server.address() as AddressInfo;
  state.url = `http://127.0.0.1:${address.port}`;
  state.sharedClient = createClient(state.url, 'anon-key', {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  state.admin = {
    from: () => ({
      select: () => ({
        eq: () => ({
          maybeSingle: async () => ({ data: { is_active: true }, error: null }),
        }),
      }),
    }),
  };
});

afterAll(async () => {
  server.closeAllConnections();
  await new Promise<void>((resolve) => server.close(() => resolve()));
});

describe('auth.service refresh isolation', () => {
  it('dua refresh bersamaan dengan token berbeda menghasilkan dua sesi berbeda', async () => {
    state.refreshRequests.length = 0;

    const [owner, kasir] = await Promise.all([
      authService.refresh('rt-owner'),
      authService.refresh('rt-kasir'),
    ]);

    expect(owner).toMatchObject({ access_token: 'at-owner', refresh_token: 'rt-owner-baru' });
    expect(kasir).toMatchObject({ access_token: 'at-kasir', refresh_token: 'rt-kasir-baru' });
    expect([...state.refreshRequests].sort()).toEqual(['rt-kasir', 'rt-owner']);
  });
});
