import { createPortal } from 'react-dom';
import { Printer, X } from 'lucide-react';
import FeeBreakdown from './FeeBreakdown';
import { formatRupiah, ORDER_TYPE_LABELS, PAYMENT_LABELS } from './orders.utils';
import type { NotaData } from './nota.utils';

const dateTime = (iso: string) => `${new Date(iso).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })} WIB`;

// Dirender di luar #root supaya saat dicetak hanya nota yang keluar (lihat index.css).
export default function NotaModal({ nota, onClose }: { nota: NotaData; onClose: () => void }) {
  const due = Math.max(0, nota.fees.total - nota.paid);
  const over = Math.max(0, nota.paid - nota.fees.total);
  const row = 'flex justify-between gap-3';
  return createPortal(<div
    className="nota-print fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    aria-label={nota.title}
  >
    <section className="max-h-[90dvh] w-full max-w-sm space-y-3 overflow-y-auto rounded-xl bg-white p-5 text-sm text-gray-900">
      <header className="flex items-start justify-between gap-3">
        <div>
          <p className="font-bold">Madani Fried Chicken</p>
          <h2 className="text-lg font-bold">{nota.title}</h2>
        </div>
        <button type="button" onClick={onClose} aria-label="Tutup" className="print:hidden"><X size={20} /></button>
      </header>
      <div className="space-y-1">
        <p className={row}><span>No.</span><span>{nota.number}</span></p>
        {nota.name && <p className={row}><span>Nama</span><strong className="min-w-0 break-words text-right">{nota.name}</strong></p>}
        <p className={row}><span>{nota.name ? 'Dipesan' : 'Waktu'}</span><span>{dateTime(nota.createdAt)}</span></p>
        {nota.pickupAt && <p className={row}><span>Diambil</span><strong>{dateTime(nota.pickupAt)}</strong></p>}
        <p className={row}><span>Jenis</span><span>{ORDER_TYPE_LABELS[nota.orderType]}</span></p>
      </div>
      <ul className="space-y-2 border-y border-dashed border-gray-300 py-3">
        {nota.items.map((item, index) => <li key={index} className={row}>
          <span>{item.nama}<br /><span className="text-xs text-gray-600">{item.qty} × {formatRupiah(item.harga)}</span></span>
          <span className="shrink-0 tabular-nums">{formatRupiah(item.harga * item.qty)}</span>
        </li>)}
      </ul>
      <FeeBreakdown fees={nota.fees} />
      <p className={`${row} text-base font-bold`}><span>Total</span><span className="tabular-nums">{formatRupiah(nota.fees.total)}</span></p>
      {nota.payments.map((p, index) => <p key={index} className={row}><span>{p.label}{p.method && ` (${PAYMENT_LABELS[p.method]})`}</span><span className="tabular-nums">{formatRupiah(p.amount)}</span></p>)}
      <p className={`${row} font-bold`}><span>{over > 0 ? 'Kelebihan bayar' : due > 0 ? 'Sisa bayar' : 'Status'}</span><span>{over > 0 ? formatRupiah(over) : due > 0 ? formatRupiah(due) : 'LUNAS'}</span></p>
      {nota.estimate && <p className="text-xs text-gray-600">Total mengikuti harga menu di hari pengambilan.</p>}
      <button type="button" onClick={() => window.print()} className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand p-3 font-semibold text-white print:hidden"><Printer size={16} /> Cetak nota</button>
    </section>
  </div>, document.body);
}
