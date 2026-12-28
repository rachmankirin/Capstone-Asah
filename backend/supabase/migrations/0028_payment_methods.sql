-- FS-21: pembayaran Transfer dan Debit (revisi 29 Des 2026).
--
-- Berdiri sendiri karena nilai enum baru tidak boleh dipakai di transaksi yang
-- menambahkannya. fn_create_transaction tidak berubah: selain tunai, transaksi
-- dimulai sebagai draft sampai kasir memastikan uangnya masuk.
alter type payment_method add value if not exists 'transfer';
alter type payment_method add value if not exists 'debit';
