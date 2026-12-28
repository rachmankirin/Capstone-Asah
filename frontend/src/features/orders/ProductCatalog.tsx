import { Minus, Plus } from 'lucide-react';
import Pagination from '../../components/ui/Pagination';
import { getMenuStatus } from '../menu/types/menu.types';
import { formatRupiah, validateCart } from './orders.utils';
import ProductThumb from './ProductThumb';
import QtyInput from './QtyInput';
import { useShowProductImage } from './useShowProductImage';
import { addEntry, describeSplit, entryCapacity, entryQty, type CatalogEntry } from './packageGroups';
import type { CartItem, OrderProduct } from './types/orders.types';
export default function ProductCatalog({ entries, catalog, cart, page, size, onPage, onSize, onQty, disabled, loading, failed }: {
  entries: CatalogEntry[];
  catalog: OrderProduct[];
  cart: CartItem[];
  page: number;
  size: number;
  onPage: (n: number) => void;
  onSize: (n: number) => void;
  onQty: (entry: CatalogEntry, qty: number) => void;
  disabled: boolean;
  loading: boolean;
  failed: boolean;
}) {
  const showImage = useShowProductImage();
  if (loading) return <p role="status" className="py-8 text-center text-sm text-gray-600">Memuat menu...</p>;
  if (failed) return <p className="py-8 text-center text-sm text-gray-600">Menu belum dapat ditampilkan. Gunakan tombol Muat ulang untuk mencoba lagi.</p>;
  const current = Math.min(page, Math.max(1, Math.ceil(entries.length / size)));
  return <>
    <div className="grid gap-3 @min-[420px]:grid-cols-2 @min-[680px]:grid-cols-3">
      {entries.slice((current - 1) * size, current * size).map(entry => {
        const p = entry.variants[0].product;
        const qty = entryQty(cart, entry);
        const canAdd = addEntry(cart, entry, catalog) !== null;
        // Alasan tombol mati, dihitung dari varian pertama.
        const errors = canAdd ? [] : validateCart(
          cart.some(i => i.product_id === p.id)
            ? cart.map(i => i.product_id === p.id ? { ...i, qty: i.qty + 1 } : i)
            : [...cart, { product_id: p.id, qty: 1 }],
          catalog,
        );
        const split = describeSplit(cart, entry);
        const capacity = p.kategori === 'paket' ? entryCapacity(entry) : null;
        const status = p.kategori === 'paket'
          ? (addEntry([], entry, catalog) ? 'available' : 'out_of_stock')
          : getMenuStatus(p);
        const label = status === 'available'
          ? 'Tersedia'
          : status === 'low_stock' ? 'Menipis' : status === 'out_of_stock' ? 'Habis' : 'Tidak tersedia';
        return <article
          key={entry.id}
          className="flex min-w-0 items-center gap-3 rounded-xl border border-gray-200 bg-white p-3 @min-[420px]:flex-col @min-[420px]:items-stretch @min-[420px]:gap-2"
        >
          {showImage && (
            <div className="aspect-[4/3] w-full overflow-hidden rounded-lg">
              <ProductThumb
                key={p.thumbnail_url ?? p.image_url ?? p.id}
                src={p.thumbnail_url ?? p.image_url}
                alt={`Gambar ${entry.nama}`}
                className="h-full w-full"
              />
            </div>
          )}
          <div className="min-w-0 flex-1 space-y-1 @min-[420px]:space-y-2">
          <div className="flex flex-wrap items-start justify-between gap-1">
            <h3 className="text-sm font-semibold">
              {entry.nama}
            </h3>
            <span
              className={`rounded-full px-2 py-1 text-[10px] font-semibold ${status === 'available'
                ? 'bg-green-50 text-green-700'
                : status === 'low_stock' ? 'bg-amber-100 text-amber-800' : 'bg-red-50 text-red-700'}`}
            >
              {label}
            </span>
          </div>
          <p className="font-bold">
            {formatRupiah(p.harga)}
          </p>
          <p className="text-xs text-gray-500">
            {
              p.kategori === 'paket'
                ? (capacity === null ? 'Kapasitas mengikuti komponen' : `Bisa ${capacity} paket`)
                : p.track_stock ? `Stok ${p.lokasi}: ${p.stok ?? '—'}` : 'Tanpa pencatatan stok'
            }
          </p>
          {split && <p className="text-xs font-medium text-gray-700">{split}</p>}
          </div>
          {qty > 0
            ? <div className="flex w-36 shrink-0 items-center justify-between gap-1.5 @min-[420px]:mt-auto @min-[420px]:w-full @min-[420px]:gap-2" role="group" aria-label={`Jumlah ${entry.nama}`}>
              <button
                type="button"
                aria-label={`Kurangi ${entry.nama}`}
                disabled={disabled}
                onClick={() => onQty(entry, qty - 1)}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-gray-200 disabled:opacity-40"
              ><Minus size={16} /></button>
              <QtyInput label={`Jumlah ${entry.nama}`} qty={qty} disabled={disabled} onChange={v => onQty(entry, v)} className="h-11 w-full min-w-0 text-lg" />
              <button
                type="button"
                aria-label={`Tambah ${entry.nama}`}
                title={errors.join('\n')}
                disabled={disabled || !canAdd}
                onClick={() => onQty(entry, qty + 1)}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-brand text-white disabled:bg-gray-200 disabled:text-gray-500"
              ><Plus size={16} /></button>
            </div>
            : <button
              type="button"
              title={errors.join('\n')}
              disabled={disabled || !canAdd}
              onClick={() => onQty(entry, qty + 1)}
              className="flex h-11 w-28 shrink-0 items-center justify-center gap-1 @min-[420px]:mt-auto @min-[420px]:w-full rounded-lg bg-brand px-3 text-sm font-semibold text-white disabled:bg-gray-200 disabled:text-gray-500"
            ><Plus size={15} /> Tambah</button>}
        </article>;
      })}
    </div>
    {!entries.length && <p className="py-8 text-center text-sm text-gray-500">Menu tidak ditemukan.</p>}
    <Pagination
      page={current}
      total={entries.length}
      size={size}
      onPage={onPage}
      onSize={onSize}
      sizeOptions={[6, 12, 24]}
    />
  </>;
}
