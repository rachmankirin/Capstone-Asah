import { transactionFees } from './orders.utils';
import { preorderFees } from './preorders.utils';
import type { OrderFees, OrderProduct, OrderType, PaymentMethod, Preorder, TransactionHistoryItem } from './types/orders.types';

export interface NotaData {
  title: 'Nota Eceran' | 'Nota Pesanan';
  number: string;
  name: string | null;
  createdAt: string;
  pickupAt: string | null;
  orderType: OrderType;
  items: { nama: string; qty: number; harga: number }[];
  fees: OrderFees;
  // Metode null kalau pembayarannya bisa lebih dari satu cara (DP lalu pelunasan).
  payments: { label: string; method: PaymentMethod | null; amount: number }[];
  paid: number;
  estimate: boolean;
}

const shortId = (id: string) => id.slice(0, 8).toUpperCase();

export function preorderNota(preorder: Preorder, catalog: OrderProduct[]): NotaData | null {
  const fees = preorderFees(preorder, catalog);
  if (!fees) return null;
  const payments = [...preorder.payments].sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at));
  return {
    title: 'Nota Pesanan',
    number: `P-${shortId(preorder.id)}`,
    name: preorder.label,
    createdAt: preorder.created_at,
    pickupAt: preorder.pickup_at,
    orderType: preorder.order_type,
    items: preorder.items.map(item => {
      const product = catalog.find(p => p.id === item.product_id)!;
      return { nama: product.nama, qty: item.qty, harga: product.harga };
    }),
    fees,
    payments: payments.map((p, index) => ({ label: `Bayar ${index + 1}`, method: p.method, amount: Number(p.amount) })),
    paid: payments.reduce((sum, p) => sum + Number(p.amount), 0),
    estimate: true,
  };
}

export function transactionNota(t: TransactionHistoryItem, names: Map<string, string>): NotaData {
  const fees = transactionFees(t);
  const prepaid = Number(t.prepaid_amount ?? 0);
  const isPreorder = t.sales_type === 'pesanan';
  const settled = t.status === 'confirmed' ? Math.max(0, fees.total - prepaid) : 0;
  return {
    title: isPreorder ? 'Nota Pesanan' : 'Nota Eceran',
    number: `${isPreorder ? 'P' : 'E'}-${shortId(isPreorder ? t.client_ref : t.id)}`,
    name: null,
    createdAt: t.created_at,
    pickupAt: null,
    orderType: t.order_type ?? 'bawa_pulang',
    items: t.transaction_items.filter(i => !i.parent_item_id)
      .map(i => ({ nama: names.get(i.product_id) ?? 'Menu lama', qty: i.qty, harga: Number(i.unit_price) })),
    fees,
    payments: [
      ...(prepaid > 0 ? [{ label: 'Dibayar sebelumnya', method: null, amount: prepaid }] : []),
      ...(settled > 0 ? [{ label: 'Dibayar', method: t.payment_method, amount: settled }] : []),
    ],
    paid: prepaid + settled,
    estimate: false,
  };
}
