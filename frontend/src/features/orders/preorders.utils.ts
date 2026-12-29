import type { CartItem, OrderFees, OrderProduct, Preorder } from './types/orders.types';
import { calculateCartTotal, calculateFees, wibDate } from './orders.utils';

// Mitra memakai stok H-2 untuk pesanan besar.
const PREPARE_DAYS = 2;

export function daysUntil(pickupAt: string, now = new Date()): number {
  return Math.round((Date.parse(wibDate(new Date(pickupAt))) - Date.parse(wibDate(now))) / 86_400_000);
}

export function needsPreparation(preorder: Preorder): boolean {
  return daysUntil(preorder.pickup_at) <= PREPARE_DAYS;
}

export function pickupLabel(pickupAt: string): string {
  const days = daysUntil(pickupAt);
  const when = days < 0 ? 'Terlewat' : days === 0 ? 'Hari ini' : days === 1 ? 'Besok' : `${days} hari lagi`;
  return `${new Date(pickupAt).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta', weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })} · ${when}`;
}

// Null kalau ada menu yang sudah tidak dijual.
export function preorderFees(preorder: Preorder, catalog: OrderProduct[]): OrderFees | null {
  try {
    return calculateFees(calculateCartTotal(preorder.items, catalog), preorder.order_type, preorder.surcharge, Number(preorder.delivery_fee));
  } catch {
    return null;
  }
}

// Jumlah tiap bahan setelah paket diurai, mis. 300 Paket Besar = 300 Nasi + 300 ayam.
export function requiredProducts(items: CartItem[], catalog: OrderProduct[]): { nama: string; qty: number }[] {
  const products = new Map(catalog.map(p => [p.id, p]));
  const needs = new Map<string, number>();
  const add = (nama: string, qty: number) => needs.set(nama, (needs.get(nama) ?? 0) + qty);
  for (const item of items) {
    const product = products.get(item.product_id);
    if (!product) continue;
    if (product.kategori === 'paket') product.items.forEach(c => add(c.product.nama, c.qty * item.qty));
    else add(product.nama, item.qty);
  }
  return [...needs].map(([nama, qty]) => ({ nama, qty })).sort((a, b) => b.qty - a.qty || a.nama.localeCompare(b.nama, 'id'));
}

export function preorderPaid(preorder: Preorder): number {
  return preorder.payments.reduce((sum, p) => sum + Number(p.amount), 0);
}

export function paymentStatus(paid: number, total: number): 'Belum bayar' | 'DP' | 'Lunas' {
  return paid <= 0 ? 'Belum bayar' : paid < total ? 'DP' : 'Lunas';
}
