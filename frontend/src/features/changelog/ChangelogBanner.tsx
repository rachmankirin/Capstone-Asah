import { Megaphone, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useUnreadChangelog } from './useUnreadChangelog';

// Tampil di Dashboard sampai update terbaru dibuka atau ditutup.
export default function ChangelogBanner() {
  const { unread, markRead } = useUnreadChangelog();
  if (!unread) return null;
  return <div className="flex items-center gap-1 rounded-xl border border-gray-200 bg-white pr-2 text-sm text-gray-900">
    <Link to="../changelog" relative="path" className="flex min-w-0 flex-1 items-center gap-3 p-3">
      <Megaphone size={18} className="shrink-0 text-brand" />
      <span>Ada yang baru di aplikasi. <strong className="text-brand">Lihat perubahannya</strong></span>
    </Link>
    <button type="button" onClick={markRead} aria-label="Tutup pemberitahuan" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-gray-500 hover:bg-gray-50">
      <X size={18} />
    </button>
  </div>;
}
