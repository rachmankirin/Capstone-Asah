-- FS-22: DP dikembalikan penuh saat pesanan batal (keputusan ketua 29 Des 2026).
--
-- Pesanan batal tidak bisa diubah lagi, jadi updated_by dan updated_at sekaligus
-- mencatat siapa dan kapan uangnya dikembalikan.

BEGIN;

alter table preorders
  add column refund_amount numeric(12,2) not null default 0 check (refund_amount >= 0),
  add column refund_method payment_method,
  add constraint preorders_refund check (
    (refund_amount = 0 and refund_method is null)
    or (refund_amount > 0 and status = 'batal' and refund_method is not null and refund_method in ('tunai', 'transfer'))
  );

create function fn_cancel_preorder(
  p_preorder_id uuid,
  p_actor uuid,
  p_reason text,
  p_refund_amount numeric default 0,
  p_refund_method payment_method default null
) returns preorders
language plpgsql
security definer
set search_path = public
as $$
declare
  v_pre preorders;
  v_role user_role;
  v_paid numeric(12,2);
begin
  perform fn_assert_active(p_actor);
  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membatalkan pesanan' using errcode = 'P0001';
  end if;

  -- Baris pesanan dikunci supaya DP tidak bertambah di tengah pembatalan.
  select * into v_pre from preorders where id = p_preorder_id for update;
  if not found then
    raise exception 'NOT_FOUND: pesanan terjadwal tidak ditemukan' using errcode = 'P0001';
  end if;
  -- Sengaja ditolak, bukan dianggap berhasil, supaya uangnya tidak dikembalikan dua kali.
  if v_pre.status = 'batal' then
    raise exception 'VALIDATION_ERROR: pesanan sudah dibatalkan sebelumnya, jangan kembalikan uangnya lagi' using errcode = 'P0001';
  end if;
  if v_pre.status <> 'menunggu' then
    raise exception 'VALIDATION_ERROR: pesanan sudah diproses' using errcode = 'P0001';
  end if;

  select coalesce(sum(amount), 0) into v_paid from preorder_payments where preorder_id = v_pre.id;
  if coalesce(p_refund_amount, 0) <> v_paid then
    raise exception 'VALIDATION_ERROR: uang yang harus dikembalikan Rp%, muat ulang halaman', trunc(v_paid) using errcode = 'P0001';
  end if;
  if v_paid > 0 and (p_refund_method is null or p_refund_method not in ('tunai', 'transfer')) then
    raise exception 'VALIDATION_ERROR: pilih pengembalian lewat tunai atau transfer' using errcode = 'P0001';
  end if;

  update preorders
     set status = 'batal',
         cancel_reason = p_reason,
         refund_amount = v_paid,
         refund_method = case when v_paid > 0 then p_refund_method end,
         updated_by = p_actor,
         updated_at = now()
   where id = v_pre.id
   returning * into v_pre;
  return v_pre;
end;
$$;

revoke all on function fn_cancel_preorder(uuid, uuid, text, numeric, payment_method) from public, anon, authenticated;
grant execute on function fn_cancel_preorder(uuid, uuid, text, numeric, payment_method) to service_role;

COMMIT;
