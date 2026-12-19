import { beforeEach, describe, expect, it, vi } from 'vitest';
import request from 'supertest';

const state = vi.hoisted(() => ({
  auth: {} as any,
  admin: {} as any,
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAuth: () => state.auth,
  supabaseAdmin: () => state.admin,
  createIsolatedAuth: () => state.auth,
}));

import { createApp } from '../src/app.js';

const app = createApp();

function setCookieHeader(res: request.Response): string {
  const header = res.headers['set-cookie'];
  return Array.isArray(header) ? header.join('; ') : String(header ?? '');
}

describe('POST /api/v1/auth/logout', () => {
  let signOut: ReturnType<typeof vi.fn>;
  let refreshSession: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    signOut = vi.fn().mockResolvedValue({ data: null, error: null });
    refreshSession = vi.fn().mockResolvedValue({
      data: { session: null },
      error: { message: 'invalid refresh token' },
    });
    state.admin = { auth: { admin: { signOut } } };
    state.auth = { auth: { refreshSession } };
  });

  it('mencabut sesi bearer dan menghapus cookie refresh', async () => {
    const res = await request(app)
      .post('/api/v1/auth/logout')
      .set('Authorization', 'Bearer access-uji')
      .set('Cookie', 'madani_rt=refresh-uji');

    expect(res.status).toBe(200);
    expect(res.body).toEqual({ success: true, data: { logged_out: true } });
    expect(signOut).toHaveBeenCalledWith('access-uji', 'local');

    const cookie = setCookieHeader(res);
    expect(cookie).toContain('madani_rt=');
    expect(cookie).toMatch(/Expires=Thu, 01 Jan 1970 00:00:00 GMT/i);
    expect(cookie).toContain('Path=/api/v1/auth');
    expect(cookie).toContain('HttpOnly');
    expect(cookie).toContain('SameSite=Lax');
  });

  it('dengan cookie saja tetap mencabut sesi dari refresh cookie', async () => {
    refreshSession.mockResolvedValue({
      data: { session: { access_token: 'access-dari-cookie', refresh_token: 'rt-baru', expires_in: 3600, user: { id: 'u1' } } },
      error: null,
    });

    const res = await request(app)
      .post('/api/v1/auth/logout')
      .set('Cookie', 'madani_rt=refresh-uji');

    expect(res.status).toBe(200);
    expect(refreshSession).toHaveBeenCalledWith({ refresh_token: 'refresh-uji' });
    expect(signOut).toHaveBeenCalledWith('access-dari-cookie', 'local');
  });

  it('tetap sukses dan menghapus cookie meski Supabase gagal', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    signOut.mockRejectedValue(new Error('supabase down'));
    refreshSession.mockRejectedValue(new Error('supabase down'));

    const res = await request(app)
      .post('/api/v1/auth/logout')
      .set('Authorization', 'Bearer access-uji')
      .set('Cookie', 'madani_rt=refresh-uji');

    expect(res.status).toBe(200);
    expect(res.body).toEqual({ success: true, data: { logged_out: true } });
    expect(setCookieHeader(res)).toContain('madani_rt=');
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
  });

  it('tanpa token tetap sukses dan menghapus cookie (idempoten)', async () => {
    const res = await request(app).post('/api/v1/auth/logout');

    expect(res.status).toBe(200);
    expect(res.body).toEqual({ success: true, data: { logged_out: true } });
    expect(signOut).not.toHaveBeenCalled();
    expect(refreshSession).not.toHaveBeenCalled();
    expect(setCookieHeader(res)).toContain('madani_rt=');
  });
});
