import { useState } from 'react';
import { formatRupiah, PAYMENT_LABELS } from './orders.utils';
import type { PaymentMethod } from './types/orders.types';

export default function PreorderPaymentForm({ due, disabled, onClose, onSubmit }: {
  due: number;
  disabled: boolean;
  onClose: () => void;
  onSubmit: (amount: number, method: PaymentMethod) => void;
}) {
  const [kind, setKind] = useState<'dp' | 'lunas'>('dp');
  const [amount, setAmount] = useState('');
  const [method, setMethod] = useState<PaymentMethod>('tunai');
  const value = kind === 'lunas' ? due : Number(amount);
  const valid = value > 0 && value <= due;
  return <form
    className="space-y-3 rounded-lg bg-gray-50 p-3"
    onSubmit={e => {
      e.preventDefault();
      if (valid) onSubmit(value, method);
    }}
  >
    <div className="grid grid-cols-2 gap-2">
      {([['dp', 'DP'], ['lunas', `Lunas ${formatRupiah(due)}`]] as const).map(([id, label]) => <button
        key={id}
        type="button"
        aria-pressed={kind === id}
        onClick={() => setKind(id)}
        className={`rounded-lg border bg-white px-2 py-2.5 text-sm ${kind === id ? 'border-brand font-semibold text-brand' : 'border-gray-200'}`}
      >{label}</button>)}
    </div>
    {kind === 'dp' && <label className="block text-xs text-gray-600">Jumlah DP (Rp)<input inputMode="numeric" value={amount} onChange={e => setAmount(e.target.value.replace(/\D/g, '').slice(0, 9))} className="mt-1 w-full rounded-lg border border-gray-200 bg-white p-3 text-sm" /></label>}
    {kind === 'dp' && Number(amount) > due && <p className="text-xs text-red-700">DP tidak boleh lebih dari sisa {formatRupiah(due)}.</p>}
    <label className="block text-xs text-gray-600">Dibayar dengan<select value={method} onChange={e => setMethod(e.target.value as PaymentMethod)} className="mt-1 w-full rounded-lg border border-gray-200 bg-white p-3 text-sm">
      {(Object.keys(PAYMENT_LABELS) as PaymentMethod[]).map(m => <option key={m} value={m}>{PAYMENT_LABELS[m]}</option>)}
    </select></label>
    <p className="text-xs text-gray-600">Simpan setelah uangnya benar-benar diterima. Pembayaran yang sudah disimpan tidak bisa dihapus.</p>
    <div className="grid grid-cols-2 gap-2">
      <button type="button" onClick={onClose} className="rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm">Kembali</button>
      <button disabled={disabled || !valid} className="rounded-lg bg-brand px-3 py-2.5 text-sm font-semibold text-white disabled:opacity-50">Simpan</button>
    </div>
  </form>;
}
