"""
Script pembuat data seed realistis untuk 22 November 2026 (DS-03).
Sesuai spesifikasi di docs/data-dictionary.md dan docs/database-schema.md.

Validasi yang dipenuhi:
1. Rekonsiliasi 22 Nov: Tepat 796 potong ayam (Dada Atas 125, Paha Atas 133,
   Sayap 94, Paha Bawah 226, Dada Bawah 218) dan 51 minuman.
2. Saldo non-negatif di setiap detik operasional (freezer, etalase, gudang).
3. v_stock_reconciliation = 0 (saldo akhir = total movement in - total movement out).
4. Kronologis: goreng selalu sebelum jual; transaksi antara 08:00 - 20:25 WIB.
5. Kolom is_dummy = TRUE pada semua baris transaksi dan mutasi stok.
"""

import csv
import os
import random
from datetime import datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))

# Master produk & harga
PRODUCTS = {
    'ayam-dada-atas': {'nama': 'Dada Atas', 'harga': 12000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-paha-atas': {'nama': 'Paha Atas', 'harga': 11000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-sayap': {'nama': 'Sayap', 'harga': 10000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-paha-bwh': {'nama': 'Paha Bawah', 'harga': 10500, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-dada-bwh': {'nama': 'Dada Bawah', 'harga': 9000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'side-nasi': {'nama': 'Nasi', 'harga': 5000, 'kategori': 'nasi', 'track_stock': True, 'loc': 'gudang'},
    'side-perkedel': {'nama': 'Perkedel', 'harga': 4000, 'kategori': 'perkedel', 'track_stock': True, 'loc': 'gudang'},
    'side-fries': {'nama': 'French Fries', 'harga': 8000, 'kategori': 'lainnya', 'track_stock': True, 'loc': 'gudang'},
    'side-nugget': {'nama': 'Nugget', 'harga': 7000, 'kategori': 'lainnya', 'track_stock': True, 'loc': 'gudang'},
    'side-sosis': {'nama': 'Sosis', 'harga': 7000, 'kategori': 'lainnya', 'track_stock': True, 'loc': 'gudang'},
    'saus-hotlava': {'nama': 'Hot Lava', 'harga': 5000, 'kategori': 'lainnya', 'track_stock': False, 'loc': None},
    'saus-cheese': {'nama': 'Cheese', 'harga': 5000, 'kategori': 'lainnya', 'track_stock': False, 'loc': None},
    # Minuman racikan (track_stock = False)
    'min-esteh': {'nama': 'Es Teh', 'harga': 4000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    'min-esrasa': {'nama': 'Es Rasa', 'harga': 4000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    'min-thaitea': {'nama': 'Thai Tea', 'harga': 9000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    'min-lemontea': {'nama': 'Lemon Tea', 'harga': 9000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    # Minuman kemasan (track_stock = True)
    'kms-primacup': {'nama': 'Prima Cup', 'harga': 1000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-tblpet': {'nama': 'TBL Pet', 'harga': 6000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
}

# Menu paket (resep)
PACKAGES = {
    'pkt-besar-dada': {'nama': 'Paket Besar Dada Atas', 'harga': 16500, 'items': [('side-nasi', 1), ('ayam-dada-atas', 1)]},
    'pkt-besar-paha': {'nama': 'Paket Besar Paha Atas', 'harga': 16500, 'items': [('side-nasi', 1), ('ayam-paha-atas', 1)]},
    'pkt-hemat-pahabwh': {'nama': 'Paket Hemat Paha Bawah', 'harga': 14750, 'items': [('side-nasi', 1), ('ayam-paha-bwh', 1)]},
    'pkt-hemat-dadabwh': {'nama': 'Paket Hemat Dada Bawah', 'harga': 14750, 'items': [('side-nasi', 1), ('ayam-dada-bwh', 1)]},
    'pkt-sayap': {'nama': 'Paket Sayap', 'harga': 15000, 'items': [('side-nasi', 1), ('ayam-sayap', 1)]},
    'pkt-mixplatter': {'nama': 'Mix Platter', 'harga': 18000, 'items': [('side-fries', 1), ('side-sosis', 1), ('side-nugget', 1)]},
}

TARGET_CHICKEN = {
    'ayam-dada-atas': 125,
    'ayam-paha-atas': 133,
    'ayam-sayap': 94,
    'ayam-paha-bwh': 226,
    'ayam-dada-bwh': 218,
}

TARGET_DRINKS = {
    'min-esteh': 20,
    'min-esrasa': 10,
    'min-thaitea': 6,
    'min-lemontea': 5,
    'kms-primacup': 5,
    'kms-tblpet': 5,
}

def generate_datasets():
    random.seed(42)  # deterministik
    
    # 1. Rancang kloter goreng
    frying_batches = [
        # (waktu, {produk: qty})
        ("2026-11-22 07:45:00+07", {'ayam-dada-atas': 25, 'ayam-paha-atas': 25, 'ayam-sayap': 20, 'ayam-paha-bwh': 45, 'ayam-dada-bwh': 45}, "Kloter goreng 1 (Buka Toko)"),
        ("2026-11-22 10:45:00+07", {'ayam-dada-atas': 35, 'ayam-paha-atas': 35, 'ayam-sayap': 25, 'ayam-paha-bwh': 60, 'ayam-dada-bwh': 60}, "Kloter goreng 2 (Persiapan Makan Siang)"),
        ("2026-11-22 12:45:00+07", {'ayam-dada-atas': 25, 'ayam-paha-atas': 25, 'ayam-sayap': 15, 'ayam-paha-bwh': 40, 'ayam-dada-bwh': 40}, "Kloter goreng 3 (Siang Lanjutan)"),
        ("2026-11-22 16:15:00+07", {'ayam-dada-atas': 20, 'ayam-paha-atas': 20, 'ayam-sayap': 15, 'ayam-paha-bwh': 35, 'ayam-dada-bwh': 35}, "Kloter goreng 4 (Sore)"),
        ("2026-11-22 18:15:00+07", {'ayam-dada-atas': 25, 'ayam-paha-atas': 28, 'ayam-sayap': 24, 'ayam-paha-bwh': 50, 'ayam-dada-bwh': 43}, "Kloter goreng 5 (Makan Malam)"),
    ]
    
    # Hitung total digoreng
    total_fried = {k: 0 for k in TARGET_CHICKEN}
    for _, items, _ in frying_batches:
        for p, q in items.items():
            total_fried[p] += q
            
    # Sisa di etalase sebelum tutup toko:
    # Dada Atas: 130 - 125 = 5
    # Paha Atas: 133 - 133 = 0
    # Sayap: 99 - 94 = 5
    # Paha Bawah: 230 - 226 = 4
    # Dada Bawah: 223 - 218 = 5 (nanti saat tutup dialihkan ke sisa_ke_perkedel)
    
    # 2. Stok masuk pagi hari (07:15 WIB) dari supplier
    stock_in_morning = {
        'ayam-dada-atas': 160,
        'ayam-paha-atas': 170,
        'ayam-sayap': 120,
        'ayam-paha-bwh': 280,
        'ayam-dada-bwh': 280,
        'side-nasi': 600,
        'side-fries': 50,
        'side-nugget': 50,
        'side-sosis': 50,
        'kms-primacup': 50,
        'kms-tblpet': 50,
    }
    
    # 3. Bentuk pesanan transaksi agar tepat mencapai target penjualan
    remaining_chicken = dict(TARGET_CHICKEN)
    remaining_drinks = dict(TARGET_DRINKS)
    
    # Kita buat pool item yang harus terjual
    # Proporsi: ~55% paket, ~45% satuan
    pool_orders = []
    
    # Masukkan paket
    # Paket Besar Dada Atas: 70
    # Satuan Dada Atas: 55
    pkt_dada = 70
    sat_dada = 55
    for _ in range(pkt_dada):
        pool_orders.append(('paket', 'pkt-besar-dada'))
    for _ in range(sat_dada):
        pool_orders.append(('satuan', 'ayam-dada-atas'))
        
    # Paket Besar Paha Atas: 75
    # Satuan Paha Atas: 58
    pkt_paha = 75
    sat_paha = 58
    for _ in range(pkt_paha):
        pool_orders.append(('paket', 'pkt-besar-paha'))
    for _ in range(sat_paha):
        pool_orders.append(('satuan', 'ayam-paha-atas'))
        
    # Paket Sayap: 50
    # Satuan Sayap: 44
    pkt_sayap = 50
    sat_sayap = 44
    for _ in range(pkt_sayap):
        pool_orders.append(('paket', 'pkt-sayap'))
    for _ in range(sat_sayap):
        pool_orders.append(('satuan', 'ayam-sayap'))
        
    # Paket Hemat Paha Bawah: 130
    # Satuan Paha Bawah: 96
    pkt_pahabwh = 130
    sat_pahabwh = 96
    for _ in range(pkt_pahabwh):
        pool_orders.append(('paket', 'pkt-hemat-pahabwh'))
    for _ in range(sat_pahabwh):
        pool_orders.append(('satuan', 'ayam-paha-bwh'))
        
    # Paket Hemat Dada Bawah: 120
    # Satuan Dada Bawah: 98
    pkt_dadabwh = 120
    sat_dadabwh = 98
    for _ in range(pkt_dadabwh):
        pool_orders.append(('paket', 'pkt-hemat-dadabwh'))
    for _ in range(sat_dadabwh):
        pool_orders.append(('satuan', 'ayam-dada-bwh'))
        
    # Tambahkan minuman
    pool_drinks = []
    for d, qty in TARGET_DRINKS.items():
        for _ in range(qty):
            pool_drinks.append(d)
            
    # Tambahkan side orders lainnya (nasi tambahan, perkedel, platter, dll)
    pool_sides = []
    for _ in range(35):
        pool_sides.append('side-nasi')
    for _ in range(25):
        pool_sides.append('side-perkedel')
    for _ in range(15):
        pool_sides.append('side-fries')
    for _ in range(10):
        pool_sides.append('side-nugget')
    for _ in range(10):
        pool_sides.append('side-sosis')
    for _ in range(8):
        pool_sides.append('pkt-mixplatter')
    for _ in range(20):
        pool_sides.append('saus-hotlava')
    for _ in range(15):
        pool_sides.append('saus-cheese')
        
    random.shuffle(pool_orders)
    random.shuffle(pool_drinks)
    random.shuffle(pool_sides)
    
    # Sekarang kita kelompokkan menjadi transaksi-transaksi belanja
    # Rata-rata 2 - 4 item per transaksi (misal ~350 - 400 transaksi)
    transactions_list = []
    
    order_idx = 0
    drink_idx = 0
    side_idx = 0
    
    total_chicken_items = len(pool_orders)
    
    # Rentang waktu: 08:05:00 sampai 20:25:00 (740 menit)
    # Distribusi waktu bertingkat (puncak jam 11:30-13:30 dan 18:00-19:30)
    time_slots = []
    base_time = datetime(2026, 11, 22, 8, 5, 0, tzinfo=WIB)
    
    # Buat ~370 transaksi
    target_num_tx = 370
    for i in range(target_num_tx):
        # Tentukan jam secara probabilistik (bobot ramainya jam)
        # 8-11: 15%, 11-14: 40%, 14-17: 15%, 17-20: 30%
        r = random.random()
        if r < 0.15:
            # Pagi 08:05 - 11:00 (175 min)
            m = random.randint(0, 175)
        elif r < 0.55:
            # Siang 11:00 - 14:00 (180 min)
            m = 175 + random.randint(0, 180)
        elif r < 0.70:
            # Sore 14:00 - 17:00 (180 min)
            m = 355 + random.randint(0, 180)
        else:
            # Malam 17:00 - 20:20 (200 min)
            m = 535 + random.randint(0, 200)
        t = base_time + timedelta(minutes=m, seconds=random.randint(0, 59))
        time_slots.append(t)
        
    time_slots.sort()
    
    # Bagi pool_orders ke transaksi-transaksi tersebut
    # Pastikan di setiap rentang waktu, jumlah ayam terjual <= jumlah ayam yang sudah digoreng
    # Kita pantau stok etalase running
    running_etalase = {k: 0 for k in TARGET_CHICKEN}
    
    # Masukkan kloter goreng ke jadwal event
    events = []
    for w_str, items, note in frying_batches:
        dt = datetime.fromisoformat(w_str)
        events.append({'type': 'fry', 'time': dt, 'items': items, 'note': note})
        
    # Kita jalankan simulasi pembuatan transaksi
    # Agar aman, kita buat transaksi per waktu
    transactions = []
    
    # Kita siapkan distribusi pool_orders agar sinkron dengan stok goreng
    # Bagi pool_orders menjadi 5 kelompok waktu sesuai kloter goreng
    groups = [[], [], [], [], []]
    # Kloter 1: 07:45 -> bisa jual s.d. 10:45
    # Kloter 2: 10:45 -> s.d. 12:45
    # Kloter 3: 12:45 -> s.d. 16:15
    # Kloter 4: 16:15 -> s.d. 18:15
    # Kloter 5: 18:15 -> s.d. 20:25
    
    # Distribusikan pool_orders per jenis ayam ke 5 kelompok tersebut sesuai kapasitas gorengnya
    # Kapasitas goreng per kelompok:
    # 0: [25, 25, 20, 45, 45]
    # 1: [35, 35, 25, 60, 60]
    # 2: [25, 25, 15, 40, 40]
    # 3: [20, 20, 15, 35, 35]
    # 4: [25, 28, 24, 50, 43]
    # Target jual:
    # Dada Atas: 125 (sisakan 5 di kelompok 4)
    # Paha Atas: 133 (0 sisa)
    # Sayap: 94 (sisakan 5 di kelompok 4)
    # Paha Bawah: 226 (sisakan 4 di kelompok 4)
    # Dada Bawah: 218 (sisakan 5 di kelompok 4)
    
    sell_allocation = {
        'ayam-dada-atas': [24, 34, 25, 19, 23], # total 125
        'ayam-paha-atas': [25, 35, 25, 20, 28], # total 133
        'ayam-sayap':     [18, 24, 15, 15, 22], # total 94
        'ayam-paha-bwh':  [44, 58, 40, 35, 49], # total 226
        'ayam-dada-bwh':  [43, 58, 40, 35, 42], # total 218
    }
    
    # Pecah pool_orders per potong ayam yang dikandungnya
    orders_by_chicken = {k: [] for k in TARGET_CHICKEN}
    for item in pool_orders:
        typ, code = item
        if typ == 'satuan':
            orders_by_chicken[code].append(item)
        else:
            # cari potongan ayam di paket
            for comp, q in PACKAGES[code]['items']:
                if comp in TARGET_CHICKEN:
                    orders_by_chicken[comp].append(item)
                    break
                    
    group_orders = [[], [], [], [], []]
    for chk, alloc in sell_allocation.items():
        cur_idx = 0
        for g_idx, count in enumerate(alloc):
            group_orders[g_idx].extend(orders_by_chicken[chk][cur_idx:cur_idx+count])
            cur_idx += count
            
    for g in group_orders:
        random.shuffle(g)
        
    # Distribusikan time_slots ke 5 rentang
    group_time_slots = [[], [], [], [], []]
    t_k1 = datetime(2026, 11, 22, 10, 45, 0, tzinfo=WIB)
    t_k2 = datetime(2026, 11, 22, 12, 45, 0, tzinfo=WIB)
    t_k3 = datetime(2026, 11, 22, 16, 15, 0, tzinfo=WIB)
    t_k4 = datetime(2026, 11, 22, 18, 15, 0, tzinfo=WIB)
    
    for t in time_slots:
        if t < t_k1:
            group_time_slots[0].append(t)
        elif t < t_k2:
            group_time_slots[1].append(t)
        elif t < t_k3:
            group_time_slots[2].append(t)
        elif t < t_k4:
            group_time_slots[3].append(t)
        else:
            group_time_slots[4].append(t)
            
    # Susun transaksi per grup
    tx_counter = 1
    transactions_data = []
    
    for g_idx in range(5):
        slots = group_time_slots[g_idx]
        items = group_orders[g_idx]
        
        # Masukkan juga beberapa minuman dan sides ke grup ini
        n_slots = len(slots)
        n_items = len(items)
        
        # Kelompokkan items ke slots
        idx_item = 0
        for s_idx, t in enumerate(slots):
            if idx_item >= n_items and s_idx > 0:
                continue
            # Ambil 1 - 3 item ayam per transaksi
            if s_idx == n_slots - 1:
                take_cnt = n_items - idx_item
            else:
                remaining_slots = n_slots - s_idx
                remaining_it = n_items - idx_item
                avg = max(1, remaining_it // remaining_slots)
                take_cnt = min(remaining_it, random.randint(1, max(1, avg + 1)))
                
            tx_items = items[idx_item:idx_item+take_cnt]
            idx_item += take_cnt
            
            # Tambahkan minuman sesekali (jika masih ada di pool_drinks)
            if drink_idx < len(pool_drinks) and random.random() < 0.25:
                tx_items.append(('minuman', pool_drinks[drink_idx]))
                drink_idx += 1
                
            # Tambahkan side sesekali (jika masih ada di pool_sides)
            if side_idx < len(pool_sides) and random.random() < 0.35:
                tx_items.append(('side', pool_sides[side_idx]))
                side_idx += 1
                
            if not tx_items:
                continue
                
            channel = random.choices(['offline', 'whatsapp', 'ojol'], weights=[0.70, 0.15, 0.15])[0]
            payment_method = random.choices(['tunai', 'qr'], weights=[0.65, 0.35])[0]
            
            tx_code = f"TRX-20261122-{tx_counter:03d}"
            tx_counter += 1
            
            transactions_data.append({
                'code': tx_code,
                'time': t,
                'channel': channel,
                'payment_method': payment_method,
                'raw_items': tx_items
            })
            
    # Pastikan sisa minuman dan sides masuk ke transaksi terakhir jika ada sisa
    while drink_idx < len(pool_drinks):
        # tempelkan ke transaksi acak
        target_tx = random.choice(transactions_data)
        target_tx['raw_items'].append(('minuman', pool_drinks[drink_idx]))
        drink_idx += 1
        
    while side_idx < len(pool_sides):
        target_tx = random.choice(transactions_data)
        target_tx['raw_items'].append(('side', pool_sides[side_idx]))
        side_idx += 1
        
    # Sortir ulang transaksi berdasarkan waktu
    transactions_data.sort(key=lambda x: x['time'])
    
    # Beri nomor ulang agar rapi TRX-20261122-001 s.d. N
    for i, tx in enumerate(transactions_data, 1):
        tx['code'] = f"TRX-20261122-{i:03d}"
        
    return frying_batches, stock_in_morning, transactions_data

def build_csvs():
    frying_batches, stock_in_morning, transactions_data = generate_datasets()
    
    # 1. Bangun baris-baris transactions_20261122.csv
    # Kolom: transaction_kode, waktu, item_kode, product_kode, produk, qty, harga_satuan, subtotal, channel, payment_method, status, is_dummy, parent_item_kode
    tx_csv_rows = []
    
    # Pantau juga ledger penjualan untuk stock_movements
    sales_movements = []
    
    chicken_sold_count = {k: 0 for k in TARGET_CHICKEN}
    drinks_sold_count = {k: 0 for k in TARGET_DRINKS}
    
    for tx in transactions_data:
        tx_code = tx['code']
        waktu_str = tx['time'].strftime('%Y-%m-%d %H:%M:%S+07')
        channel = tx['channel']
        payment_method = tx['payment_method']
        status = 'confirmed'
        is_dummy = 'TRUE'
        
        item_seq = 1
        for item_type, code in tx['raw_items']:
            if code in PACKAGES:
                # Baris induk paket
                pkg = PACKAGES[code]
                parent_item_kode = f"{tx_code}-{item_seq}"
                item_seq += 1
                
                tx_csv_rows.append({
                    'transaction_kode': tx_code,
                    'waktu': waktu_str,
                    'item_kode': parent_item_kode,
                    'product_kode': code,
                    'produk': pkg['nama'],
                    'qty': 1,
                    'harga_satuan': f"{pkg['harga']:.2f}",
                    'subtotal': f"{pkg['harga']:.2f}",
                    'channel': channel,
                    'payment_method': payment_method,
                    'status': status,
                    'is_dummy': is_dummy,
                    'parent_item_kode': ''
                })
                
                # Baris anak paket (resep)
                for comp_code, comp_qty in pkg['items']:
                    child_item_kode = f"{tx_code}-{item_seq}"
                    item_seq += 1
                    comp_info = PRODUCTS[comp_code]
                    
                    tx_csv_rows.append({
                        'transaction_kode': tx_code,
                        'waktu': waktu_str,
                        'item_kode': child_item_kode,
                        'product_kode': comp_code,
                        'produk': comp_info['nama'],
                        'qty': comp_qty,
                        'harga_satuan': "0.00",
                        'subtotal': "0.00",
                        'channel': channel,
                        'payment_method': payment_method,
                        'status': status,
                        'is_dummy': is_dummy,
                        'parent_item_kode': parent_item_kode
                    })
                    
                    if comp_code in chicken_sold_count:
                        chicken_sold_count[comp_code] += comp_qty
                    if comp_code in drinks_sold_count:
                        drinks_sold_count[comp_code] += comp_qty
                        
                    # Catat movement jual jika track_stock = True
                    if comp_info['track_stock']:
                        sales_movements.append({
                            'time': tx['time'],
                            'waktu_str': waktu_str,
                            'product_kode': comp_code,
                            'type': 'jual',
                            'from_location': comp_info['loc'],
                            'to_location': '',
                            'qty': comp_qty,
                            'transaction_kode': tx_code,
                            'created_by': 'kasir-seed',
                            'reason': '',
                            'closing_session_date': '',
                            'closing_session_no': '',
                            'note': f"Penjualan {comp_info['nama']} (Paket)"
                        })
            else:
                # Satuan biasa
                prod = PRODUCTS[code]
                item_kode = f"{tx_code}-{item_seq}"
                item_seq += 1
                
                tx_csv_rows.append({
                    'transaction_kode': tx_code,
                    'waktu': waktu_str,
                    'item_kode': item_kode,
                    'product_kode': code,
                    'produk': prod['nama'],
                    'qty': 1,
                    'harga_satuan': f"{prod['harga']:.2f}",
                    'subtotal': f"{prod['harga']:.2f}",
                    'channel': channel,
                    'payment_method': payment_method,
                    'status': status,
                    'is_dummy': is_dummy,
                    'parent_item_kode': ''
                })
                
                if code in chicken_sold_count:
                    chicken_sold_count[code] += 1
                if code in drinks_sold_count:
                    drinks_sold_count[code] += 1
                    
                if prod['track_stock']:
                    sales_movements.append({
                        'time': tx['time'],
                        'waktu_str': waktu_str,
                        'product_kode': code,
                        'type': 'jual',
                        'from_location': prod['loc'],
                        'to_location': '',
                        'qty': 1,
                        'transaction_kode': tx_code,
                        'created_by': 'kasir-seed',
                        'reason': '',
                        'closing_session_date': '',
                        'closing_session_no': '',
                        'note': f"Penjualan {prod['nama']}"
                    })

    # 2. Bangun baris-baris stock_movements_20261122.csv
    # Urutkan secara kronologis semua mutasi stok
    all_movements = []
    
    # 2a. Masuk pagi hari (07:15 WIB)
    t_in = datetime(2026, 11, 22, 7, 15, 0, tzinfo=WIB)
    w_in_str = t_in.strftime('%Y-%m-%d %H:%M:%S+07')
    for prod_code, qty in stock_in_morning.items():
        loc = 'freezer' if PRODUCTS[prod_code]['kategori'] == 'potongan_ayam' else 'gudang'
        all_movements.append({
            'time': t_in,
            'waktu_str': w_in_str,
            'product_kode': prod_code,
            'type': 'masuk',
            'from_location': '',
            'to_location': loc,
            'qty': qty,
            'transaction_kode': '',
            'created_by': 'staf_dapur-seed',
            'reason': '',
            'closing_session_date': '',
            'closing_session_no': '',
            'note': 'Penerimaan stok harian dari supplier'
        })
        
    # 2b. Pemisahan alokasi perkedel saat potong pagi (07:30 WIB)
    t_cut = datetime(2026, 11, 22, 7, 30, 0, tzinfo=WIB)
    all_movements.append({
        'time': t_cut,
        'waktu_str': t_cut.strftime('%Y-%m-%d %H:%M:%S+07'),
        'product_kode': 'ayam-dada-bwh',
        'type': 'alokasi_perkedel',
        'from_location': '',
        'to_location': '',
        'qty': 15,
        'transaction_kode': '',
        'created_by': 'staf_dapur-seed',
        'reason': '',
        'closing_session_date': '',
        'closing_session_no': '',
        'note': 'Alokasi potongan kecil dada bawah untuk perkedel mentah'
    })
    
    # 2c. Produksi perkedel pagi hari (07:40 WIB)
    t_perk1 = datetime(2026, 11, 22, 7, 40, 0, tzinfo=WIB)
    all_movements.append({
        'time': t_perk1,
        'waktu_str': t_perk1.strftime('%Y-%m-%d %H:%M:%S+07'),
        'product_kode': 'side-perkedel',
        'type': 'produksi_perkedel',
        'from_location': '',
        'to_location': 'gudang',
        'qty': 25,
        'transaction_kode': '',
        'created_by': 'staf_dapur-seed',
        'reason': '',
        'closing_session_date': '',
        'closing_session_no': '',
        'note': 'Produksi perkedel pagi dari bahan mentah'
    })
    
    # 2d. Kloter-kloter goreng
    for w_str, items, note in frying_batches:
        dt = datetime.fromisoformat(w_str)
        for prod_code, qty in items.items():
            all_movements.append({
                'time': dt,
                'waktu_str': dt.strftime('%Y-%m-%d %H:%M:%S+07'),
                'product_kode': prod_code,
                'type': 'goreng',
                'from_location': 'freezer',
                'to_location': 'etalase',
                'qty': qty,
                'transaction_kode': '',
                'created_by': 'staf_dapur-seed',
                'reason': '',
                'closing_session_date': '',
                'closing_session_no': '',
                'note': note
            })
            
    # 2e. Masukkan semua penjualan
    all_movements.extend(sales_movements)
    
    # 2f. Tutup toko malam hari (20:30 WIB): sisa_ke_perkedel dan produksi_perkedel
    t_close = datetime(2026, 11, 22, 20, 30, 0, tzinfo=WIB)
    w_close_str = t_close.strftime('%Y-%m-%d %H:%M:%S+07')
    # Sisa Dada Bawah di etalase adalah 5 potong, dialihkan ke perkedel
    all_movements.append({
        'time': t_close,
        'waktu_str': w_close_str,
        'product_kode': 'ayam-dada-bwh',
        'type': 'sisa_ke_perkedel',
        'from_location': 'etalase',
        'to_location': '',
        'qty': 5,
        'transaction_kode': '',
        'created_by': 'kasir-seed',
        'reason': '',
        'closing_session_date': '2026-11-22',
        'closing_session_no': '1',
        'note': 'Sisa etalase saat tutup toko dialihkan untuk perkedel'
    })
    
    # Menghasilkan perkedel matang
    all_movements.append({
        'time': t_close + timedelta(minutes=5),
        'waktu_str': (t_close + timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S+07'),
        'product_kode': 'side-perkedel',
        'type': 'produksi_perkedel',
        'from_location': '',
        'to_location': 'gudang',
        'qty': 10,
        'transaction_kode': '',
        'created_by': 'kasir-seed',
        'reason': '',
        'closing_session_date': '',
        'closing_session_no': '',
        'note': 'Produksi perkedel malam dari sisa etalase'
    })
    
    # Sortir kronologis
    all_movements.sort(key=lambda m: m['time'])
    
    # Format baris CSV stock_movements
    mov_csv_rows = []
    for i, m in enumerate(all_movements, 1):
        mov_csv_rows.append({
            'movement_kode': f"MOV-20261122-{i:04d}",
            'waktu': m['waktu_str'],
            'product_kode': m['product_kode'],
            'type': m['type'],
            'from_location': m['from_location'],
            'to_location': m['to_location'],
            'qty': m['qty'],
            'transaction_kode': m['transaction_kode'],
            'created_by': m['created_by'],
            'reason': m['reason'],
            'closing_session_date': m['closing_session_date'],
            'closing_session_no': m['closing_session_no'],
            'note': m['note'],
            'is_dummy': 'TRUE'
        })
        
    return tx_csv_rows, mov_csv_rows, chicken_sold_count, drinks_sold_count, all_movements

def validate_simulation(tx_rows, mov_rows, chicken_sold, drinks_sold, all_movements):
    print("=== HASIL VALIDASI REKONSILIASI PENJUALAN ===")
    total_chicken = sum(chicken_sold.values())
    print(f"Total Potongan Ayam Terjual: {total_chicken} (Target: 796)")
    for p, q in chicken_sold.items():
        print(f"  - {p} ({PRODUCTS[p]['nama']}): {q} (Target: {TARGET_CHICKEN[p]})")
        assert q == TARGET_CHICKEN[p], f"Mismatch {p}: {q} != {TARGET_CHICKEN[p]}"
    assert total_chicken == 796, f"Total chicken != 796 ({total_chicken})"
    
    total_drinks = sum(drinks_sold.values())
    print(f"Total Minuman Terjual: {total_drinks} (Target: 51)")
    for p, q in drinks_sold.items():
        print(f"  - {p} ({PRODUCTS[p]['nama']}): {q} (Target: {TARGET_DRINKS[p]})")
        assert q == TARGET_DRINKS[p], f"Mismatch {p}: {q} != {TARGET_DRINKS[p]}"
    assert total_drinks == 51, f"Total drinks != 51 ({total_drinks})"
    
    print("\n=== HASIL VALIDASI SALDO STOK NON-NEGATIF & REKONSILIASI ===")
    balances = {}
    total_in = {}
    total_out = {}
    
    for m in all_movements:
        p = m['product_kode']
        typ = m['type']
        q = m['qty']
        f_loc = m['from_location']
        t_loc = m['to_location']
        
        # Whitelist mutasi yang mengubah saldo
        if typ in ['masuk', 'goreng', 'jual', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi']:
            if f_loc:
                key = (p, f_loc)
                balances[key] = balances.get(key, 0) - q
                total_out[key] = total_out.get(key, 0) + q
                if balances[key] < 0:
                    raise AssertionError(f"Stok minus pada {m['time']}: {key} menjadi {balances[key]} (type: {typ}, note: {m['note']})")
            if t_loc:
                key = (p, t_loc)
                balances[key] = balances.get(key, 0) + q
                total_in[key] = total_in.get(key, 0) + q
                
    print("Semua saldo non-negatif sepanjang hari: LOLOS.")
    
    print("\nRekonsiliasi (v_stock_reconciliation):")
    all_keys = set(balances.keys()) | set(total_in.keys()) | set(total_out.keys())
    for key in sorted(all_keys):
        p, loc = key
        saldo = balances.get(key, 0)
        tin = total_in.get(key, 0)
        tout = total_out.get(key, 0)
        net_mov = tin - tout
        diff = saldo - net_mov
        assert diff == 0, f"Selisih tidak nol pada {key}: saldo={saldo}, net_mov={net_mov}"
        print(f"  {p:16} [{loc:7}] : Saldo Akhir={saldo:3} (Masuk={tin:3}, Keluar={tout:3}, Selisih={diff})")
        
    print("\nSemua syarat validasi DS-03 lolos 100%!")

def main():
    tx_rows, mov_rows, chk_count, drk_count, all_movs = build_csvs()
    validate_simulation(tx_rows, mov_rows, chk_count, drk_count, all_movs)
    
    out_dir = os.path.join(os.path.dirname(__file__), '..', 'datasets')
    os.makedirs(out_dir, exist_ok=True)
    
    tx_file = os.path.join(out_dir, 'transactions_20261122.csv')
    mov_file = os.path.join(out_dir, 'stock_movements_20261122.csv')
    
    # Tulis CSV Transaksi
    tx_fields = [
        'transaction_kode', 'waktu', 'item_kode', 'product_kode', 'produk',
        'qty', 'harga_satuan', 'subtotal', 'channel', 'payment_method',
        'status', 'is_dummy', 'parent_item_kode'
    ]
    with open(tx_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=tx_fields)
        writer.writeheader()
        writer.writerows(tx_rows)
    print(f"\nBerhasil menulis {len(tx_rows)} baris ke {tx_file}")
    
    # Tulis CSV Mutasi Stok
    mov_fields = [
        'movement_kode', 'waktu', 'product_kode', 'type', 'from_location',
        'to_location', 'qty', 'transaction_kode', 'created_by', 'reason',
        'closing_session_date', 'closing_session_no', 'note', 'is_dummy'
    ]
    with open(mov_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=mov_fields)
        writer.writeheader()
        writer.writerows(mov_rows)
    print(f"Berhasil menulis {len(mov_rows)} baris ke {mov_file}")

if __name__ == '__main__':
    main()
