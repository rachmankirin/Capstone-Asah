import type { AuthRole } from '../auth/types/auth.types';

export interface ChangeItem {
  title: string;
  description: string;
  roles: AuthRole[];
}

export interface Release {
  // Tanggal update naik ke web (YYYY-MM-DD). Harus unik, dipakai sebagai penanda sudah dibaca.
  date: string;
  items: ChangeItem[];
}

const ALL: AuthRole[] = ['owner', 'kasir', 'staf_dapur'];
const SALES: AuthRole[] = ['owner', 'kasir'];
const OWNER: AuthRole[] = ['owner'];

// Update terbaru di atas. Tulis yang terasa oleh pengguna dengan bahasa sehari-hari;
// catatan teknis tetap di docs/CHANGELOG.md.
export const RELEASES: Release[] = [
  {
    date: '2026-12-29',
    items: [
      { title: 'Jumlah pesanan langsung terlihat', description: 'Tombol Tambah berubah jadi − jumlah +. Di HP, jumlah item dan total belanja selalu tampil di atas layar.', roles: SALES },
      { title: 'Jumlah bisa langsung diketik', description: 'Tidak perlu menekan + berkali-kali. Pesanan paket minimal 2, setelah itu bebas.', roles: SALES },
      { title: 'Harga khusus ojol', description: 'Pilih Ojol saat membuat pesanan, dan harganya otomatis menyesuaikan. Owner mengatur harganya di Menu Makanan.', roles: SALES },
      { title: 'Bayar dengan Transfer dan Debit', description: 'Dua pilihan baru selain Tunai dan QRIS.', roles: SALES },
      { title: 'HP bergetar saat stok menipis', description: 'Nama menu yang menipis ikut ditampilkan. Getar hanya ada di HP Android.', roles: ALL },
      { title: 'Paket Besar dan Paket Hemat lebih ringkas', description: 'Cukup pilih jumlah paketnya. Potongan ayam dibagi otomatis, misalnya 3 Paket Besar jadi 2 Dada Atas dan 1 Paha Atas.', roles: SALES },
      { title: 'Pajak, surcharge, dan biaya antar', description: 'Makan di tempat ditambah pajak 10%. Pesanan di luar jam 07.00–20.00 ditambah 5%. Biaya antar bisa diisi untuk pesanan antar.', roles: SALES },
      { title: 'Pesanan untuk tanggal lain', description: 'Catat pesanan dari tab Terjadwal. Stok baru berkurang saat pesanan diproses di hari pengambilan, dan isinya masih bisa diubah sebelum itu.', roles: SALES },
      { title: 'DP dan Lunas untuk pesanan', description: 'Catat DP atau pelunasan, lalu lihat sisa bayarnya di tab Terjadwal. Notanya bisa dicetak. Kalau pesanan batal, pengembalian uangnya ikut tercatat.', roles: SALES },
      { title: 'Eceran dan pesanan dipisah', description: 'Daftar pesanan bisa disaring, dan omzet keduanya terpisah di Laporan.', roles: SALES },
      { title: 'Pajak dan biaya antar terpisah dari omzet', description: 'Di Laporan, keduanya ditulis di luar omzet supaya angka penjualan tetap jelas.', roles: OWNER },
    ],
  },
  {
    date: '2026-12-20',
    items: [
      { title: 'Foto menu', description: 'Menu dan paket bisa diberi foto. Fotonya tampil saat memeriksa pesanan sebelum bayar.', roles: SALES },
    ],
  },
  {
    date: '2026-12-19',
    items: [
      { title: 'Asisten lewat Telegram', description: 'Owner yang sudah didaftarkan bisa menanyakan stok dan omzet dari Telegram.', roles: OWNER },
      { title: 'Catat ulasan pelanggan', description: 'Tambah ulasan dari tab Ulasan di Laporan. Aplikasi menandai apakah ulasannya positif atau negatif.', roles: OWNER },
      { title: 'Keluar akun lebih aman', description: 'Saat keluar, akun ikut keluar di semua tab browser yang terbuka.', roles: ALL },
    ],
  },
  {
    date: '2026-12-18',
    items: [
      { title: 'Notifikasi stok dan toko', description: 'Ikon lonceng menampilkan stok yang habis atau menipis.', roles: ALL },
      { title: 'Laporan stok', description: 'Tab Stok di Laporan menampilkan sisa stok dan riwayat keluar masuknya.', roles: OWNER },
      { title: 'Asisten lebih paham pertanyaan sehari-hari', description: 'Bisa ditanya "hari ini laku berapa", dan akan bertanya balik kalau pertanyaannya kurang jelas.', roles: OWNER },
    ],
  },
  {
    date: '2026-12-16',
    items: [
      { title: 'Dashboard sesuai peran', description: 'Halaman awal menampilkan hal yang paling dibutuhkan owner, kasir, dan staf dapur.', roles: ALL },
      { title: 'Asisten Madani AI', description: 'Tanyakan stok, omzet, atau prosedur toko langsung dari aplikasi.', roles: OWNER },
    ],
  },
  {
    date: '2026-12-15',
    items: [
      { title: 'Laporan penjualan', description: 'Lihat omzet, jumlah transaksi, jam ramai, dan menu terlaris.', roles: OWNER },
    ],
  },
];

// Tiap peran hanya melihat perubahan yang menyangkut pekerjaannya.
export function releasesFor(role: AuthRole): Release[] {
  return RELEASES
    .map(release => ({ ...release, items: release.items.filter(item => item.roles.includes(role)) }))
    .filter(release => release.items.length > 0);
}
