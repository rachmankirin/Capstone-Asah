-- FS-22: DP dan Lunas untuk pesanan, serta pemisahan eceran dan pesanan (revisi 29 Des 2026).
--
-- Eceran  = transaksi langsung di kasir.
-- Pesanan = transaksi yang berasal dari preorders.

BEGIN;

alter table transactions
  add column sales_type text not null default 'eceran' check (sales_type in ('eceran', 'pesanan')),
  -- Uang yang sudah diterima sebelum hari pengambilan (DP atau pelunasan).
  add column prepaid_amount numeric(12,2) not null default 0 check (prepaid_amount >= 0),
  add constraint transactions_prepaid_type check (prepaid_amount = 0 or sales_type = 'pesanan');

update transactions t set sales_type = 'pesanan'
 where exists (select 1 from preorders p where p.transaction_id = t.id);

create table preorder_payments (
  id          uuid primary key default gen_random_uuid(),
  client_ref  uuid not null unique,
  preorder_id uuid not null references preorders (id) on delete restrict,
  amount      numeric(12,2) not null check (amount > 0),
  method      payment_method not null,
  created_by  uuid not null references profiles (id) on delete restrict,
  created_at  timestamptz not null default now()
);

create index preorder_payments_preorder_idx on preorder_payments (preorder_id);

alter table preorder_payments enable row level security;
revoke all on table preorder_payments from public, anon, authenticated;
grant select on table preorder_payments to service_role;

create function fn_add_preorder_payment(
  p_preorder_id uuid,
  p_actor uuid,
  p_client_ref uuid,
  p_amount numeric,
  p_method payment_method
) returns preorder_payments
language plpgsql
security definer
set search_path = public
as $$
declare
  v_pre preorders;
  v_pay preorder_payments;
  v_role user_role;
begin
  perform fn_assert_active(p_actor);
  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa mencatat pembayaran' using errcode = 'P0001';
  end if;

  -- Baris pesanan dikunci supaya pembayaran tidak masuk saat pesanan sedang diproses.
  select * into v_pre from preorders where id = p_preorder_id for update;
  if not found then
    raise exception 'NOT_FOUND: pesanan terjadwal tidak ditemukan' using errcode = 'P0001';
  end if;

  select * into v_pay from preorder_payments where client_ref = p_client_ref;
  if found then
    if v_pay.preorder_id <> p_preorder_id or v_pay.amount <> p_amount or v_pay.method <> p_method then
      raise exception 'VALIDATION_ERROR: pembayaran ini sudah tercatat dengan isi berbeda' using errcode = 'P0001';
    end if;
    return v_pay;
  end if;

  if v_pre.status <> 'menunggu' then
    raise exception 'VALIDATION_ERROR: pesanan sudah diproses atau dibatalkan' using errcode = 'P0001';
  end if;

  insert into preorder_payments (client_ref, preorder_id, amount, method, created_by)
  values (p_client_ref, p_preorder_id, p_amount, p_method, p_actor)
  returning * into v_pay;
  return v_pay;
end;
$$;

-- Tambahan dari 0027: memperhitungkan uang yang sudah diterima.
create or replace function fn_process_preorder(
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
  v_tx transactions;
  v_paid numeric(12,2);
  v_last_method payment_method;
begin
  select * into v_pre from preorders where id = p_preorder_id for update;
  if not found then
    raise exception 'NOT_FOUND: pesanan terjadwal tidak ditemukan' using errcode = 'P0001';
  end if;
  if v_pre.status = 'batal' then
    raise exception 'VALIDATION_ERROR: pesanan terjadwal sudah dibatalkan' using errcode = 'P0001';
  end if;

  select coalesce(sum(amount), 0) into v_paid from preorder_payments where preorder_id = v_pre.id;
  select method into v_last_method from preorder_payments
   where preorder_id = v_pre.id order by created_at desc, id desc limit 1;

  -- Pesanan lunas tidak menerima uang lagi, jadi metodenya mengikuti pembayaran terakhir.
  if v_paid > 0 and v_paid >= p_total_confirm then
    p_method := v_last_method;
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

  if v_pre.status = 'menunggu' then
    update transactions
       set sales_type = 'pesanan',
           prepaid_amount = v_paid,
           status = case when v_paid >= total then 'confirmed'::transaction_status else status end,
           payment_status = case when v_paid >= total then 'paid'::payment_status else payment_status end,
           paid_at = case when v_paid >= total then now() else paid_at end
     where id = (v_result -> 'transaction' ->> 'id')::uuid
     returning * into v_tx;

    update preorders
       set status = 'selesai', transaction_id = v_tx.id, updated_by = p_actor, updated_at = now()
     where id = v_pre.id;

    v_result := jsonb_set(v_result, '{transaction}', to_jsonb(v_tx));
  end if;

  return v_result;
end;
$$;

-- Kolom baru di belakang; total_omzet tetap jumlah keduanya.
create or replace view v_daily_sales
as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       count(*)::int                                   as jumlah_transaksi,
       coalesce(sum(t.total - t.tax_amount - t.delivery_fee), 0)::numeric(14,2) as total_omzet,
       t.is_dummy,
       coalesce(sum(t.tax_amount), 0)::numeric(14,2)       as total_pajak,
       coalesce(sum(t.surcharge_amount), 0)::numeric(14,2) as total_surcharge,
       coalesce(sum(t.delivery_fee), 0)::numeric(14,2)     as total_biaya_antar,
       coalesce(sum(t.total - t.tax_amount - t.delivery_fee) filter (where t.sales_type = 'eceran'), 0)::numeric(14,2)  as omzet_eceran,
       coalesce(sum(t.total - t.tax_amount - t.delivery_fee) filter (where t.sales_type = 'pesanan'), 0)::numeric(14,2) as omzet_pesanan,
       (count(*) filter (where t.sales_type = 'pesanan'))::int as jumlah_pesanan
  from transactions t
 where t.status = 'confirmed'
 group by 1, t.is_dummy;

revoke all on function fn_add_preorder_payment(uuid, uuid, uuid, numeric, payment_method) from public, anon, authenticated;
grant execute on function fn_add_preorder_payment(uuid, uuid, uuid, numeric, payment_method) to service_role;
revoke all on function fn_process_preorder(uuid, uuid, payment_method, numeric) from public, anon, authenticated;
grant execute on function fn_process_preorder(uuid, uuid, payment_method, numeric) to service_role;

COMMIT;
