import { useSyncExternalStore } from 'react';

const QUERY = '(min-width: 640px)';

function subscribe(callback: () => void) {
  const media = window.matchMedia(QUERY);
  media.addEventListener('change', callback);
  return () => media.removeEventListener('change', callback);
}

function getSnapshot() {
  return window.matchMedia(QUERY).matches;
}

function getServerSnapshot() {
  return true;
}

export function useShowProductImage() {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
