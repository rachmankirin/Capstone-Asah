export const SUPABASE_PAGE_SIZE = 1000;

// Supabase/PostgREST membatasi jumlah baris per respons. Ambil semua halaman
// dengan urutan yang stabil agar laporan rentang panjang tidak terpotong.
export async function fetchAllPages<T>(
  page: (from: number, to: number) => PromiseLike<{ data: T[] | null; error: unknown }>,
  pageSize = SUPABASE_PAGE_SIZE,
): Promise<T[]> {
  const rows: T[] = [];

  for (let from = 0; ; from += pageSize) {
    const { data, error } = await page(from, from + pageSize - 1);
    if (error) throw error;
    const batch = data ?? [];
    rows.push(...batch);
    if (batch.length < pageSize) return rows;
  }
}
