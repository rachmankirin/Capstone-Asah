import { formatRupiah } from './orders.utils';
import type { OrderFees } from './types/orders.types';
// Hanya tampil kalau ada biaya tambahan, supaya pesanan biasa tetap ringkas.
export default function FeeBreakdown({ fees }: { fees: OrderFees }) {
  const rows = [
    { label: 'Pajak resto 10%', value: fees.tax },
    { label: 'Surcharge luar jam 5%', value: fees.surcharge },
    { label: 'Biaya antar', value: fees.delivery },
  ].filter(row => row.value > 0);
  if (!rows.length) return null;
  return <dl className="space-y-1 text-sm text-gray-600">
    {[{ label: 'Subtotal menu', value: fees.subtotal }, ...rows].map(row => <div key={row.label} className="flex justify-between gap-3">
      <dt>{row.label}</dt>
      <dd className="tabular-nums">{formatRupiah(row.value)}</dd>
    </div>)}
  </dl>;
}
