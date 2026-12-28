import { useState } from 'react';
import { Plus, Trash2, X } from 'lucide-react';
import FeeBreakdown from './FeeBreakdown';
import { calculateCartTotal, calculateFees, formatRupiah, isOutsideNormalHours, ORDER_TYPE_LABELS, wibDate } from './orders.utils';
import { entryQty, packageMinimumError, splitQty, type CatalogEntry } from './packageGroups';
import type { OrderProduct, OrderType, Preorder, PreorderInput, SalesChannel } from './types/orders.types';

const field = 'mt-1 w-full rounded-lg border border-gray-200 bg-white p-3 text-sm';
const wibTime = (iso: string) => new Date(iso).toLocaleTimeString('en-GB', { timeZone: 'Asia/Jakarta', hour: '2-digit', minute: '2-digit' });

export default function PreorderForm({ preorder, entries, catalog, busy, error, onClose, onSubmit }: {
  preorder: Preorder | null;
  entries: CatalogEntry[];
  catalog: OrderProduct[];
  busy: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (input: PreorderInput) => void;
}) {
  const [label, setLabel] = useState(preorder?.label ?? '');
  const [date, setDate] = useState(preorder ? wibDate(new Date(preorder.pickup_at)) : '');
  const [time, setTime] = useState(preorder ? wibTime(preorder.pickup_at) : '');
  const [rows, setRows] = useState<{ entryId: string; qty: string }[]>(() => {
    const saved = preorder
      ? entries.filter(e => entryQty(preorder.items, e) > 0).map(e => ({ entryId: e.id, qty: String(entryQty(preorder.items, e)) }))
      : [];
    return saved.length ? saved : [{ entryId: '', qty: '' }];
  });
  const [channel, setChannel] = useState<SalesChannel>(preorder?.channel ?? 'offline');
  const [type, setType] = useState<OrderType>(preorder?.order_type ?? 'bawa_pulang');
  const [delivery, setDelivery] = useState(preorder ? String(Number(preorder.delivery_fee) || '') : '');
  const [surchargeChoice, setSurchargeChoice] = useState<boolean | null>(preorder?.surcharge ?? null);
  const [note, setNote] = useState(preorder?.note ?? '');

  const today = wibDate();
  const pickup = date && time ? new Date(`${date}T${time}:00+07:00`) : null;
  const surcharge = surchargeChoice ?? (pickup !== null && isOutsideNormalHours(pickup));
  const missing = preorder?.items.some(i => !catalog.some(p => p.id === i.product_id)) ?? false;
  const filled = rows.filter(r => r.entryId && Number(r.qty) > 0);
  // Untuk pesanan hari ini, pembagian potongan mengikuti stok yang ada.
  const items = filled.flatMap(r => {
    const entry = entries.find(e => e.id === r.entryId);
    return entry ? splitQty(entry, Number(r.qty), date === today) : [];
  });
  const fees = calculateFees(calculateCartTotal(items, catalog), type, surcharge, Number(delivery));
  const problem = label.trim().length < 2 ? 'Isi nama pesanan.'
    : !pickup ? 'Isi tanggal dan jam ambil.'
      : date < today ? 'Tanggal ambil sudah lewat.'
        : !filled.length || filled.length !== rows.length ? 'Lengkapi menu dan jumlahnya.'
          : packageMinimumError(items, catalog);
  const setRow = (index: number, change: Partial<{ entryId: string; qty: string }>) =>
    setRows(old => old.map((r, i) => i === index ? { ...r, ...change } : r));

  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    aria-label="Pesanan terjadwal"
  >
    <form
      onSubmit={e => {
        e.preventDefault();
        if (busy || problem || !pickup) return;
        onSubmit({
          label: label.trim(),
          pickup_at: pickup.toISOString(),
          channel,
          order_type: type,
          surcharge,
          delivery_fee: type === 'antar' ? Number(delivery) : 0,
          items,
          note: note.trim() || null,
        });
      }}
      className="max-h-[90dvh] w-full max-w-lg space-y-4 overflow-y-auto rounded-xl bg-white p-5"
    >
      <header className="flex justify-between">
        <h2 className="text-lg font-bold">{preorder ? 'Ubah pesanan terjadwal' : 'Pesanan untuk tanggal lain'}</h2>
        <button type="button" disabled={busy} onClick={onClose} aria-label="Tutup"><X size={20} /></button>
      </header>
      <p className="rounded-lg bg-gray-50 p-3 text-sm text-gray-700">Stok belum berkurang saat pesanan disimpan. Stok dipotong saat pesanan diproses di hari pengambilan.</p>
      <label className="block text-sm">Nama pesanan<input value={label} onChange={e => setLabel(e.target.value)} maxLength={100} placeholder="mis. Acara sekolah" className={field} /></label>
      <div className="grid grid-cols-2 gap-3">
        <label className="block min-w-0 text-sm">Tanggal ambil<input type="date" min={today} value={date} onChange={e => setDate(e.target.value)} className={field} /></label>
        <label className="block min-w-0 text-sm">Jam ambil<input type="time" value={time} onChange={e => setTime(e.target.value)} className={field} /></label>
      </div>
      <fieldset className="space-y-2">
        <legend className="text-sm">Menu</legend>
        {missing && <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Ada menu di pesanan ini yang sudah tidak dijual. Pilih penggantinya sebelum menyimpan.</p>}
        {rows.map((row, index) => <div key={index} className="flex items-center gap-2">
          <select
            aria-label={`Menu ${index + 1}`}
            value={row.entryId}
            onChange={e => setRow(index, { entryId: e.target.value })}
            className="min-w-0 flex-1 rounded-lg border border-gray-200 bg-white p-3 text-sm"
          >
            <option value="">Pilih menu</option>
            {entries.filter(e => e.id === row.entryId || !rows.some(r => r.entryId === e.id)).map(e => <option key={e.id} value={e.id}>{e.nama}</option>)}
          </select>
          <input
            aria-label={`Jumlah ${index + 1}`}
            inputMode="numeric"
            value={row.qty}
            onChange={e => setRow(index, { qty: e.target.value.replace(/\D/g, '').slice(0, 3) })}
            placeholder="Jumlah"
            className="w-20 rounded-lg border border-gray-200 p-3 text-sm"
          />
          <button
            type="button"
            aria-label={`Hapus menu ${index + 1}`}
            disabled={rows.length === 1}
            onClick={() => setRows(old => old.filter((_, i) => i !== index))}
            className="p-2 text-gray-600 disabled:opacity-30"
          ><Trash2 size={18} /></button>
        </div>)}
        <button
          type="button"
          onClick={() => setRows(old => [...old, { entryId: '', qty: '' }])}
          className="flex items-center gap-1 rounded-lg border border-gray-200 px-3 py-2 text-sm"
        ><Plus size={15} /> Tambah menu</button>
      </fieldset>
      <div className="grid grid-cols-2 gap-3">
        <label className="block min-w-0 text-sm">Jenis pesanan<select value={type} onChange={e => setType(e.target.value as OrderType)} className={field}>
          {(Object.keys(ORDER_TYPE_LABELS) as OrderType[]).map(t => <option key={t} value={t}>{ORDER_TYPE_LABELS[t]}</option>)}
        </select></label>
        <label className="block min-w-0 text-sm">Dipesan lewat<select value={channel} onChange={e => setChannel(e.target.value as SalesChannel)} className={field}>
          <option value="offline">Offline</option>
          <option value="whatsapp">WhatsApp</option>
        </select></label>
      </div>
      {type === 'antar' && <label className="block text-sm">Biaya antar (Rp)<input inputMode="numeric" value={delivery} onChange={e => setDelivery(e.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="0 kalau gratis" className={field} /></label>}
      <label className="flex items-center gap-2 text-sm text-gray-700"><input type="checkbox" checked={surcharge} onChange={e => setSurchargeChoice(e.target.checked)} className="h-5 w-5" /> Surcharge luar jam 07.00–20.00 (5%)</label>
      <label className="block text-sm">Catatan<textarea value={note} onChange={e => setNote(e.target.value)} maxLength={300} className={field} /></label>
      <FeeBreakdown fees={fees} />
      <div className="flex justify-between"><span className="text-sm text-gray-500">Perkiraan total</span><strong className="text-xl text-brand">{formatRupiah(fees.total)}</strong></div>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      {problem && <p className="text-xs text-gray-600">{problem}</p>}
      <button disabled={busy || !!problem} className="w-full rounded-lg bg-brand p-3 text-sm font-semibold text-white disabled:opacity-50">{busy ? 'Menyimpan...' : 'Simpan pesanan'}</button>
    </form>
  </div>;
}
