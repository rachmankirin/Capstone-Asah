import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({
  results: [] as { data: unknown; error: unknown }[],
  calls: [] as { op: string; values?: unknown; filters: [string, unknown][] }[],
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({
    from: () => {
      const call: (typeof state.calls)[number] = { op: 'select', filters: [] };
      state.calls.push(call);
      const finish = async () => state.results.shift() ?? { data: null, error: null };
      const chain = {
        insert: (values: unknown) => { call.op = 'insert'; call.values = values; return chain; },
        update: (values: unknown) => { call.op = 'update'; call.values = values; return chain; },
        select: () => chain,
        eq: (column: string, value: unknown) => { call.filters.push([column, value]); return chain; },
        single: finish,
        maybeSingle: finish,
      };
      return chain;
    },
  }),
}));

const { cancelSchema, createSchema, paymentSchema } = await import('../src/routes/preorders.js');
const service = await import('../src/services/preorders.service.js');

const productId = 'f3192e04-3b2d-45d0-adf2-c819fb233759';
const clientRef = '1618d59f-f85a-4ef0-bf4d-7e32b128bdff';
const input = (over: Partial<Parameters<typeof service.updatePreorder>[2]> = {}) => ({
  label: 'Acara sekolah',
  pickup_at: new Date(Date.now() + 7 * 86_400_000).toISOString(),
  channel: 'offline' as const,
  order_type: 'bawa_pulang' as const,
  surcharge: false,
  delivery_fee: 0,
  items: [{ product_id: productId, qty: 300 }],
  ...over,
});

beforeEach(() => {
  state.results = [];
  state.calls = [];
});

describe('FS-18 validasi', () => {
  it('menerima 300 per menu', () => {
    expect(createSchema.validate({ client_ref: clientRef, ...input() }).error).toBeUndefined();
  });

  it.each([
    ['items', { items: [] }],
    ['items', { items: [{ product_id: productId, qty: 1 }, { product_id: productId, qty: 2 }] }],
    ['items', { items: [{ product_id: productId, qty: 1000 }] }],
    ['label', { label: ' ' }],
    ['pickup_at', { pickup_at: 'besok' }],
    ['delivery_fee', { delivery_fee: 5000 }],
  ])('menolak %s yang salah', (field, over) => {
    const { error } = createSchema.validate({ client_ref: clientRef, ...input(), ...over });
    expect(error?.details[0]?.path[0]).toBe(field);
  });
});

describe('FS-18 penyimpanan', () => {
  it('menolak tanggal yang sudah lewat tanpa menyentuh database', async () => {
    const pickup_at = new Date(Date.now() - 2 * 86_400_000).toISOString();
    await expect(service.createPreorder('kasir', clientRef, input({ pickup_at }))).rejects.toMatchObject({ code: 'VALIDATION_ERROR' });
    expect(state.calls).toHaveLength(0);
  });

  it('kiriman ulang memperbarui pesanan yang sama', async () => {
    state.results = [{ data: null, error: { code: '23505' } }, { data: { id: 'p1' }, error: null }];
    await expect(service.createPreorder('kasir', clientRef, input())).resolves.toEqual({ id: 'p1' });
    expect(state.calls[1]).toMatchObject({ op: 'update', filters: [['client_ref', clientRef], ['status', 'menunggu']] });
  });

  it('menolak perubahan pada pesanan yang sudah diproses', async () => {
    await expect(service.updatePreorder('kasir', 'p1', input())).rejects.toMatchObject({ code: 'VALIDATION_ERROR' });
    expect(state.calls[0].filters).toContainEqual(['status', 'menunggu']);
  });
});

describe('FS-22 pembayaran pesanan', () => {
  const payment = { client_ref: clientRef, amount: 50000, payment_method: 'transfer' };

  it.each(['tunai', 'qr', 'transfer', 'debit'])('menerima %s', (payment_method) => {
    expect(paymentSchema.validate({ ...payment, payment_method }).error).toBeUndefined();
  });

  it.each([['amount', 0], ['amount', 1000.5], ['payment_method', 'cek'], ['client_ref', 'x']])('menolak %s=%s', (field, value) => {
    expect(paymentSchema.validate({ ...payment, [field]: value }).error?.details[0]?.path).toEqual([field]);
  });
});

describe('FS-22 pembatalan dan pengembalian DP', () => {
  const reason = 'Acara diundur';

  it('pesanan tanpa DP cukup alasan', () => {
    expect(cancelSchema.validate({ reason })).toMatchObject({ value: { reason, refund_amount: 0 } });
  });

  it.each(['tunai', 'transfer'])('menerima pengembalian lewat %s', (refund_method) => {
    expect(cancelSchema.validate({ reason, refund_amount: 50000, refund_method }).error).toBeUndefined();
  });

  it.each([
    ['refund_method', { refund_amount: 50000 }],
    ['refund_method', { refund_amount: 50000, refund_method: 'qr' }],
    ['refund_method', { refund_method: 'tunai' }],
    ['refund_amount', { refund_amount: -1 }],
    ['reason', { reason: 'ya' }],
  ])('menolak %s yang salah', (field, over) => {
    expect(cancelSchema.validate({ reason, ...over }).error?.details[0]?.path).toEqual([field]);
  });
});
