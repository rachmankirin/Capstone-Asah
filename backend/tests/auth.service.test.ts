import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({
  auth: {} as any,
  admin: {} as any,
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAuth: () => state.auth,
  supabaseAdmin: () => state.admin,
  createIsolatedAuth: () => state.auth,
}));

import * as authService from '../src/services/auth.service.js';

function mockProfile(profile: Record<string, unknown> | null) {
  state.auth = {
    auth: { signInWithPassword: vi.fn() },
  };
  state.admin = {
    from: vi.fn().mockReturnValue({
      select: vi.fn().mockReturnValue({
        eq: vi.fn().mockReturnValue({
          maybeSingle: vi.fn().mockResolvedValue({ data: profile, error: null }),
        }),
      }),
    }),
  };
}

describe('auth.service', () => {
  beforeEach(() => {
    state.auth = {};
    state.admin = {};
  });

  it('login sukses mengembalikan token dan profil', async () => {
    mockProfile({ id: 'u1', nama: 'Owner Uji', role: 'owner', is_active: true });
    state.auth.auth.signInWithPassword.mockResolvedValue({
      data: {
        user: { id: 'u1' },
        session: { access_token: 'at', refresh_token: 'rt', expires_in: 3600 },
      },
      error: null,
    });

    const result = await authService.login('owner@madani.local', 'passwordku');
    expect(result.access_token).toBe('at');
    expect(result.refresh_token).toBe('rt');
    expect(result.token_type).toBe('bearer');
    expect(result.user).toMatchObject({ id: 'u1', nama: 'Owner Uji', role: 'owner' });
  });

  it('login kredensial salah ditolak 401', async () => {
    mockProfile(null);
    state.auth.auth.signInWithPassword.mockResolvedValue({
      data: { user: null, session: null },
      error: { message: 'Invalid login credentials' },
    });

    await expect(authService.login('x@x.local', 'passwordku')).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
    });
  });

  it('login akun nonaktif ditolak 401', async () => {
    mockProfile({ id: 'u1', nama: 'Mantan', role: 'kasir', is_active: false });
    state.auth.auth.signInWithPassword.mockResolvedValue({
      data: { user: { id: 'u1' }, session: { access_token: 'at', refresh_token: 'rt', expires_in: 3600 } },
      error: null,
    });

    await expect(authService.login('x@x.local', 'passwordku')).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
      message: 'Akun dinonaktifkan',
    });
  });

  it('me mengembalikan profil', async () => {
    mockProfile({ id: 'u1', nama: 'Owner Uji', role: 'owner', is_active: true });
    const result = await authService.me('u1');
    expect(result).toMatchObject({ id: 'u1', role: 'owner', is_active: true });
  });

  it('refresh akun nonaktif ditolak 401', async () => {
    state.auth = {
      auth: {
        refreshSession: vi.fn().mockResolvedValue({
          data: {
            session: {
              access_token: 'at',
              refresh_token: 'rt',
              expires_in: 3600,
              user: { id: 'u1' },
            },
          },
          error: null,
        }),
      },
    };
    state.admin = {
      from: vi.fn().mockReturnValue({
        select: vi.fn().mockReturnValue({
          eq: vi.fn().mockReturnValue({
            maybeSingle: vi.fn().mockResolvedValue({
              data: { is_active: false },
              error: null,
            }),
          }),
        }),
      }),
    };

    await expect(authService.refresh('refresh-token-uji')).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
      message: 'Akun dinonaktifkan',
    });
  });

  it('logout mencabut sesi bearer dan sesi cookie', async () => {
    const signOut = vi.fn().mockResolvedValue({ data: null, error: null });
    const refreshSession = vi.fn().mockResolvedValue({
      data: { session: { access_token: 'at-cookie', refresh_token: 'rt-baru', expires_in: 3600, user: { id: 'u1' } } },
      error: null,
    });
    state.admin = { auth: { admin: { signOut } } };
    state.auth = { auth: { refreshSession } };

    const result = await authService.logout('at-bearer', 'rt-cookie');

    expect(result).toEqual({ logged_out: true });
    expect(signOut).toHaveBeenNthCalledWith(1, 'at-bearer', 'local');
    expect(refreshSession).toHaveBeenCalledWith({ refresh_token: 'rt-cookie' });
    expect(signOut).toHaveBeenNthCalledWith(2, 'at-cookie', 'local');
  });

  it('logout dengan cookie saja mencabut sesi hasil refresh cookie', async () => {
    const signOut = vi.fn().mockResolvedValue({ data: null, error: null });
    const refreshSession = vi.fn().mockResolvedValue({
      data: { session: { access_token: 'at-cookie', refresh_token: 'rt-baru', expires_in: 3600, user: { id: 'u1' } } },
      error: null,
    });
    state.admin = { auth: { admin: { signOut } } };
    state.auth = { auth: { refreshSession } };

    await authService.logout(undefined, 'rt-cookie');

    expect(refreshSession).toHaveBeenCalledWith({ refresh_token: 'rt-cookie' });
    expect(signOut).toHaveBeenCalledWith('at-cookie', 'local');
  });

  it('logout tetap sukses saat sesi sudah tidak valid atau Supabase gagal', async () => {
    const signOut = vi.fn().mockRejectedValue(new Error('session not found'));
    const refreshSession = vi.fn().mockRejectedValue(new Error('refresh token invalid'));
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    state.admin = { auth: { admin: { signOut } } };
    state.auth = { auth: { refreshSession } };

    await expect(authService.logout('at-kedaluwarsa', 'rt-lama')).resolves.toEqual({ logged_out: true });
    expect(signOut).toHaveBeenCalledWith('at-kedaluwarsa', 'local');
    expect(warn).toHaveBeenCalled();
    const logged = JSON.stringify(warn.mock.calls);
    expect(logged).not.toContain('at-kedaluwarsa');
    expect(logged).not.toContain('rt-lama');
    warn.mockRestore();
  });

  it('logout dengan bearer kedaluwarsa tetap mencabut sesi dari cookie', async () => {
    const signOut = vi.fn()
      .mockResolvedValueOnce({ data: null, error: { code: 'session_not_found', status: 403 } })
      .mockResolvedValueOnce({ data: null, error: null });
    const refreshSession = vi.fn().mockResolvedValue({
      data: { session: { access_token: 'at-cookie', refresh_token: 'rt-baru', expires_in: 3600, user: { id: 'u1' } } },
      error: null,
    });
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    state.admin = { auth: { admin: { signOut } } };
    state.auth = { auth: { refreshSession } };

    await expect(authService.logout('at-kedaluwarsa', 'rt-cookie')).resolves.toEqual({ logged_out: true });
    expect(signOut).toHaveBeenNthCalledWith(1, 'at-kedaluwarsa', 'local');
    expect(signOut).toHaveBeenNthCalledWith(2, 'at-cookie', 'local');
    expect(warn).toHaveBeenCalledTimes(1);
    expect(JSON.stringify(warn.mock.calls)).not.toContain('at-kedaluwarsa');
    warn.mockRestore();
  });

  it('logout tanpa token mengembalikan sukses tanpa memanggil Supabase', async () => {
    const signOut = vi.fn();
    const refreshSession = vi.fn();
    state.admin = { auth: { admin: { signOut } } };
    state.auth = { auth: { refreshSession } };

    await expect(authService.logout()).resolves.toEqual({ logged_out: true });
    expect(signOut).not.toHaveBeenCalled();
    expect(refreshSession).not.toHaveBeenCalled();
  });

  it('refresh akun aktif sukses', async () => {
    state.auth = {
      auth: {
        refreshSession: vi.fn().mockResolvedValue({
          data: {
            session: {
              access_token: 'at-baru',
              refresh_token: 'rt-baru',
              expires_in: 3600,
              user: { id: 'u1' },
            },
          },
          error: null,
        }),
      },
    };
    state.admin = {
      from: vi.fn().mockReturnValue({
        select: vi.fn().mockReturnValue({
          eq: vi.fn().mockReturnValue({
            maybeSingle: vi.fn().mockResolvedValue({
              data: { is_active: true },
              error: null,
            }),
          }),
        }),
      }),
    };

    const result = await authService.refresh('refresh-token-uji');
    expect(result.access_token).toBe('at-baru');
    expect(result.token_type).toBe('bearer');
  });
});
