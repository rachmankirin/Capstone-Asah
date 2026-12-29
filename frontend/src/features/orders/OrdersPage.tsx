import { useEffect, useState, useRef } from 'react';
import { RefreshCw, ShoppingCart, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import TransactionHistory from './TransactionHistory';
import TransactionDetailModal from './TransactionDetailModal';
import VoidTransactionModal from './VoidTransactionModal';
import OrderStats from './OrderStats';
import OrderFilters, { type CatalogCategory, type CatalogSort } from './OrderFilters';
import ProductCatalog from './ProductCatalog';
import OrderCart from './OrderCart';
import PreorderForm from './PreorderForm';
import PreorderPanel from './PreorderPanel';
import NotaModal from './NotaModal';
import { preorderNota, transactionNota, type NotaData } from './nota.utils';
import { preorderFees, preorderPaid } from './preorders.utils';
import StoreStatus from './StoreStatus';
import PaymentModal from './PaymentModal';
import PaymentSuccessModal from './PaymentSuccessModal';
import StoreModal from './StoreModal';
import { isAxiosError } from 'axios';
import { getOrderCatalog, getOrdersError, getStoreCurrent, getTransactions, getClosingItems, createTransaction, settlePayment, openStore, reopenStore, closeStore, voidTransaction, cancelOjolOrder, markLossSettled, getPreorders, createPreorder, updatePreorder, cancelPreorder, processPreorder, addPreorderPayment, getPreorderRefunds } from './services/orders.service';
import { buildCatalogEntries, countPackages, entryQty, MIN_PACKAGES, setEntryQty, type CatalogEntry } from './packageGroups';
import { vibrateAlert } from '../../utils/vibrate';
import { buildTransactionRequest, newClientRef, calculateCartTotal, calculateFees, isOutsideNormalHours, amountDue, CHANNEL_LABELS, formatRupiah, getOrderStatus, ORDER_STATUS_LABELS, pricedCatalog, sortTransactions, transactionFees, wibDate } from './orders.utils';
import type { ClosingItem, CloseStoreRequest, CreateTransactionRequest, CreateTransactionResult, Transaction, CartItem, OrderProduct, TransactionHistoryItem, StoreCurrent, OrderDisplayStatus, PaymentMethod, SalesChannel, CancelReason, OrderFees, OrderType, SalesType, Preorder, PreorderInput, PreorderRefund } from './types/orders.types';
export default function OrdersPage() {
  const { accessToken, user } = useAuth();
  const navigate = useNavigate();
  const [detail, setDetail] = useState<TransactionHistoryItem | null>(null);
  const [cancel, setCancel] = useState<{
    transaction: TransactionHistoryItem;
    ojol: boolean;
  } | null>(null);
  const [loss, setLoss] = useState<TransactionHistoryItem | null>(null);
  const [payment, setPayment] = useState(false);
  const [nota, setNota] = useState<NotaData | null>(null);
  const [salesType, setSalesType] = useState<SalesType | 'all'>('all');
  const paymentRef = useRef<{ key: string; ref: string } | null>(null);
  const [tx, setTx] = useState<Transaction | null>(null);
  const [success, setSuccess] = useState<Transaction | null>(null);
  const [storeMode, setStoreMode] = useState<'open' | 'reopen' | 'close' | null>(null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState('');
  const [notice, setNotice] = useState('');
  const [qtyWarning, setQtyWarning] = useState('');
  const [lowStock, setLowStock] = useState<CreateTransactionResult['low_stock']>([]);
  const [retry, setRetry] = useState<CreateTransactionRequest | null>(null);
  const lock = useRef(false);
  const [catalog, setCatalog] = useState<OrderProduct[]>([]);
  const [closingItems, setClosingItems] = useState<ClosingItem[]>([]);
  const [rows, setRows] = useState<TransactionHistoryItem[]>([]);
  const [store, setStore] = useState<StoreCurrent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const [cart, setCart] = useState<CartItem[]>([]);
  const [reviewItems, setReviewItems] = useState<CartItem[]>([]);
  const [note, setNote] = useState('');
  const [channel, setChannel] = useState<SalesChannel>('offline');
  const [method, setMethod] = useState<PaymentMethod>('tunai');
  const [orderType, setOrderType] = useState<OrderType>('bawa_pulang');
  const [deliveryFee, setDeliveryFee] = useState('');
  // null = ikuti jam sekarang; terisi setelah kasir mengubahnya sendiri.
  const [surchargeChoice, setSurchargeChoice] = useState<boolean | null>(null);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<CatalogCategory>('all');
  const [sort, setSort] = useState<CatalogSort>('asc');
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(12);
  const [filter, setFilter] = useState<OrderDisplayStatus | 'all'>('all');
  const [historyPage, setHistoryPage] = useState(1);
  const [historySize, setHistorySize] = useState(5);
  const [historySearch, setHistorySearch] = useState('');
  const [tab, setTab] = useState<'catalog' | 'cart' | 'history' | 'preorder'>('catalog');
  const [preorders, setPreorders] = useState<Preorder[] | null>([]);
  const [refunds, setRefunds] = useState<PreorderRefund[] | null>([]);
  // clientRef dibuat sekali per form supaya simpan ulang tidak mendobel pesanan.
  const [preorderForm, setPreorderForm] = useState<{ preorder: Preorder | null; clientRef: string } | null>(null);
  const [processing, setProcessing] = useState<{ preorder: Preorder; method: PaymentMethod } | null>(null);
  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    const signal = controller.signal;
    Promise.all([
      getOrderCatalog(accessToken, signal),
      getStoreCurrent(signal).then(async (s) => ({
        s,
        t: await getTransactions(s.sesi_tertunda && s.sesi ? s.sesi.business_date : wibDate(), signal),
      })),
      getClosingItems(signal),
      // Kasir tetap bisa berjualan walau daftar ini gagal dimuat.
      getPreorders(signal).catch(() => null),
      getPreorderRefunds(signal).catch(() => null),
    ]).then(([c, { s, t }, closing, scheduled, refunded]) => {
      if (!signal.aborted) {
        setCatalog(c);
        setClosingItems(closing);
        setPreorders(scheduled);
        setRefunds(refunded);
        setStore(s);
        setRows(t);
        setError('');
      }
    }).catch(e => {
      if (!signal.aborted) setError(getOrdersError(e));
    }).finally(() => {
      if (!signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [accessToken, revision]);
  // Pesanan terjadwal selalu memakai harga biasa.
  const baseEntries = buildCatalogEntries(catalog);
  const orderCatalog = pricedCatalog(catalog, channel);
  const entries = buildCatalogEntries(orderCatalog);
  const keyword = search.trim().toLocaleLowerCase('id');
  const filtered = entries.filter(e => (category === 'all' || e.variants[0].product.kategori === category)
    && [e.nama, ...e.variants.map(v => v.product.nama)].some(nama => nama.toLocaleLowerCase('id').includes(keyword))).sort((a, b) => sort === 'priceAsc'
      ? a.harga - b.harga
      : sort === 'priceDesc'
        ? b.harga - a.harga
        : sort === 'desc' ? b.nama.localeCompare(a.nama, 'id') : a.nama.localeCompare(b.nama, 'id'));
  const names = new Map(catalog.map(p => [p.id, p.nama]));
  const history = sortTransactions(rows).filter(t => (salesType === 'all' || (t.sales_type ?? 'eceran') === salesType) && (filter === 'all' || getOrderStatus(t) === filter)
    && (`${t.id} ${t.created_at} ${t.transaction_items.map(i => names.get(i.product_id) ?? i.product_id).join(' ')}`).toLowerCase().includes(historySearch.trim().toLowerCase()));
  const hp = Math.min(historyPage, Math.max(1, Math.ceil(history.length / historySize)));
  // Harga ojol ditagih platform, jadi surcharge tidak dicentang otomatis.
  const surcharge = surchargeChoice ?? (channel !== 'ojol' && isOutsideNormalHours());
  let fees: OrderFees | null = null;
  try {
    fees = calculateFees(calculateCartTotal(cart, orderCatalog), orderType, surcharge, Number(deliveryFee));
  }
  catch { /* missing product: prevent checkout */ }
  const processingFees = processing && preorderFees(processing.preorder, catalog);
  const disabled = loading || !!error || busy || !!retry || store?.sesi?.status !== 'open' || !!store?.sesi_tertunda;
  const itemCount = cart.reduce((n, i) => n + i.qty, 0);
  function changeQty(entry: CatalogEntry, qty: number) {
    const current = entryQty(cart, entry);
    if (retry || busy || (qty > current && disabled))
      return;
    // Paket pertama langsung 2 karena pesanan paket minimal 2.
    const isPackage = entry.variants[0].product.kategori === 'paket';
    const target = isPackage && current === 0 && qty === 1 && countPackages(cart, catalog) === 0 ? MIN_PACKAGES : qty;
    const next = setEntryQty(cart, entry, target, orderCatalog);
    const added = entryQty(next, entry);
    setCart(next);
    setQtyWarning(added < target ? `${entry.nama} hanya bisa ${added} karena stok atau batas jumlah.` : '');
  }
  // Produk yang hilang dari katalog tetap harus bisa dikeluarkan dari keranjang.
  function removeMissing(id: string) {
    if (!retry && !busy) setCart(old => old.filter(i => i.product_id !== id));
  }
  function chooseFilter(v: OrderDisplayStatus | 'all') {
    setFilter(v);
    setHistoryPage(1);
    setTab('history');
  }
  function reload() {
    setLoading(true);
    setRevision(v => v + 1);
  }
  async function run(action: () => Promise<void>) {
    if (lock.current)
      return; lock.current = true; setBusy(true); setActionError(''); try {
        await action();
      }
    catch (e) {
      setActionError(getOrdersError(e));
    }
    finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function savePreorder(input: PreorderInput) {
    if (!preorderForm) return;
    void run(async () => {
      if (preorderForm.preorder) await updatePreorder(preorderForm.preorder.id, input);
      else await createPreorder(preorderForm.clientRef, input);
      setPreorderForm(null);
      setNotice('Pesanan terjadwal disimpan. Stok belum berkurang.');
      reload();
    });
  }
  function finishProcess(target = processing) {
    if (!target) return;
    void run(async () => {
      const total = preorderFees(target.preorder, catalog)?.total ?? 0;
      const { transaction: t, low_stock } = await processPreorder(target.preorder.id, target.method, total);
      warnLowStock(low_stock);
      setProcessing(null);
      reload();
      if (getOrderStatus(t) === 'confirmed') {
        setPayment(false);
        setSuccess(t);
      } else {
        setTx(t);
      }
    });
  }
  function payPreorder(preorder: Preorder, amount: number, method: PaymentMethod) {
    // Ref yang sama dipakai saat mengulang pembayaran yang sama, supaya tidak tercatat dobel.
    const key = `${preorder.id}:${preorder.payments.length}:${amount}:${method}`;
    if (paymentRef.current?.key !== key) paymentRef.current = { key, ref: newClientRef() };
    const { ref } = paymentRef.current;
    void run(async () => {
      await addPreorderPayment(preorder.id, ref, amount, method);
      setNotice(`Pembayaran ${formatRupiah(amount)} untuk ${preorder.label} tersimpan.`);
      reload();
    });
  }
  function begin() {
    setReviewItems(cart.map((item) => ({ ...item })));
    setTx(null);
    setActionError('');
    setPayment(true);
  }
  function warnLowStock(items: CreateTransactionResult['low_stock']) {
    setLowStock(items);
    if (items.length) vibrateAlert();
  }
  function create() {
    void run(async () => {
      const payload = retry ?? buildTransactionRequest(cart, orderCatalog, channel, method, newClientRef(), note, orderType, surcharge, Number(deliveryFee)); setRetry(payload); let result; try {
        result = await createTransaction(payload);
      }
      catch (e) {
        if (isAxiosError(e) && e.response && [400, 401, 403, 404, 422].includes(e.response.status))
          setRetry(null);
        throw e;
      } setRetry(null); warnLowStock(result.low_stock); setQtyWarning(''); setCart([]); setNote(''); setChannel('offline'); setMethod('tunai'); setOrderType('bawa_pulang'); setDeliveryFee(''); setSurchargeChoice(null); reload(); if (result.deduplicated)
        setNotice('Pesanan sudah pernah tercatat sebelumnya — tidak ada transaksi baru yang dibuat.'); const t = result.transaction; if (getOrderStatus(t) === 'confirmed') {
        setPayment(false);
        setSuccess(t);
      }
      else if (getOrderStatus(t) === 'pending' || getOrderStatus(t) === 'failed') {
        setTx(t);
      }
      else {
        setPayment(false);
        setNotice('Transaksi sudah tercatat dengan status ' + ORDER_STATUS_LABELS[getOrderStatus(t)]);
      }
    });
  }
  function settle(result: 'paid' | 'failed', cash = false) {
    if (!tx)
      return; void run(async () => {
        const t = await settlePayment(tx.id, { result, switch_to_cash: cash }); setPayment(false); setTx(null); reload(); if (getOrderStatus(t) === 'confirmed')
          setSuccess(t);
        else
          setNotice('Pembayaran ditandai gagal. Ganti ke tunai atau batalkan melalui riwayat.');
      });
  }
  function storeAction(payload: CloseStoreRequest) {
    void run(async () => {
      if (storeMode === 'close') {
        if (rows.some(t => t.status === 'draft'))
          throw new Error('Selesaikan semua transaksi draft sebelum menutup toko.');
        const result = await closeStore(payload);
        setNotice(result.warnings?.length
          ? 'Toko ditutup dengan catatan: ' + JSON.stringify(result.warnings)
          : 'Toko berhasil ditutup.');
      }
      else if (storeMode === 'reopen') {
        await reopenStore(payload.note ?? '');
        setNotice('Toko dibuka ulang.');
      }
      else {
        await openStore(payload.note ?? undefined);
        setNotice('Toko berhasil dibuka.');
      } setStoreMode(null); reload();
    });
  }
  return <section className="@container/orders min-w-0 space-y-4 text-gray-900"><header className="flex flex-wrap items-center justify-between gap-3">
    <div>
      <h1 className="text-2xl font-bold">Pesanan</h1>
      <p className="mt-1 text-sm text-gray-500">Catat penjualan harian dan pantau status tiap pesanan.</p>
    </div>
    <button
      type="button"
      disabled={loading}
      onClick={() => {
        setLoading(true);
        setError('');
        setRevision(v => v + 1);
      }}
      className="flex items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm disabled:opacity-50"
    ><RefreshCw size={16} /> Muat ulang</button>
  </header><StoreStatus
      data={store}
      disabled={loading || busy || !!error || !!retry}
      onAction={() => {
        setActionError('');
        setStoreMode(store?.sesi?.status === 'open' ? 'close' : store?.sesi ? 'reopen' : 'open');
      }}
    />{notice
      && <div
        role="status"
        className="flex items-center justify-between gap-3 rounded-lg bg-green-50 p-3 text-sm text-green-800"
      >
        <span>
          {notice}
        </span>
        <button
          type="button"
          aria-label="Tutup notifikasi"
          onClick={() => setNotice('')}
          className="shrink-0 rounded-md p-1 hover:bg-green-100"
        >
          <X size={18} />
        </button>
      </div>}{lowStock.length > 0
        && <div
          role="alert"
          className="flex items-start justify-between gap-3 rounded-lg bg-amber-100 p-3 text-sm text-amber-900"
        >
          <span><strong>Stok menipis:</strong> {lowStock.map(i => `${i.nama} sisa ${i.qty}`).join(', ')}</span>
          <button
            type="button"
            aria-label="Tutup peringatan stok"
            onClick={() => setLowStock([])}
            className="shrink-0 rounded-md p-1 hover:bg-amber-200"
          >
            <X size={18} />
          </button>
        </div>}{retry && !payment
        && <button
          className="rounded-lg bg-amber-100 p-3 text-sm"
          onClick={begin}
        >Hasil transaksi belum pasti. Ulangi request yang sama.</button>}{loading && <p
          role="status"
          className="text-sm text-gray-500"
        >Memuat data pesanan...</p>}{error
          && <p
            role="alert"
            className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
          >
            {error}
          </p>}<div className={`${tab === 'history' ? 'block' : 'hidden'} @min-[950px]/orders:block`}><OrderStats
      rows={rows}
      onFilter={chooseFilter}
      active={filter}
      unavailable={loading || !!error}
    /></div><div className="sticky top-0 z-20 -mx-4 space-y-2 bg-[#F8F9FB] px-4 py-2 @min-[950px]/orders:hidden">
      <div className="grid grid-cols-4 gap-1.5">
        {([{ id: 'catalog', label: 'Buat pesanan' }, { id: 'cart', label: `Keranjang (${itemCount})` }, { id: 'history', label: 'Daftar pesanan' }, { id: 'preorder', label: `Terjadwal (${preorders?.length ?? '—'})` }] as const).map(t => <button
          type="button"
          key={t.id}
          onClick={() => setTab(t.id)}
          className={`rounded-lg px-1 py-2 text-xs font-semibold ${tab === t.id ? 'bg-brand text-white' : 'border border-gray-200 bg-white'}`}
        >
          {t.label}
        </button>)}
      </div>
      {tab === 'catalog' && itemCount > 0 && <button
        type="button"
        onClick={() => setTab('cart')}
        className="flex w-full items-center justify-between gap-2 rounded-lg bg-brand px-3 py-3 text-sm font-semibold text-white shadow-md"
      >
        <span className="flex items-center gap-2"><ShoppingCart size={16} /> {itemCount} item</span>
        <span className="tabular-nums">{fees === null ? '—' : formatRupiah(fees.total)} · Lihat keranjang</span>
      </button>}
      {(tab === 'catalog' || tab === 'cart') && qtyWarning && <p role="status" className="rounded-lg bg-amber-100 px-3 py-2 text-xs text-amber-900">{qtyWarning}</p>}
    </div><div className="grid items-start gap-4 @min-[950px]/orders:grid-cols-[minmax(0,2fr)_minmax(290px,1fr)]">
      <div
        className={`${tab === 'catalog' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0 rounded-xl border border-gray-200 bg-white p-4`}
      >
        <div className="@container space-y-4">
          <header>
            <p className="text-xs font-bold uppercase text-brand">Buat pesanan</p>
            <h2 className="font-bold">Pilih menu lalu tambahkan ke keranjang</h2>
          </header>
          {!loading && !error && disabled
            && <p className="rounded-lg bg-amber-50 p-2 text-xs text-amber-800">
              {store?.sesi_tertunda
                ? 'Selesaikan sesi sebelumnya terlebih dahulu.'
                : 'Toko belum buka. Penambahan menu dinonaktifkan.'}
            </p>}
          <div>
            <p className="mb-1 text-xs text-gray-600">Pesanan dari</p>
            <div className="grid grid-cols-3 gap-2">
              {(Object.keys(CHANNEL_LABELS) as SalesChannel[]).map(c => <button
                key={c}
                type="button"
                aria-pressed={channel === c}
                disabled={!!retry}
                onClick={() => setChannel(c)}
                className={`rounded-lg border px-2 py-2.5 text-sm ${channel === c ? 'border-brand bg-brand-soft font-semibold text-brand' : 'border-gray-200'}`}
              >{CHANNEL_LABELS[c]}</button>)}
            </div>
            {channel === 'ojol' && <p className="mt-1 text-xs text-gray-600">Harga yang tampil adalah harga ojol.</p>}
          </div>
          <OrderFilters
            search={search}
            category={category}
            sort={sort}
            onSearch={v => {
              setSearch(v);
              setPage(1);
            }}
            onCategory={v => {
              setCategory(v);
              setPage(1);
            }}
            onSort={v => {
              setSort(v);
              setPage(1);
            }}
          />
          <ProductCatalog
            loading={loading && catalog.length === 0}
            failed={!!error && catalog.length === 0}
            entries={filtered}
            catalog={orderCatalog}
            cart={cart}
            page={page}
            size={size}
            onPage={setPage}
            onSize={v => {
              setSize(v);
              setPage(1);
            }}
            onQty={changeQty}
            disabled={disabled}
          />
        </div>
      </div>
      <div className={`${tab === 'cart' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0 @min-[950px]/orders:sticky @min-[950px]/orders:top-4 @min-[950px]/orders:max-h-[calc(100dvh-7rem)] @min-[950px]/orders:overflow-y-auto`}>
        <OrderCart
          cart={cart}
          entries={entries}
          catalog={orderCatalog}
          fees={fees}
          orderType={orderType}
          surcharge={surcharge}
          deliveryFee={deliveryFee}
          onOrderType={v => {
            if (!retry)
              setOrderType(v);
          }}
          onSurcharge={v => {
            if (!retry)
              setSurchargeChoice(v);
          }}
          onDeliveryFee={v => {
            if (!retry)
              setDeliveryFee(v);
          }}
          note={note}
          channel={channel}
          method={method}
          onNote={v => {
            if (!retry)
              setNote(v);
          }}
          onChannel={v => {
            if (!retry)
              setChannel(v);
          }}
          onMethod={v => {
            if (!retry)
              setMethod(v);
          }}
          onQty={changeQty}
          onRemoveMissing={removeMissing}
          disabled={disabled}
          onCheckout={begin}
        />
      </div>
    </div><section
      className={`${tab === 'history' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0 space-y-3 rounded-xl border border-gray-200 bg-white p-4`}
    >
      <div className="grid grid-cols-3 gap-2" role="group" aria-label="Data penjualan">
        {([['all', 'Semua'], ['eceran', 'Eceran'], ['pesanan', 'Pesanan']] as const).map(([id, label]) => <button
          key={id}
          type="button"
          aria-pressed={salesType === id}
          onClick={() => {
            setSalesType(id);
            setHistoryPage(1);
          }}
          className={`rounded-lg border px-2 py-2.5 text-sm ${salesType === id ? 'border-brand bg-brand-soft font-semibold text-brand' : 'border-gray-200'}`}
        >{label}</button>)}
      </div>
      <TransactionHistory
        rows={rows}
        history={history}
        names={names}
        filter={filter}
        search={historySearch}
        page={hp}
        size={historySize}
        disabled={busy || loading || !!error || !!retry}
        owner={user?.role === 'owner'}
        activeBusinessDate={store?.sesi?.business_date ?? wibDate()}
        onFilter={chooseFilter}
        onSearch={v => {
          setHistorySearch(v);
          setHistoryPage(1);
        }}
        onPage={setHistoryPage}
        onSize={v => {
          setHistorySize(v);
          setHistoryPage(1);
        }}
        onDetail={setDetail}
        onPay={t => {
          setReviewItems([]);
          setTx(t);
          setActionError('');
          setPayment(true);
        }}
        onVoid={(transaction, ojol) => {
          setActionError('');
          setCancel({ transaction, ojol });
        }}
        onLoss={t => {
          setActionError('');
          setLoss(t);
        }}
      />
    </section><section
      className={`${tab === 'preorder' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0 space-y-3 rounded-xl border border-gray-200 bg-white p-4`}
    >
      <PreorderPanel
        preorders={preorders}
        refunds={refunds}
        entries={baseEntries}
        catalog={catalog}
        disabled={busy || loading || !!error || !!retry}
        canProcess={!disabled}
        onNew={() => {
          setActionError('');
          setPreorderForm({ preorder: null, clientRef: newClientRef() });
        }}
        onEdit={preorder => {
          setActionError('');
          setPreorderForm({ preorder, clientRef: '' });
        }}
        onCancel={(preorder, reason, refundMethod) => {
          void run(async () => {
            const refund = preorderPaid(preorder);
            await cancelPreorder(preorder.id, reason, refund, refundMethod);
            setNotice(refund > 0
              ? `Pesanan ${preorder.label} dibatalkan. Pengembalian ${formatRupiah(refund)} tercatat.`
              : 'Pesanan terjadwal dibatalkan.');
            reload();
          });
        }}
        onPay={payPreorder}
        onNota={preorder => setNota(preorderNota(preorder, catalog))}
        onProcess={(preorder, method) => {
          // Sudah lunas: tidak ada uang yang diterima lagi, jadi langsung diproses.
          if (preorderPaid(preorder) >= (preorderFees(preorder, catalog)?.total ?? Infinity)) {
            finishProcess({ preorder, method });
            return;
          }
          setReviewItems(preorder.items);
          setTx(null);
          setActionError('');
          setProcessing({ preorder, method });
          setPayment(true);
        }}
      />
      {actionError && !payment && !preorderForm && !cancel && !loss && !storeMode && <p role="alert" className="text-sm text-red-700">{actionError}</p>}
    </section>{preorderForm
      && <PreorderForm
        preorder={preorderForm.preorder}
        entries={baseEntries}
        catalog={catalog}
        busy={busy}
        error={actionError}
        onClose={() => setPreorderForm(null)}
        onSubmit={savePreorder}
      />}{detail
      && <TransactionDetailModal
        transaction={detail}
        names={names}
        onClose={() => setDetail(null)}
        onNota={() => {
          setNota(transactionNota(detail, names));
          setDetail(null);
        }}
      />} {nota && <NotaModal nota={nota} onClose={() => setNota(null)} />} {cancel
        && <VoidTransactionModal
          transaction={cancel.transaction}
          ojol={cancel.ojol}
          busy={busy}
          error={actionError}
          activeBusinessDate={store?.sesi?.business_date ?? wibDate()}
          onClose={() => setCancel(null)}
          onSubmit={(code: CancelReason, reason, platform) => {
            void run(async () => {
              if (cancel.ojol)
                await cancelOjolOrder(cancel.transaction.id, { reason, platform: platform || null });
              else
                await voidTransaction(cancel.transaction.id, { reason_code: code, reason }); setCancel(null); setNotice('Transaksi berhasil dibatalkan.'); reload();
            });
          }}
        />}{loss
          && <div
            role="dialog"
            aria-modal="true"
            aria-label="Lunasi kerugian"
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          >
            <section className="w-full max-w-sm space-y-4 rounded-xl bg-white p-5">
              <h2 className="font-bold">Lunasi kerugian</h2>
              <p className="text-sm">Konfirmasi kerugian {formatRupiah(Number(loss.loss_amount))} sudah diterima dari kasir.</p>
              {actionError
                && <p
                  role="alert"
                  className="text-sm text-red-700"
                >
                  {actionError}
                </p>}
              <div className="flex justify-end gap-2">
                <button
                  disabled={busy}
                  onClick={() => setLoss(null)}
                  className="rounded-lg border px-3 py-2 text-sm"
                >Kembali</button>
                <button
                  disabled={busy}
                  onClick={() => {
                    void run(async () => {
                      await markLossSettled(loss.id);
                      setLoss(null);
                      setNotice('Kerugian ditandai lunas.');
                      reload();
                    });
                  }}
                  className="rounded-lg bg-brand px-3 py-2 text-sm text-white disabled:opacity-50"
                >Konfirmasi</button>
              </div>
            </section>
          </div>}{payment
            && <PaymentModal
              key={tx?.id ?? 'new'}
              method={tx?.payment_method ?? processing?.method ?? retry?.payment_method ?? method}
              prepaid={tx ? Number(tx.prepaid_amount ?? 0) : processing ? preorderPaid(processing.preorder) : 0}
              total={tx ? amountDue(tx) : processing ? Math.max(0, (processingFees?.total ?? 0) - preorderPaid(processing.preorder)) : retry?.total_confirm ?? fees?.total ?? 0}
              fees={tx ? transactionFees(tx) : processing ? processingFees : retry ? null : fees}
              transaction={tx}
              items={reviewItems}
              catalog={processing ? catalog : orderCatalog}
              busy={busy}
              error={actionError}
              onClose={() => {
                setPayment(false);
                setTx(null);
                setProcessing(null);
                setReviewItems([]);
              }}
              onCreate={processing ? () => finishProcess() : create}
              onSettle={settle}
            />}{success
              && <PaymentSuccessModal
                transaction={success}
                onClose={() => {
                  setSuccess(null);
                  setTab('catalog');
                }}
              />}{storeMode
                && <StoreModal
                  overdueDate={store?.sesi_tertunda ? store.sesi?.business_date : undefined}
                  mode={storeMode}
                  owner={user?.role === 'owner'}
                  onGoToInventory={() => {
                    if (user?.role !== 'owner') return;
                    setStoreMode(null);
                    navigate('/owner/inventory');
                  }}
                  closingItems={closingItems}
                  rows={rows}
                  date={store?.sesi?.business_date ?? store?.business_date ?? wibDate()}
                  busy={busy}
                  error={actionError}
                  onClose={() => setStoreMode(null)}
                  onSubmit={storeAction}
                />}</section>;
}
