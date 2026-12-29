import { useState } from 'react';
import { X } from 'lucide-react';
import { calculateChange, formatRupiah, PAYMENT_LABELS } from './orders.utils';
import FeeBreakdown from './FeeBreakdown';
import ProductThumb from './ProductThumb';
import type { CartItem, OrderFees, OrderProduct, PaymentMethod, Transaction } from './types/orders.types';
const CHECK_TEXT = {
  qr: 'Pelanggan memasukkan nominal sendiri. Periksa dana masuk di aplikasi merchant sebelum konfirmasi.',
  transfer: 'Periksa dana masuk di mutasi rekening toko. Jangan hanya melihat bukti transfer dari pelanggan.',
  debit: 'Masukkan nominal di mesin EDC, lalu pastikan struknya menyatakan berhasil.',
};
export default function PaymentModal({ method, total, prepaid, fees, transaction, busy, error, items, catalog, onClose, onCreate, onSettle }: {
  method: PaymentMethod;
  total: number;
  prepaid: number;
  fees: OrderFees | null;
  transaction: Transaction | null;
  busy: boolean;
  error: string;
  items: CartItem[];
  catalog: OrderProduct[];
  onClose: () => void;
  onCreate: () => void;
  onSettle: (result: 'paid' | 'failed', cash?: boolean) => void;
}) {
  const [received, setReceived] = useState('');
  const [verified, setVerified] = useState(false);
  const [cash, setCash] = useState(transaction?.payment_status === 'failed');
  const [missing, setMissing] = useState(false);
  const isCash = method === 'tunai' || cash;
  const change = received.trim() ? calculateChange(total, Number(received)) : null;
  const button = 'rounded-lg bg-brand px-4 py-3 text-sm font-semibold text-white disabled:opacity-50';
  const summary = items.flatMap((item) => {
    const product = catalog.find((entry) => entry.id === item.product_id);
    if (!product) return [];
    return [{
      id: item.product_id,
      nama: product.nama,
      qty: item.qty,
      harga: Number(product.harga),
      imageUrl: product.thumbnail_url ?? product.image_url ?? null,
    }];
  });
  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    aria-label="Pembayaran"
  >
    <section className="max-h-[90dvh] w-full max-w-lg overflow-y-auto rounded-xl bg-white p-5 space-y-4">
      <header className="flex justify-between">
        <div>
          <p className="text-xs font-bold text-brand">PEMBAYARAN</p>
          <h2 className="text-lg font-bold">
            Pembayaran {isCash ? 'tunai' : PAYMENT_LABELS[method]}
          </h2>
        </div>
        <button
          disabled={busy}
          onClick={onClose}
          aria-label="Tutup"
        >
          <X size={20} />
        </button>
      </header>
      <p className="text-3xl font-bold text-brand">
        {formatRupiah(total)}
      </p>
      {transaction && <p className="text-xs text-gray-500">Transaksi {transaction.id.slice(0, 8)}</p>}
      {summary.length > 0 && (
        <section aria-label="Ringkasan pesanan" className="space-y-2 rounded-xl border border-gray-200 bg-gray-50/70 p-3">
          <h3 className="text-sm font-semibold text-gray-900">Pesanan</h3>
          <ul className="max-h-48 space-y-2 overflow-y-auto pr-1">
            {summary.map((item) => (
              <li key={item.id} className="flex items-center gap-3">
                <ProductThumb
                  key={item.imageUrl ?? item.id}
                  src={item.imageUrl}
                  alt={`Gambar ${item.nama}`}
                  className="h-12 w-12 shrink-0 rounded-lg"
                />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-gray-800">{item.nama}</p>
                  <p className="text-xs text-gray-500">{item.qty} × {formatRupiah(item.harga)}</p>
                </div>
                <span className="shrink-0 text-sm font-semibold tabular-nums text-gray-800">
                  {formatRupiah(item.harga * item.qty)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      {fees && <FeeBreakdown fees={fees} />}
      {prepaid > 0 && <p className="rounded-lg bg-gray-50 p-3 text-sm">Total {formatRupiah(total + prepaid)}, sudah dibayar {formatRupiah(prepaid)}. <strong>Sisanya {formatRupiah(total)}.</strong></p>}
      {
        isCash
          ? <>
            <label className="block text-sm">Uang diterima<input
              type="number"
              min="0"
              step="1"
              value={received}
              onChange={e => setReceived(e.target.value)}
              disabled={busy}
              className="mt-1 w-full rounded-lg border p-3"
            /></label>
            <p className="text-sm">Kembalian: <strong>
              {change === null ? '—' : formatRupiah(change)}
            </strong></p>
          </>
          : transaction
            ? <>
              {method === 'qr' && <>
              <img
                src={`${import.meta.env.BASE_URL}qris-madani.png`}
                alt="QRIS resmi Madani"
                onError={() => setMissing(true)}
                className={`mx-auto max-h-56 max-w-full ${missing ? 'hidden' : ''}`}
              />
              {missing
                && <p className="rounded-lg bg-amber-50 p-3 text-sm">Aset QRIS belum tersedia. Gunakan QRIS resmi fisik milik toko.</p>}
              </>}
              <p className="text-sm text-gray-600">{CHECK_TEXT[method]}</p>
              <label className="flex gap-2 text-sm"><input
                type="checkbox"
                checked={verified}
                onChange={e => setVerified(e.target.checked)}
                disabled={busy}
              /> Dana dengan nominal yang benar sudah diterima.</label>
            </>
            : <p className="text-sm text-gray-600">Buat transaksi terlebih dahulu. Stok akan berkurang saat transaksi dibuat, sebelum konfirmasi lunas.</p>
      }
      {error && <p
        role="alert"
        className="text-sm text-red-700"
      >
        {error}
      </p>}
      <div className="flex flex-wrap justify-end gap-2">
        <button
          disabled={busy}
          onClick={onClose}
          className="rounded-lg border px-4 py-2 text-sm"
        >Tutup</button>
        {transaction && !isCash
          && <>
            <button
              disabled={busy}
              onClick={() => onSettle('failed')}
              className="rounded-lg border px-3 py-2 text-sm"
            >Tandai gagal</button>
            <button
              disabled={busy}
              onClick={() => setCash(true)}
              className="rounded-lg border px-3 py-2 text-sm"
            >Ganti tunai</button>
          </>}
        <button
          className={button}
          disabled={busy || (isCash ? change === null : !!transaction && !verified)}
          onClick={() => transaction ? onSettle('paid', isCash) : onCreate()}
        >
          {busy
            ? 'Memproses...'
            : transaction ? 'Konfirmasi lunas' : isCash ? 'Terima pembayaran' : `Buat transaksi ${PAYMENT_LABELS[method]}`}
        </button>
      </div>
    </section>
  </div>;
}
