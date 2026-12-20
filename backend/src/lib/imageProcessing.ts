import { createHash } from 'node:crypto';
import sharp from 'sharp';
import { AppError } from './errors.js';

export const MAX_PRODUCT_IMAGE_BYTES = 5 * 1024 * 1024;
const MAX_INPUT_PIXELS = 25_000_000;
const MAX_IMAGE_DIMENSION = 1200;
const THUMBNAIL_DIMENSION = 320;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export type ProductImageMime = 'image/jpeg' | 'image/png' | 'image/webp';

export function detectImageMime(buffer: Buffer): ProductImageMime | null {
  if (!Buffer.isBuffer(buffer) || buffer.length < 12) return null;
  if (buffer[0] === 0xff && buffer[1] === 0xd8 && buffer[2] === 0xff) return 'image/jpeg';
  if (
    buffer[0] === 0x89 && buffer[1] === 0x50 && buffer[2] === 0x4e && buffer[3] === 0x47 &&
    buffer[4] === 0x0d && buffer[5] === 0x0a && buffer[6] === 0x1a && buffer[7] === 0x0a
  ) return 'image/png';
  if (
    buffer.subarray(0, 4).toString('ascii') === 'RIFF' &&
    buffer.subarray(8, 12).toString('ascii') === 'WEBP'
  ) return 'image/webp';
  return null;
}

export function buildPublicImageUrl(baseUrl: string, path: string | null | undefined): string | null {
  if (!path) return null;
  const encodedPath = path.split('/').map((segment) => encodeURIComponent(segment)).join('/');
  return `${baseUrl.replace(/\/+$/, '')}/storage/v1/object/public/product-images/${encodedPath}`;
}

export function buildProductImagePaths(productId: string, hash: string): { imagePath: string; thumbPath: string } {
  if (!UUID.test(productId) || !/^[0-9a-f]{64}$/.test(hash)) {
    throw new AppError('VALIDATION_ERROR', 'Data gambar produk tidak valid');
  }
  const base = `products/${productId}/${hash}`;
  return { imagePath: `${base}.webp`, thumbPath: `${base}-thumb.webp` };
}

export interface ProcessedProductImage {
  full: Buffer;
  thumb: Buffer;
  width: number;
  height: number;
  hash: string;
}

export async function processProductImage(input: Buffer): Promise<ProcessedProductImage> {
  if (!Buffer.isBuffer(input) || input.length === 0) {
    throw new AppError('VALIDATION_ERROR', 'Gambar produk tidak ditemukan');
  }
  if (input.length > MAX_PRODUCT_IMAGE_BYTES) {
    throw new AppError('VALIDATION_ERROR', 'Ukuran gambar maksimal 5 MB');
  }
  if (!detectImageMime(input)) {
    throw new AppError('VALIDATION_ERROR', 'Format gambar harus JPEG, PNG, atau WebP');
  }

  try {
    const metadata = await sharp(input, { limitInputPixels: MAX_INPUT_PIXELS, failOn: 'error' }).metadata();
    if (!metadata.format || !['jpeg', 'png', 'webp'].includes(metadata.format)) {
      throw new AppError('VALIDATION_ERROR', 'Format gambar harus JPEG, PNG, atau WebP');
    }
    if ((metadata.pages ?? 1) > 1) {
      throw new AppError('VALIDATION_ERROR', 'Gambar animasi tidak didukung');
    }
    if (!metadata.width || !metadata.height || metadata.width * metadata.height > MAX_INPUT_PIXELS) {
      throw new AppError('VALIDATION_ERROR', 'Dimensi gambar terlalu besar');
    }

    const fullResult = await sharp(input, { limitInputPixels: MAX_INPUT_PIXELS, failOn: 'error', animated: false })
      .rotate()
      .resize({
        width: MAX_IMAGE_DIMENSION,
        height: MAX_IMAGE_DIMENSION,
        fit: 'inside',
        withoutEnlargement: true,
      })
      .webp({ quality: 78, effort: 4 })
      .toBuffer({ resolveWithObject: true });

    const thumbResult = await sharp(fullResult.data, { limitInputPixels: MAX_INPUT_PIXELS, failOn: 'error' })
      .resize({
        width: THUMBNAIL_DIMENSION,
        height: THUMBNAIL_DIMENSION,
        fit: 'inside',
        withoutEnlargement: true,
      })
      .webp({ quality: 75, effort: 4 })
      .toBuffer({ resolveWithObject: true });

    if (detectImageMime(fullResult.data) !== 'image/webp' || detectImageMime(thumbResult.data) !== 'image/webp') {
      throw new AppError('VALIDATION_ERROR', 'Gambar gagal diproses');
    }

    return {
      full: fullResult.data,
      thumb: thumbResult.data,
      width: fullResult.info.width,
      height: fullResult.info.height,
      hash: createHash('sha256').update(fullResult.data).digest('hex'),
    };
  } catch (error) {
    if (error instanceof AppError) throw error;
    throw new AppError('VALIDATION_ERROR', 'Gambar tidak dapat diproses');
  }
}
