import DeleteConfirmModal from './DeleteConfirmModal';

import { useEffect, useRef, useState } from 'react';
import type { ChangeEvent, FormEvent } from 'react';

import {
  X,
  Minus,
  Plus,
  Info,
  LoaderCircle,
  AlertCircle,
  Image as ImageIcon,
  Trash2,
} from 'lucide-react';

import {
  CATEGORY_LABELS,
  UNIT_LABELS,
} from './types/menu.types';

import type {
  MenuProduct,
  MenuCategory,
  MenuUnit,
} from './types/menu.types';

interface MenuModalProps {
  product: MenuProduct | null;
  products: MenuProduct[];
  onClose: () => void;
  onSave: (product: MenuProduct, image?: File | null, removeImage?: boolean) => Promise<void>;
  onDelete: (product: MenuProduct) => Promise<void>;
}

const inputClass = `
  h-11 w-full rounded-lg border border-gray-200
  bg-white px-3 text-sm outline-none
  focus:border-brand focus:ring-2 focus:ring-brand/10
  disabled:bg-gray-100 disabled:cursor-not-allowed
`;

export default function MenuModal({
  product,
  products,
  onClose,
  onSave,
  onDelete,
}: MenuModalProps) {
  const [nama, setNama] = useState(
    product?.nama ?? '',
  );

  const [kategori, setKategori] =
    useState<MenuCategory>(
      product?.kategori ?? 'potongan_ayam',
    );

  const [unit, setUnit] = useState<MenuUnit>(
    product?.unit ?? 'potong',
  );

  const [harga, setHarga] = useState(
    product ? String(product.harga) : '',
  );

  const [hargaOjol, setHargaOjol] = useState(
    product?.harga_ojol == null ? '' : String(product.harga_ojol),
  );

  const [trackStock, setTrackStock] = useState(
    product?.track_stock ?? true,
  );

  const [minStock, setMinStock] = useState(
    product?.min_stock == null
      ? ''
      : String(product.min_stock),
  );

  const [isActive, setIsActive] = useState(
    product?.is_active ?? true,
  );

  const [imageFile, setImageFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [removeImage, setRemoveImage] = useState(false);

  const [error, setError] = useState('');

  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [confirmDelete, setConfirmDelete] =
    useState(false);

  const busy = saving || deleting;
  const operationLock = useRef(false);

  const lokasi =
    kategori === 'potongan_ayam'
      ? 'etalase'
      : 'gudang';

  const previewSrc =
    previewUrl ??
    (removeImage ? null : product?.thumbnail_url ?? product?.image_url ?? null);

  useEffect(() => () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  function handleClose() {
    if (!operationLock.current) {
      onClose();
    }
  }

  function handleImageChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    if (!file) return;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError('Format gambar harus JPEG, PNG, atau WebP.');
      event.target.value = '';
      return;
    }
    if (file.size > 4 * 1024 * 1024) {
      setError('Ukuran gambar maksimal 4 MB.');
      event.target.value = '';
      return;
    }
    setError('');
    setPreviewUrl(URL.createObjectURL(file));
    setImageFile(file);
    setRemoveImage(false);
  }

  function handleRemoveImage() {
    setPreviewUrl(null);
    setImageFile(null);
    setRemoveImage(Boolean(product?.image_url));
  }

  // ==========================================
  // SUBMIT FORM
  // ==========================================

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();

    if (operationLock.current || confirmDelete) return;

    setError('');

    const cleanName = nama.trim();
    const price = Number(harga);
    const ojolPrice = hargaOjol.trim() === '' ? null : Number(hargaOjol);

    if (!cleanName || cleanName.length > 80) {
      setError('Nama menu harus terdiri dari 1–80 karakter.');
      return;
    }

    if (
      harga.trim() === '' ||
      !Number.isFinite(price) ||
      price < 0 ||
      price > 9999999999.99
    ) {
      setError('Harga menu tidak valid.');
      return;
    }

    if (ojolPrice !== null && (!Number.isFinite(ojolPrice) || ojolPrice < 0 || ojolPrice > 9999999999.99)) {
      setError('Harga ojol tidak valid.');
      return;
    }

    if (
      trackStock &&
      minStock !== '' &&
      (
        !Number.isInteger(Number(minStock)) ||
        Number(minStock) < 0 ||
        Number(minStock) > 9999
      )
    ) {
      setError('Minimum stok harus antara 0–9999.');
      return;
    }

    const duplicate = products.some(
      (item) =>
        item.id !== product?.id &&
        item.is_active &&
        isActive &&
        item.nama.toLowerCase() ===
          cleanName.toLowerCase(),
    );

    if (duplicate) {
      setError('Nama menu aktif sudah digunakan.');
      return;
    }

    operationLock.current = true;
    setSaving(true);

    try {
      await onSave({
        id: product?.id ?? '',
        nama: cleanName,
        kategori,
        unit,
        harga: price,
        harga_ojol: ojolPrice,
        track_stock: trackStock,
        is_active: product ? isActive : true,
        image_url: product?.image_url ?? null,
        thumbnail_url: product?.thumbnail_url ?? null,
        stok: product?.stok ?? null,

        min_stock:
          trackStock && minStock !== ''
            ? Number(minStock)
            : null,

        lokasi: trackStock ? lokasi : null,
      }, imageFile, removeImage);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Gagal menyimpan menu.',
      );
    } finally {
      operationLock.current = false;
      setSaving(false);
    }
  }

  // ==========================================
  // DELETE PRODUCT
  // ==========================================

  async function handleDelete() {
    if (!product || operationLock.current) return;

    operationLock.current = true;
    setDeleting(true);
    setError('');

    try {
      await onDelete(product);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Gagal menghapus menu.',
      );

      setConfirmDelete(false);
    } finally {
      operationLock.current = false;
      setDeleting(false);
    }
  }

  return (
    <>
    <div
      className="
        fixed inset-0 z-[100] flex items-center
        justify-center bg-black/40 p-3
        backdrop-blur-[2px] sm:p-5
      "
      onClick={handleClose}
    >
      <section
        inert={confirmDelete}
        role="dialog"
        aria-modal="true"
        aria-labelledby="menu-modal-title"
        onClick={(event) => event.stopPropagation()}
        className="
          flex max-h-[92dvh] w-full max-w-lg
          flex-col overflow-hidden rounded-2xl
          bg-white shadow-xl
        "
      >
        {/* Header */}

        <header className="
          flex shrink-0 items-start justify-between
          gap-3 border-b border-gray-100 p-4 sm:p-5
        ">
          <div>
            <h2
              id="menu-modal-title"
              className="text-lg font-bold text-gray-900"
            >
              {product ? 'Edit Menu' : 'Tambah Menu'}
            </h2>

            <p className="mt-1 text-xs text-gray-500">
              Kelola informasi menu usaha.
            </p>
          </div>

          <button
            type="button"
            disabled={busy}
            onClick={handleClose}
            aria-label="Tutup modal"
            className="
              rounded-lg p-2 text-gray-400
              hover:bg-gray-100 disabled:opacity-50
            "
          >
            <X size={20} />
          </button>
        </header>

        <form
          onSubmit={handleSubmit}
          className="flex min-h-0 flex-1 flex-col"
        >
          {/* Body */}

          <div className="
            min-h-0 flex-1 overflow-y-auto
            p-4 sm:p-5
          ">
            {error && (
              <div
                role="alert"
                className="
                  mb-4 flex items-start gap-2
                  rounded-lg border border-red-200
                  bg-red-50 p-3 text-sm text-red-700
                "
              >
                <AlertCircle
                  size={17}
                  className="mt-0.5 shrink-0"
                />

                <p>{error}</p>
              </div>
            )}

            <fieldset
              disabled={busy || confirmDelete}
              className="space-y-4"
            >
              {/* Nama */}

              <label className="block space-y-1.5">
                <span className="text-sm font-medium">
                  Nama Menu *
                </span>

                <input
                  id="menu-name"
                  name="nama"
                  type="text"
                  maxLength={80}
                  required
                  value={nama}
                  onChange={(e) => setNama(e.target.value)}
                  placeholder="Masukkan nama menu"
                  className={inputClass}
                />
              </label>

              {/* Kategori dan satuan */}

              <div className="grid grid-cols-2 gap-3">
                <label className="space-y-1.5">
                  <span className="text-sm font-medium">
                    Kategori *
                  </span>

                  <select
                    name="kategori"
                    value={kategori}
                    disabled={Boolean(product)}
                    onChange={(e) =>
                      setKategori(
                        e.target.value as MenuCategory,
                      )
                    }
                    className={inputClass}
                  >
                    {Object.entries(CATEGORY_LABELS).map(
                      ([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ),
                    )}
                  </select>
                </label>

                <label className="space-y-1.5">
                  <span className="text-sm font-medium">
                    Satuan *
                  </span>

                  <select
                    name="unit"
                    value={unit}
                    onChange={(e) =>
                      setUnit(e.target.value as MenuUnit)
                    }
                    className={inputClass}
                  >
                    {Object.entries(UNIT_LABELS)
                      .filter(([value]) => value !== 'paket')
                      .map(([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ))}
                  </select>
                </label>
              </div>

              {/* Harga */}

              <label className="block space-y-1.5">
                <span className="text-sm font-medium">
                  Harga Jual (Rp) *
                </span>

                <input
                  name="harga"
                  type="number"
                  min="0"
                  max="9999999999.99"
                  step="0.01"
                  required
                  value={harga}
                  onChange={(e) => setHarga(e.target.value)}
                  placeholder="12000"
                  className={inputClass}
                />
              </label>

              <label className="block space-y-1.5">
                <span className="text-sm font-medium">
                  Harga Ojol (Rp)
                </span>

                <input
                  type="number"
                  min="0"
                  max="9999999999.99"
                  step="0.01"
                  value={hargaOjol}
                  onChange={(e) => setHargaOjol(e.target.value)}
                  placeholder="Kosongkan kalau sama dengan harga biasa"
                  className={inputClass}
                />
              </label>

              {/* Gambar opsional */}

              <div className="space-y-2">
                <span className="text-sm font-medium">
                  Gambar Menu (opsional)
                </span>

                <div className="flex items-center gap-3 rounded-xl border border-gray-200 p-3">
                  <div className="h-20 w-20 shrink-0 overflow-hidden rounded-lg bg-gray-100">
                    {previewSrc ? (
                      <img
                        src={previewSrc}
                        alt={`Pratinjau ${nama.trim() || 'menu'}`}
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center text-gray-400">
                        <ImageIcon size={22} aria-hidden="true" />
                      </div>
                    )}
                  </div>

                  <div className="min-w-0 flex-1 space-y-2">
                    <input
                      id="menu-image"
                      name="image"
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handleImageChange}
                      className="block w-full text-xs text-gray-600 file:mr-2 file:rounded-lg file:border-0 file:bg-brand-soft file:px-3 file:py-2 file:font-semibold file:text-brand"
                    />

                    <p className="text-xs leading-5 text-gray-500">
                      JPEG, PNG, atau WebP, maksimal 4 MB. Gambar diubah otomatis ke WebP dan diperkecil.
                    </p>

                    {previewSrc && (
                      <button
                        type="button"
                        disabled={busy || confirmDelete}
                        onClick={handleRemoveImage}
                        className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50"
                      >
                        <Trash2 size={14} />
                        Hapus gambar
                      </button>
                    )}
                  </div>
                </div>
              </div>

              {/* Track stock */}

              <label className="
                flex items-center justify-between gap-3
                rounded-xl border border-gray-200 p-3
              ">
                <div>
                  <p className="text-sm font-semibold">
                    Lacak Stok
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    Catat persediaan produk.
                  </p>
                </div>

                <input
                  name="track_stock"
                  type="checkbox"
                  checked={trackStock}
                  disabled={Boolean(product)}
                  onChange={(e) =>
                    setTrackStock(e.target.checked)
                  }
                  className="h-5 w-5 accent-brand"
                />
              </label>

              {/* Minimum stock */}

              {trackStock && (
                <div className="space-y-2">
                  <label
                    htmlFor="minimum-stock"
                    className="text-sm font-medium"
                  >
                    Minimum Stok Jual
                  </label>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      aria-label="Kurangi minimum stok"
                      onClick={() =>
                        setMinStock(
                          String(
                            Math.max(
                              0,
                              Number(minStock) - 1,
                            ),
                          ),
                        )
                      }
                      className="
                        flex h-11 w-11 shrink-0
                        items-center justify-center
                        rounded-lg border border-gray-200
                      "
                    >
                      <Minus size={17} />
                    </button>

                    <input
                      id="minimum-stock"
                      name="min_stock"
                      type="number"
                      min="0"
                      max="9999"
                      step="1"
                      value={minStock}
                      placeholder="Belum diatur"
                      onChange={(e) =>
                        setMinStock(e.target.value)
                      }
                      className={`${inputClass} text-center`}
                    />

                    <button
                      type="button"
                      aria-label="Tambah minimum stok"
                      onClick={() =>
                        setMinStock(
                          String(
                            Math.min(
                              9999,
                              Number(minStock) + 1,
                            ),
                          ),
                        )
                      }
                      className="
                        flex h-11 w-11 shrink-0
                        items-center justify-center
                        rounded-lg border border-gray-200
                      "
                    >
                      <Plus size={17} />
                    </button>
                  </div>

                  <p className="text-xs text-gray-500">
                    Kosongkan jika minimum stok belum ditetapkan.
                  </p>

                  <div className="
                    flex items-start gap-2 rounded-lg
                    bg-blue-50 p-3 text-xs text-blue-700
                  ">
                    <Info size={16} className="shrink-0" />

                    <p>
                      Lokasi stok jual: {lokasi}.
                      Stok awal dimasukkan melalui
                      halaman Persediaan.
                    </p>
                  </div>
                </div>
              )}

              {/* Status */}

              <label className="
                flex items-center justify-between gap-3
                rounded-xl border border-gray-200 p-3
              ">
                <div>
                  <p className="text-sm font-semibold">
                    Status Aktif
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    {product
                      ? 'Menu nonaktif tidak tampil dalam katalog. Menu tidak dapat dinonaktifkan selama masih memiliki stok.'
                      : 'Menu baru otomatis berstatus aktif.'}
                  </p>
                </div>

                <input
                  name="is_active"
                  type="checkbox"
                  checked={isActive}
                  disabled={!product}
                  onChange={(e) =>
                    setIsActive(e.target.checked)
                  }
                  className="h-5 w-5 accent-brand"
                />
              </label>
            </fieldset>

          </div>

          {/* Footer */}

          <footer className="
            flex shrink-0 flex-wrap justify-end gap-2 bg-white
            border-t border-gray-100 p-4 sm:p-5
          ">
            {product && <button type="button" disabled={busy || confirmDelete} onClick={() => setConfirmDelete(true)} className="mr-auto rounded-lg px-3 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50">Hapus</button>}
            <button
              type="button"
              disabled={busy || confirmDelete}
              onClick={handleClose}
              className="
                rounded-lg border border-gray-200
                px-5 py-2.5 text-sm font-medium
                text-gray-600 hover:bg-gray-50
                disabled:opacity-50
              "
            >
              Batal
            </button>

            <button
              type="submit"
              disabled={busy || confirmDelete}
              className="
                inline-flex items-center justify-center
                gap-2 rounded-lg bg-brand px-5 py-2.5
                text-sm font-semibold text-white
                hover:bg-brand-dark
                disabled:cursor-not-allowed
                disabled:opacity-50
              "
            >
              {saving && (
                <LoaderCircle
                  size={16}
                  className="animate-spin"
                />
              )}

              {saving
                ? 'Menyimpan...'
                : product
                  ? 'Simpan Perubahan'
                  : 'Simpan Menu'}
            </button>
          </footer>
        </form>
      </section>
    </div>
    {confirmDelete && product && (
      <DeleteConfirmModal
        name={product.nama}
        kind="menu"
        busy={deleting}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={() => void handleDelete()}
      />
    )}
    </>
  );
}