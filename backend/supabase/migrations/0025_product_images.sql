-- FS-06: gambar produk opsional disimpan di Supabase Storage, bukan di PostgreSQL.
-- Database hanya menyimpan object key dan waktu pembaruan.

alter table public.products
  add column if not exists image_path text,
  add column if not exists image_thumb_path text,
  add column if not exists image_updated_at timestamptz;

alter table public.products drop constraint if exists products_image_path_check;
alter table public.products
  add constraint products_image_path_check check (
    image_path is null or (
      char_length(image_path) between 1 and 300
      and image_path not like '/%'
      and image_path not like '%..%'
    )
  );

alter table public.products drop constraint if exists products_image_thumb_path_check;
alter table public.products
  add constraint products_image_thumb_path_check check (
    image_thumb_path is null or (
      char_length(image_thumb_path) between 1 and 300
      and image_thumb_path not like '/%'
      and image_thumb_path not like '%..%'
    )
  );

alter table public.products drop constraint if exists products_image_pair_check;
alter table public.products
  add constraint products_image_pair_check check (
    (image_path is null and image_thumb_path is null)
    or (image_path is not null and image_thumb_path is not null)
  );

-- Bucket publik untuk gambar produk. Penulisan hanya lewat backend service_role;
-- tidak ada policy write untuk anon/authenticated.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('product-images', 'product-images', true, 5242880, array['image/webp']::text[])
on conflict (id) do update
set public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;
