import { getEnv } from '../config/env.js';
import { buildPublicImageUrl } from './imageProcessing.js';

export const PRODUCT_SELECT =
  'id, nama, kategori, unit, harga, harga_ojol, is_active, track_stock, image_path, image_thumb_path, image_updated_at';

export interface ProductImageFields {
  image_path?: string | null;
  image_thumb_path?: string | null;
  image_updated_at?: string | null;
}

export function toProductResponse<T extends ProductImageFields>(row: T) {
  const { image_path, image_thumb_path, ...rest } = row;
  const baseUrl = getEnv().SUPABASE_URL.replace(/\/+$/, '');
  return {
    ...rest,
    image_url: buildPublicImageUrl(baseUrl, image_path),
    thumbnail_url: buildPublicImageUrl(baseUrl, image_thumb_path),
  };
}
