-- FS-17: pajak resto, surcharge di luar jam, dan biaya antar (permintaan mitra 26 Des 2026).
--
-- `total` tetap jumlah yang dibayar pelanggan. Harga menu saja =
-- total - tax_amount - surcharge_amount - delivery_fee.
-- Transaksi lama tidak punya biaya tambahan, jadi semua kolom baru bernilai 0.
-- Aman diterapkan sebelum backend baru naik: parameter baru punya nilai bawaan.

BEGIN;

create type order_type as enum ('bawa_pulang', 'makan_di_tempat', 'antar');

alter table transactions
  add column order_type order_type not null default 'bawa_pulang',
  add column tax_amount numeric(12,2) not null default 0 check (tax_amount >= 0),
  add column surcharge_amount numeric(12,2) not null default 0 check (surcharge_amount >= 0),
  add column delivery_fee numeric(12,2) not null default 0 check (delivery_fee >= 0),
  add constraint transactions_fees check (tax_amount + surcharge_amount + delivery_fee <= total),
  add constraint transactions_tax_type check (tax_amount = 0 or order_type = 'makan_di_tempat'),
  add constraint transactions_delivery_type check (delivery_fee = 0 or order_type = 'antar');

-- Omzet tidak memuat pajak (titipan) dan biaya antar (ongkos kirim).
-- Surcharge tetap dihitung sebagai omzet. Kolom baru ditambahkan di belakang
-- supaya pembaca view yang lama tidak berubah.
create or replace view v_daily_sales
as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       count(*)::int                                   as jumlah_transaksi,
       coalesce(sum(t.total - t.tax_amount - t.delivery_fee), 0)::numeric(14,2) as total_omzet,
       t.is_dummy,
       coalesce(sum(t.tax_amount), 0)::numeric(14,2)       as total_pajak,
       coalesce(sum(t.surcharge_amount), 0)::numeric(14,2) as total_surcharge,
       coalesce(sum(t.delivery_fee), 0)::numeric(14,2)     as total_biaya_antar
  from transactions t
 where t.status = 'confirmed'
 group by 1, t.is_dummy;

-- Tanda tangan fungsi berubah. Versi lama dihapus supaya PostgREST tidak
-- menemukan dua fungsi dengan nama yang sama.
drop function public.fn_create_transaction(uuid, uuid, transaction_channel, payment_method, jsonb, numeric, text);

-- Isi sama dengan 0019, ditambah jenis pesanan dan tiga biaya.
CREATE OR REPLACE FUNCTION public.fn_create_transaction(p_kasir uuid, p_client_ref uuid, p_channel transaction_channel, p_method payment_method, p_items jsonb, p_total_confirm numeric, p_note text DEFAULT NULL::text, p_order_type order_type DEFAULT 'bawa_pulang', p_surcharge boolean DEFAULT false, p_delivery_fee numeric DEFAULT 0)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_existing transactions;
  v_business_date date := (now() at time zone 'Asia/Jakarta')::date;
  v_latest closing_sessions;
  v_item jsonb;
  v_product products;
  v_pid uuid;
  v_qty integer;
  v_total numeric(12,2) := 0;
  v_tax numeric(12,2) := 0;
  v_surcharge numeric(12,2) := 0;
  v_delivery numeric(12,2) := coalesce(p_delivery_fee, 0);
  v_tx transactions;
  v_tx_id uuid;
  v_pay_status payment_status;
  v_status transaction_status;
  v_paid_at timestamptz;
  v_parent_id uuid;
  v_comp record;
  v_req record;
  v_avail_qty integer;
  v_items jsonb;
  v_low_stock jsonb;
  v_available jsonb;
  v_role user_role;
  v_fp_in text;
  v_fp_db text;
