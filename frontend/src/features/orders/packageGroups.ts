import type { MenuPackage, MenuProduct } from '../menu/types/menu.types';
import type { CartItem, OrderProduct } from './types/orders.types';
import { validateCart } from './orders.utils';

// Permintaan mitra (27 Des 2026): kasir cukup melihat "Paket Besar" dan
// "Paket Hemat"; potongan ayamnya dibagi otomatis. Di database paketnya tetap
// empat produk, jadi stok, laporan, dan data analisis tidak berubah.
//
// Potongan yang lebih depan di daftar ini mendapat giliran lebih dulu:
// 3 Paket Besar = 2 Dada Atas + 1 Paha Atas,
// 3 Paket Hemat = 2 Paha Bawah + 1 Dada Bawah.
const PIECE_ORDER = ['Dada Atas', 'Paha Atas', 'Paha Bawah', 'Dada Bawah'];

export interface CatalogVariant {
  product: OrderProduct;
  label: string;
}

export interface CatalogEntry {
  id: string;
  nama: string;
  harga: number;
  // Satu varian untuk menu biasa, dua atau lebih untuk paket gabungan.
  variants: CatalogVariant[];
}

function pieceRank(label: string): number {
  const index = PIECE_ORDER.findIndex(name => name.toLowerCase() === label.toLowerCase());
  return index === -1 ? PIECE_ORDER.length : index;
}

// "Paket Besar Dada Atas" berisi Dada Atas -> nama dasar "Paket Besar".
function splitPackage(product: MenuPackage, pieces: Map<string, MenuProduct>) {
  const chicken = product.items.filter(item => pieces.has(item.component_product_id));
  if (chicken.length !== 1) return null;
  const label = pieces.get(chicken[0].component_product_id)!.nama;
  if (!product.nama.toLowerCase().endsWith(` ${label.toLowerCase()}`)) return null;
  const base = product.nama.slice(0, -label.length).trim();
  if (!base) return null;
  // Hanya digabung kalau harga, jumlah potongan, dan isi lainnya sama persis.
  const others = product.items
    .filter(item => item !== chicken[0])
    .map(item => `${item.component_product_id}:${item.qty}`)
    .sort()
    .join(',');
  return { base, label, key: `${base.toLowerCase()}|${product.harga}|${chicken[0].qty}|${others}` };
}

export function buildCatalogEntries(catalog: OrderProduct[]): CatalogEntry[] {
  const pieces = new Map(
    catalog.filter((p): p is MenuProduct => p.kategori === 'potongan_ayam').map(p => [p.id, p]),
  );
  const entries: CatalogEntry[] = [];
  const groups = new Map<string, CatalogEntry>();
  for (const product of catalog) {
    const split = product.kategori === 'paket' ? splitPackage(product, pieces) : null;
    const group = split && groups.get(split.key);
    if (split && group) {
      group.variants.push({ product, label: split.label });
      continue;
    }
    const entry: CatalogEntry = {
      id: product.id,
      nama: split?.base ?? product.nama,
      harga: product.harga,
      variants: [{ product, label: split?.label ?? product.nama }],
    };
    if (split) groups.set(split.key, entry);
    entries.push(entry);
  }
  for (const entry of entries) {
    // Paket yang tidak punya pasangan tampil dengan nama lengkapnya.
    if (entry.variants.length === 1) entry.nama = entry.variants[0].product.nama;
    else entry.variants.sort((a, b) => pieceRank(a.label) - pieceRank(b.label) || a.label.localeCompare(b.label, 'id'));
  }
  return entries;
}

export function entryQty(cart: CartItem[], entry: CatalogEntry): number {
  return entry.variants.reduce((sum, v) => sum + (cart.find(i => i.product_id === v.product.id)?.qty ?? 0), 0);
}

function withQty(cart: CartItem[], id: string, delta: number): CartItem[] {
  return cart.some(i => i.product_id === id)
    ? cart.map(i => i.product_id === id ? { ...i, qty: i.qty + delta } : i).filter(i => i.qty > 0)
    : [...cart, { product_id: id, qty: delta }];
}

// Tambah satu: varian yang paling sedikit didahulukan supaya terbagi rata.
// Kalau stok potongannya tidak cukup, dipakai varian lain. Null = tidak bisa ditambah.
export function addEntry(cart: CartItem[], entry: CatalogEntry, catalog: OrderProduct[]): CartItem[] | null {
  const qty = (v: CatalogVariant) => cart.find(i => i.product_id === v.product.id)?.qty ?? 0;
  for (const variant of [...entry.variants].sort((a, b) => qty(a) - qty(b))) {
    const next = withQty(cart, variant.product.id, 1);
    if (!validateCart(next, catalog).length) return next;
  }
  return null;
}

