import { useState } from 'react';
import { CalendarPlus } from 'lucide-react';
import { formatRupiah, ORDER_TYPE_LABELS, PAYMENT_LABELS } from './orders.utils';
import { describeSplit, entryQty, type CatalogEntry } from './packageGroups';
import PreorderPaymentForm from './PreorderPaymentForm';
import { daysUntil, needsPreparation, paymentStatus, pickupLabel, preorderFees, preorderPaid, requiredProducts } from './preorders.utils';
import type { OrderProduct, PaymentMethod, Preorder, PreorderRefund, RefundMethod } from './types/orders.types';

const REFUND_METHODS: RefundMethod[] = ['tunai', 'transfer'];

export default function PreorderPanel({ preorders, refunds, entries, catalog, disabled, canProcess, onNew, onEdit, onCancel, onProcess, onPay, onNota }: {
  preorders: Preorder[] | null;
  refunds: PreorderRefund[] | null;
  entries: CatalogEntry[];
  catalog: OrderProduct[];
  disabled: boolean;
  canProcess: boolean;
  onNew: () => void;
  onEdit: (preorder: Preorder) => void;
  onCancel: (preorder: Preorder, reason: string, refundMethod: RefundMethod) => void;
  onProcess: (preorder: Preorder, method: PaymentMethod) => void;
  onPay: (preorder: Preorder, amount: number, method: PaymentMethod) => void;
  onNota: (preorder: Preorder) => void;
}) {
  const [cancelling, setCancelling] = useState('');
  // Kunci memuat jumlah pembayaran, jadi form menutup sendiri setelah tersimpan.
  const [paying, setPaying] = useState('');
  const [reason, setReason] = useState('');
  const [refundMethod, setRefundMethod] = useState<RefundMethod>('tunai');
  const [method, setMethod] = useState<PaymentMethod>('tunai');
  const needs = requiredProducts((preorders ?? []).filter(needsPreparation).flatMap(p => p.items), catalog);
  const button = 'rounded-lg border border-gray-200 px-3 py-2.5 text-sm disabled:opacity-50';
  return <>
    <header className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <p className="text-xs font-bold uppercase text-brand">Pesanan terjadwal</p>
        <h2 className="font-bold">Pesanan untuk tanggal lain</h2>
      </div>
      <button
        type="button"
        disabled={disabled || preorders === null}
        onClick={onNew}
        className="flex items-center gap-2 rounded-lg bg-brand px-3 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
      ><CalendarPlus size={16} /> Catat pesanan</button>
    </header>
    {preorders === null && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">Pesanan terjadwal gagal dimuat. Tekan Muat ulang.</p>}
    {preorders?.length === 0 && <p className="py-6 text-center text-sm text-gray-500">Belum ada pesanan terjadwal.</p>}
    {needs.length > 0 && <div className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
      <p className="font-semibold">Siapkan untuk pesanan sampai 2 hari ke depan</p>
      <p>{needs.map(n => `${n.qty} ${n.nama}`).join(' · ')}</p>
    </div>}
    <div className="grid gap-3 @min-[950px]/orders:grid-cols-2">
      {preorders?.map(p => {
        const fees = preorderFees(p, catalog);
        // Diproses lebih awal berarti stok hari ini yang terpotong.
        const ready = daysUntil(p.pickup_at) <= 0;
        const paid = preorderPaid(p);
        const due = fees ? Math.max(0, fees.total - paid) : 0;
        const status = fees ? paymentStatus(paid, fees.total) : null;
        const payKey = `${p.id}:${p.payments.length}`;
        const lines = entries.filter(e => entryQty(p.items, e) > 0);
        return <article key={p.id} className="space-y-2 rounded-xl border border-gray-200 p-3">
          <div className="flex items-start justify-between gap-3">
            <h3 className="min-w-0 break-words text-sm font-semibold">{p.label}</h3>
            <strong className="shrink-0 text-sm">{fees ? formatRupiah(fees.total) : '—'}</strong>
          </div>
          <p className="text-sm text-gray-700">{pickupLabel(p.pickup_at)} · {ORDER_TYPE_LABELS[p.order_type]}</p>
          <ul className="text-sm">
            {lines.map(e => {
              const split = describeSplit(p.items, e);
              return <li key={e.id}>{entryQty(p.items, e)} {e.nama}{split && <span className="text-gray-500"> ({split})</span>}</li>;
            })}
          </ul>
          {status && <p className="flex flex-wrap items-center gap-2 text-sm">
            <span className={`rounded-full px-2 py-1 text-xs font-semibold ${status === 'Lunas' ? 'bg-green-50 text-green-700' : status === 'DP' ? 'bg-amber-100 text-amber-800' : 'bg-gray-100 text-gray-700'}`}>{status}</span>
            {status === 'DP' && <span>Dibayar {formatRupiah(paid)}, sisa <strong>{formatRupiah(due)}</strong></span>}
            {fees && paid > fees.total && <span className="text-red-700">Kelebihan bayar {formatRupiah(paid - fees.total)}</span>}
          </p>}
          {p.note && <p className="break-words text-xs text-gray-600">Catatan: {p.note}</p>}
          {!fees && <p className="text-xs text-red-700">Ada menu yang sudah tidak dijual. Ubah pesanan dulu sebelum diproses.</p>}
          {!ready && <p className="text-xs text-gray-600">Bisa diproses di hari pengambilan. Kalau diambil lebih cepat, ubah tanggalnya dulu.</p>}
          {cancelling === p.id
            ? <form
              className="space-y-2"
              onSubmit={e => {
                e.preventDefault();
                if (reason.trim().length >= 5) onCancel(p, reason.trim(), refundMethod);
              }}
            >
              {paid > 0 && <div className="space-y-2 rounded-lg bg-amber-50 p-3 text-amber-900">
                <p className="text-sm font-semibold">Kembalikan {formatRupiah(paid)} ke pelanggan</p>
                <label className="block text-xs">Dikembalikan lewat<select value={refundMethod} onChange={e => setRefundMethod(e.target.value as RefundMethod)} className="mt-1 w-full rounded-lg border border-gray-200 bg-white p-3 text-sm text-gray-900">
                  {REFUND_METHODS.map(m => <option key={m} value={m}>{PAYMENT_LABELS[m]}</option>)}
                </select></label>
                <p className="text-xs">Batalkan setelah uangnya benar-benar dikembalikan. Catatannya tidak bisa diubah.</p>
              </div>}
              <label className="block text-xs text-gray-600">Alasan batal (minimal 5 huruf)<input value={reason} onChange={e => setReason(e.target.value)} maxLength={500} className="mt-1 w-full rounded-lg border border-gray-200 p-3 text-sm" /></label>
              <div className="flex gap-2">
                <button type="button" onClick={() => setCancelling('')} className={button}>Kembali</button>
                <button disabled={disabled || reason.trim().length < 5} className={`${button} border-red-200 text-red-700`}>Batalkan pesanan</button>
              </div>
            </form>
            : paying === payKey ? <PreorderPaymentForm due={due} disabled={disabled} onClose={() => setPaying('')} onSubmit={(amount, m) => onPay(p, amount, m)} />
            : <div className="grid grid-cols-2 gap-2">
              <button type="button" disabled={disabled} onClick={() => onEdit(p)} className={button}>Ubah</button>
              <button type="button" disabled={disabled} onClick={() => { setCancelling(p.id); setReason(''); setRefundMethod('tunai'); }} className={button}>Batal</button>
              <button type="button" disabled={!fees} onClick={() => onNota(p)} className={button}>Nota</button>
              {status !== 'Lunas' && <button type="button" disabled={disabled || !fees} onClick={() => setPaying(payKey)} className={button}>Catat bayar</button>}
              {ready && status !== 'Lunas' && <select aria-label={`Metode bayar ${p.label}`} value={method} onChange={e => setMethod(e.target.value as PaymentMethod)} className="min-w-0 rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm">
                {(Object.keys(PAYMENT_LABELS) as PaymentMethod[]).map(m => <option key={m} value={m}>{PAYMENT_LABELS[m]}</option>)}
              </select>}
              {ready && <button type="button" disabled={disabled || !canProcess || !fees} onClick={() => onProcess(p, method)} className={`${button} border-brand font-semibold text-brand`}>{status === 'Lunas' ? 'Serahkan pesanan' : 'Proses'}</button>}
            </div>}
        </article>;
      })}
    </div>
    {refunds === null && <p className="text-xs text-red-700">Catatan pengembalian DP gagal dimuat. Tekan Muat ulang.</p>}
    {!!refunds?.length && <details className="rounded-lg border border-gray-200 p-3 text-sm">
      <summary className="cursor-pointer font-semibold">Pengembalian DP 30 hari terakhir ({refunds.length})</summary>
      <ul className="mt-3 space-y-3">
        {refunds.map(r => <li key={r.id} className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="break-words">{r.label}</p>
            <p className="break-words text-xs text-gray-600">{new Date(r.refunded_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}{r.staff && ` · oleh ${r.staff.nama}`} · {r.cancel_reason}</p>
          </div>
          <p className="shrink-0 text-right"><strong>{formatRupiah(Number(r.refund_amount))}</strong><span className="block text-xs text-gray-600">{PAYMENT_LABELS[r.refund_method]}</span></p>
        </li>)}
      </ul>
    </details>}
    {!canProcess && !!preorders?.length && <p className="text-xs text-gray-600">Pesanan bisa diproses setelah toko dibuka.</p>}
  </>;
}
