import { Minus, Plus, ShoppingCart } from 'lucide-react';
import Select from '../../components/ui/Select';
import { formatRupiah, ORDER_TYPE_LABELS, PAYMENT_LABELS, validateCart } from './orders.utils';
import FeeBreakdown from './FeeBreakdown';
import QtyInput from './QtyInput';
import ProductThumb from './ProductThumb';
import { useShowProductImage } from './useShowProductImage';
import { addEntry, describeSplit, entryQty, packageMinimumError, type CatalogEntry } from './packageGroups';
import type { CartItem, OrderFees, OrderProduct, OrderType, PaymentMethod, SalesChannel } from './types/orders.types';
export default function OrderCart({ cart, catalog, entries, fees, note, channel, method, orderType, surcharge, deliveryFee, onOrderType, onSurcharge, onDeliveryFee, onNote, onChannel, onMethod, onQty, onRemoveMissing, disabled, onCheckout }: {
  cart: CartItem[];
  catalog: OrderProduct[];
  entries: CatalogEntry[];
  fees: OrderFees | null;
  note: string;
  channel: SalesChannel;
  method: PaymentMethod;
  orderType: OrderType;
  surcharge: boolean;
  deliveryFee: string;
  onOrderType: (v: OrderType) => void;
  onSurcharge: (v: boolean) => void;
  onDeliveryFee: (v: string) => void;
  onNote: (v: string) => void;
  onChannel: (v: SalesChannel) => void;
  onMethod: (v: PaymentMethod) => void;
  onQty: (entry: CatalogEntry, qty: number) => void;
  onRemoveMissing: (id: string) => void;
  disabled: boolean;
  onCheckout: () => void;
}) {
  const errors = cart.length ? [...validateCart(cart, catalog), packageMinimumError(cart, catalog)].filter(Boolean) : [];
  const showImage = useShowProductImage();
  // Satu baris per menu; paket gabungan tidak dipecah jadi dua baris.
  const rows = [...new Set(cart.map(i => entries.find(e => e.variants.some(v => v.product.id === i.product_id)) ?? i.product_id))];
  return <section className="space-y-4 rounded-xl border border-gray-200 bg-white p-4">
    <header className="flex items-center justify-between">
      <div>
        <p className="text-xs font-bold uppercase text-brand">Keranjang</p>
        <h2 className="font-bold">Pesanan saat ini</h2>
      </div>
      <span className="rounded-full bg-gray-100 px-2 py-1 text-xs">{cart.reduce((n, i) => n + i.qty, 0)} item</span>
    </header>
    {!cart.length
      && <div className="py-8 text-center text-gray-400">
        <ShoppingCart className="mx-auto mb-2" />
        <p className="text-sm">Keranjang masih kosong</p>
      </div>}
    {rows.map(entry => {
      if (typeof entry === 'string') return <div
        key={entry}
        className="flex items-center justify-between gap-2 border-b border-gray-100 pb-3"
      >
        <p className="text-sm font-semibold">Menu tidak tersedia</p>
        <button
          type="button"
          onClick={() => onRemoveMissing(entry)}
          className="rounded border px-3 py-2 text-xs"
        >Hapus</button>
      </div>;
      const p = entry.variants[0].product;
      const qty = entryQty(cart, entry);
      const split = describeSplit(cart, entry);
      return <div
        key={entry.id}
        className="flex flex-wrap items-center gap-2 border-b border-gray-100 pb-3"
      >
        <div className="flex min-w-[90px] flex-1 items-center gap-2">
          {showImage && (
            <ProductThumb
              key={p.thumbnail_url ?? p.image_url ?? entry.id}
              src={p.thumbnail_url ?? p.image_url}
              alt={entry.nama}
              className="h-10 w-10 shrink-0 rounded-lg"
            />
          )}
          <div className="min-w-0">
            <p className="text-sm font-semibold">
              {entry.nama}
            </p>
            {split && <p className="text-xs font-medium text-gray-700">{split}</p>}
            <p className="text-xs text-gray-500">{formatRupiah(entry.harga)} / item</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label={`Kurangi ${entry.nama}`}
            onClick={() => onQty(entry, qty - 1)}
            className="flex h-9 w-9 items-center justify-center rounded border"
          >
            <Minus size={14} />
          </button>
          <QtyInput label={`Jumlah ${entry.nama}`} qty={qty} disabled={disabled} onChange={v => onQty(entry, v)} className="h-9 w-12 text-sm" />
          <button
            type="button"
            aria-label={`Tambah ${entry.nama}`}
            disabled={disabled || addEntry(cart, entry, catalog) === null}
            onClick={() => onQty(entry, qty + 1)}
            className="flex h-9 w-9 items-center justify-center rounded border disabled:opacity-40"
          >
            <Plus size={14} />
          </button>
        </div>
        <span className="text-sm font-bold">
          {formatRupiah(entry.harga * qty)}
        </span>
      </div>;
    })}
    <label className="block text-xs text-gray-600">Catatan<textarea
      value={note}
      onChange={e => onNote(e.target.value)}
      maxLength={500}
      placeholder="Tambah catatan pesanan (opsional)"
      className="mt-1 w-full rounded-lg border border-gray-200 p-3 text-sm"
    /></label>
    <div>
      <p className="mb-1 text-xs text-gray-600">Channel penjualan</p>
      <Select
        label="Channel penjualan"
        value={channel}
        onChange={v => onChannel(v as SalesChannel)}
        options={[{ value: 'offline', label: 'Offline' }, { value: 'whatsapp', label: 'WhatsApp' }, { value: 'ojol', label: 'Ojol' }]}
      />
    </div>
    <div>
      <p className="mb-2 text-xs text-gray-600">Jenis pesanan</p>
      <div className="grid grid-cols-3 gap-2">
        {(Object.keys(ORDER_TYPE_LABELS) as OrderType[]).map(type => <button
          key={type}
          type="button"
          aria-pressed={orderType === type}
          onClick={() => onOrderType(type)}
          className={`rounded-lg border px-2 py-2.5 text-xs ${orderType === type ? 'border-brand bg-brand-soft font-semibold text-brand' : 'border-gray-200'}`}
        >
          {ORDER_TYPE_LABELS[type]}
        </button>)}
      </div>
    </div>
    {orderType === 'antar' && <label className="block text-xs text-gray-600">Biaya antar (Rp)<input
      type="text"
      inputMode="numeric"
      value={deliveryFee}
      onChange={e => onDeliveryFee(e.target.value.replace(/\D/g, '').slice(0, 6))}
      placeholder="0 kalau gratis"
      className="mt-1 w-full rounded-lg border border-gray-200 p-3 text-sm"
    /></label>}
    <label className="flex items-center gap-2 text-sm text-gray-700"><input
      type="checkbox"
      checked={surcharge}
      onChange={e => onSurcharge(e.target.checked)}
      className="h-5 w-5"
    /> Surcharge luar jam 07.00–20.00 (5%)</label>
    {fees && <FeeBreakdown fees={fees} />}
    <div className="flex justify-between">
      <span className="text-sm text-gray-500">Total</span>
      <strong className="text-xl text-brand">
        {fees === null ? '—' : formatRupiah(fees.total)}
      </strong>
    </div>
    <div>
      <p className="mb-2 text-xs text-gray-600">Bayar</p>
      <div className="grid grid-cols-2 gap-2">
        {(Object.keys(PAYMENT_LABELS) as PaymentMethod[]).map(m => <button
          key={m}
          type="button"
          aria-pressed={method === m}
          onClick={() => onMethod(m)}
          className={`rounded-lg border p-2 text-sm ${method === m ? 'border-brand bg-brand-soft font-semibold text-brand' : 'border-gray-200'}`}
        >
          {PAYMENT_LABELS[m]}
        </button>)}
      </div>
    </div>
    {errors.map(e => <p
      key={e}
      className="text-xs text-red-700"
    >
      {e}
    </p>)}
    <button
      type="button"
      onClick={onCheckout}
      disabled={disabled || !cart.length || fees === null || errors.length > 0}
      className="w-full rounded-lg bg-brand p-3 text-sm font-semibold text-white disabled:opacity-50"
    >Proses pesanan</button>
  </section>;
}