// Kurangi satu: kebalikan dari urutan penambahan.
export function removeEntry(cart: CartItem[], entry: CatalogEntry): CartItem[] {
  const qty = (v: CatalogVariant) => cart.find(i => i.product_id === v.product.id)?.qty ?? 0;
  const [variant] = [...entry.variants].reverse().sort((a, b) => qty(b) - qty(a));
  return qty(variant) > 0 ? withQty(cart, variant.product.id, -1) : cart;
}

// "2 Dada Atas · 1 Paha Atas"; kosong untuk menu biasa.
export function describeSplit(cart: CartItem[], entry: CatalogEntry): string {
  if (entry.variants.length < 2) return '';
  return entry.variants
    .map(v => ({ label: v.label, qty: cart.find(i => i.product_id === v.product.id)?.qty ?? 0 }))
    .filter(v => v.qty > 0)
    .map(v => `${v.qty} ${v.label}`)
    .join(' · ');
}

// Kapasitas gabungan: nasi (dan isi lain) dipakai bersama, potongan ayam dijumlahkan.
export function entryCapacity(entry: CatalogEntry): number | null {
  const packages = entry.variants.map(v => v.product).filter((p): p is MenuPackage => p.kategori === 'paket');
  if (packages.length < 2) return packages[0]?.kapasitas ?? null;
  const fits = (p: MenuPackage, chicken: boolean) => p.items
    .filter(item => (item.product.kategori === 'potongan_ayam') === chicken)
    .reduce((min, item) => {
      if (!item.product.is_active) return 0;
      return item.product.track_stock ? Math.min(min, Math.floor((item.product.stok ?? 0) / item.qty)) : min;
    }, Infinity);
  const total = Math.min(fits(packages[0], false), packages.reduce((sum, p) => sum + fits(p, true), 0));
  return Number.isFinite(total) ? total : null;
}

// Bagi jumlah besar sekaligus (pesanan terjadwal): rata, sisanya ke potongan
// pertama. `limitToStock` memindahkan kekurangan ke potongan yang masih ada.
export function splitQty(entry: CatalogEntry, qty: number, limitToStock: boolean): CartItem[] {
  const count = entry.variants.length;
  const even = entry.variants.map((_, index) => Math.floor(qty / count) + (index < qty % count ? 1 : 0));
  const room = entry.variants.map(({ product }) => {
    if (!limitToStock || product.kategori !== 'paket') return Infinity;
    const chicken = product.items.find(item => item.product.kategori === 'potongan_ayam');
    return chicken?.product.track_stock ? Math.floor((chicken.product.stok ?? 0) / chicken.qty) : Infinity;
  });
  let result = even;
  if (room.reduce((sum, n) => sum + n, 0) >= qty) {
    result = even.map((n, index) => Math.min(n, room[index]));
    let left = qty - result.reduce((sum, n) => sum + n, 0);
    result = result.map((n, index) => {
      const extra = Math.min(left, room[index] - n);
      left -= extra;
      return n + extra;
    });
  }
  return entry.variants
    .map((v, index) => ({ product_id: v.product.id, qty: result[index] }))
    .filter(item => item.qty > 0);
}

// Isi jumlah satu menu sekaligus (diketik). Kalau stok tidak cukup, berhenti di
// jumlah terbanyak yang masih bisa.
export function setEntryQty(cart: CartItem[], entry: CatalogEntry, qty: number, catalog: OrderProduct[]): CartItem[] {
  let next = cart;
  for (let count = entryQty(cart, entry); count > qty; count--) next = removeEntry(next, entry);
  for (let count = entryQty(cart, entry); count < qty; count++) {
    const added = addEntry(next, entry, catalog);
    if (!added) break;
    next = added;
  }
  return next;
}

// Permintaan mitra (29 Des 2026): pesan paket minimal 2, setelah itu bebas (3, 4, 5).
// Dihitung dari semua paket di satu pesanan, jadi 1 Paket Besar + 1 Paket Hemat boleh.
export const MIN_PACKAGES = 2;

export function countPackages(cart: CartItem[], catalog: OrderProduct[]): number {
  return cart.reduce((sum, i) => sum + (catalog.find(p => p.id === i.product_id)?.kategori === 'paket' ? i.qty : 0), 0);
}

export function packageMinimumError(cart: CartItem[], catalog: OrderProduct[]): string {
  const count = countPackages(cart, catalog);
  return count > 0 && count < MIN_PACKAGES ? `Pesanan paket minimal ${MIN_PACKAGES}. Tambah ${MIN_PACKAGES - count} paket lagi.` : '';
}
