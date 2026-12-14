import { describe, expect, it } from 'vitest';
import { fetchAllPages } from '../src/lib/pagination.js';

describe('fetchAllPages', () => {
  it('mengambil semua halaman sampai data habis', async () => {
    const all = Array.from({ length: 1500 }, (_, index) => index);
    const calls: Array<[number, number]> = [];

    const rows = await fetchAllPages(async (from, to) => {
      calls.push([from, to]);
      return { data: all.slice(from, to + 1), error: null };
    });

    expect(rows).toHaveLength(1500);
    expect(calls).toEqual([
      [0, 999],
      [1000, 1999],
    ]);
  });

  it('berhenti saat satu halaman kosong', async () => {
    const rows = await fetchAllPages(async () => ({ data: [], error: null }));
    expect(rows).toEqual([]);
  });

  it('meneruskan error dari Supabase', async () => {
    await expect(
      fetchAllPages(async () => ({ data: null, error: new Error('gagal') })),
    ).rejects.toThrow('gagal');
  });
});
