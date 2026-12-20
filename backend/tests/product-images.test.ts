import { describe, expect, it } from 'vitest';
import sharp from 'sharp';
import {
  MAX_PRODUCT_IMAGE_BYTES,
  buildProductImagePaths,
  buildPublicImageUrl,
  detectImageMime,
  processProductImage,
} from '../src/lib/imageProcessing.js';

const PRODUCT_ID = '11111111-2222-4333-8444-555555555555';

describe('gambar produk: validasi dan normalisasi', () => {
  it('mengenali magic bytes JPEG, PNG, WebP dan menolak teks/SVG', async () => {
    const png = await sharp({ create: { width: 4, height: 4, channels: 4, background: '#ff0000' } }).png().toBuffer();
    const jpeg = await sharp(png).jpeg().toBuffer();
    const webp = await sharp(png).webp().toBuffer();

    expect(detectImageMime(png)).toBe('image/png');
    expect(detectImageMime(jpeg)).toBe('image/jpeg');
    expect(detectImageMime(webp)).toBe('image/webp');
    expect(detectImageMime(Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"></svg>'))).toBeNull();
    expect(detectImageMime(Buffer.from('bukan gambar'))).toBeNull();
  });

  it('mengubah gambar besar menjadi WebP dan thumbnail yang lebih kecil', async () => {
    const png = await sharp({
      create: { width: 1600, height: 1000, channels: 4, background: { r: 160, g: 40, b: 30, alpha: 1 } },
    }).png().toBuffer();

    const result = await processProductImage(png);
    const fullMeta = await sharp(result.full).metadata();
    const thumbMeta = await sharp(result.thumb).metadata();

    expect(result.hash).toMatch(/^[0-9a-f]{64}$/);
    expect(fullMeta.format).toBe('webp');
    expect(fullMeta.width).toBeLessThanOrEqual(1200);
    expect(fullMeta.height).toBeLessThanOrEqual(1200);
    expect(thumbMeta.format).toBe('webp');
    expect(Math.max(thumbMeta.width ?? 0, thumbMeta.height ?? 0)).toBeLessThanOrEqual(320);
    expect(result.width).toBe(fullMeta.width);
    expect(result.height).toBe(fullMeta.height);
  });

  it('menolak file bukan gambar, file kosong, dan file melebihi batas 4 MB', async () => {
    expect(MAX_PRODUCT_IMAGE_BYTES).toBe(4 * 1024 * 1024);
    await expect(processProductImage(Buffer.alloc(0))).rejects.toMatchObject({ code: 'VALIDATION_ERROR' });
    await expect(processProductImage(Buffer.from('<svg></svg>'))).rejects.toMatchObject({ code: 'VALIDATION_ERROR' });
    await expect(processProductImage(Buffer.alloc(MAX_PRODUCT_IMAGE_BYTES + 1))).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
      message: 'Ukuran gambar maksimal 4 MB',
    });
  });

  it('membuat path object yang aman dan URL publik ter-encode', () => {
    const hash = 'a'.repeat(64);
    expect(buildProductImagePaths(PRODUCT_ID, hash)).toEqual({
      imagePath: `products/${PRODUCT_ID}/${hash}.webp`,
      thumbPath: `products/${PRODUCT_ID}/${hash}-thumb.webp`,
    });
    expect(() => buildProductImagePaths('../owner', hash)).toThrow();
    expect(() => buildProductImagePaths(PRODUCT_ID, '../hash')).toThrow();
    expect(buildPublicImageUrl('https://contoh.supabase.co/', `products/${PRODUCT_ID}/${hash}.webp`))
      .toBe(`https://contoh.supabase.co/storage/v1/object/public/product-images/products/${PRODUCT_ID}/${hash}.webp`);
    expect(buildPublicImageUrl('https://contoh.supabase.co', null)).toBeNull();
  });
});
