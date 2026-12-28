import { useState } from 'react';

// Jumlah bisa langsung diketik. Selama fokus, kotak boleh kosong; setelah
// selesai, isinya kembali ke jumlah yang benar-benar masuk keranjang.
export default function QtyInput({ label, qty, disabled, onChange, className }: {
  label: string;
  qty: number;
  disabled: boolean;
  onChange: (qty: number) => void;
  className: string;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const commit = () => {
    if (draft !== null && draft !== '' && Number(draft) !== qty) onChange(Number(draft));
    setDraft(null);
  };
  return <input
    type="text"
    inputMode="numeric"
    enterKeyHint="done"
    aria-label={label}
    value={draft ?? String(qty)}
    disabled={disabled}
    onFocus={e => {
      setDraft(String(qty));
      e.target.select();
    }}
    onChange={e => setDraft(e.target.value.replace(/\D/g, '').slice(0, 3))}
    onBlur={commit}
    onKeyDown={e => {
      if (e.key === 'Enter') e.currentTarget.blur();
    }}
    className={`rounded-lg border border-gray-200 bg-white text-center font-bold tabular-nums focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20 ${className}`}
  />;
}
