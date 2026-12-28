import { describe, expect, it } from 'vitest';
import { createSchema } from '../src/routes/transactions.js';

const base = {
  client_ref: '1618d59f-f85a-4ef0-bf4d-7e32b128bdff',
  total_confirm: 14750,
  channel: 'offline',
  payment_method: 'tunai',
  items: [{ product_id: 'f3192e04-3b2d-45d0-adf2-c819fb233759', qty: 1 }],
};

describe('FS-17 biaya tambahan', () => {
  it('mengisi nilai bawaan untuk frontend lama', () => {
    const { error, value } = createSchema.validate(base);
    expect(error).toBeUndefined();
    expect(value).toMatchObject({ order_type: 'bawa_pulang', surcharge: false, delivery_fee: 0 });
  });

  it('menerima biaya antar untuk pesanan antar', () => {
    const { error } = createSchema.validate({ ...base, order_type: 'antar', delivery_fee: 10000 });
    expect(error).toBeUndefined();
  });

  it.each(['bawa_pulang', 'makan_di_tempat'])('menolak biaya antar untuk %s', (order_type) => {
    const { error } = createSchema.validate({ ...base, order_type, delivery_fee: 10000 });
    expect(error?.details[0]?.path).toEqual(['delivery_fee']);
  });

  it.each([-1, 1.5, 1_000_001])('menolak biaya antar %s', (delivery_fee) => {
    const { error } = createSchema.validate({ ...base, order_type: 'antar', delivery_fee });
    expect(error?.details[0]?.path).toEqual(['delivery_fee']);
  });

  it('menolak jenis pesanan yang tidak dikenal', () => {
    const { error } = createSchema.validate({ ...base, order_type: 'drive_thru' });
    expect(error?.details[0]?.path).toEqual(['order_type']);
  });
});
