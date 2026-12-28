import { useCallback, useSyncExternalStore } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { releasesFor } from './changelog.data';

const listeners = new Set<() => void>();
// Cadangan kalau browser memblokir localStorage.
const memory = new Map<string, string>();

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

function read(key: string): string | null {
  try {
    return localStorage.getItem(key) ?? memory.get(key) ?? null;
  } catch {
    return memory.get(key) ?? null;
  }
}

// Status sudah dibaca disimpan per akun di perangkat ini.
export function useUnreadChangelog() {
  const { user } = useAuth();
  const key = `madani_changelog_seen:${user?.id ?? ''}`;
  const latest = user ? releasesFor(user.role)[0]?.date ?? '' : '';
  const seen = useSyncExternalStore(subscribe, () => read(key));
  const markRead = useCallback(() => {
    memory.set(key, latest);
    try {
      localStorage.setItem(key, latest);
    } catch { /* Tersimpan di memori sampai halaman ditutup. */ }
    listeners.forEach(listener => listener());
  }, [key, latest]);
  return { unread: latest !== '' && (seen ?? '') < latest, markRead };
}
