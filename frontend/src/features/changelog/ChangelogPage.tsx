import { useEffect } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { releasesFor } from './changelog.data';
import { useUnreadChangelog } from './useUnreadChangelog';

const formatDate = (date: string) => new Date(`${date}T00:00:00+07:00`)
  .toLocaleDateString('id-ID', { timeZone: 'Asia/Jakarta', day: 'numeric', month: 'long', year: 'numeric' });

export default function ChangelogPage() {
  const { user } = useAuth();
  const { markRead } = useUnreadChangelog();
  useEffect(() => markRead(), [markRead]);
  if (!user) return null;

  return <section className="mx-auto max-w-3xl space-y-4 text-gray-900">
    <header>
      <h1 className="text-2xl font-bold">Yang Baru</h1>
      <p className="mt-1 text-sm text-gray-600">Perubahan terbaru di aplikasi yang berkaitan dengan pekerjaanmu.</p>
    </header>
    {releasesFor(user.role).map(release => <article key={release.date} className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
      <h2 className="text-sm font-semibold text-brand"><time dateTime={release.date}>{formatDate(release.date)}</time></h2>
      <ul className="mt-3 space-y-4">
        {release.items.map(item => <li key={item.title}>
          <h3 className="font-semibold">{item.title}</h3>
          <p className="mt-0.5 text-sm leading-relaxed text-gray-600">{item.description}</p>
        </li>)}
      </ul>
    </article>)}
  </section>;
}