begin
  if p_client_ref is null then
    raise exception 'VALIDATION_ERROR: client_ref wajib diisi' using errcode = 'P0001';
  end if;

  if p_order_type is null or p_surcharge is null then
    raise exception 'VALIDATION_ERROR: jenis pesanan dan surcharge wajib diisi' using errcode = 'P0001';
  end if;
  if v_delivery < 0 or (v_delivery > 0 and p_order_type <> 'antar') then
    raise exception 'VALIDATION_ERROR: biaya antar hanya untuk pesanan antar dan tidak boleh negatif' using errcode = 'P0001';
  end if;

  perform fn_assert_active(p_kasir);

  select role into v_role from profiles where id = p_kasir;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membuat transaksi' using errcode = 'P0001';
  end if;

  perform pg_advisory_xact_lock(71007, 1);
  select * into v_existing from transactions where client_ref = p_client_ref;
  if found then
    v_fp_in := null;
    if p_items is not null and jsonb_typeof(p_items) = 'array' then
      begin
        select coalesce(string_agg(pid || ':' || qty::text, ',' order by pid, qty::text), '')
          into v_fp_in
          from (
            select (e ->> 'product_id')::uuid::text as pid, (e ->> 'qty')::integer as qty
              from jsonb_array_elements(p_items) e
          ) t;
      exception when others then
        raise exception 'VALIDATION_ERROR: product_id atau qty pada items tidak valid' using errcode = 'P0001';
      end;
    end if;
    v_fp_in := coalesce(p_channel::text, '') || '|' || coalesce(p_method::text, '') || '|' || coalesce(v_fp_in, '')
      || '|' || p_order_type::text || '|' || p_surcharge::text || '|' || v_delivery::text;

    select coalesce(string_agg(product_id::text || ':' || qty::text, ',' order by product_id::text, qty::text), '')
      into v_fp_db
      from transaction_items
     where transaction_id = v_existing.id and parent_item_id is null;
    v_fp_db := v_existing.channel::text || '|' || v_existing.payment_method::text || '|' || coalesce(v_fp_db, '')
      || '|' || v_existing.order_type::text || '|' || (v_existing.surcharge_amount > 0)::text || '|' || v_existing.delivery_fee::text;

    if v_fp_in is distinct from v_fp_db then
      raise exception 'VALIDATION_ERROR: client_ref sudah dipakai untuk pesanan yang berbeda' using errcode = 'P0001';
    end if;

    select coalesce(jsonb_agg(to_jsonb(ti)), '[]'::jsonb) into v_items
      from transaction_items ti where ti.transaction_id = v_existing.id;
    return jsonb_build_object(
      'transaction', to_jsonb(v_existing),
      'items', v_items,
      'low_stock', '[]'::jsonb,
      'available_paket', '[]'::jsonb,
      'deduplicated', true
    );
  end if;

  select * into v_latest from closing_sessions
   where status = 'open' and business_date = v_business_date
   limit 1 for update;
  if not found then
    raise exception 'STORE_NOT_OPEN: buka toko hari ini atau selesaikan sesi sebelumnya' using errcode = 'P0001';
  end if;

  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items wajib array dan tidak kosong' using errcode = 'P0001';
  end if;

  drop table if exists pg_temp._req;
  create temp table _req (product_id uuid primary key, qty integer not null) on commit drop;

  for v_item in select * from jsonb_array_elements(p_items) loop
    if not (v_item ? 'product_id') or not (v_item ? 'qty') then
      raise exception 'VALIDATION_ERROR: setiap item wajib punya product_id dan qty' using errcode = 'P0001';
    end if;

    if jsonb_typeof(v_item -> 'qty') is distinct from 'number' then
      raise exception 'VALIDATION_ERROR: qty harus berupa angka' using errcode = 'P0001';
    end if;

    begin
      v_pid := (v_item ->> 'product_id')::uuid;
    exception when others then
      raise exception 'VALIDATION_ERROR: product_id tidak valid' using errcode = 'P0001';
    end;

    begin
      v_qty := (v_item ->> 'qty')::integer;
    exception when others then
      raise exception 'VALIDATION_ERROR: qty harus bilangan bulat' using errcode = 'P0001';
    end;

    if v_qty is null or v_qty <= 0 or v_qty > 99 then
      raise exception 'VALIDATION_ERROR: qty harus bilangan bulat 1-99' using errcode = 'P0001';
    end if;

    select * into v_product from products where id = v_pid;
    if not found then
      raise exception 'VALIDATION_ERROR: produk % tidak ditemukan', v_pid using errcode = 'P0001';
    end if;
    if not v_product.is_active then
      raise exception 'VALIDATION_ERROR: produk % nonaktif', v_product.nama using errcode = 'P0001';
    end if;

    v_total := v_total + (v_product.harga * v_qty);

    if v_product.kategori = 'paket' then
      if not exists (select 1 from paket_items where paket_product_id = v_product.id) then
        raise exception 'VALIDATION_ERROR: paket % belum punya resep', v_product.nama using errcode = 'P0001';
      end if;

      for v_comp in
        select pi.component_product_id, pi.qty as comp_qty, p2.nama, p2.is_active, p2.track_stock
          from paket_items pi
          join products p2 on p2.id = pi.component_product_id
         where pi.paket_product_id = v_product.id
      loop
        if not v_comp.is_active then
          raise exception 'VALIDATION_ERROR: paket % tidak bisa dijual: komponen % nonaktif', v_product.nama, v_comp.nama using errcode = 'P0001';
        end if;

        if v_comp.track_stock then
          insert into _req (product_id, qty)
          values (v_comp.component_product_id, v_comp.comp_qty * v_qty)
          on conflict (product_id) do update set qty = _req.qty + excluded.qty;
        end if;
      end loop;
    elsif v_product.track_stock then
      insert into _req (product_id, qty)
      values (v_product.id, v_qty)
      on conflict (product_id) do update set qty = _req.qty + excluded.qty;
    end if;
  end loop;

  for v_req in
    select r.product_id, r.qty, p.nama, fn_sales_location(p.kategori) as loc
      from _req r
      join products p on p.id = r.product_id
     order by r.product_id
  loop
    select qty into v_avail_qty
      from stock_balances
     where product_id = v_req.product_id and location = v_req.loc
       for update;

    if not found or v_avail_qty < v_req.qty then
      raise exception 'STOCK_INSUFFICIENT: % di % sisa %, butuh %',
        v_req.nama, v_req.loc, coalesce(v_avail_qty, 0), v_req.qty using errcode = 'P0001';
    end if;
  end loop;

  -- Biaya tambahan dihitung dari harga menu, dibulatkan ke rupiah.
  if p_order_type = 'makan_di_tempat' then
    v_tax := round(v_total * 0.10);
  end if;
  if p_surcharge then
    v_surcharge := round(v_total * 0.05);
  end if;
  v_total := v_total + v_tax + v_surcharge + v_delivery;

  if p_total_confirm is null or v_total <> p_total_confirm then
    raise exception 'TOTAL_MISMATCH: total database % tidak sama dengan total dikonfirmasi %',
      v_total, p_total_confirm using errcode = 'P0001';
  end if;

  if p_method = 'tunai' then
    v_pay_status := 'paid';
    v_status := 'confirmed';
    v_paid_at := now();
  else
    v_pay_status := 'pending';
    v_status := 'draft';
    v_paid_at := null;
  end if;

  insert into transactions (
    client_ref, kasir_id, channel, payment_method, payment_status,
    paid_at, status, total, total_verified, note,
    order_type, tax_amount, surcharge_amount, delivery_fee
  ) values (
    p_client_ref, p_kasir, p_channel, p_method, v_pay_status,
    v_paid_at, v_status, v_total, true, p_note,
    p_order_type, v_tax, v_surcharge, v_delivery
  ) returning * into v_tx;
  v_tx_id := v_tx.id;

  for v_item in select * from jsonb_array_elements(p_items) loop
    v_pid := (v_item ->> 'product_id')::uuid;
    v_qty := (v_item ->> 'qty')::integer;
    select * into v_product from products where id = v_pid;

    if v_product.kategori = 'paket' then
      insert into transaction_items (transaction_id, product_id, qty, unit_price, subtotal, is_from_paket)
      values (v_tx_id, v_product.id, v_qty, v_product.harga, v_product.harga * v_qty, false)
      returning id into v_parent_id;

      for v_comp in
        select pi.component_product_id, pi.qty as comp_qty
          from paket_items pi
         where pi.paket_product_id = v_product.id
      loop
        insert into transaction_items (
          transaction_id, product_id, qty, unit_price, subtotal, parent_item_id, is_from_paket
        ) values (
          v_tx_id, v_comp.component_product_id, v_comp.comp_qty * v_qty, 0, 0, v_parent_id, true
        );
      end loop;
    else
      insert into transaction_items (transaction_id, product_id, qty, unit_price, subtotal)
      values (v_tx_id, v_product.id, v_qty, v_product.harga, v_product.harga * v_qty);
    end if;
  end loop;

  for v_req in
    select r.product_id, r.qty, fn_sales_location(p.kategori) as loc
      from _req r
      join products p on p.id = r.product_id
     order by r.product_id
  loop
    perform fn_move_stock(
      p_product_id := v_req.product_id,
      p_type := 'jual',
      p_qty := v_req.qty,
      p_actor := p_kasir,
      p_from := v_req.loc,
      p_transaction_id := v_tx_id
    );
  end loop;

  select coalesce(jsonb_agg(jsonb_build_object(
           'product_id', sb.product_id, 'nama', p.nama, 'location', sb.location,
           'qty', sb.qty, 'min_stock', st.min_stock)), '[]'::jsonb)
    into v_low_stock
    from stock_balances sb
    join products p on p.id = sb.product_id
    join stock_thresholds st on st.product_id = sb.product_id and st.location = sb.location
   where st.min_stock is not null and sb.qty <= st.min_stock
     and sb.product_id in (select product_id from _req);

  select coalesce(jsonb_agg(jsonb_build_object(
           'paket_product_id', va.paket_product_id, 'paket_nama', va.paket_nama,
           'available', va.available, 'komponen_penghambat', va.komponen_penghambat)), '[]'::jsonb)
    into v_available
    from v_paket_availability va
   where va.paket_product_id in (
     select pi.paket_product_id from paket_items pi
      where pi.component_product_id in (select product_id from _req)
   );

  select coalesce(jsonb_agg(to_jsonb(ti)), '[]'::jsonb) into v_items
    from transaction_items ti where ti.transaction_id = v_tx_id;

  return jsonb_build_object(
    'transaction', to_jsonb(v_tx),
    'items', v_items,
    'low_stock', v_low_stock,
    'available_paket', v_available,
    'deduplicated', false
  );
