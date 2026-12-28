-- FS-18: pesanan untuk tanggal lain (permintaan mitra 26 Des 2026).
--
-- Pesanan terjadwal disimpan terpisah dari transactions: selama menunggu, stok
-- dan omzet tidak berubah dan isinya masih bisa diganti. Saat pesanan diambil,
-- fn_process_preorder membuat transaksi biasa dan baru di situ stok dipotong.

BEGIN;

create table preorders (
  id             uuid primary key default gen_random_uuid(),
  client_ref     uuid not null unique,
  label          text not null check (char_length(btrim(label)) between 2 and 100),
  pickup_at      timestamptz not null,
  channel        transaction_channel not null default 'offline',
  order_type     order_type not null default 'bawa_pulang',
  surcharge      boolean not null default false,
  delivery_fee   numeric(12,2) not null default 0 check (delivery_fee >= 0),
  items          jsonb not null check (jsonb_typeof(items) = 'array' and jsonb_array_length(items) between 1 and 50),
  note           text check (char_length(note) <= 300),
  status         text not null default 'menunggu' check (status in ('menunggu', 'selesai', 'batal')),
  cancel_reason  text,
  transaction_id uuid unique references transactions (id) on delete restrict,
  created_by     uuid not null references profiles (id) on delete restrict,
  updated_by     uuid not null references profiles (id) on delete restrict,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  constraint preorders_delivery_type check (delivery_fee = 0 or order_type = 'antar'),
  constraint preorders_done check ((status = 'selesai') = (transaction_id is not null)),
  constraint preorders_cancel check (status <> 'batal' or (cancel_reason is not null and char_length(btrim(cancel_reason)) >= 5))
);

create index preorders_waiting_idx on preorders (pickup_at) where status = 'menunggu';

alter table preorders enable row level security;
revoke all on table preorders from public, anon, authenticated;
grant select, insert, update on table preorders to service_role;

-- Pesanan besar (mis. 300 paket) melewati batas 99 per menu. Batas di database
-- dinaikkan jadi 999; kasir biasa tetap dibatasi 99 oleh Joi dan layar kasir.
do $$
declare
  v_def text;
  v_new text;
begin
  select pg_get_functiondef(p.oid) into strict v_def
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.proname = 'fn_create_transaction';
  v_new := replace(replace(v_def, 'v_qty > 99 then', 'v_qty > 999 then'), 'bilangan bulat 1-99''', 'bilangan bulat 1-999''');
  if v_new = v_def then
    raise exception 'batas qty di fn_create_transaction tidak ditemukan';
  end if;
  execute v_new;
end;
$$;

create function fn_process_preorder(
  p_preorder_id uuid,
  p_actor uuid,
  p_method payment_method,
  p_total_confirm numeric
) returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_pre preorders;
  v_result jsonb;
begin
  select * into v_pre from preorders where id = p_preorder_id for update;
  if not found then
    raise exception 'NOT_FOUND: pesanan terjadwal tidak ditemukan' using errcode = 'P0001';
  end if;
  if v_pre.status = 'batal' then
    raise exception 'VALIDATION_ERROR: pesanan terjadwal sudah dibatalkan' using errcode = 'P0001';
  end if;

  -- id pesanan dipakai sebagai client_ref, jadi menekan tombol dua kali tidak
  -- membuat dua transaksi. Role, stok, dan total dicek di fungsi ini.
  v_result := fn_create_transaction(
    p_kasir := p_actor,
    p_client_ref := v_pre.id,
    p_channel := v_pre.channel,
    p_method := p_method,
    p_items := v_pre.items,
    p_total_confirm := p_total_confirm,
    p_note := left('Pesanan terjadwal: ' || v_pre.label || coalesce(' | ' || v_pre.note, ''), 500),
    p_order_type := v_pre.order_type,
    p_surcharge := v_pre.surcharge,
    p_delivery_fee := v_pre.delivery_fee
  );

  update preorders
     set status = 'selesai',
         transaction_id = (v_result -> 'transaction' ->> 'id')::uuid,
         updated_by = p_actor,
         updated_at = now()
   where id = v_pre.id and status = 'menunggu';

  return v_result;
end;
$$;

revoke all on function fn_process_preorder(uuid, uuid, payment_method, numeric) from public, anon, authenticated;
grant execute on function fn_process_preorder(uuid, uuid, payment_method, numeric) to service_role;

COMMIT;
