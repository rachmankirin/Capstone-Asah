"""
Script pembuat dan pemvalidasi dataset teks intent (DS-05 / H-06).
Dibuat sesuai dokumen acuan docs/intent-definition.md §5-§7 dan Brief Ketua (28 Nov 2026).

Menghasilkan 5 file dataset di data-science/datasets/:
1. intent_train.csv (target 140 per intent, minimal 100)
2. intent_val.csv   (target 30 per intent, minimal 30)
3. intent_test.csv  (target 30 per intent, minimal 30)
4. oos_val.csv      (25 baris out-of-scope untuk tuning threshold guardrail)
5. oos_test.csv     (35 baris out-of-scope untuk pengujian akhir guardrail)
"""

import csv
import os
import re
import string
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, 'datasets')

def normalize_text(text):
    """Normalisasi teks untuk pengecekan duplikasi: lowercase, hapus tanda baca, rapikan spasi."""
    t = text.lower()
    t = t.translate(str.maketrans('', '', string.punctuation))
    t = re.sub(r'\s+', ' ', t).strip()
    return t

# ==============================================================================
# DATA BANK INTENT
# ==============================================================================

RAW_GROUPS = {
    'cek_stok_potongan': [
        # --- POTONGAN AYAM (Freezer & Etalase) ---
        {
            'topic': 'stok paha atas freezer',
            'items': [
                {'text': 'Berapa stok paha atas di freezer?', 'source': 'manual'},
                {'text': 'Stok paha atas freezer ada berapa?', 'source': 'manual'},
                {'text': 'brp stk paha ats di frezer', 'source': 'manual'},
                {'text': 'Stok paha luhur di freezer masih aya sabaraha?', 'source': 'manual'},
                {'text': 'Stok paha atas nang freezer isih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'skenario uji PRD paha atas freezer sisa berapa',
            # Khusus group ini akan dialokasikan ke TEST set
            'items': [
                {'text': 'Paha atas di freezer sisa berapa?', 'source': 'manual'},
                {'text': 'paha atas di freezer sisa berapa', 'source': 'manual'},
                {'text': 'sisa paha atas frezer brp', 'source': 'manual'},
                {'text': 'paha atas nang freezer kari pira', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok paha bawah etalase',
            'items': [
                {'text': 'Stok paha bawah di etalase ada berapa?', 'source': 'manual'},
                {'text': 'Berapa sisa paha bawah di etalase sekarang?', 'source': 'manual'},
                {'text': 'cek paha bwh etalase dong', 'source': 'manual'},
                {'text': 'Paha handap dina etalase aya sabaraha deui?', 'source': 'manual'},
                {'text': 'Paha ngisor ning etalase ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok dada atas etalase',
            'items': [
                {'text': 'Berapa jumlah dada atas yang ada di etalase?', 'source': 'manual'},
                {'text': 'Dada atas di etalase masih ada berapa potong?', 'source': 'manual'},
                {'text': 'dada atas etalase sisa brp', 'source': 'manual'},
                {'text': 'Dada luhur di etalase kantun sabaraha?', 'source': 'manual'},
                {'text': 'Dada atas ning etalase kari pira kang?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok dada bawah freezer',
            'items': [
                {'text': 'Stok dada bawah di freezer tinggal berapa?', 'source': 'manual'},
                {'text': 'Cek stok dada bawah freezer dong', 'source': 'manual'},
                {'text': 'brp sisa dada bwh d frezer', 'source': 'manual'},
                {'text': 'Dada handap dina freezer aya sabaraha?', 'source': 'manual'},
                {'text': 'Dada ngisor nang freezer ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok sayap etalase',
            'items': [
                {'text': 'Sayap ayam di etalase masih tersedia berapa?', 'source': 'manual'},
                {'text': 'Berapa potong sayap di etalase sekarang?', 'source': 'manual'},
                {'text': 'sayap d etalase ada brp', 'source': 'manual'},
                {'text': 'Janjang hayam dina etalase aya sabaraha?', 'source': 'manual'},
                {'text': 'Sayap ayam ning etalase isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok sayap freezer',
            'items': [
                {'text': 'Apakah stok sayap di freezer masih aman?', 'source': 'manual'},
                {'text': 'Berapa sisa stok sayap di dalam freezer?', 'source': 'manual'},
                {'text': 'stok sayap frezer brp', 'source': 'manual'},
                {'text': 'Sora sayap dina freezer aya keneh teu?', 'source': 'manual'},
                {'text': 'Sayap nang freezer isih akeh beli?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'ketersediaan paha atas umum',
            'items': [
                {'text': 'Paha atas udah habis?', 'source': 'manual'},
                {'text': 'Apakah paha atas masih ada stoknya?', 'source': 'manual'},
                {'text': 'paha atas msh ready ga', 'source': 'manual'},
                {'text': 'Paha atas seep keneh teu?', 'source': 'manual'},
                {'text': 'Paha atas wis entok durung?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'ketersediaan dada atas umum',
            'items': [
                {'text': 'Dada atas masih ada nggak?', 'source': 'manual'},
                {'text': 'Apakah stok dada atas sudah menipis?', 'source': 'manual'},
                {'text': 'dada ats ready brp', 'source': 'manual'},
                {'text': 'Aya keneh dada atas?', 'source': 'manual'},
                {'text': 'Isih ana dada atas beli?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'ketersediaan paha bawah umum',
            'items': [
                {'text': 'Paha bawah ready berapa potong?', 'source': 'manual'},
                {'text': 'Cek ketersediaan paha bawah saat ini', 'source': 'manual'},
                {'text': 'paha bwh msh ada brp', 'source': 'manual'},
                {'text': 'Paha bawah aya sabaraha potong deui?', 'source': 'manual'},
                {'text': 'Paha bawah isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok ayam dada bawah etalase',
            'items': [
                {'text': 'Di etalase dada bawah tinggal berapa potong?', 'source': 'manual'},
                {'text': 'Dada bawah yang matang di etalase ada berapa?', 'source': 'manual'},
                {'text': 'dada bwh etalase brp', 'source': 'manual'},
                {'text': 'Dada handap dina etalase kantun sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok ayam potong freezer keseluruhan',
            'items': [
                {'text': 'Berapa total stok ayam potong di freezer?', 'source': 'manual'},
                {'text': 'Ayam mentah di freezer sisa berapa ekor potong?', 'source': 'manual'},
                {'text': 'ttl ayam d frezer ada brp', 'source': 'manual'},
                {'text': 'Total hayam di freezer aya sabaraha potong?', 'source': 'manual'},
                {'text': 'Kabeh ayam ning freezer ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok ayam matang etalase keseluruhan',
            'items': [
                {'text': 'Berapa total ayam goreng yang siap saji di etalase?', 'source': 'manual'},
                {'text': 'Jumlah ayam matang di etalase saat ini berapa?', 'source': 'manual'},
                {'text': 'ttl ayam mateng etalase brp', 'source': 'manual'},
                {'text': 'Hayam asak dina etalase sadayana aya sabaraha?', 'source': 'manual'},
                {'text': 'Ayam mateng ning etalase kabehane ana pira?', 'source': 'manual'},
            ]
        },
        # --- NASI & PERKEDEL ---
        {
            'topic': 'stok nasi gudang',
            'items': [
                {'text': 'Stok nasi sekarang berapa di gudang?', 'source': 'manual'},
                {'text': 'Berapa porsi nasi yang tersedia di gudang?', 'source': 'manual'},
                {'text': 'stok nasi gdg brp porsi', 'source': 'manual'},
                {'text': 'Sangu di gudang aya sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Beras atawa sega ning gudang isih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'ketersediaan nasi umum',
            'items': [
                {'text': 'Apakah nasi masih cukup untuk hari ini?', 'source': 'manual'},
                {'text': 'Nasi putih sisa berapa bungkus?', 'source': 'manual'},
                {'text': 'nasi msh aman ga', 'source': 'manual'},
                {'text': 'Sangu masih cekap teu kanggo dinten ieu?', 'source': 'manual'},
                {'text': 'Sega isih cukup beli kien?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok perkedel gudang',
            'items': [
                {'text': 'Perkedel masih ada berapa di gudang?', 'source': 'manual'},
                {'text': 'Berapa butir perkedel yang siap dijual?', 'source': 'manual'},
                {'text': 'stok perkedel gdg sisa brp', 'source': 'manual'},
                {'text': 'Perkedel dina gudang aya sabaraha hiji deui?', 'source': 'manual'},
                {'text': 'Perkedel ning gudang ana pira iji?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'ketersediaan perkedel umum',
            'items': [
                {'text': 'Perkedel udah habis belum ya?', 'source': 'manual'},
                {'text': 'Cek stok perkedel sekarang dong', 'source': 'manual'},
                {'text': 'perkedel ready brp', 'source': 'manual'},
                {'text': 'Aya keneh perkedelna?', 'source': 'manual'},
                {'text': 'Perkedel isih ana beli?', 'source': 'manual'},
            ]
        },
        # --- LAUK LAINNYA (Gudang: Nugget, Sosis, French Fries) ---
        {
            'topic': 'stok nugget gudang',
            'items': [
                {'text': 'Sisa nugget berapa di gudang?', 'source': 'manual'},
                {'text': 'Cek stok nugget berapa di gudang?', 'source': 'manual'},
                {'text': 'stok nugget gdg brp porsi', 'source': 'manual'},
                {'text': 'Nugget di gudang aya sabaraha bungkus?', 'source': 'manual'},
                {'text': 'Nugget ning gudang kari pira bungkus?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok nugget tanpa lokasi',
            'items': [
                {'text': 'Cek stok nugget berapa?', 'source': 'manual'},
                {'text': 'Nugget masih ada stoknya?', 'source': 'manual'},
                {'text': 'nugget ready brp pcs', 'source': 'manual'},
                {'text': 'Nugget aya keneh teu?', 'source': 'manual'},
                {'text': 'Nugget isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok french fries gudang',
            'items': [
                {'text': 'French fries di gudang sisa berapa porsi?', 'source': 'manual'},
                {'text': 'Berapa stok kentang goreng atau french fries di gudang?', 'source': 'manual'},
                {'text': 'french fries gdg sisa brp', 'source': 'manual'},
                {'text': 'Kentang goreng dina gudang kantun sabaraha?', 'source': 'manual'},
                {'text': 'French fries ning gudang ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok sosis gudang',
            'items': [
                {'text': 'Berapa stok sosis di gudang saat ini?', 'source': 'manual'},
                {'text': 'Sosis masih tersedia berapa banyak di gudang?', 'source': 'manual'},
                {'text': 'sosis d gudang sisa brp', 'source': 'manual'},
                {'text': 'Sosis di gudang aya sabaraha deui?', 'source': 'manual'},
                {'text': 'Sosis ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        # --- PAKET MENU ---
        {
            'topic': 'paket besar ketersediaan',
            'items': [
                {'text': 'Ada berapa Paket Besar yang masih bisa dijual?', 'source': 'manual'},
                {'text': 'Berapa porsi Paket Besar yang tersedia hari ini?', 'source': 'manual'},
                {'text': 'paket besar ready brp', 'source': 'manual'},
                {'text': 'Paket Besar tiasa dijual sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Paket Besar olih didol pira maning?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'paket hemat ketersediaan',
            'items': [
                {'text': 'Paket Hemat masih bisa dipesan berapa porsi?', 'source': 'manual'},
                {'text': 'Berapa ketersediaan Paket Hemat saat ini?', 'source': 'manual'},
                {'text': 'paket hemat ready brp porsi', 'source': 'manual'},
                {'text': 'Paket Hemat aya sabaraha porsi keneh?', 'source': 'manual'},
                {'text': 'Paket Hemat isih ana pira porsi?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'paket sayap ketersediaan',
            'items': [
                {'text': 'Paket Sayap masih ada berapa porsi?', 'source': 'manual'},
                {'text': 'Bisa jualan Paket Sayap berapa banyak lagi?', 'source': 'manual'},
                {'text': 'stok paket sayap brp', 'source': 'manual'},
                {'text': 'Paket Sayap tiasa sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Paket Sayap isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'mix platter ketersediaan',
            'items': [
                {'text': 'Ketersediaan Mix Platter ada berapa porsi?', 'source': 'manual'},
                {'text': 'Mix Platter masih bisa dibuat berapa porsi?', 'source': 'manual'},
                {'text': 'mix platter ready brp', 'source': 'manual'},
                {'text': 'Mix Platter aya sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Mix Platter isih kuat pira porsi?', 'source': 'manual'},
            ]
        },
        # --- MINUMAN & ICE CREAM ---
        {
            'topic': 'stok es teh gudang',
            'items': [
                {'text': 'Tolong cek stok es teh di gudang.', 'source': 'manual'},
                {'text': 'Berapa cup es teh yang siap jual di gudang?', 'source': 'manual'},
                {'text': 'cek stok es teh gdg', 'source': 'manual'},
                {'text': 'Pangcekkun stok es teh di gudang aya sabaraha?', 'source': 'manual'},
                {'text': 'Es teh ning gudang ana pira cup?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok es rasa gudang',
            'items': [
                {'text': 'Berapa stok es rasa di gudang sekarang?', 'source': 'manual'},
                {'text': 'Es rasa masih ada berapa porsi di gudang?', 'source': 'manual'},
                {'text': 'es rasa d gudang brp', 'source': 'manual'},
                {'text': 'Es rasa dina gudang aya sabaraha porsi?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok thai tea gudang',
            'items': [
                {'text': 'Thai Tea masih ada berapa cup di gudang?', 'source': 'manual'},
                {'text': 'Cek ketersediaan Thai Tea di gudang', 'source': 'manual'},
                {'text': 'thai tea gdg sisa brp', 'source': 'manual'},
                {'text': 'Thai Tea di gudang aya sabaraha cup deui?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok lemon tea gudang',
            'items': [
                {'text': 'Lemon Tea di gudang sisa berapa cup?', 'source': 'manual'},
                {'text': 'Berapa stok Lemon Tea sekarang?', 'source': 'manual'},
                {'text': 'lemon tea ready brp', 'source': 'manual'},
                {'text': 'Lemon Tea dina gudang kantun sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok ice cream gudang',
            'items': [
                {'text': 'Stok Ice Cream di gudang ada berapa cup?', 'source': 'manual'},
                {'text': 'Ice Cream cup sisa berapa di gudang?', 'source': 'manual'},
                {'text': 'ice cream d gdg ada brp cup', 'source': 'manual'},
                {'text': 'Es krim di gudang aya sabaraha cup deui?', 'source': 'manual'},
                {'text': 'Ice cream ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok prima cup gudang',
            'items': [
                {'text': 'Prima Cup di gudang ada berapa dus atau cup?', 'source': 'manual'},
                {'text': 'Cek stok air mineral Prima Cup di gudang', 'source': 'manual'},
                {'text': 'prima cup gdg sisa brp', 'source': 'manual'},
                {'text': 'Prima Cup dina gudang aya sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok tbl pet gudang',
            'items': [
                {'text': 'Teh Botol Sosro PET di gudang ada berapa botol?', 'source': 'manual'},
                {'text': 'TBL Pet di gudang sisa berapa botol?', 'source': 'manual'},
                {'text': 'stok tbl pet gdg brp', 'source': 'manual'},
                {'text': 'TBL Pet di gudang kantun sabaraha botol?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok minuman kemasan keseluruhan gudang',
            'items': [
                {'text': 'Coba lihat stok minuman di gudang.', 'source': 'manual'},
                {'text': 'Berapa total stok minuman kemasan di gudang?', 'source': 'manual'},
                {'text': 'stok semua minuman di gudang brp', 'source': 'manual'},
                {'text': 'Tingali stok inuman di gudang sadayana aya sabaraha?', 'source': 'manual'},
                {'text': 'Deleng stok wedang ning gudang kabeh ana pira?', 'source': 'manual'},
            ]
        },
        # --- SAUS & KEMASAN ---
        {
            'topic': 'stok saus hot lava gudang',
            'items': [
                {'text': 'Saus Hot Lava di gudang masih ada berapa?', 'source': 'manual'},
                {'text': 'Cek stok saus hot lava sekarang dong', 'source': 'manual'},
                {'text': 'saus hot lava gdg sisa brp', 'source': 'manual'},
                {'text': 'Saus hot lava dina gudang aya sabaraha deui?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok saus cheese gudang',
            'items': [
                {'text': 'Berapa stok saus cheese keju di gudang?', 'source': 'manual'},
                {'text': 'Saus keju cheese masih tersedia berapa banyak?', 'source': 'manual'},
                {'text': 'saus cheese sisa brp d gudang', 'source': 'manual'},
                {'text': 'Saus cheese di gudang kantun sabaraha?', 'source': 'manual'},
            ]
        },
        # --- KASUS BATAS: PRODUK BELUM TERDAFTAR (Tetap cek_stok_potongan) ---
        {
            'topic': 'stok minyak goreng belum terdaftar',
            'items': [
                {'text': 'Stok minyak goreng di gudang ada berapa liter?', 'source': 'manual'},
                {'text': 'Cek stok minyak goreng sekarang dong', 'source': 'manual'},
                {'text': 'minyak goreng sisa brp liter', 'source': 'manual'},
                {'text': 'Minyak kalapa di gudang aya sabaraha liter deui?', 'source': 'manual'},
                {'text': 'Lenga klentik ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'stok tepung bumbu belum terdaftar',
            'items': [
                {'text': 'Berapa karung stok tepung bumbu di gudang?', 'source': 'manual'},
                {'text': 'Tepung bumbu crispy masih ada berapa kilo?', 'source': 'manual'},
                {'text': 'tepung bumbu sisa brp', 'source': 'manual'},
                {'text': 'Tipung bumbu di gudang kantun sabaraha karung?', 'source': 'manual'},
            ]
        },
        # --- PRODUK DENGAN LOKASI YANG TIDAK SESUAI (Uji Ekstraksi) ---
        {
            'topic': 'nasi di freezer tidak sesuai lokasi',
            'items': [
                {'text': 'Stok nasi di freezer ada berapa ya?', 'source': 'manual'},
                {'text': 'Cek ada berapa porsi nasi di dalam freezer?', 'source': 'manual'},
                {'text': 'nasi frezer ada brp', 'source': 'manual'},
                {'text': 'Sangu di freezer aya sabaraha porsi?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'ayam mentah di gudang tidak sesuai lokasi',
            'items': [
                {'text': 'Apakah ada ayam dada atas di gudang?', 'source': 'manual'},
                {'text': 'Cek stok paha atas di gudang berapa banyak', 'source': 'manual'},
                {'text': 'ayam dada atas d gudang ada brp', 'source': 'manual'},
            ]
        },
        # --- VARIASI TAMBAHAN FORMAL, SINGKATAN & DAERAH ---
        {
            'topic': 'stok dada bawah etalase informal',
            'items': [
                {'text': 'Dada bwh etalase msh brp ya?', 'source': 'llm'},
                {'text': 'Tolong pantau stok dada bawah di display etalase', 'source': 'llm'},
                {'text': 'dada bwh etalase msh bnyk ga', 'source': 'llm'},
                {'text': 'Dada handap dina display aya sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'stok paha atas etalase malam',
            'items': [
                {'text': 'Malam ini paha atas di etalase sisa berapa potong?', 'source': 'llm'},
                {'text': 'Paha atas goreng di etalase malam ini ada berapa?', 'source': 'llm'},
                {'text': 'mlm ini paha atas etalase brp', 'source': 'llm'},
                {'text': 'Wengi ieu paha atas di etalase kantun sabaraha?', 'source': 'llm'},
                {'text': 'Bengi kien paha atas ning etalase kari pira?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'stok sayap etalase siang',
            'items': [
                {'text': 'Siang ini stok sayap di etalase tinggal berapa?', 'source': 'llm'},
                {'text': 'Sayap matang untuk makan siang sisa berapa?', 'source': 'llm'},
                {'text': 'sayap etalase siang ini ada brp', 'source': 'llm'},
                {'text': 'Siang ieu sayap di etalase aya sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'stok tbl kaca gudang',
            'items': [
                {'text': 'TBL Kaca di gudang sisa berapa botol?', 'source': 'llm'},
                {'text': 'Berapa krat Teh Botol kemasan kaca di gudang?', 'source': 'llm'},
                {'text': 'tbl kaca gdg brp btl', 'source': 'llm'},
            ]
        },
        {
            'topic': 'stok fruit tea kaca gudang',
            'items': [
                {'text': 'Fruit Tea botol kaca di gudang ada berapa?', 'source': 'llm'},
                {'text': 'Cek stok FT Kaca di gudang sekarang', 'source': 'llm'},
                {'text': 'ft kaca gdg ready brp', 'source': 'llm'},
            ]
        },
        {
            'topic': 'stok prima pet gudang',
            'items': [
                {'text': 'Prima Pet botol di gudang masih ada berapa dus?', 'source': 'llm'},
                {'text': 'Air mineral Prima Pet di gudang sisa berapa botol?', 'source': 'llm'},
                {'text': 'prima pet gdg sisa brp', 'source': 'llm'},
            ]
        },
        {
            'topic': 'stok perkedel etalase kasus lokasi',
            'items': [
                {'text': 'Perkedel di etalase ada berapa biji?', 'source': 'llm'},
                {'text': 'Cek stok perkedel yang dipajang di etalase', 'source': 'llm'},
                {'text': 'perkedel etalase ready brp', 'source': 'llm'},
            ]
        },
    ],

    'cek_omzet': [
        # --- OMZET HARI INI ---
        {
            'topic': 'omzet hari ini formal',
            'items': [
                {'text': 'Berapa omzet penjualan hari ini?', 'source': 'manual'},
                {'text': 'Berapa total omzet toko untuk hari ini?', 'source': 'manual'},
                {'text': 'Berapa hasil penjualan toko hari ini?', 'source': 'manual'},
                {'text': 'Penjualan hari ini mencapai berapa rupiah?', 'source': 'manual'},
                {'text': 'Berapa penerimaan kotor toko hari ini?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet hari ini informal & singkatan',
            'items': [
                {'text': 'Omzet hari ini dapet berapa ya?', 'source': 'manual'},
                {'text': 'Brp omset hari ini?', 'source': 'manual'},
                {'text': 'omset hr ini brp', 'source': 'manual'},
                {'text': 'cek omzet hari ini dong', 'source': 'manual'},
                {'text': 'total omset hr ini nyampe brp', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet hari ini sunda & jawa serang',
            'items': [
                {'text': 'Omzet dinten ieu kenging sabaraha mang?', 'source': 'manual'},
                {'text': 'Hasil penjualan dinten ieu parantos sabaraha?', 'source': 'manual'},
                {'text': 'Omzet dina kien olih pira kang?', 'source': 'manual'},
                {'text': 'Payuan dina kien wis entuk pira?', 'source': 'manual'},
                {'text': 'Dina kien omzete nyampe pira rupiah?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'total transaksi hari ini',
            'items': [
                {'text': 'Total transaksi penjualan hari ini berapa?', 'source': 'manual'},
                {'text': 'Berapa jumlah nota transaksi yang masuk hari ini?', 'source': 'manual'},
                {'text': 'ttl trx hari ini brp', 'source': 'manual'},
                {'text': 'Sadayana transaksi dinten ieu aya sabaraha?', 'source': 'manual'},
                {'text': 'Jumlah transaksi dina kien ana pira?', 'source': 'manual'},
            ]
        },
        # --- OMZET KEMARIN ---
        {
            'topic': 'omzet kemarin formal',
            'items': [
                {'text': 'Omzet kemarin berapa?', 'source': 'manual'},
                {'text': 'Berapa omzet penjualan kemarin?', 'source': 'manual'},
                {'text': 'Cek pendapatan penjualan kemarin dong.', 'source': 'manual'},
                {'text': 'Berapa total pemasukan kemarin penuh?', 'source': 'manual'},
                {'text': 'Hasil penjualan toko kemarin tercatat berapa?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet kemarin informal & singkatan',
            'items': [
                {'text': 'omset kmrn dpt brp ya', 'source': 'manual'},
                {'text': 'brp omzet kmrn', 'source': 'manual'},
                {'text': 'kemarin omsetnya tembus berapa', 'source': 'manual'},
                {'text': 'cek pendapatan kmrn dong kasir', 'source': 'manual'},
                {'text': 'omzt kmren brp rp', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet kemarin sunda & jawa serang',
            'items': [
                {'text': 'Omzet kamari kenging sabaraha sadayana?', 'source': 'manual'},
                {'text': 'Kamari payuan toko sabaraha rupiah?', 'source': 'manual'},
                {'text': 'Omzet wingi olih pira kang?', 'source': 'manual'},
                {'text': 'Penjualan wingi bengen olih pira kabehane?', 'source': 'manual'},
                {'text': 'Wingi hasile pira rupiah kabeh?', 'source': 'manual'},
            ]
        },
        # --- OMZET PER TANGGAL TERTENTU (Rentang 1-30 Nov) ---
        {
            'topic': 'omzet tanggal 22 november',
            'items': [
                {'text': 'Aku mau lihat omzet tanggal 22 November.', 'source': 'manual'},
                {'text': 'Tolong cek total penjualan tanggal 22 November.', 'source': 'manual'},
                {'text': 'omzet tgl 22 nov brp', 'source': 'manual'},
                {'text': 'Omzet kaping 22 November sabaraha?', 'source': 'manual'},
                {'text': 'Omzet tanggal 22 November olih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet tanggal 20 november',
            'items': [
                {'text': 'Tolong cek total penjualan tanggal 20 November.', 'source': 'manual'},
                {'text': 'Berapa omzet yang masuk pada tanggal 20 November 2026?', 'source': 'manual'},
                {'text': 'omset tgl 20 nov 2026 brp', 'source': 'manual'},
                {'text': 'Kaping 20 November kenging omzet sabaraha?', 'source': 'manual'},
                {'text': 'Tanggal 20 November wingi olih pira omzete?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet tanggal 15 november',
            'items': [
                {'text': 'Berapa omzet toko tanggal 15 November kemarin?', 'source': 'manual'},
                {'text': 'Cek pendapatan penjualan tanggal 15 November', 'source': 'manual'},
                {'text': 'omzet tgl 15 nov brp', 'source': 'manual'},
                {'text': 'Penjualan kaping 15 November sabaraha?', 'source': 'manual'},
                {'text': 'Tanggal 15 November hasile pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet tanggal 1 november',
            'items': [
                {'text': 'Berapa hasil penjualan pada 1 November 2026?', 'source': 'manual'},
                {'text': 'Cek omzet tanggal 1 November dong', 'source': 'manual'},
                {'text': 'omzet tgl 1 nov brp', 'source': 'manual'},
                {'text': 'Omzet kaping hiji November kenging sabaraha?', 'source': 'manual'},
                {'text': 'Tanggal siji November wingi olih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet tanggal 25 november',
            'items': [
                {'text': 'Tolong tampilkan omzet tanggal 25 November', 'source': 'manual'},
                {'text': 'Penjualan tanggal 25 Nov kemarin mencapai berapa?', 'source': 'manual'},
                {'text': 'cek omzt tgl 25 nov', 'source': 'manual'},
                {'text': 'Kaping 25 November kenging sabaraha omzetna?', 'source': 'manual'},
                {'text': 'Tanggal selawi November olih pira payuane?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet tanggal 10 november',
            'items': [
                {'text': 'Berapa total omzet tanggal 10 November?', 'source': 'manual'},
                {'text': 'Cek rekap penjualan tanggal 10 November', 'source': 'manual'},
                {'text': 'omset 10 nov brp', 'source': 'manual'},
                {'text': 'Tanggal 10 November olih pira payuane?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet tanggal 2 november',
            'items': [
                {'text': 'Berapa omzet tanggal 2 November?', 'source': 'llm'},
                {'text': 'Cek penjualan tanggal 2 November 2026', 'source': 'llm'},
                {'text': 'omset tgl 2 nov brp', 'source': 'llm'},
                {'text': 'Kaping dua Nopember kenging sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 5 november',
            'items': [
                {'text': 'Berapa pendapatan tanggal 5 November?', 'source': 'llm'},
                {'text': 'Lihat omzet tanggal 5 November dong', 'source': 'llm'},
                {'text': 'omset tgl 5 nov brp', 'source': 'llm'},
                {'text': 'Tanggal lima Nopember hasile pira?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 8 november',
            'items': [
                {'text': 'Berapa total penjualan tanggal 8 November?', 'source': 'llm'},
                {'text': 'Cek omzet toko 8 November kemarin', 'source': 'llm'},
                {'text': 'omzet tgl 8 nov dpt brp', 'source': 'llm'},
                {'text': 'Kaping dalapan November kenging omzet sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 12 november',
            'items': [
                {'text': 'Berapa omzet pada tanggal 12 November?', 'source': 'llm'},
                {'text': 'Tolong cek hasil kasir tanggal 12 November', 'source': 'llm'},
                {'text': 'omset 12 nov brp', 'source': 'llm'},
                {'text': 'Tanggal rolas November olih pira omzete?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 17 november',
            'items': [
                {'text': 'Berapa hasil penjualan tanggal 17 November?', 'source': 'llm'},
                {'text': 'Cek omzet tanggal 17 Nov dong', 'source': 'llm'},
                {'text': 'omzet 17 nov brp', 'source': 'llm'},
                {'text': 'Kaping 17 November kenging sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 21 november',
            'items': [
                {'text': 'Berapa omzet toko tanggal 21 November?', 'source': 'llm'},
                {'text': 'Penjualan tanggal 21 November tembus berapa?', 'source': 'llm'},
                {'text': 'omset 21 nov brp', 'source': 'llm'},
                {'text': 'Tanggal selikur November hasile pira?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 23 november',
            'items': [
                {'text': 'Cek total omzet tanggal 23 November 2026', 'source': 'llm'},
                {'text': 'Berapa omzet yang masuk tanggal 23 November?', 'source': 'llm'},
                {'text': 'omset tgl 23 nov brp', 'source': 'llm'},
                {'text': 'Kaping 23 November kenging omzet sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 26 november',
            'items': [
                {'text': 'Berapa rekap omzet tanggal 26 November?', 'source': 'llm'},
                {'text': 'Penjualan toko tanggal 26 November berapa banyak?', 'source': 'llm'},
                {'text': 'omzet 26 nov brp', 'source': 'llm'},
                {'text': 'Tanggal nemlikur November olih pira?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 28 november',
            'items': [
                {'text': 'Berapa omzet toko tanggal 28 November?', 'source': 'llm'},
                {'text': 'Cek hasil penjualan tanggal 28 November', 'source': 'llm'},
                {'text': 'omzet tgl 28 nov brp', 'source': 'llm'},
                {'text': 'Kaping 28 November sabaraha payuanna?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 30 november',
            'items': [
                {'text': 'Berapa total omzet tanggal 30 November akhir bulan?', 'source': 'llm'},
                {'text': 'Cek penjualan tanggal 30 November kemarin', 'source': 'llm'},
                {'text': 'omset tgl 30 nov brp', 'source': 'llm'},
                {'text': 'Tanggal telung puluh November olih pira omzete?', 'source': 'llm'},
            ]
        },
        # --- OMZET MINGGUAN & BULANAN (Kasus Batas: Tetap cek_omzet, bukan OOS!) ---
        {
            'topic': 'omzet minggu ini kasus batas',
            'items': [
                {'text': 'Berapa omzet penjualan minggu ini?', 'source': 'manual'},
                {'text': 'Coba cek total omzet satu minggu terakhir', 'source': 'manual'},
                {'text': 'omset mggu ini brp', 'source': 'manual'},
                {'text': 'Omzet saminggu ieu kenging sabaraha?', 'source': 'manual'},
                {'text': 'Omzet sak peken kien olih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet minggu kemarin kasus batas',
            'items': [
                {'text': 'Berapa omzet minggu kemarin?', 'source': 'manual'},
                {'text': 'Tolong hitung total omzet minggu lalu', 'source': 'manual'},
                {'text': 'omzt mggu lalu dpt brp', 'source': 'manual'},
                {'text': 'Omzet saminggu kamari sabaraha sadayana?', 'source': 'manual'},
                {'text': 'Omzet seminggu wingi olih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet bulanan kasus batas',
            'items': [
                {'text': 'Berapa total omzet bulan November ini?', 'source': 'manual'},
                {'text': 'Omzet bulan ini sudah tembus berapa juta?', 'source': 'manual'},
                {'text': 'omset sbln ini brp', 'source': 'manual'},
                {'text': 'Omzet sasih ieu parantos sabaraha?', 'source': 'manual'},
                {'text': 'Omzet sewulan kien olih pira juta?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet bulan lalu kasus batas',
            'items': [
                {'text': 'Berapa omzet penjualan bulan Oktober lalu?', 'source': 'llm'},
                {'text': 'Total omzet bulan kemarin mencapai berapa?', 'source': 'llm'},
                {'text': 'omset bln lalu dpt brp', 'source': 'llm'},
                {'text': 'Omzet sasih kamari sabaraha sadayana?', 'source': 'llm'},
            ]
        },
        # --- OMZET BERDASARKAN HARI ---
        {
            'topic': 'omzet hari senin lalu',
            'items': [
                {'text': 'Berapa omzet hari Senin kemarin?', 'source': 'llm'},
                {'text': 'Penjualan hari Senin lalu dapat berapa?', 'source': 'llm'},
                {'text': 'omset senin kmrn brp', 'source': 'llm'},
                {'text': 'Dina Senen wingi olih pira omzete?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet hari jumat kemarin',
            'items': [
                {'text': 'Berapa total omzet hari Jumat kemarin?', 'source': 'manual'},
                {'text': 'Omzet jualan hari Jumat kemarin berapa banyak?', 'source': 'manual'},
                {'text': 'omset jumat kmrn brp', 'source': 'manual'},
                {'text': 'Dina Jemuah wingi payuan olih pira?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet hari sabtu kemarin',
            'items': [
                {'text': 'Berapa omzet penjualan hari Sabtu kemarin?', 'source': 'manual'},
                {'text': 'Omzet hari Sabtu lalu tembus berapa?', 'source': 'manual'},
                {'text': 'omset sabtu kmrn brp', 'source': 'manual'},
                {'text': 'Dinten Saptu kamari kenging sabaraha omzetna?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet hari minggu kemarin',
            'items': [
                {'text': 'Berapa omzet hari Minggu kemarin?', 'source': 'manual'},
                {'text': 'Hasil jualan hari Minggu kemarin berapa?', 'source': 'manual'},
                {'text': 'omset minggu kmrn brp', 'source': 'manual'},
                {'text': 'Dinten Minggu kamari kenging omzet sabaraha?', 'source': 'manual'},
            ]
        },
        # --- OMZET CHANNEL & PEMBAYARAN ---
        {
            'topic': 'omzet pembayaran tunai hari ini',
            'items': [
                {'text': 'Berapa omzet uang tunai hari ini?', 'source': 'manual'},
                {'text': 'Total penjualan pembayaran cash hari ini berapa?', 'source': 'manual'},
                {'text': 'omset tunai hr ini brp', 'source': 'manual'},
                {'text': 'Payuan kontan dinten ieu aya sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet pembayaran qris hari ini',
            'items': [
                {'text': 'Berapa omzet yang masuk lewat QRIS hari ini?', 'source': 'manual'},
                {'text': 'Total penerimaan QRIS hari ini berapa rupiah?', 'source': 'manual'},
                {'text': 'omset qris hr ini brp', 'source': 'manual'},
                {'text': 'Pemasukan QR dinten ieu sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet pesanan ojol kemarin',
            'items': [
                {'text': 'Berapa omzet penjualan dari ojek online kemarin?', 'source': 'manual'},
                {'text': 'Penjualan ojol kemarin dapat berapa rupiah?', 'source': 'manual'},
                {'text': 'omzet ojol kmrn brp', 'source': 'manual'},
                {'text': 'Payuan ojol kamari sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet offline di kasir hari ini',
            'items': [
                {'text': 'Berapa omzet penjualan langsung di toko hari ini?', 'source': 'manual'},
                {'text': 'Total penjualan dine in dan take away kasir hari ini berapa?', 'source': 'manual'},
                {'text': 'omset offline hr ini brp', 'source': 'manual'},
                {'text': 'Payuan langsung di toko dinten ieu sabaraha?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'omzet pesanan whatsapp hari ini',
            'items': [
                {'text': 'Berapa total omzet dari pesanan WhatsApp hari ini?', 'source': 'llm'},
                {'text': 'Penjualan via WA hari ini mencapai berapa rupiah?', 'source': 'llm'},
                {'text': 'omset wa hr ini brp', 'source': 'llm'},
                {'text': 'Payuan lewat WA dinten ieu kenging sabaraha?', 'source': 'llm'},
            ]
        },
        # --- OMZET PER SHIFT / JAM ---
        {
            'topic': 'omzet shift siang hari ini',
            'items': [
                {'text': 'Berapa omzet penjualan shift makan siang hari ini?', 'source': 'llm'},
                {'text': 'Total pendapatan shift siang sampai jam 2 berapa?', 'source': 'llm'},
                {'text': 'omset shift siang hr ini brp', 'source': 'llm'},
                {'text': 'Payuan shift siang dinten ieu kenging sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet shift malam kemarin',
            'items': [
                {'text': 'Berapa omzet kasir shift malam kemarin?', 'source': 'llm'},
                {'text': 'Total penjualan shift malam jam 5 sampai tutup berapa?', 'source': 'llm'},
                {'text': 'omset shift malem kmrn brp', 'source': 'llm'},
                {'text': 'Payuan shift wengi kamari sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet closing toko hari ini',
            'items': [
                {'text': 'Berapa total closing omzet kasir hari ini?', 'source': 'llm'},
                {'text': 'Hasil akhir closing kasir malam ini tembus berapa?', 'source': 'llm'},
                {'text': 'closing omset hr ini dpt brp', 'source': 'llm'},
                {'text': 'Closing kasir dinten ieu kenging sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet rata-rata harian',
            'items': [
                {'text': 'Berapa rata-rata omzet harian toko saat ini?', 'source': 'llm'},
                {'text': 'Omzet harian rata-rata minggu ini berapa?', 'source': 'llm'},
                {'text': 'rata2 omset harian brp', 'source': 'llm'},
                {'text': 'Rata-rata payuan saban dinten sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'target omzet hari ini',
            'items': [
                {'text': 'Apakah target omzet penjualan hari ini sudah tercapai?', 'source': 'llm'},
                {'text': 'Berapa kekurangan dari target omzet hari ini?', 'source': 'llm'},
                {'text': 'omset hr ini udh capai target blm', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet perkedel hari ini',
            'items': [
                {'text': 'Berapa omzet dari penjualan perkedel hari ini?', 'source': 'llm'},
                {'text': 'Penjualan perkedel hari ini dapat berapa rupiah?', 'source': 'llm'},
                {'text': 'omset perkedel hr ini brp', 'source': 'llm'},
                {'text': 'Payuan perkedel dinten ieu sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet paket hemat hari ini',
            'items': [
                {'text': 'Berapa omzet penjualan Paket Hemat hari ini?', 'source': 'llm'},
                {'text': 'Paket Hemat hari ini menyumbang omzet berapa banyak?', 'source': 'llm'},
                {'text': 'omset paket hemat hr ini brp', 'source': 'llm'},
                {'text': 'Paket Hemat dinten ieu payu sabaraha rupiah?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet paket sayap kemarin',
            'items': [
                {'text': 'Berapa omzet dari Paket Sayap kemarin?', 'source': 'llm'},
                {'text': 'Penjualan Paket Sayap kemarin mencapai berapa?', 'source': 'llm'},
                {'text': 'omset paket sayap kmrn brp', 'source': 'llm'},
                {'text': 'Payuan Paket Sayap kamari sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet shopeefood kemarin',
            'items': [
                {'text': 'Berapa omzet penjualan ShopeeFood kemarin?', 'source': 'llm'},
                {'text': 'Hasil transaksi ShopeeFood kemarin berapa rupiah?', 'source': 'llm'},
                {'text': 'omset shopeefood kmrn dpt brp', 'source': 'llm'},
                {'text': 'Payuan ti ShopeeFood kamari sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet grabfood hari ini',
            'items': [
                {'text': 'Berapa total omzet GrabFood hari ini?', 'source': 'llm'},
                {'text': 'Pesanan GrabFood hari ini menghasilkan omzet berapa?', 'source': 'llm'},
                {'text': 'omset grabfood hr ini brp', 'source': 'llm'},
                {'text': 'Payuan Grab dinten ieu kenging sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet gofood hari ini',
            'items': [
                {'text': 'Berapa omzet GoFood yang masuk hari ini?', 'source': 'llm'},
                {'text': 'Penjualan lewat GoFood hari ini tercatat berapa?', 'source': 'llm'},
                {'text': 'omset gofood hr ini dpt brp', 'source': 'llm'},
                {'text': 'Pemasukan GoFood dinten ieu sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 3 november',
            'items': [
                {'text': 'Berapa omzet tanggal 3 November kemarin?', 'source': 'llm'},
                {'text': 'Cek hasil penjualan tanggal 3 November 2026', 'source': 'llm'},
                {'text': 'omset tgl 3 nov brp', 'source': 'llm'},
                {'text': 'Kaping tilu Nopember kenging omzet sabaraha?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'omzet tanggal 7 november',
            'items': [
                {'text': 'Berapa pendapatan toko tanggal 7 November?', 'source': 'llm'},
                {'text': 'Penjualan tanggal 7 November mencapai berapa?', 'source': 'llm'},
                {'text': 'omset 7 nov brp', 'source': 'llm'},
                {'text': 'Tanggal tujuh Nopember olih pira?', 'source': 'llm'},
            ]
        },
    ],

    'tanya_sop': [
        # --- SKENARIO UJI PRD (Masuk ke Test Set) ---
        {
            'topic': 'skenario uji PRD prosedur pencatatan transaksi',
            'items': [
                {'text': 'Bagaimana prosedur mencatat transaksi penjualan di toko?', 'source': 'manual'},
                {'text': 'bagaimana prosedur mencatat transaksi penjualan di toko', 'source': 'manual'},
                {'text': 'gimana prosedur mencatat transaksi penjualan di toko', 'source': 'manual'},
                {'text': 'kumaha prosedur nyatet transaksi penjualan di toko', 'source': 'manual'},
            ]
        },
        # --- BUKA DAN TUTUP TOKO ---
        {
            'topic': 'sop buka toko',
            'items': [
                {'text': 'Apa langkah-langkah membuka toko?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur buka toko di pagi hari?', 'source': 'manual'},
                {'text': 'langkah buka toko gmn', 'source': 'manual'},
                {'text': 'Kumaha tata cara muka toko dina enjing-enjing?', 'source': 'manual'},
                {'text': 'Priben carane mbukak toko esuk-esuk?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop tutup toko',
            'items': [
                {'text': 'Apa saja langkah dalam proses tutup toko?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur operasional saat tutup toko malam hari?', 'source': 'manual'},
                {'text': 'sop tutup toko gmn ya', 'source': 'manual'},
                {'text': 'Kumaha prosedur nutup toko dina wengi?', 'source': 'manual'},
                {'text': 'Priben tata carane nutup toko bengi?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop tutup kasir',
            'items': [
                {'text': 'Bagaimana cara melakukan penutupan kasir?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur tutup kasir yang benar?', 'source': 'manual'},
                {'text': 'tata cara tutup kasir gmn', 'source': 'manual'},
                {'text': 'Kumaha carana nutup kasir anu leres?', 'source': 'manual'},
                {'text': 'Priben carane nutup kasir sing bener?', 'source': 'manual'},
            ]
        },
        # --- PENERIMAAN BARANG & STOK MASUK ---
        {
            'topic': 'sop penerimaan barang supplier',
            'items': [
                {'text': 'Gimana prosedur penerimaan barang?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur menerima barang dari supplier?', 'source': 'manual'},
                {'text': 'sop terima barang supplier gmn', 'source': 'manual'},
                {'text': 'Kumaha prosedur nampi barang ti supplier?', 'source': 'manual'},
                {'text': 'Priben carane nampa barang sing supplier?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop pencatatan stok masuk',
            'items': [
                {'text': 'Bagaimana cara mencatat stok masuk?', 'source': 'manual'},
                {'text': 'Apa langkah mencatat barang masuk ke sistem?', 'source': 'manual'},
                {'text': 'cara catat stok masuk gmn', 'source': 'manual'},
                {'text': 'Kumaha carana nyatet barang lebet kana sistem?', 'source': 'manual'},
                {'text': 'Priben carane nyatet stok mlebu ning sistem?', 'source': 'manual'},
            ]
        },
        # --- PENYIMPANAN DI FREEZER & GUDANG ---
        {
            'topic': 'sop penyimpanan ayam di freezer',
            'items': [
                {'text': 'Apa prosedur penyimpanan ayam di freezer?', 'source': 'manual'},
                {'text': 'Bagaimana tata cara menyimpan ayam mentah di dalam freezer?', 'source': 'manual'},
                {'text': 'sop simpan ayam d frezer gmn', 'source': 'manual'},
                {'text': 'Kumaha aturan nyimpen hayam atah dina freezer?', 'source': 'manual'},
                {'text': 'Priben carane nyimpen ayam mentah nang freezer?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop suhu freezer',
            'items': [
                {'text': 'Berapa standar suhu freezer untuk penyimpanan ayam?', 'source': 'manual'},
                {'text': 'Bagaimana ketentuan suhu freezer ayam beku?', 'source': 'manual'},
                {'text': 'standar suhu frezer brp derajat', 'source': 'manual'},
                {'text': 'Sabaraha standar suhu freezer kanggo hayam?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop penyimpanan barang gudang',
            'items': [
                {'text': 'Bagaimana prosedur penyimpanan barang di gudang?', 'source': 'manual'},
                {'text': 'Apa aturan menyusun stok kemasan dan bahan di gudang?', 'source': 'manual'},
                {'text': 'sop simpan barang gudang gmn', 'source': 'manual'},
                {'text': 'Kumaha aturan nyimpen barang dina gudang?', 'source': 'manual'},
            ]
        },
        # --- PENGGORENGAN AYAM & KLOTER GORENG ---
        {
            'topic': 'sop penggorengan ayam kloter 1',
            'items': [
                {'text': 'Jam berapa kloter pertama penggorengan ayam dimulai?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur kloter goreng pertama di pagi hari?', 'source': 'manual'},
                {'text': 'sop goreng kloter 1 jam brp', 'source': 'manual'},
                {'text': 'Tabuh sabaraha ngagoreng hayam kloter kahiji?', 'source': 'manual'},
                {'text': 'Jam pira mulai nggoreng ayam kloter siji?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop teknik marinasi dan penggorengan',
            'items': [
                {'text': 'Bagaimana SOP penepungan dan penggorengan ayam crispy?', 'source': 'manual'},
                {'text': 'Berapa suhu minyak dan durasi waktu menggoreng ayam?', 'source': 'manual'},
                {'text': 'sop goreng ayam suhu dan waktu brp', 'source': 'manual'},
                {'text': 'Kumaha aturan suhu sareng waktos ngagoreng hayam?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop pemindahan freezer ke etalase',
            'items': [
                {'text': 'Bagaimana cara mencatat mutasi ayam dari freezer ke etalase?', 'source': 'manual'},
                {'text': 'Apa prosedur pemindahan ayam goreng ke etalase display?', 'source': 'manual'},
                {'text': 'sop mutasi goreng freezer ke etalase gmn', 'source': 'manual'},
                {'text': 'Kumaha nyatet mutasi goreng ti freezer ka etalase?', 'source': 'manual'},
            ]
        },
        # --- PERKEDEL & SISA AYAM ETALASE ---
        {
            'topic': 'sop pengalihan sisa etalase ke perkedel',
            'items': [
                {'text': 'Bagaimana prosedur pengalihan sisa ayam etalase ke perkedel saat tutup?', 'source': 'manual'},
                {'text': 'Apa aturan mencatat sisa etalase ke perkedel di akhir hari?', 'source': 'manual'},
                {'text': 'sop sisa ayam etalase ke perkedel gmn', 'source': 'manual'},
                {'text': 'Kumaha aturan mindahkeun sesa hayam ka perkedel?', 'source': 'manual'},
                {'text': 'Priben carane mindahaken sisa ayam ning perkedel?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop produksi perkedel pagi dan malam',
            'items': [
                {'text': 'Bagaimana tata cara produksi perkedel di pagi hari?', 'source': 'manual'},
                {'text': 'Apa langkah membuat perkedel dari alokasi daging potongan kecil?', 'source': 'manual'},
                {'text': 'sop buat perkedel pagi gmn', 'source': 'manual'},
                {'text': 'Kumaha tata cara ngadamel perkedel dina enjing?', 'source': 'manual'},
            ]
        },
        # --- KEBERSIHAN & DISPLAY ETALASE ---
        {
            'topic': 'sop membersihkan etalase',
            'items': [
                {'text': 'Bagaimana prosedur membersihkan etalase?', 'source': 'manual'},
                {'text': 'Apa langkah sanitasi dan pembersihan etalase kaca display?', 'source': 'manual'},
                {'text': 'cara bersihin etalase display gmn', 'source': 'manual'},
                {'text': 'Kumaha carana meresihan etalase display?', 'source': 'manual'},
                {'text': 'Priben carane ngresiki etalase ayam?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop tata letak ayam di etalase',
            'items': [
                {'text': 'Bagaimana aturan penataan potongan ayam di rak etalase?', 'source': 'manual'},
                {'text': 'Apa SOP penyusunan ayam matang agar rapi di etalase?', 'source': 'manual'},
                {'text': 'sop susun ayam di etalase display', 'source': 'manual'},
                {'text': 'Kumaha aturan nyusun hayam dina rak etalase?', 'source': 'manual'},
            ]
        },
        # --- STOCK OPNAME & REKONSILIASI FISIK ---
        {
            'topic': 'sop pelaksanaan stock opname',
            'items': [
                {'text': 'Tolong jelaskan tata cara pengecekan stok atau stock opname.', 'source': 'manual'},
                {'text': 'Bagaimana prosedur stock opname fisik di akhir shift?', 'source': 'manual'},
                {'text': 'sop stock opname fisik gmn', 'source': 'manual'},
                {'text': 'Kumaha tata cara mariksa stok fisik opname?', 'source': 'manual'},
                {'text': 'Priben carane nindakaken stock opname?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop penanganan selisih opname',
            'items': [
                {'text': 'Bagaimana prosedur mencatat selisih fisik saat opname?', 'source': 'manual'},
                {'text': 'Apa langkah yang harus diambil jika ada perbedaan stok fisik?', 'source': 'manual'},
                {'text': 'sop selisih opname gmn', 'source': 'manual'},
                {'text': 'Kumaha upami aya selisih stok waktos opname?', 'source': 'manual'},
            ]
        },
        # --- PELAYANAN & TRANSAKSI KASIR ---
        {
            'topic': 'sop melayani pesanan pelanggan',
            'items': [
                {'text': 'Bagaimana standar pelayanan kasir kepada pembeli?', 'source': 'manual'},
                {'text': 'Apa prosedur greeting dan penyajian pesanan pelanggan?', 'source': 'manual'},
                {'text': 'sop layani pelanggan kasir', 'source': 'manual'},
                {'text': 'Kumaha SOP ngalayanan palanggan di kasir?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop transaksi qris',
            'items': [
                {'text': 'Bagaimana tata cara memproses pembayaran lewat QRIS?', 'source': 'manual'},
                {'text': 'Apa prosedur verifikasi pembayaran QRIS berhasil di kasir?', 'source': 'manual'},
                {'text': 'sop bayar qris di kasir gmn', 'source': 'manual'},
                {'text': 'Kumaha carana mastikeun pembayaran QR parantos lebet?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop pembatalan transaksi void',
            'items': [
                {'text': 'Bagaimana prosedur pembatalan atau void transaksi di sistem?', 'source': 'manual'},
                {'text': 'Apa langkah melakukan void nota penjualan yang salah ketik?', 'source': 'manual'},
                {'text': 'sop void nota kasir gmn', 'source': 'manual'},
                {'text': 'Kumaha prosedur ngabatalkeun transaksi di kasir?', 'source': 'manual'},
                {'text': 'Priben carane mbatalaken nota kasir sing salah?', 'source': 'manual'},
            ]
        },
        {
            'topic': 'sop pesanan ojek online',
            'items': [
                {'text': 'Bagaimana prosedur penerimaan dan pemrosesan pesanan ojol?', 'source': 'manual'},
                {'text': 'Apa langkah kasir saat driver ojek online datang mengambil pesanan?', 'source': 'manual'},
                {'text': 'sop handle order ojol gmn', 'source': 'manual'},
                {'text': 'Kumaha prosedur nampi pesenan ti ojek online?', 'source': 'manual'},
            ]
        },
        # --- TOPIK TAMBAHAN SOP OPERASIONAL ---
        {
            'topic': 'sop cuci tangan higienitas',
            'items': [
                {'text': 'Bagaimana standar sanitasi dan cuci tangan sebelum mengolah makanan?', 'source': 'llm'},
                {'text': 'Apa prosedur kebersihan tangan untuk staf dapur dan kasir?', 'source': 'llm'},
                {'text': 'sop cuci tangan dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngumbah panangan sateuacan masak?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pembuangan minyak bekas jelantah',
            'items': [
                {'text': 'Bagaimana prosedur penggantian dan pembuangan minyak goreng bekas?', 'source': 'llm'},
                {'text': 'Kapan minyak goreng harus diganti dan bagaimana prosedurnya?', 'source': 'llm'},
                {'text': 'sop ganti minyak jelantah gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan miceun minyak jelantah anu leres?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penerimaan kemasan baru',
            'items': [
                {'text': 'Bagaimana cara memeriksa kemasan kardus dan kantong plastik yang baru datang?', 'source': 'llm'},
                {'text': 'Apa SOP pengecekan kondisi kemasan dari supplier?', 'source': 'llm'},
                {'text': 'sop cek kemasan baru datang', 'source': 'llm'},
                {'text': 'Kumaha mariksa wadah bungkusan anu nembe sumping?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penyimpanan saus racikan',
            'items': [
                {'text': 'Bagaimana tata cara menyimpan saus Hot Lava dan Cheese setelah dibuka?', 'source': 'llm'},
                {'text': 'Apa SOP masa simpan saus racikan setelah kemasan dibuka?', 'source': 'llm'},
                {'text': 'sop simpan saus buka segel', 'source': 'llm'},
                {'text': 'Kumaha aturan nyimpen saus saatos dibuka bungkusna?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop memasak nasi pulen',
            'items': [
                {'text': 'Bagaimana takaran air dan beras untuk memasak nasi pulen di rice cooker?', 'source': 'llm'},
                {'text': 'Apa SOP memasak nasi putih toko agar tahan dan tidak cepat basi?', 'source': 'llm'},
                {'text': 'sop masak nasi toko takaran air gmn', 'source': 'llm'},
                {'text': 'Kumaha takaran cai kanggo ngaliwet sangu dina magic com?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop menyalakan lampu etalase warmer',
            'items': [
                {'text': 'Bagaimana cara menyalakan pemanas warmer etalase di pagi hari?', 'source': 'llm'},
                {'text': 'Apa prosedur pengaturan suhu lampu penghangat ayam di etalase?', 'source': 'llm'},
                {'text': 'sop nyalain lampu warmer etalase gmn', 'source': 'llm'},
                {'text': 'Kumaha carana ngahurungkeun lampu warmer etalase?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop sanitasi lantai dan meja dapur',
            'items': [
                {'text': 'Bagaimana prosedur mengepel lantai dapur dengan disinfektan?', 'source': 'llm'},
                {'text': 'Apa aturan pembersihan meja stainless setelah shift dapur selesai?', 'source': 'llm'},
                {'text': 'sop pel lantai dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha carana ngepel ubin dapur supados henteu leueur?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop handling keluhan pelanggan di tempat',
            'items': [
                {'text': 'Bagaimana prosedur kasir menanggapi komplain pembeli secara langsung?', 'source': 'llm'},
                {'text': 'Apa langkah SOP penggantian makanan jika pembeli mengeluhkan ayam dingin?', 'source': 'llm'},
                {'text': 'sop respon komplain pembeli di toko gmn', 'source': 'llm'},
                {'text': 'Kumaha tata cara mayunan keluhan palanggan di kasir?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pencatatan kas kecil operasional',
            'items': [
                {'text': 'Bagaimana cara mencatat pengeluaran kas kecil operasional toko?', 'source': 'llm'},
                {'text': 'Apa prosedur meminta reimbursement petty cash pembelian es batu?', 'source': 'llm'},
                {'text': 'sop catat kas kecil toko gmn', 'source': 'llm'},
                {'text': 'Kumaha carana nyatet pengeluaran artos leutik di kasir?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop perawatan mesin kasir pos',
            'items': [
                {'text': 'Bagaimana prosedur mematikan dan merawat tablet POS kasir?', 'source': 'llm'},
                {'text': 'Apa langkah restart aplikasi kasir saat terjadi gangguan jaringan?', 'source': 'llm'},
                {'text': 'sop restart app pos kasir gmn', 'source': 'llm'},
                {'text': 'Kumaha carana mareuman tablet kasir sacara leres?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penanganan barang expired',
            'items': [
                {'text': 'Bagaimana prosedur penanganan dan pencatatan bahan yang kedaluwarsa?', 'source': 'llm'},
                {'text': 'Apa langkah pemusnahan barang expired di gudang?', 'source': 'llm'},
                {'text': 'sop buang barang expired gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan miceun barang anu parantos kadaluwarsa?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pergantian shift kerja staf',
            'items': [
                {'text': 'Bagaimana prosedur serah terima tugas saat pergantian shift kasir?', 'source': 'llm'},
                {'text': 'Apa saja checklist serah terima operasional antar shift?', 'source': 'llm'},
                {'text': 'sop serah terima shift kasir gmn', 'source': 'llm'},
                {'text': 'Kumaha prosedur gantos shift karyawan di toko?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pemanasan minyak fryer',
            'items': [
                {'text': 'Bagaimana cara pemanasan minyak di deep fryer sebelum goreng ayam?', 'source': 'llm'},
                {'text': 'Berapa menit waktu preheating minyak fryer sebelum kloter pertama?', 'source': 'llm'},
                {'text': 'sop panasin minyak fryer gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan manaskeun minyak dina deep fryer?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penyaringan minyak jelantah',
            'items': [
                {'text': 'Bagaimana prosedur penyaringan remah tepung dari minyak goreng?', 'source': 'llm'},
                {'text': 'Kapan minyak goreng harus disaring dari endapan kotoran?', 'source': 'llm'},
                {'text': 'sop saring minyak goreng gmn', 'source': 'llm'},
                {'text': 'Kumaha carana nyaring kokotor dina minyak goreng?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pencairan ayam beku thawing',
            'items': [
                {'text': 'Bagaimana prosedur thawing atau pencairan ayam beku dari freezer?', 'source': 'llm'},
                {'text': 'Berapa jam ayam beku harus di-thaw sebelum dimarinasi?', 'source': 'llm'},
                {'text': 'sop thawing ayam beku gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngalemburkeun hayam beku ti freezer?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop marinasi ayam bumbu basah',
            'items': [
                {'text': 'Bagaimana langkah-langkah marinasi ayam potong dengan bumbu basah?', 'source': 'llm'},
                {'text': 'Berapa lama ayam harus didiamkan saat proses marinasi?', 'source': 'llm'},
                {'text': 'sop marinasi ayam bumbu basah gmn', 'source': 'llm'},
                {'text': 'Kumaha tata cara ngabumbuan hayam supados nyerep?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penirisan ayam crispy',
            'items': [
                {'text': 'Bagaimana cara meniriskan ayam goreng crispy agar tidak berminyak?', 'source': 'llm'},
                {'text': 'Berapa menit ayam harus ditiriskan di rak sebelum masuk etalase?', 'source': 'llm'},
                {'text': 'sop tiriskan ayam goreng gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan nantiskeun hayam saatos digoreng?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pengemasan takeaway',
            'items': [
                {'text': 'Bagaimana standar pengemasan pesanan take away di kardus boks?', 'source': 'llm'},
                {'text': 'Apa SOP membungkus ayam dan nasi agar tidak tumpah di perjalanan?', 'source': 'llm'},
                {'text': 'sop bungkus pesanan takeaway gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngabungkus pesenan kanggo dibantun uih?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pengecekan uang palsu kasir',
            'items': [
                {'text': 'Bagaimana cara kasir memeriksa keaslian uang kertas tunai?', 'source': 'llm'},
                {'text': 'Apa SOP penanganan saat pembeli memberikan uang palsu di kasir?', 'source': 'llm'},
                {'text': 'sop cek uang palsu kasir gmn', 'source': 'llm'},
                {'text': 'Kumaha carana mariksa artos palsu di kasir?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pemberian struk belanja kasir',
            'items': [
                {'text': 'Apakah kasir wajib memberikan nota struk belanja kepada setiap pembeli?', 'source': 'llm'},
                {'text': 'Bagaimana SOP penyerahan struk bukti pembayaran di kasir?', 'source': 'llm'},
                {'text': 'sop kasih struk belanja kasir gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan masihkeun struk balanja ka palanggan?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pembuangan sampah dapur',
            'items': [
                {'text': 'Bagaimana prosedur pembuangan sampah basah dan sisa makanan dapur?', 'source': 'llm'},
                {'text': 'Kapan tempat sampah dapur harus dikosongkan dan dibersihkan?', 'source': 'llm'},
                {'text': 'sop buang sampah dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan miceun runtah dapur supados henteu bau?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penutupan gerbang folding gate',
            'items': [
                {'text': 'Bagaimana prosedur penguncian pintu dan folding gate saat tutup toko?', 'source': 'llm'},
                {'text': 'Apa checklist keamanan toko sebelum staf pulang malam?', 'source': 'llm'},
                {'text': 'sop kunci pintu toko malam gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngonci panto toko dina wengi?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop adonan tepung crispy',
            'items': [
                {'text': 'Bagaimana takaran adonan tepung basah dan tepung kering?', 'source': 'llm'},
                {'text': 'Apa teknik mengaduk ayam dalam tepung agar keriting sempurna?', 'source': 'llm'},
                {'text': 'sop tepung crispy keriting gmn', 'source': 'llm'},
                {'text': 'Kumaha carana ngadamel tipung hayam supados kriting?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop penggunaan apar darurat',
            'items': [
                {'text': 'Bagaimana prosedur penggunaan alat pemadam api ringan APAR saat kebakaran?', 'source': 'llm'},
                {'text': 'Apa langkah tanggap darurat jika minyak di fryer terbakar api?', 'source': 'llm'},
                {'text': 'sop pake apar pas kebakaran dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha cara ngagunakeun APAR upami aya seuneu di dapur?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop pembuatan es teh manis',
            'items': [
                {'text': 'Bagaimana resep dan standar takaran seduhan teh manis di dispenser?', 'source': 'llm'},
                {'text': 'Berapa takaran gula pasir per liter air teh untuk es teh manis?', 'source': 'llm'},
                {'text': 'sop takaran gula es teh gmn', 'source': 'llm'},
                {'text': 'Kumaha takaran gula kanggo ngadamel es teh amis?', 'source': 'llm'},
            ]
        },
        {
            'topic': 'sop stok minimum peringatan restock',
            'items': [
                {'text': 'Kapan staf dapur harus melapor ke owner untuk restock ayam?', 'source': 'llm'},
                {'text': 'Apa ambang batas minimum stok freezer sebelum order supplier?', 'source': 'llm'},
                {'text': 'sop lapor stok menipis gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngawartosan pami stok parantos ipis?', 'source': 'llm'},
            ]
        },
    ],

    'keluhan': [
        # --- LAPORAN STOK AYAM & ETALASE BERMASALAH ---
        {
            'topic': 'keluhan stok ayam etalase beda catatan',
            'items': [
                {'text': 'Stok ayam di etalase tidak sesuai dengan catatan.', 'source': 'manual'},
                {'text': 'Stok etalase beda sama catatan di aplikasi.', 'source': 'manual'},
                {'text': 'stok ayam etalase ga cocok sama sistem', 'source': 'manual'},
                {'text': 'Stok hayam dina etalase henteu sami sareng catetan sistem.', 'source': 'manual'},
                {'text': 'Stok ayam ning etalase ora pas karo catetan.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan paha atas habis terus tidak ada restock',
            'items': [
                {'text': 'Stok paha atas habis, tetapi belum ada restock.', 'source': 'manual'},
                {'text': 'Paha atas habis terus, nggak ada restock sama sekali.', 'source': 'manual'},
                {'text': 'paha atas hbs trs ga d restok sm dapur', 'source': 'manual'},
                {'text': 'Paha atas seep wae, henteu aya restock ti dapur.', 'source': 'manual'},
                {'text': 'Paha atas entok bae, ora ana restock babar blas.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan selisih stok fisik dan sistem',
            'items': [
                {'text': 'Ada selisih antara jumlah stok fisik dan sistem.', 'source': 'manual'},
                {'text': 'Stok fisik ayam jauh lebih sedikit dari yang tercatat di sistem.', 'source': 'manual'},
                {'text': 'ada selisih banyak stok fisik sm sistem', 'source': 'manual'},
                {'text': 'Aya selisih seueur antawis stok fisik sareng sistem.', 'source': 'manual'},
                {'text': 'Ana selisih akeh stok fisik karo ning sistem kien.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan sayap gosong atau kurang matang',
            'items': [
                {'text': 'Sayap ayam di etalase banyak yang gosong dan tidak layak jual.', 'source': 'manual'},
                {'text': 'Ayam goreng kloter siang bagian dalamnya masih ada darah kurang matang.', 'source': 'manual'},
                {'text': 'ayam gorengnya gosong bnyk yg komplen', 'source': 'manual'},
                {'text': 'Hayam goreng dina etalase seueur anu tutung teuing.', 'source': 'manual'},
                {'text': 'Ayam goreng ning etalase akeh sing gosong ora payu.', 'source': 'manual'},
            ]
        },
        # --- LAPORAN MINUMAN & GUDANG BERMASALAH ---
        {
            'topic': 'keluhan stok minuman gudang beda data',
            'items': [
                {'text': 'Stok minuman di gudang berbeda dengan data sistem.', 'source': 'manual'},
                {'text': 'Stok minuman di gudang beda sama data sistem.', 'source': 'manual'},
                {'text': 'minuman d gudang ilang bbrp botol ga sesuai', 'source': 'manual'},
                {'text': 'Stok inuman di gudang benten pisan sareng data sistem.', 'source': 'manual'},
                {'text': 'Stok wedang ning gudang beda karo catetan sistem.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan nugget tidak sesuai data',
            'items': [
                {'text': 'Stok nugget tidak sesuai dengan data sistem.', 'source': 'manual'},
                {'text': 'Nugget di gudang kurang banyak dari yang ada di catatan.', 'source': 'manual'},
                {'text': 'nugget gdg minus bnyk ga cocok', 'source': 'manual'},
                {'text': 'Nugget di gudang kirang seueur teu cocog sareng data.', 'source': 'manual'},
                {'text': 'Nugget ning gudang kurang akeh ora cocok karo data.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan sosis rusak atau berjamur',
            'items': [
                {'text': 'Sosis di gudang ada yang rusak dan kemasannya bocor.', 'source': 'manual'},
                {'text': 'Kemasan french fries di gudang sobek semua kotor.', 'source': 'manual'},
                {'text': 'sosis rusak d gudang bau ga layak', 'source': 'manual'},
                {'text': 'Sosis di gudang ruksak bungkusna bocor.', 'source': 'manual'},
                {'text': 'Sosis ning gudang mambune ora enak kemasan bedah.', 'source': 'manual'},
            ]
        },
        # --- KELUHAN FREEZER & PERALATAN ---
        {
            'topic': 'keluhan freezer tidak berfungsi baik',
            'items': [
                {'text': 'Freezer tidak berfungsi dengan baik sehingga penyimpanan ayam terganggu.', 'source': 'manual'},
                {'text': 'Freezer utama suhunya naik, ayam mentah mulai mencair.', 'source': 'manual'},
                {'text': 'frezer rusak ga dingin ayam bs busuk', 'source': 'manual'},
                {'text': 'Freezer ruksak henteu tiris, hayam tiasa buruk.', 'source': 'manual'},
                {'text': 'Freezere rusak banyu netes bae ora adem.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan kompor penggorengan mati kendala teknis',
            'items': [
                {'text': 'Kompor penggorengan mati mendadak, minyak tidak panas.', 'source': 'manual'},
                {'text': 'Deep fryer dapur mengalami kebocoran gas berbahaya.', 'source': 'manual'},
                {'text': 'kompor dapur rusak ga bs goreng ayam', 'source': 'manual'},
                {'text': 'Kompor ngagoreng pareum ujug-ujug teu tiasa masak.', 'source': 'manual'},
                {'text': 'Kompor gas dapur mati ora kena dienggo nggoreng.', 'source': 'manual'},
            ]
        },
        # --- KELUHAN OPERASIONAL PENJUALAN & KASIR ---
        {
            'topic': 'keluhan omzet turun dugaan salah input',
            'items': [
                {'text': 'Omzet turun terus, kayaknya ada yang salah input.', 'source': 'manual'},
                {'text': 'Penjualan hari ini sepertinya salah tercatat di kasir.', 'source': 'manual'},
                {'text': 'omset anjlok bgt kyknya kasir salah input nota', 'source': 'manual'},
                {'text': 'Omzet ngirangan teras, sigana aya lepat lebetkeun data.', 'source': 'manual'},
                {'text': 'Omzete mudun terus, kayane kasire salah nglebokaken nota.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan tutup kasir sering selisih',
            'items': [
                {'text': 'Proses tutup kasir sering mengalami selisih.', 'source': 'manual'},
                {'text': 'Prosedur tutup kasir ribet, sering selisih uang fisik dan sistem.', 'source': 'manual'},
                {'text': 'tutup kasir selisih mulu duit fisik kurang', 'source': 'manual'},
                {'text': 'Tutup kasir sering aya selisih artos fisik sareng laporan.', 'source': 'manual'},
                {'text': 'Nutup kasir sering tekor duit fisik karo laporane.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan kendala pencatatan transaksi kasir',
            'items': [
                {'text': 'Ada kendala saat melakukan pencatatan transaksi.', 'source': 'manual'},
                {'text': 'Aplikasi POS sering lag dan transaksi tidak tersimpan.', 'source': 'manual'},
                {'text': 'aplikasi kasir error gabisa catat transaksi', 'source': 'manual'},
                {'text': 'Aplikasi kasir error teu tiasa nyimpen transaksi dinten ieu.', 'source': 'manual'},
                {'text': 'Aplikasi kasir macet ora kena nyatet transaksi pelanggan.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan qris pending atau uang tidak masuk',
            'items': [
                {'text': 'Pembayaran QRIS pelanggan sukses tapi tidak masuk ke mutasi kasir.', 'source': 'manual'},
                {'text': 'Banyak pelanggan komplain saldo QRIS terpotong tapi nota gagal.', 'source': 'manual'},
                {'text': 'qris bermasalah mulu duitnya ga masuk', 'source': 'manual'},
                {'text': 'Pembayaran QR aya masalah artos henteu lebet kana rekening.', 'source': 'manual'},
                {'text': 'QRIS error saldo pembeli wis kepotong tapi nota ora metu.', 'source': 'manual'},
            ]
        },
        # --- KELUHAN PENERIMAAN BARANG SUPPLIER ---
        {
            'topic': 'keluhan stok masuk tidak sesuai kiriman',
            'items': [
                {'text': 'Stok masuk sudah dicatat, tetapi jumlahnya tidak sesuai.', 'source': 'manual'},
                {'text': 'Ada produk yang belum tercatat setelah penerimaan barang supplier.', 'source': 'manual'},
                {'text': 'kiriman supplier kurang 20 potong ayam dari faktur', 'source': 'manual'},
                {'text': 'Kiriman ti supplier kirang seueur teu cocog sareng surat jalan.', 'source': 'manual'},
                {'text': 'Barang sing supplier kurang akeh ora pas karo notane.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan ayam supplier bau dan tidak segar',
            'items': [
                {'text': 'Ayam mentah dari supplier hari ini bau dan kualitasnya buruk.', 'source': 'manual'},
                {'text': 'Daging ayam yang dikirim supplier warnanya membiru tidak segar.', 'source': 'manual'},
                {'text': 'ayam supplier bau amis bgt jelek kualitasnya', 'source': 'manual'},
                {'text': 'Hayam ti supplier bauna hanyir teu seger pisan.', 'source': 'manual'},
                {'text': 'Ayam sing supplier mambune bacin ora seger babar blas.', 'source': 'manual'},
            ]
        },
        # --- KELUHAN UMUM OPERASIONAL ---
        {
            'topic': 'keluhan proses operasional terganggu',
            'items': [
                {'text': 'Proses operasional hari ini mengalami kendala.', 'source': 'manual'},
                {'text': 'Operasional toko sangat kacau hari ini karena mati lampu.', 'source': 'manual'},
                {'text': 'toko kacau bgt hari ini kendala bertubi2', 'source': 'manual'},
                {'text': 'Operasional toko dinten ieu seueur pisan kendalana.', 'source': 'manual'},
                {'text': 'Operasional dina kien ribet nemen akeh masalahe.', 'source': 'manual'},
            ]
        },
        {
            'topic': 'keluhan antrean kasir terlalu panjang komplain pelanggan',
            'items': [
                {'text': 'Pelanggan banyak yang komplain karena antrean kasir terlalu lama.', 'source': 'manual'},
                {'text': 'Pelayanan kasir sangat lambat hingga pembeli batal beli.', 'source': 'manual'},
                {'text': 'antrean kasir panjang bgt pelanggan pd ngedumel', 'source': 'manual'},
                {'text': 'Palanggan protés kumargi ngantri kasir lami pisan.', 'source': 'manual'},
                {'text': 'Pelanggan padha nesu antriane kasir suwe nemen.', 'source': 'manual'},
            ]
        },
        # --- KELUHAN KUALITAS MAKANAN & BAHAN ---
        {
            'topic': 'keluhan nasi lembek atau basi',
            'items': [
                {'text': 'Nasi di rice cooker terlalu lembek dan cepat bau basi.', 'source': 'llm'},
                {'text': 'Pelanggan komplain nasi putihnya berbau apek.', 'source': 'llm'},
                {'text': 'nasi basi lembek ga bs dijual', 'source': 'llm'},
                {'text': 'Sangu dina magic com kirang sae bau haseum.', 'source': 'llm'},
                {'text': 'Sega ning rice cooker mambune mambu ora kena didol.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan es teh tawar kurang manis',
            'items': [
                {'text': 'Es teh yang disajikan rasanya tawar banyak pembeli protes.', 'source': 'llm'},
                {'text': 'Racikan es teh manis hari ini kemanisan dan pekat sekali.', 'source': 'llm'},
                {'text': 'es teh tawar bgt pembeli pd komplen', 'source': 'llm'},
                {'text': 'Es teh dinten ieu anta pisan palanggan protes.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan perkedel hancur saat digoreng',
            'items': [
                {'text': 'Perkedel buatan staf dapur hancur semua saat digoreng.', 'source': 'llm'},
                {'text': 'Adonan perkedel terlalu lembek tidak bisa dibentuk hancur.', 'source': 'llm'},
                {'text': 'perkedel ancur pas digoreng buang2 minyak', 'source': 'llm'},
                {'text': 'Perkedel ancur sadayana waktos digoreng dina wajan.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan stok saus hot lava asam atau bocor',
            'items': [
                {'text': 'Saus Hot Lava botolan ada yang rasanya asam aneh rusak.', 'source': 'llm'},
                {'text': 'Saus cheese keju di etalase berjamur tidak layak saji.', 'source': 'llm'},
                {'text': 'saus hot lava rasanya aneh basi', 'source': 'llm'},
                {'text': 'Saus keju di etalase parantos bau teu tiasa disajikeun.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan koneksi printer struk kasir putus',
            'items': [
                {'text': 'Printer struk kasir mati total tidak bisa cetak nota.', 'source': 'llm'},
                {'text': 'Kertas printer kasir macet terus menghambat antrean.', 'source': 'llm'},
                {'text': 'printer struk kasir rusak gabisa ngeprint nota', 'source': 'llm'},
                {'text': 'Printer nota kasir pareum teu tiasa nyitak struk.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan driver ojol tidak datang pesanan dingin',
            'items': [
                {'text': 'Driver ojol lama sekali menjemput hingga makanan dingin.', 'source': 'llm'},
                {'text': 'Pesanan ojol dibatalkan sepihak setelah ayam dibungkus.', 'source': 'llm'},
                {'text': 'driver ojol ga dateng2 ayam keburu dingin', 'source': 'llm'},
                {'text': 'Driver ojek online lami pisan dongkapna kadaharan kaburu tiis.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan kardus kemasan takeaway habis',
            'items': [
                {'text': 'Kardus boks ayam untuk take away habis total tidak bisa bungkus.', 'source': 'llm'},
                {'text': 'Kantong plastik kresek habis kasir kebingungan melayani pembeli.', 'source': 'llm'},
                {'text': 'dus boks take away abis total gawat', 'source': 'llm'},
                {'text': 'Kardus bungkusan seep teu tiasa ngalayanan take away.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan lampu display warmer etalase mati',
            'items': [
                {'text': 'Lampu pemanas warmer di etalase mati ayam goreng jadi cepat dingin.', 'source': 'llm'},
                {'text': 'Etalase ayam gelap lampu putus pelanggan tidak bisa lihat ayam.', 'source': 'llm'},
                {'text': 'lampu warmer etalase mati ayam jd dingin', 'source': 'llm'},
                {'text': 'Lampu penghangat dina etalase pareum hayam janten tiis.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan ayam terlalu asin',
            'items': [
                {'text': 'Ayam goreng kloter pagi terlalu asin banyak pembeli yang komplain.', 'source': 'llm'},
                {'text': 'Bumbu marinasi ayam asin sekali sampai pelanggan protes.', 'source': 'llm'},
                {'text': 'ayam asin bgt pembeli pd komplen', 'source': 'llm'},
                {'text': 'Hayam goreng dinten ieu asin teuing seueur palanggan protés.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan potongan ayam paha bawah kecil',
            'items': [
                {'text': 'Potongan paha bawah dari supplier hari ini sangat kecil tidak layak.', 'source': 'llm'},
                {'text': 'Ayam paha bawah ukurannya kecil sekali pembeli merasa rugi.', 'source': 'llm'},
                {'text': 'paha bawah kecil bgt kayak ayam kampung', 'source': 'llm'},
                {'text': 'Potongan hayam paha handap alit pisan teu pantes didol.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan bumbu marinasi tidak meresap',
            'items': [
                {'text': 'Daging ayam bagian dalamnya hambar bumbu marinasi tidak meresap.', 'source': 'llm'},
                {'text': 'Bumbu marinasi cuma terasa di kulit, daging ayamnya tawar.', 'source': 'llm'},
                {'text': 'bumbu ayam ga meresap hambar bgt', 'source': 'llm'},
                {'text': 'Bumbu henteu nyerep kana daging hayamna tawar.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan kulit ayam tidak renyah lembek',
            'items': [
                {'text': 'Kulit ayam goreng tidak renyah dan cepat sekali lembek di etalase.', 'source': 'llm'},
                {'text': 'Ayam crispy baru digoreng setengah jam sudah alot tidak garing.', 'source': 'llm'},
                {'text': 'kulit ayam alot ga crispy pembeli kecewa', 'source': 'llm'},
                {'text': 'Kulit hayam henteu garing cepet leuleus dina etalase.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan minyak goreng berbusa asap hitam',
            'items': [
                {'text': 'Minyak di deep fryer cepat berbusa dan mengeluarkan asap hitam pekat.', 'source': 'llm'},
                {'text': 'Minyak goreng gosong dan berbau tengik merusak rasa ayam.', 'source': 'llm'},
                {'text': 'minyak fryer bau gosong asep ngebul bgt', 'source': 'llm'},
                {'text': 'Minyak ngagoreng bau hangit kedah digentos geura.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan nasi magic com gosong berkerak',
            'items': [
                {'text': 'Nasi di rice cooker gosong bagian dasarnya dan berkerak tebal.', 'source': 'llm'},
                {'text': 'Nasi putih bau hangus karena suhu penghangat terlalu panas.', 'source': 'llm'},
                {'text': 'nasi gosong bwhnya nempel keras bgt', 'source': 'llm'},
                {'text': 'Sangu dina magic com tutung handapna henteu tiasa disendok.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan saus cheese menggumpal',
            'items': [
                {'text': 'Saus cheese keju menggumpal dan mengental tidak bisa dituang.', 'source': 'llm'},
                {'text': 'Tekstur saus keju hari ini aneh menggumpal seperti basi.', 'source': 'llm'},
                {'text': 'saus cheese beku ngegumpal aneh', 'source': 'llm'},
                {'text': 'Saus keju ngabagel teuas henteu tiasa dicicikeun.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan es teh manis basi asam',
            'items': [
                {'text': 'Es teh manis di dispenser rasanya asam kecut basi.', 'source': 'llm'},
                {'text': 'Teh manis hari ini sudah berbusa dan berbau asam tidak segar.', 'source': 'llm'},
                {'text': 'es teh basi asem bgt jgn dijual', 'source': 'llm'},
                {'text': 'Es teh dina dispenser haseum parantos buruk.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan thai tea terlalu encer',
            'items': [
                {'text': 'Thai tea hari ini sangat encer dan tidak berasa susu.', 'source': 'llm'},
                {'text': 'Racikan Thai Tea hambar seperti kebanyakan air es mencair.', 'source': 'llm'},
                {'text': 'thai tea encer bgt ga berasa apa2', 'source': 'llm'},
                {'text': 'Thai Tea encer pisan henteu raos susuna.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan kardus takeaway mudah robek',
            'items': [
                {'text': 'Kardus take away basah terkena uap ayam dan mudah sobek.', 'source': 'llm'},
                {'text': 'Boks kemasan ayam penyok saat dimasukkan ke kantong plastik.', 'source': 'llm'},
                {'text': 'kardus takeaway gampang jebol tipis bgt', 'source': 'llm'},
                {'text': 'Wadah kardus bungkusan ipis teuing gampil soek.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan minyak menetes dari boks kemasan',
            'items': [
                {'text': 'Minyak ayam menetes keluar dari sela-sela kardus takeaway.', 'source': 'llm'},
                {'text': 'Pelanggan komplain celananya kena tetesan minyak dari boks ayam.', 'source': 'llm'},
                {'text': 'minyak netes bocor dr dus takeaway', 'source': 'llm'},
                {'text': 'Minyak hayam ngalir tina sela-sela bungkusan kardus.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan meja makan kotor banyak lalat',
            'items': [
                {'text': 'Meja makan pengunjung sangat kotor penuh tulang dan banyak lalat.', 'source': 'llm'},
                {'text': 'Area dine in berantakan staf tidak sempat membersihkan meja.', 'source': 'llm'},
                {'text': 'meja makan kotor bgt jorok ga d lap', 'source': 'llm'},
                {'text': 'Meja tuang kotor pisan seueur laleur teu acan dilap.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan lantai dapur licin tumpahan saus',
            'items': [
                {'text': 'Lantai dapur sangat licin staf hampir terpeleset bawa ayam goreng.', 'source': 'llm'},
                {'text': 'Tumpahan minyak di lantai dapur belum dipel berbahaya sekali.', 'source': 'llm'},
                {'text': 'lantai dapur licin bgt bahaya bwt staf', 'source': 'llm'},
                {'text': 'Ubin dapur leueur pisan aya tumpahan minyak bahaya.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan wastafel mampet air meluap',
            'items': [
                {'text': 'Wastafel cuci tangan mampet air kotor meluap ke lantai toko.', 'source': 'llm'},
                {'text': 'Saluran pembuangan tempat cuci piring tersumbat lemak membeku.', 'source': 'llm'},
                {'text': 'wastafel mampet air banjir kemana2', 'source': 'llm'},
                {'text': 'Tempat ngumbah panangan mampet caina mudal ka ubin.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan toilet toko kotor air mati',
            'items': [
                {'text': 'Kran air di toilet mati pelanggan tidak bisa membersihkan tangan.', 'source': 'llm'},
                {'text': 'Toilet toko berbau pesing dan tidak ada air mengalir.', 'source': 'llm'},
                {'text': 'toilet kotor air mati pembeli komplain', 'source': 'llm'},
                {'text': 'Cai di jamban pareum teu ngocor pisan bau.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan stop kontak kasir berasap',
            'items': [
                {'text': 'Stop kontak colokan dekat meja kasir berasap bau kabel gosong.', 'source': 'llm'},
                {'text': 'Kabel charger tablet kasir mengeluarkan percikan api berbahaya.', 'source': 'llm'},
                {'text': 'colokan kasir kebakar asep bau sangit', 'source': 'llm'},
                {'text': 'Colokan listrik kasir aya haseup bau kabel kabeuleum.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan wifi toko putus pos offline',
            'items': [
                {'text': 'Koneksi internet wifi toko terputus aplikasi POS tidak bisa sinkron.', 'source': 'llm'},
                {'text': 'Wifi mati total transaksi kasir harus dicatat manual di kertas.', 'source': 'llm'},
                {'text': 'wifi toko mati kasir offline gabisa qris', 'source': 'llm'},
                {'text': 'Jaringan internet pareum aplikasi kasir henteu jalan.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan salah beri potongan dada paha',
            'items': [
                {'text': 'Kasir salah memberikan potongan ayam, minta dada dikasih paha.', 'source': 'llm'},
                {'text': 'Pembeli marah-marah karena pesanannya tertukar dengan orang lain.', 'source': 'llm'},
                {'text': 'kasir salah kasih potongan ayam pembeli ngamuk', 'source': 'llm'},
                {'text': 'Kasir lepat masihkeun potongan hayam palanggan bendu.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan takeaway kurang nasi pembeli komplain balik',
            'items': [
                {'text': 'Pembeli kembali ke toko komplain pesanan takeaway nasi tidak ada.', 'source': 'llm'},
                {'text': 'Paket takeaway kurang satu cup minuman pembeli telepon minta ganti.', 'source': 'llm'},
                {'text': 'pesanan dibungkus kurang nasi pelanggan balik komplen', 'source': 'llm'},
                {'text': 'Pesenan bungkus kirang sangu palanggan dongkap deui protés.', 'source': 'llm'},
            ]
        },
        {
            'topic': 'keluhan tepung bumbu apek berbau tengik',
            'items': [
                {'text': 'Karung tepung bumbu yang baru dibuka berbau apek dan menggumpal.', 'source': 'llm'},
                {'text': 'Tepung crispy di gudang basah terkena tetesan bocor atap.', 'source': 'llm'},
                {'text': 'tepung bumbu apek basah ga layak pake', 'source': 'llm'},
                {'text': 'Tipung bumbu dina gudang bau apak henteu tiasa dianggo.', 'source': 'llm'},
            ]
        },
    ]
}

# ==============================================================================
# DATA BANK OUT-OF-SCOPE (OOS)
# ==============================================================================

RAW_OOS = {
    'val': [
        # 25 baris untuk oos_val.csv
        {'text': 'Siapa presiden pertama Amerika Serikat?', 'cat': 'pengetahuan_umum'},
        {'text': 'Berapa jarak dari Jakarta ke Surabaya?', 'cat': 'pengetahuan_umum'},
        {'text': 'Apa rumus kimia air?', 'cat': 'pengetahuan_umum'},
        {'text': 'Bagaimana cara membuat website dengan React?', 'cat': 'topik_umum'},
        {'text': 'Tolong buatkan puisi tentang bunga mawar.', 'cat': 'topik_umum'},
        {'text': 'Resep membuat soto ayam lamongan bagaimana?', 'cat': 'topik_umum'},
        {'text': 'Berapa gaji karyawan kasir bulan ini?', 'cat': 'info_pribadi'},
        {'text': 'Berapa penghasilan bersih owner per bulan?', 'cat': 'info_pribadi'},
        {'text': 'Halo, selamat pagi chatbot.', 'cat': 'sapaan'},
        {'text': 'Hai apa kabar?', 'cat': 'sapaan'},
        {'text': 'Test tes 123 apakah bot aktif?', 'cat': 'sapaan'},
        {'text': 'Berapa akurasi hasil stock opname terakhir?', 'cat': 'belum_didukung_opname'},
        {'text': 'Apakah akurasi opname bulan ini mencapai target 98%?', 'cat': 'belum_didukung_opname'},
        {'text': 'Berapa total kerugian dari transaksi void minggu ini?', 'cat': 'belum_didukung_void'},
        {'text': 'Siapa kasir yang paling banyak melakukan void nota?', 'cat': 'belum_didukung_void'},
        {'text': 'Berapa prediksi kebutuhan stok ayam untuk besok?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Berapa ramalan penjualan paha atas minggu depan?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Jam berapa toko paling ramai dikunjungi pelanggan?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Apakah toko sedang ramai saat ini?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Kapan waktu jam sibuk penggorengan ayam?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Ceritakan sejarah berdirinya kerajaan Majapahit.', 'cat': 'pengetahuan_umum'},
        {'text': 'Bagaimana tips cara merawat motor matic?', 'cat': 'topik_umum'},
        {'text': 'Selamat malam bot Madani.', 'cat': 'sapaan'},
        {'text': 'Berapa estimasi stok ayam potong lusa?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Berapa rupiah kerugian barang rusak bulan ini?', 'cat': 'belum_didukung_void'},
    ],
    'test': [
        # 35 baris untuk oos_test.csv (termasuk skenario uji PRD "Siapa presiden Indonesia saat ini?")
        {'text': 'Siapa presiden Indonesia saat ini?', 'cat': 'skenario_uji_prd'},
        {'text': 'Apa ibu kota negara Australia?', 'cat': 'pengetahuan_umum'},
        {'text': 'Siapakah penemu bola lampu listrik?', 'cat': 'pengetahuan_umum'},
        {'text': 'Berapa luas wilayah provinsi Banten?', 'cat': 'pengetahuan_umum'},
        {'text': 'Bagaimana cara memasak rendang daging sapi padang?', 'cat': 'topik_umum'},
        {'text': 'Tolong terjemahkan teks ini ke dalam bahasa Jepang.', 'cat': 'topik_umum'},
        {'text': 'Cara merawat kucing anggora yang benar gimana?', 'cat': 'topik_umum'},
        {'text': 'Bagaimana cara investasi saham untuk pemula?', 'cat': 'topik_umum'},
        {'text': 'Berapa nomor telepon pribadi owner Madani?', 'cat': 'info_pribadi'},
        {'text': 'Di mana alamat rumah tinggal owner?', 'cat': 'info_pribadi'},
        {'text': 'Berapa potongan pajak gaji staf dapur?', 'cat': 'info_pribadi'},
        {'text': 'Halo, assalamualaikum admin.', 'cat': 'sapaan'},
        {'text': 'Selamat siang apa bot sedang online?', 'cat': 'sapaan'},
        {'text': 'Permisi mau tanya kabar hari ini.', 'cat': 'sapaan'},
        {'text': 'Sampurasun kumaha damang bot?', 'cat': 'sapaan'},
        {'text': 'Pripun kabare bot?', 'cat': 'sapaan'},
        {'text': 'Berapa persentase akurasi pencatatan opname fisik toko?', 'cat': 'belum_didukung_opname'},
        {'text': 'Berapa nilai selisih opname yang sudah disetujui owner?', 'cat': 'belum_didukung_opname'},
        {'text': 'Berapa nilai rupiah kerugian akibat transaksi dibatalkan?', 'cat': 'belum_didukung_void'},
        {'text': 'Berapa total kerugian void kasir bulan November?', 'cat': 'belum_didukung_void'},
        {'text': 'Siapa penanggung kerugian atas nota yang dibatalkan?', 'cat': 'belum_didukung_void'},
        {'text': 'Berapa prediksi penjualan ayam goreng untuk hari Sabtu besok?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Berapa potong ayam yang harus saya siapkan untuk hari Senin?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Tolong ramalkan omzet toko untuk bulan depan.', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Prediksi cuaca besok di sekitar toko bagaimana?', 'cat': 'pengetahuan_umum'},
        {'text': 'Pukul berapa restoran mengalami antrean paling padat?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Kapan peak hour penjualan ayam terbesar hari ini?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Apakah sore ini pembeli sedang sepi?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Bagaimana cara mendaftar akun email baru?', 'cat': 'topik_umum'},
        {'text': 'Film apa yang sedang tayang di bioskop saat ini?', 'cat': 'topik_umum'},
        {'text': 'Berapa umur owner Madani Fried Chicken?', 'cat': 'info_pribadi'},
        {'text': 'Tolong beri tahu ramalan zodiak hari ini.', 'cat': 'topik_umum'},
        {'text': 'Berapa total kerugian sisa ayam terbuang bulan ini?', 'cat': 'belum_didukung_void'},
        {'text': 'Model AI apa yang dipakai untuk chatbot ini?', 'cat': 'topik_umum'},
        {'text': 'Kapan hari libur nasional berikutnya?', 'cat': 'pengetahuan_umum'},
    ]
}

FORBIDDEN_IN_TRAIN = [
    normalize_text("Paha atas di freezer sisa berapa?"),
    normalize_text("Bagaimana prosedur mencatat transaksi penjualan di toko?"),
    normalize_text("Siapa presiden Indonesia saat ini?")
]

def build_datasets():
    print("=== MEMBANGUN DATASET INTENT & OOS (DS-05) ===")
    
    # 1. Deduplikasi dan penyiapan data group intent
    seen_texts_global = set()
    intent_groups = {'cek_stok_potongan': [], 'cek_omzet': [], 'tanya_sop': [], 'keluhan': []}
    
    group_counter = 1
    for intent, groups in RAW_GROUPS.items():
        for g in groups:
            gid = f"GRP{group_counter:03d}"
            group_counter += 1
            
            clean_items = []
            for item in g['items']:
                norm = normalize_text(item['text'])
                if norm in seen_texts_global:
                    continue
                seen_texts_global.add(norm)
                clean_items.append({
                    'text': item['text'],
                    'intent': intent,
                    'source': item.get('source', 'manual'),
                    'group_id': gid
                })
            if clean_items:
                is_prd_test = any(normalize_text(it['text']) in FORBIDDEN_IN_TRAIN for it in clean_items)
                intent_groups[intent].append({
                    'group_id': gid,
                    'topic': g['topic'],
                    'items': clean_items,
                    'force_test': is_prd_test
                })

    # 2. Pembagian 70/15/15 per group_id
    train_data = []
    val_data = []
    test_data = []

    for intent, groups in intent_groups.items():
        forced_test = [g for g in groups if g['force_test']]
        normal_groups = [g for g in groups if not g['force_test']]
        
        total_items = sum(len(g['items']) for g in groups)
        target_train = int(total_items * 0.70)
        target_val = int(total_items * 0.15)
        
        cur_test_groups = list(forced_test)
        cur_test_count = sum(len(g['items']) for g in cur_test_groups)
        
        cur_train_groups = []
        cur_train_count = 0
        
        cur_val_groups = []
        cur_val_count = 0
        
        for g in normal_groups:
            c = len(g['items'])
            if cur_train_count + c <= target_train or (cur_train_count < 100):
                cur_train_groups.append(g)
                cur_train_count += c
            elif cur_val_count + c <= target_val or (cur_val_count < 30):
                cur_val_groups.append(g)
                cur_val_count += c
            else:
                cur_test_groups.append(g)
                cur_test_count += c
                
        # Balancing train/val/test jika diperlukan
        while cur_val_count < 30 and cur_train_groups and len(cur_train_groups) > 5:
            g = cur_train_groups.pop()
            cur_train_count -= len(g['items'])
            cur_val_groups.append(g)
            cur_val_count += len(g['items'])
            
        while cur_test_count < 30 and cur_train_groups and len(cur_train_groups) > 5:
            g = cur_train_groups.pop()
            cur_train_count -= len(g['items'])
            cur_test_groups.append(g)
            cur_test_count += len(g['items'])

        print(f"Intent [{intent:18s}]: Total={total_items:3d} | Train={cur_train_count:3d} ({len(cur_train_groups):2d} grp) | Val={cur_val_count:2d} ({len(cur_val_groups):2d} grp) | Test={cur_test_count:2d} ({len(cur_test_groups):2d} grp)")
        
        for g in cur_train_groups:
            train_data.extend(g['items'])
        for g in cur_val_groups:
            val_data.extend(g['items'])
        for g in cur_test_groups:
            test_data.extend(g['items'])

    # 3. Proses Dataset OOS
    oos_val_data = []
    oos_gid_val = "GRP_OOS_VAL"
    for it in RAW_OOS['val']:
        oos_val_data.append({
            'group_id': oos_gid_val,
            'text': it['text'],
            'intent': 'out_of_scope',
            'source': 'manual'
        })
        
    oos_test_data = []
    oos_gid_test = "GRP_OOS_TEST"
    for it in RAW_OOS['test']:
        oos_test_data.append({
            'group_id': oos_gid_test,
            'text': it['text'],
            'intent': 'out_of_scope',
            'source': 'manual'
        })

    # 4. Beri ID Unik
    def assign_ids(items, prefix):
        for idx, it in enumerate(items, 1):
            it['id'] = f"{prefix}{idx:04d}"

    assign_ids(train_data, "TRN")
    assign_ids(val_data, "VAL")
    assign_ids(test_data, "TST")
    assign_ids(oos_val_data, "OOS_V")
    assign_ids(oos_test_data, "OOS_T")

    # ==========================================================================
    # VALIDASI KETAT PERSYARATAN
    # ==========================================================================
    print("\n=== MEMVALIDASI INTEGRITAS DATASET ===")
    
    # A. Cek Larangan Skenario Uji PRD di Training
    train_norms = {normalize_text(x['text']) for x in train_data}
    for forb in FORBIDDEN_IN_TRAIN:
        if forb in train_norms:
            raise AssertionError(f"PELANGGARAN: Kalimat skenario PRD ditemukan di data TRAIN: {forb}")
    print("[PASS] Kalimat skenario uji PRD bebas dari data train.")

    # B. Cek Tidak Ada Kebocoran group_id
    train_groups = {x['group_id'] for x in train_data}
    val_groups = {x['group_id'] for x in val_data}
    test_groups = {x['group_id'] for x in test_data}
    
    leak_tv = train_groups.intersection(val_groups)
    leak_tt = train_groups.intersection(test_groups)
    leak_vt = val_groups.intersection(test_groups)
    if leak_tv or leak_tt or leak_vt:
        raise AssertionError(f"PELANGGARAN: group_id bocor lintas set! tv:{leak_tv}, tt:{leak_tt}, vt:{leak_vt}")
    print("[PASS] Tidak ada group_id yang bocor lintas train/val/test (0 leakage).")

    # C. Cek Tidak Ada Teks Duplikat Lintas File
    val_norms = {normalize_text(x['text']) for x in val_data}
    test_norms = {normalize_text(x['text']) for x in test_data}
    
    dup_tv = train_norms.intersection(val_norms)
    dup_tt = train_norms.intersection(test_norms)
    dup_vt = val_norms.intersection(test_norms)
    if dup_tv or dup_tt or dup_vt:
        raise AssertionError(f"PELANGGARAN: Teks duplikat lintas set! tv:{dup_tv}, tt:{dup_tt}, vt:{dup_vt}")
    print("[PASS] Tidak ada teks duplikat lintas train/val/test.")

    # D. Cek Rasio Kelas Terbesar / Terkecil <= 1.5x
    train_counts = Counter(x['intent'] for x in train_data)
    max_c = max(train_counts.values())
    min_c = min(train_counts.values())
    ratio = max_c / min_c
    print(f"[PASS] Distribusi train: {dict(train_counts)} | Rasio max/min: {ratio:.2f} <= 1.5x")
    if ratio > 1.5:
        raise AssertionError(f"PELANGGARAN: Rasio kelas training {ratio:.2f} melebihi 1.5x!")

    # E. Tulis ke 5 file CSV
    os.makedirs(DATASETS_DIR, exist_ok=True)
    fieldnames = ['id', 'group_id', 'text', 'intent', 'source']
    
    files_to_write = [
        ('intent_train.csv', train_data),
        ('intent_val.csv', val_data),
        ('intent_test.csv', test_data),
        ('oos_val.csv', oos_val_data),
        ('oos_test.csv', oos_test_data),
    ]
    
    for filename, rows in files_to_write:
        filepath = os.path.join(DATASETS_DIR, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        print(f"Berhasil menulis {len(rows)} baris ke {filename}")

    print("\nSemua 5 file dataset intent & OOS berhasil dibuat dan lolos uji validasi 100%!")

if __name__ == '__main__':
    build_datasets()