end;
$function$;

-- Isi sama dengan 0019; hanya rumus omzet yang mengikuti v_daily_sales.
CREATE OR REPLACE FUNCTION public.fn_close_store(p_actor uuid, p_sisa_etalase jsonb, p_hasil_perkedel jsonb, p_note text DEFAULT NULL::text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_date date := (now() at time zone 'Asia/Jakarta')::date;
  v_sess closing_sessions;
  v_item jsonb;
  v_product products;
  v_qty integer;
  v_saldo integer;
  v_warnings jsonb := '[]'::jsonb;
  v_total_omzet numeric(12,2);
  v_total_trx integer;
  v_role user_role;
begin
  perform fn_assert_active(p_actor);

  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa menutup toko' using errcode = 'P0001';
  end if;

  perform pg_advisory_xact_lock(71007, 1);
  select * into v_sess from closing_sessions
   where status = 'open' and business_date <= v_date
   order by business_date, session_no
   limit 1 for update;
  if not found then
    raise exception 'STORE_NOT_OPEN: tidak ada sesi terbuka' using errcode = 'P0001';
  end if;
  v_date := v_sess.business_date;

  select coalesce(sum(total - tax_amount - delivery_fee), 0), count(*)::int
    into v_total_omzet, v_total_trx
    from transactions
   where status = 'confirmed'
     and (created_at at time zone 'Asia/Jakarta')::date = v_date;

  select coalesce(jsonb_agg(jsonb_build_object('transaction_id', t.id, 'total', t.total)), '[]'::jsonb)
    into v_warnings
    from transactions t
   where t.status = 'draft'
     and (t.created_at at time zone 'Asia/Jakarta')::date = v_date;

  if jsonb_array_length(v_warnings) > 0 then
    raise exception 'VALIDATION_ERROR: selesaikan transaksi draft pada tanggal sesi sebelum menutup toko' using errcode = 'P0001';
  end if;

  -- Penutupan tidak boleh melakukan koreksi atau mencatat hasil produksi.
  if jsonb_typeof(coalesce(p_sisa_etalase, '[]'::jsonb)) <> 'array'
     or jsonb_typeof(coalesce(p_hasil_perkedel, '[]'::jsonb)) <> 'array' then
    raise exception 'VALIDATION_ERROR: input harus array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(coalesce(p_hasil_perkedel, '[]'::jsonb)) > 0 then
    raise exception 'VALIDATION_ERROR: catat produksi melalui Persediaan' using errcode = 'P0001';
  end if;
  -- Kunci saldo sebelum validasi; termasuk produk nonaktif yang masih bersaldo.
  perform 1 from stock_balances b join products p on p.id=b.product_id
    where b.location='etalase' and p.kategori='potongan_ayam'
    order by b.product_id for update of b;
  if exists (select 1 from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) x
    group by x->>'product_id' having count(*)>1) then
    raise exception 'VALIDATION_ERROR: produk duplikat' using errcode = 'P0001';
  end if;
  for v_item in select * from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) loop
    select * into v_product from products where id=(v_item->>'product_id')::uuid;
    if not found or v_product.kategori <> 'potongan_ayam' or not v_product.track_stock then
      raise exception 'VALIDATION_ERROR: produk ayam tidak valid' using errcode = 'P0001';
    end if;
    v_qty := (v_item->>'qty_sisa')::integer;
    select qty into v_saldo from stock_balances where product_id=v_product.id and location='etalase';
    if v_qty is null or v_qty<=0 or v_saldo is null or v_qty<>v_saldo then
      raise exception 'VALIDATION_ERROR: stok fisik berbeda; koreksi oleh owner terlebih dahulu' using errcode = 'P0001';
    end if;
  end loop;
  if exists (select 1 from stock_balances b join products p on p.id=b.product_id
    where b.location='etalase' and p.kategori='potongan_ayam' and b.qty>0
    and not exists (select 1 from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) x
      where (x->>'product_id')::uuid=b.product_id)) then
    raise exception 'VALIDATION_ERROR: masih ada stok ayam etalase yang belum dicatat; periksa juga produk nonaktif' using errcode = 'P0001';
  end if;
  for v_item in select * from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) loop
    perform fn_move_stock(p_product_id := (v_item->>'product_id')::uuid,
      p_type := 'sisa_ke_perkedel', p_qty := (v_item->>'qty_sisa')::integer,
      p_actor := p_actor, p_from := 'etalase', p_closing_session_id := v_sess.id);
  end loop;

  update closing_sessions
     set status = 'closed', closed_by = p_actor, closed_at = now(),
         total_omzet = v_total_omzet, total_transaksi = v_total_trx
   where id = v_sess.id
   returning * into v_sess;

  return jsonb_build_object('session', to_jsonb(v_sess), 'warnings', v_warnings);
end;
$function$;

revoke all on function public.fn_create_transaction(uuid, uuid, transaction_channel, payment_method, jsonb, numeric, text, order_type, boolean, numeric)
  from public, anon, authenticated;
grant execute on function public.fn_create_transaction(uuid, uuid, transaction_channel, payment_method, jsonb, numeric, text, order_type, boolean, numeric)
  to service_role;
revoke all on function public.fn_close_store(uuid, jsonb, jsonb, text) from public, anon, authenticated;
grant execute on function public.fn_close_store(uuid, jsonb, jsonb, text) to service_role;

COMMIT;
