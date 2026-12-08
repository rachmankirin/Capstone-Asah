"""
Suite Pengujian Pipeline Data End-to-End (DS-12).

Menguji seluruh pipeline Data Science dengan:
A. Sampel Normal:
   1. Rekonsiliasi hitungan manual seed 22 Nov (DS-03) & dataset 1 bulan (DS-07):
      total omzet, qty * harga_satuan == subtotal, sisa stok per potongan (etalase=0,
      freezer/gudang non-negatif & selisih ledger=0), serta jam sibuk penggorengan.
   2. Anti-leakage split berbasis waktu pada model prediksi stok (DS-08).
   3. Anti-leakage group_id, deduplikasi teks, & 100% test manual pada dataset teks (DS-05 & DS-06).
B. Sampel Bermasalah:
   1. Penolakan stok/qty negatif (<= 0) atau subtotal negatif.
   2. Penolakan nilai null/kosong (missing value) pada kolom wajib, file kosong, dan kolom hilang.
   3. Penolakan nilai prediksi negatif atau tanggal tidak valid.
   4. Deteksi mutasi kronologis tidak sah yang menyebabkan saldo etalase negatif.
"""

import csv
import io
import os
import re
import string
import sys
import unittest
from collections import Counter, defaultdict

import pandas as pd

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
DS_DIR = os.path.dirname(TESTS_DIR)
DATASETS_DIR = os.path.join(DS_DIR, 'datasets')
SCRIPTS_DIR = os.path.join(DS_DIR, 'scripts')
DASHBOARD_DIR = os.path.join(DS_DIR, 'dashboard')

sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, DASHBOARD_DIR)

from data_loader import (
    DataValidationError,
    load_and_validate_forecasts,
    load_and_validate_movements,
    load_and_validate_transactions,
)
from predict_stock_daily import CHICKEN_CUTS, build_daily_dataset, evaluate_models

