-- FS-21: harga khusus ojol (revisi 29 Des 2026). Kosong = sama dengan harga biasa.

BEGIN;

alter table products
  add column harga_ojol numeric(12,2) check (harga_ojol >= 0);

-- fn_create_transaction membaca produk di dua tempat (hitung total dan simpan
-- item). Setelah keduanya, harga diganti harga ojol kalau channel-nya ojol.
do $$
declare
  v_old constant text := 'select * into v_product from products where id = v_pid;';
  v_def text;
begin
  select pg_get_functiondef(p.oid) into strict v_def
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.proname = 'fn_create_transaction';
  if (length(v_def) - length(replace(v_def, v_old, ''))) / length(v_old) <> 2 then
    raise exception 'isi fn_create_transaction tidak seperti yang diharapkan';
  end if;
  execute replace(v_def, v_old, v_old || '
    if p_channel = ''ojol'' then
      v_product.harga := coalesce(v_product.harga_ojol, v_product.harga);
    end if;');
end;
$$;

COMMIT;
