import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import { wibRange, wibToday } from '../utils/wib.js';
import type { PaymentMethod, TransactionItemInput } from './transactions.service.js';

export interface PreorderInput {
  label: string;
  pickup_at: string;
  channel: 'offline' | 'whatsapp' | 'ojol';
  order_type: 'bawa_pulang' | 'makan_di_tempat' | 'antar';
  surcharge: boolean;
  delivery_fee: number;
  items: TransactionItemInput[];
  note?: string | null;
}

// QRIS dan debit tidak bisa dibalik dari kasir, jadi uangnya kembali lewat dua cara ini.
export const REFUND_METHODS = ['tunai', 'transfer'] as const;
export type RefundMethod = (typeof REFUND_METHODS)[number];

const FIELDS =
  'id, client_ref, label, pickup_at, channel, order_type, surcharge, delivery_fee, items, note, status, ' +
  'transaction_id, created_at, updated_at, payments:preorder_payments(id, amount, method, created_at)';

function changes(actorId: string, input: PreorderInput) {
  // Batasnya awal hari ini, bukan jam sekarang, supaya pesanan yang jam
  // ambilnya baru lewat masih bisa diperbaiki.
  if (Date.parse(input.pickup_at) < Date.parse(wibRange(wibToday()).startUtc)) {
    throw new AppError('VALIDATION_ERROR', 'Tanggal ambil sudah lewat');
  }
  return {
    label: input.label,
    pickup_at: input.pickup_at,
    channel: input.channel,
    order_type: input.order_type,
    surcharge: input.surcharge,
    delivery_fee: input.delivery_fee,
    items: input.items,
    note: input.note || null,
    updated_by: actorId,
    updated_at: new Date().toISOString(),
  };
}

export async function listWaiting() {
  const { data, error } = await supabaseAdmin()
    .from('preorders').select(FIELDS).eq('status', 'menunggu').order('pickup_at');
  if (error) throw error;
  return data ?? [];
}

// Hanya pesanan yang masih menunggu yang boleh diubah.
async function updateWaiting(column: 'id' | 'client_ref', value: string, values: Record<string, unknown>) {
  const { data, error } = await supabaseAdmin()
    .from('preorders').update(values).eq(column, value).eq('status', 'menunggu').select(FIELDS).maybeSingle();
  if (error) throw error;
  if (!data) {
    throw new AppError('VALIDATION_ERROR', 'Pesanan tidak ditemukan, atau sudah diproses atau dibatalkan. Muat ulang halaman.');
  }
  return data;
}

export async function createPreorder(actorId: string, clientRef: string, input: PreorderInput) {
  const values = changes(actorId, input);
  const { data, error } = await supabaseAdmin()
    .from('preorders').insert({ ...values, client_ref: clientRef, created_by: actorId }).select(FIELDS).single();
  // Kiriman pertama ternyata sudah tersimpan (mis. sinyal putus): simpan isi terakhir, jangan dobel.
  if (error?.code === '23505') return updateWaiting('client_ref', clientRef, values);
  if (error) throw error;
  return data;
}

export async function updatePreorder(actorId: string, id: string, input: PreorderInput) {
  return updateWaiting('id', id, changes(actorId, input));
}

export async function cancelPreorder(
  actorId: string,
  id: string,
  input: { reason: string; refund_amount: number; refund_method?: RefundMethod },
) {
  const { data, error } = await supabaseAdmin().rpc('fn_cancel_preorder', {
    p_preorder_id: id,
    p_actor: actorId,
    p_reason: input.reason,
    p_refund_amount: input.refund_amount,
    p_refund_method: input.refund_method ?? null,
  });
  if (error) throw error;
  return data;
}

const REFUND_DAYS = 30;

export async function listRefunds() {
  const since = new Date(Date.now() - REFUND_DAYS * 86_400_000).toISOString();
  const { data, error } = await supabaseAdmin()
    .from('preorders')
    .select('id, label, refund_amount, refund_method, cancel_reason, refunded_at:updated_at, staff:profiles!preorders_updated_by_fkey(nama)')
    .gt('refund_amount', 0).gte('updated_at', since).order('updated_at', { ascending: false });
  if (error) throw error;
  return data ?? [];
}

export async function processPreorder(actorId: string, id: string, method: PaymentMethod, totalConfirm: number) {
  const { data, error } = await supabaseAdmin().rpc('fn_process_preorder', {
    p_preorder_id: id,
    p_actor: actorId,
    p_method: method,
    p_total_confirm: totalConfirm,
  });
  if (error) throw error;
  return data;
}

export async function addPayment(
  actorId: string,
  id: string,
  input: { client_ref: string; amount: number; payment_method: PaymentMethod },
) {
  const { data, error } = await supabaseAdmin().rpc('fn_add_preorder_payment', {
    p_preorder_id: id,
    p_actor: actorId,
    p_client_ref: input.client_ref,
    p_amount: input.amount,
    p_method: input.payment_method,
  });
  if (error) throw error;
  return data;
}