# Catatan: di 0011_views.sql, saldo bergerak untuk tipe berikut:
LEDGER_TYPES = {'masuk', 'goreng', 'jual', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi'}


def _norm_text(text: str) -> str:
    t = text.lower().translate(str.maketrans('', '', string.punctuation))
    return re.sub(r'\s+', ' ', t).strip()


def _manual_ledger_check(mov_rows: list[dict]) -> tuple[dict, dict, dict]:
    """Menghitung saldo akhir & memeriksa saldo non-negatif secara kronologis."""
    balances = defaultdict(int)
    total_in = defaultdict(int)
    total_out = defaultdict(int)
    for m in mov_rows:
        typ = m['type']
        if typ not in LEDGER_TYPES:
            continue
        p = m['product_kode']
        q = int(m['qty'])
        assert q > 0, f"Qty mutasi harus > 0: {m}"
        f_loc = m['from_location']
        t_loc = m['to_location']
        if f_loc:
            balances[(p, f_loc)] -= q
            total_out[(p, f_loc)] += q
            assert balances[(p, f_loc)] >= 0, f"Saldo negatif pada {m['waktu']} {(p, f_loc)}: {balances[(p, f_loc)]}"
        if t_loc:
            balances[(p, t_loc)] += q
            total_in[(p, t_loc)] += q
    return balances, total_in, total_out


class TestDS12PipelineNormal(unittest.TestCase):
    """Pengujian sampel normal: omzet, sisa stok, jam sibuk, dan anti-leakage 100% cocok."""

    def test_seed_22nov_manual_reconciliation(self):
        tx_path = os.path.join(DATASETS_DIR, 'transactions_20261122.csv')
        mov_path = os.path.join(DATASETS_DIR, 'stock_movements_20261122.csv')

        tx_df = load_and_validate_transactions(tx_path)
        mov_df = load_and_validate_movements(mov_path)

        # 1. Hitungan manual omzet & konsistensi qty * harga_satuan == subtotal
        calc_sub = tx_df['qty'] * pd.to_numeric(tx_df['harga_satuan'])
        self.assertTrue((calc_sub == tx_df['subtotal']).all())
        manual_omzet = float(tx_df['subtotal'].sum())
        self.assertEqual(manual_omzet, float(pd.read_csv(tx_path)['subtotal'].sum()))

        # Anak paket wajib berharga 0 agar omzet tidak dihitung ganda
        children = tx_df[tx_df['parent_item_kode'].notna() & (tx_df['parent_item_kode'].astype(str) != '')]
        self.assertTrue((children['subtotal'] == 0).all())

        # 2. Hitungan manual potongan ayam (796 potong) & minuman (51)
        expected_cuts = {
            'ayam-dada-atas': 125,
            'ayam-paha-atas': 133,
            'ayam-sayap': 94,
            'ayam-paha-bwh': 226,
            'ayam-dada-bwh': 218,
        }
        for cut, target in expected_cuts.items():
            actual = int(tx_df[tx_df['product_kode'] == cut]['qty'].sum())
            self.assertEqual(actual, target, f"Mismatch potongan {cut}")

        # 3. Hitungan manual sisa stok per potongan & rekonsiliasi ledger = 0
        with open(mov_path, encoding='utf-8') as f:
            mov_rows = list(csv.DictReader(f))
        balances, tin, tout = _manual_ledger_check(mov_rows)
        for cut in CHICKEN_CUTS:
            self.assertEqual(balances[(cut, 'etalase')], 0, f"Etalase {cut} saat tutup harus 0")
            self.assertGreaterEqual(balances[(cut, 'freezer')], 0)
        for key in set(balances) | set(tin) | set(tout):
            self.assertEqual(balances[key], tin[key] - tout[key])

        # 4. Hitungan manual jam sibuk penggorengan (kloter terbesar pukul 10:xx WIB)
        fry_by_hour = (
            mov_df[(mov_df['type'] == 'goreng') & (mov_df['product_kode'].isin(CHICKEN_CUTS))]
            .groupby('jam')['qty']
            .sum()
        )
        peak_hour = int(fry_by_hour.idxmax())
        self.assertEqual(peak_hour, 10)
        self.assertEqual(int(fry_by_hour.sum()), sum(
            int(r['qty']) for r in mov_rows if r['type'] == 'goreng' and r['product_kode'] in CHICKEN_CUTS
        ))

    def test_monthly_dataset_manual_reconciliation(self):
        tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
        mov_path = os.path.join(DATASETS_DIR, 'stock_movements_202611_month.csv')

        tx_df = load_and_validate_transactions(tx_path)
        mov_df = load_and_validate_movements(mov_path)

        # Tidak ada transaksi sebelum jam buka 08:00 WIB
        self.assertTrue((tx_df['jam'] >= 8).all())
        self.assertTrue((tx_df['jam'] <= 20).all())

        # Total omzet cocok 100% dengan agregasi manual
        self.assertAlmostEqual(float(tx_df['subtotal'].sum()), 206933250.0, places=2)

        # Ledger 30 hari tidak pernah negatif & rekonsiliasi = 0
        with open(mov_path, encoding='utf-8') as f:
            mov_rows = list(csv.DictReader(f))
        balances, tin, tout = _manual_ledger_check(mov_rows)
        for cut in CHICKEN_CUTS:
            self.assertEqual(balances[(cut, 'etalase')], 0)
        for key in set(balances) | set(tin) | set(tout):
            self.assertEqual(balances[key], tin[key] - tout[key])

        # Jam sibuk penggorengan & penjualan cocok dengan hitungan manual
        fry_hours = mov_df[(mov_df['type'] == 'goreng') & (mov_df['product_kode'].isin(CHICKEN_CUTS))].groupby('jam')['qty'].sum()
        sell_hours = tx_df[tx_df['product_kode'].isin(CHICKEN_CUTS)].groupby('jam')['qty'].sum()
        self.assertEqual(int(fry_hours.idxmax()), 10)   # kloter goreng terbesar jam 10:xx
        self.assertEqual(int(sell_hours.idxmax()), 11)  # puncak penjualan jam 11:xx

    def test_ds08_time_split_no_leakage(self):
        tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
        df = build_daily_dataset(tx_path)
        _, train_df, test_df, _, _ = evaluate_models(df)

        # Train dan test terpisah ketat berbasis waktu
        self.assertLess(train_df['tanggal'].max(), test_df['tanggal'].min())
        self.assertEqual(len(train_df), 80)
        self.assertEqual(len(test_df), 35)

        # Pastikan lag_1 di hari pertama test sama dengan actual_qty hari terakhir train per potongan
        last_train_date = train_df['tanggal'].max()
        first_test_date = test_df['tanggal'].min()
        for cut in CHICKEN_CUTS:
            tr_val = float(train_df[(train_df['tanggal'] == last_train_date) & (train_df['product_kode'] == cut)]['actual_qty'].iloc[0])
            te_lag1 = float(test_df[(test_df['tanggal'] == first_test_date) & (test_df['product_kode'] == cut)]['lag_1'].iloc[0])
            self.assertEqual(tr_val, te_lag1)

    def test_text_datasets_no_leakage_and_manual_test(self):
        # DS-05 Intent
        intent_files = ['intent_train.csv', 'intent_val.csv', 'intent_test.csv']
        groups_per_file = {}
        norms_per_file = {}
        for fn in intent_files:
            with open(os.path.join(DATASETS_DIR, fn), encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            groups_per_file[fn] = {r['group_id'] for r in rows}
            norms_per_file[fn] = {_norm_text(r['text']) for r in rows}
            if fn == 'intent_test.csv':
                self.assertEqual({r['source'] for r in rows}, {'manual'})

        self.assertFalse(groups_per_file['intent_train.csv'] & groups_per_file['intent_val.csv'])
        self.assertFalse(groups_per_file['intent_train.csv'] & groups_per_file['intent_test.csv'])
        self.assertFalse(groups_per_file['intent_val.csv'] & groups_per_file['intent_test.csv'])
        self.assertFalse(norms_per_file['intent_train.csv'] & norms_per_file['intent_val.csv'])
        self.assertFalse(norms_per_file['intent_train.csv'] & norms_per_file['intent_test.csv'])

        # DS-06 Sentimen
        sen_norms = {}
        for fn in ['sentiment_train.csv', 'sentiment_val.csv', 'sentiment_test.csv']:
            with open(os.path.join(DATASETS_DIR, fn), encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            sen_norms[fn] = {_norm_text(r['text']) for r in rows}
            if fn == 'sentiment_test.csv':
                self.assertEqual({r['source'] for r in rows}, {'manual'})
        self.assertFalse(sen_norms['sentiment_train.csv'] & sen_norms['sentiment_val.csv'])
        self.assertFalse(sen_norms['sentiment_train.csv'] & sen_norms['sentiment_test.csv'])
        self.assertFalse(sen_norms['sentiment_val.csv'] & sen_norms['sentiment_test.csv'])


class TestDS12PipelineCorruptData(unittest.TestCase):
    """Pengujian sampel bermasalah: stok negatif, null, kolom salah, & mutasi invalid wajib ditolak."""

    def test_reject_negative_stock_and_qty(self):
        neg_tx = io.StringIO(
            "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
            "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,-3,12000,36000,offline,tunai,confirmed\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(neg_tx)

        zero_mov = io.StringIO(
            "movement_kode,waktu,product_kode,type,qty\n"
            "MOV-1,2026-11-22 09:00:00+07,ayam-dada-atas,goreng,0\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_movements(zero_mov)

        neg_mov = io.StringIO(
            "movement_kode,waktu,product_kode,type,qty\n"
            "MOV-1,2026-11-22 09:00:00+07,ayam-dada-atas,masuk,-10\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_movements(neg_mov)

    def test_reject_null_and_missing_columns(self):
        null_tx = io.StringIO(
            "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
            "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,,Dada Atas,1,12000,12000,offline,tunai,confirmed\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(null_tx)

        null_mov = io.StringIO(
            "movement_kode,waktu,product_kode,type,qty\n"
            "MOV-1,,ayam-dada-atas,goreng,5\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_movements(null_mov)

        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(io.StringIO(""))

        with self.assertRaises(DataValidationError):
            load_and_validate_movements(io.StringIO("waktu,qty\n2026-11-22 09:00:00+07,5\n"))

    def test_reject_negative_forecast_and_bad_date(self):
        neg_fc = io.StringIO("forecast_date,product_kode,predicted_qty,model_version\n2026-12-01,ayam-dada-atas,-2.0,ridge-v1\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_forecasts(neg_fc)

        bad_date_fc = io.StringIO("forecast_date,product_kode,predicted_qty,model_version\nbukan-tanggal,ayam-dada-atas,10.0,ridge-v1\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_forecasts(bad_date_fc)

    def test_detect_negative_etalase_balance_in_ledger(self):
        bad_movs = [
            {'waktu': '2026-11-22 07:30:00+07', 'product_kode': 'ayam-dada-atas', 'type': 'goreng', 'from_location': 'freezer', 'to_location': 'etalase', 'qty': '5'},
            {'waktu': '2026-11-22 09:00:00+07', 'product_kode': 'ayam-dada-atas', 'type': 'jual', 'from_location': 'etalase', 'to_location': '', 'qty': '10'},
        ]
        with self.assertRaises(AssertionError):
            _manual_ledger_check(bad_movs)


if __name__ == '__main__':
    unittest.main()
