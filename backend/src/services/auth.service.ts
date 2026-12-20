import { AppError } from '../lib/errors.js';
import {
  assertNotLocked,
  clearAttempts,
  recordFailure,
} from '../lib/loginThrottle.js';
import { supabaseAdmin, supabaseAuth, createIsolatedAuth } from '../lib/supabase.js';
import type { AuthRole } from '../middleware/auth.js';

export interface LoginResult {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: 'bearer';
  user: { id: string; nama: string; role: AuthRole };
}

export async function login(email: string, password: string): Promise<LoginResult> {
  // A07: brute-force per-akun — tolak sebelum menyentuh Supabase Auth.
  assertNotLocked(email);

  const { data, error } = await supabaseAuth().auth.signInWithPassword({ email, password });
  if (error || !data.session || !data.user) {
    recordFailure(email);
    throw new AppError('UNAUTHORIZED', 'Email atau password salah');
  }

  const { data: profile, error: profileErr } = await supabaseAdmin()
    .from('profiles')
    .select('id, nama, role, is_active')
    .eq('id', data.user.id)
    .maybeSingle();
  if (profileErr) throw profileErr;
  if (!profile) {
    throw new AppError('UNAUTHORIZED', 'Profil tidak ditemukan');
  }

  const typed = profile as { id: string; nama: string; role: AuthRole; is_active: boolean };
  if (!typed.is_active) {
    throw new AppError('UNAUTHORIZED', 'Akun dinonaktifkan');
  }

  clearAttempts(email);

  return {
    access_token: data.session.access_token,
    refresh_token: data.session.refresh_token,
    expires_in: data.session.expires_in ?? 3600,
    token_type: 'bearer',
    user: { id: typed.id, nama: typed.nama, role: typed.role },
  };
}

export async function refresh(refreshToken: string) {
  const { data, error } = await createIsolatedAuth().auth.refreshSession({ refresh_token: refreshToken });
  if (error || !data.session) {
    throw new AppError('UNAUTHORIZED', 'Refresh token tidak valid');
  }

  // A07: akun nonaktif tidak boleh mendapat token baru.
  const { data: profile, error: profileErr } = await supabaseAdmin()
    .from('profiles')
    .select('is_active')
    .eq('id', data.session.user.id)
    .maybeSingle();
  if (profileErr) throw profileErr;
  if (!profile) {
    throw new AppError('UNAUTHORIZED', 'Profil tidak ditemukan');
  }

  const typed = profile as { is_active: boolean };
  if (!typed.is_active) {
    throw new AppError('UNAUTHORIZED', 'Akun dinonaktifkan');
  }

  return {
    access_token: data.session.access_token,
    refresh_token: data.session.refresh_token,
    expires_in: data.session.expires_in ?? 3600,
    token_type: 'bearer' as const,
  };
}

function warnRevokeFailure(error: unknown): void {
  const detail = (error ?? {}) as { code?: unknown; status?: unknown; name?: unknown };
  console.warn('[auth.logout] gagal mencabut sesi Supabase', {
    code: typeof detail.code === 'string' ? detail.code : null,
    status: typeof detail.status === 'number' ? detail.status : null,
    name: typeof detail.name === 'string' ? detail.name : 'Error',
  });
}

async function revokeAccessToken(accessToken: string | undefined): Promise<void> {
  if (!accessToken) return;
  try {
    const { error } = await supabaseAdmin().auth.admin.signOut(accessToken, 'local');
    if (error) warnRevokeFailure(error);
  } catch (error) {
    // Token bisa saja sudah kedaluwarsa/dicabut; logout tetap idempoten.
    warnRevokeFailure(error);
  }
}

// FS-05: logout harus mencabut sesi refresh di server, bukan hanya menghapus
// token di browser. Access token stateless tetap berlaku sampai kedaluwarsa;
// refresh token tidak bisa dipakai lagi setelah sesi Supabase dicabut.
export async function logout(accessToken?: string, refreshToken?: string) {
  await revokeAccessToken(accessToken);
  if (refreshToken) {
    try {
      const { data, error } = await createIsolatedAuth().auth.refreshSession({ refresh_token: refreshToken });
      if (!error && data.session?.access_token) {
        await revokeAccessToken(data.session.access_token);
      }
    } catch {
      // Sesi cookie mungkin sudah tercabut bersama access token di atas.
    }
  }
  return { logged_out: true };
}

export async function me(userId: string) {
  const { data: profile, error } = await supabaseAdmin()
    .from('profiles')
    .select('id, nama, role, is_active')
    .eq('id', userId)
    .maybeSingle();
  if (error) throw error;
  if (!profile) {
    throw new AppError('UNAUTHORIZED', 'Profil tidak ditemukan');
  }
  const typed = profile as { id: string; nama: string; role: AuthRole; is_active: boolean };
  return { id: typed.id, nama: typed.nama, role: typed.role, is_active: typed.is_active };
}

export async function changePassword(userId: string, currentPassword: string, newPassword: string) {
  const admin = supabaseAdmin();
  const { data, error } = await admin.auth.admin.getUserById(userId);
  if (error) throw error;
  if (!data.user?.email) throw new AppError('NOT_FOUND', 'Email akun tidak ditemukan');
  const client = createIsolatedAuth();
  const verified = await client.auth.signInWithPassword({ email: data.user.email, password: currentPassword });
  if (verified.error || verified.data.user?.id !== userId || !verified.data.session) {
    throw new AppError('VALIDATION_ERROR', 'Kata sandi lama salah atau verifikasi gagal');
  }
  try {
    const result = await client.auth.updateUser({ password: newPassword });
    if (result.error) throw new AppError('VALIDATION_ERROR', result.error.message);
    return { updated: true };
  } finally {
    await client.auth.signOut({ scope: 'local' }).catch(() => undefined);
  }
}