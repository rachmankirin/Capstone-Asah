import { AppError } from '../lib/errors.js';
import { buildProductImagePaths, processProductImage } from '../lib/imageProcessing.js';
import { PRODUCT_SELECT, toProductResponse } from '../lib/productResponse.js';
import { supabaseAdmin } from '../lib/supabase.js';

const BUCKET = 'product-images';

interface ProductImageRow {
  id: string;
  image_path: string | null;
  image_thumb_path: string | null;
}

async function deleteStoredPaths(paths: Array<string | null | undefined>): Promise<void> {
  const unique = [...new Set(paths.filter((path): path is string => Boolean(path)))];
  if (unique.length === 0) return;
  try {
    await supabaseAdmin().storage.from(BUCKET).remove(unique);
  } catch {
    // Pembersihan object lama bersifat best-effort; data produk sudah benar.
  }
}

export async function uploadProductImage(productId: string, input: Buffer) {
  const admin = supabaseAdmin();
  const { data: current, error: currentError } = await admin
    .from('products')
    .select('id, image_path, image_thumb_path')
    .eq('id', productId)
    .maybeSingle();
  if (currentError) throw currentError;
  if (!current) throw new AppError('NOT_FOUND', 'Produk tidak ditemukan');

  const old = current as ProductImageRow;
  const processed = await processProductImage(input);
  const paths = buildProductImagePaths(productId, processed.hash);
  const bucket = admin.storage.from(BUCKET);
  const contentOptions = { contentType: 'image/webp', cacheControl: '31536000', upsert: true };

  const { error: fullError } = await bucket.upload(paths.imagePath, processed.full, contentOptions);
  if (fullError) throw new AppError('INTERNAL_ERROR', 'Gagal menyimpan gambar produk');

  const sameAsCurrent = paths.imagePath === old.image_path && paths.thumbPath === old.image_thumb_path;
  const { error: thumbError } = await bucket.upload(paths.thumbPath, processed.thumb, contentOptions);
  if (thumbError) {
    if (!sameAsCurrent) await bucket.remove([paths.imagePath]).catch(() => undefined);
    throw new AppError('INTERNAL_ERROR', 'Gagal menyimpan gambar produk');
  }

  const { data: updated, error: updateError } = await admin
    .from('products')
    .update({
      image_path: paths.imagePath,
      image_thumb_path: paths.thumbPath,
      image_updated_at: new Date().toISOString(),
    })
    .eq('id', productId)
    .select(PRODUCT_SELECT)
    .single();

  if (updateError || !updated) {
    if (!sameAsCurrent) {
      await bucket.remove([paths.imagePath, paths.thumbPath]).catch(() => undefined);
    }
    throw updateError ?? new AppError('NOT_FOUND', 'Produk tidak ditemukan');
  }

  await deleteStoredPaths(
    [old.image_path, old.image_thumb_path].filter(
      (path) => path !== paths.imagePath && path !== paths.thumbPath,
    ),
  );

  return toProductResponse(updated as Record<string, unknown>);
}

export async function removeProductImage(productId: string) {
  const admin = supabaseAdmin();
  const { data: current, error: currentError } = await admin
    .from('products')
    .select(PRODUCT_SELECT)
    .eq('id', productId)
    .maybeSingle();
  if (currentError) throw currentError;
  if (!current) throw new AppError('NOT_FOUND', 'Produk tidak ditemukan');

  const row = current as ProductImageRow & Record<string, unknown>;
  if (!row.image_path && !row.image_thumb_path) {
    return toProductResponse(row);
  }

  const { data: updated, error: updateError } = await admin
    .from('products')
    .update({ image_path: null, image_thumb_path: null, image_updated_at: new Date().toISOString() })
    .eq('id', productId)
    .select(PRODUCT_SELECT)
    .single();
  if (updateError || !updated) throw updateError ?? new AppError('NOT_FOUND', 'Produk tidak ditemukan');

  await deleteStoredPaths([row.image_path, row.image_thumb_path]);
  return toProductResponse(updated as Record<string, unknown>);
}

export async function deleteProductImageObjects(paths: Array<string | null | undefined>): Promise<void> {
  await deleteStoredPaths(paths);
}
