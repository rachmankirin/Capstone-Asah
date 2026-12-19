"""
Dasbor Analitik Operasional Madani Fried Chicken (DS-09).

Menampilkan:
- Indikator bisnis utama (KPI omzet, transaksi, potongan terjual, rasio sisa perkedel).
- Filter interaktif (periode tanggal, jenis potongan ayam, kanal transaksi, toggle dummy).
- Visualisasi EDA Q1 (jam sibuk goreng vs jual), Q2 (tren harian, potongan, Paket Besar),
  Q3 (rasio sisa ayam ke perkedel), dan proyeksi kebutuhan stok harian (DS-08).
- Unggah file CSV dengan validasi skema ketat + opsi koneksi database DS_DATABASE_URL.
"""

import os
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data_loader import (
    CHICKEN_CUTS,
    CUT_NAMES,
    DataValidationError,
    filter_movements,
    filter_transactions,
    load_and_validate_forecasts,
    load_and_validate_movements,
    load_and_validate_transactions,
    load_default_datasets,
    load_views_from_database,
)

st.set_page_config(
    page_title="Madani Fried Chicken — Dasbor DS",
    page_icon="🍗",
    layout="wide",
)

st.title("🍗 Dasbor Analitik & Prediksi Stok — Madani Fried Chicken")
st.caption("DS-09 · Pemantauan jam sibuk penggorengan, tren potongan & paket, rasio perkedel, serta prediksi stok harian (DS-08).")

# ==============================================================================
# SIDEBAR: SUMBER DATA
# ==============================================================================
st.sidebar.header("1. Sumber Data")
data_mode = st.sidebar.radio(
    "Pilih sumber data:",
    ["Dataset Demo 1 Bulan (DS-07/DS-08)", "Unggah File CSV", "Koneksi Database (DS_DATABASE_URL)"],
)

tx_df = None
mov_df = None
fc_df = None
db_views = None

if data_mode == "Dataset Demo 1 Bulan (DS-07/DS-08)":
    try:
        tx_df, mov_df, fc_df = load_default_datasets()
    except DataValidationError as exc:
        st.error(f"Gagal memuat dataset demo: {exc}")
        st.stop()

elif data_mode == "Unggah File CSV":
    st.sidebar.info("Unggah file transaksi (`transactions_*.csv`) dan mutasi stok (`stock_movements_*.csv`). File kosong atau kolom salah akan ditolak.")
    up_tx = st.sidebar.file_uploader("File Transaksi (CSV)", type=["csv"], key="up_tx")
    up_mov = st.sidebar.file_uploader("File Mutasi Stok (CSV)", type=["csv"], key="up_mov")
    up_fc = st.sidebar.file_uploader("File Prediksi Stok (CSV, opsional)", type=["csv"], key="up_fc")

    if up_tx is None or up_mov is None:
        st.warning("Silakan unggah kedua file CSV wajib (**Transaksi** dan **Mutasi Stok**) di sidebar untuk menampilkan dasbor.")
        st.stop()

    try:
        tx_df = load_and_validate_transactions(up_tx)
        mov_df = load_and_validate_movements(up_mov)
        if up_fc is not None:
            fc_df = load_and_validate_forecasts(up_fc)
        else:
            _, _, fc_df = load_default_datasets()
        st.sidebar.success("Validasi CSV lolos! Data siap dianalisis.")
    except DataValidationError as exc:
        st.error(f"❌ Validasi file gagal: {exc}")
        st.stop()

else:
    default_db_url = os.environ.get("DS_DATABASE_URL", "")
    db_url_input = st.sidebar.text_input("DS_DATABASE_URL", value=default_db_url, type="password")
    if st.sidebar.button("Muat dari Database"):
        try:
            db_views = load_views_from_database(db_url_input)
            st.sidebar.success("Berhasil memuat view v_* dan stock_forecasts dari database.")
        except DataValidationError as exc:
            st.error(f"❌ {exc}")
            st.stop()
    else:
        st.info("Masukkan `DS_DATABASE_URL` di sidebar lalu klik **Muat dari Database** (atau gunakan mode Dataset Demo / Unggah CSV).")
        st.stop()

# ==============================================================================
# MODE DATABASE (VIEW v_*)
# ==============================================================================
if db_views is not None:
    st.subheader("Ringkasan View Analitik Database (`v_*`)")
    v_daily = db_views["v_daily_sales"]
    v_hf = db_views["v_hourly_frying"]
    v_hs = db_views["v_hourly_sales"]
    v_perk = db_views["v_perkedel_ratio"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Hari Tercatat", f"{len(v_daily)}")
    c2.metric("Total Omzet", f"Rp{v_daily['total_omzet'].sum():,.0f}" if not v_daily.empty else "Rp0")
    c3.metric("Total Transaksi", f"{int(v_daily['jumlah_transaksi'].sum()):,}" if not v_daily.empty else "0")

    t_db1, t_db2, t_db3 = st.tabs(["Jam Sibuk (v_hourly_*)", "Perkedel (v_perkedel_ratio)", "Prediksi (CSV DS-08)"])
    with t_db1:
        st.caption("Catatan: `v_hourly_sales` dan `v_hourly_frying` memakai `product_id` (UUID) sesuai hak akses `ds_reader`.")
        st.dataframe(v_hs, use_container_width=True)
        st.dataframe(v_hf, use_container_width=True)
    with t_db2:
        st.dataframe(v_perk, use_container_width=True)
    with t_db3:
        _, _, fc_local = load_default_datasets()
        st.caption("Prediksi kebutuhan stok (`DS-08`) dimuat dari CSV lokal karena `ds_reader` hanya memiliki akses `SELECT` ke view `v_*`.")
        st.dataframe(fc_local, use_container_width=True)
    st.stop()

# ==============================================================================
# SIDEBAR: FILTER INTERAKTIF (MODE CSV)
# ==============================================================================
st.sidebar.header("2. Filter Analisis")
min_date = tx_df["tanggal"].min()
max_date = tx_df["tanggal"].max()

date_range = st.sidebar.date_input(
    "Periode Tanggal:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range[0] if isinstance(date_range, tuple) else date_range

cut_options = {CUT_NAMES[c]: c for c in CHICKEN_CUTS}
selected_cut_names = st.sidebar.multiselect(
    "Jenis Potongan Ayam:",
    options=list(cut_options.keys()),
    default=list(cut_options.keys()),
)
selected_cuts = [cut_options[n] for n in selected_cut_names]

all_channels = sorted(tx_df["channel"].dropna().unique().tolist())
selected_channels = st.sidebar.multiselect(
    "Kanal Transaksi:",
    options=all_channels,
    default=all_channels,
)

include_dummy = st.sidebar.checkbox("Tampilkan data dummy (is_dummy = TRUE)", value=True)

tx_f = filter_transactions(tx_df, start_date, end_date, selected_cuts, selected_channels, include_dummy)
mov_f = filter_movements(mov_df, start_date, end_date, selected_cuts, include_dummy)

if tx_f.empty:
    st.warning("Tidak ada data transaksi yang sesuai dengan kombinasi filter saat ini.")
    st.stop()

# ==============================================================================
# KPI CARDS
# ==============================================================================
n_days = max(1, (end_date - start_date).days + 1)
total_omzet = float(tx_f["subtotal"].sum())
total_trx = int(tx_f["transaction_kode"].nunique())
leaf_chicken = tx_f[tx_f["product_kode"].isin(CHICKEN_CUTS)].copy()
leaf_chicken["potongan"] = leaf_chicken["product_kode"].map(CUT_NAMES)
total_chicken_sold = int(leaf_chicken["qty"].sum())

fry_f = mov_f[(mov_f["type"] == "goreng") & (mov_f["product_kode"].isin(CHICKEN_CUTS))]
sisa_f = mov_f[(mov_f["type"] == "sisa_ke_perkedel") & (mov_f["product_kode"].isin(CHICKEN_CUTS))]
tot_fry = int(fry_f["qty"].sum())
tot_sisa = int(sisa_f["qty"].sum())
rasio_sisa_pct = (tot_sisa / tot_fry * 100.0) if tot_fry > 0 else 0.0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Omzet", f"Rp{total_omzet:,.0f}")
k2.metric("Rata-rata Omzet/Hari", f"Rp{total_omzet / n_days:,.0f}")
k3.metric("Total Transaksi", f"{total_trx:,}")
k4.metric("Potongan Ayam Terjual", f"{total_chicken_sold:,}")
k5.metric("Rasio Sisa Etalase", f"{rasio_sisa_pct:.2f}%")

# ==============================================================================
# TABS VISUALISASI
# ==============================================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔥 Q1: Jam Sibuk Goreng & Jual",
    "📈 Q2: Tren Potongan & Paket",
    "🥔 Q3: Rasio Sisa Perkedel",
    "🤖 Prediksi Stok (DS-08)",
    "✅ Validasi & Data",
])

with tab1:
    st.subheader("Perbandingan Mutasi Goreng vs Penjualan Ayam per Jam (WIB)")
    hours = list(range(7, 21))
    h_fry = fry_f.groupby("jam")["qty"].sum() / n_days
    h_sell = leaf_chicken.groupby("jam")["qty"].sum() / n_days
    hour_labels = [f"{h:02d}:00" for h in hours]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=hour_labels,
        y=[round(float(h_fry.get(h, 0.0)), 2) for h in hours],
        name="Goreng (Freezer -> Etalase)",
        marker_color="#e67e22",
        hovertemplate="%{y:.1f} potong/hari<extra>Goreng</extra>",
    ))
    fig.add_trace(go.Bar(
        x=hour_labels,
        y=[round(float(h_sell.get(h, 0.0)), 2) for h in hours],
        name="Terjual (Transaksi Terfilter)",
        marker_color="#2980b9",
        hovertemplate="%{y:.1f} potong/hari<extra>Terjual</extra>",
    ))
    fig.update_layout(
        title="Jam Sibuk Penggorengan vs Penjualan Ayam",
        xaxis_title="Jam (WIB)",
        yaxis_title="Rata-rata Potong / Hari",
        barmode="group",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=60, b=20),
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.caption("Catatan: Filter kanal memengaruhi KPI, penjualan per jam, dan grafik berbasis transaksi; mutasi stok (`goreng` dan `perkedel`) bersifat lintas kanal.")
    st.info(
        "**Rekomendasi Baseline Jadwal Goreng (DS-07):** "
        "Kloter 1 **07:30 WIB** (~19%), Kloter 2 **10:30–10:45 WIB** (~28%, puncak makan siang), "
        "Kloter 3 **12:45 WIB** (~17%), Kloter 4 **16:15 WIB** (~15%), dan Kloter 5 **18:15 WIB** (~21%, kurangi porsinya di Senin–Kamis)."
    )

with tab2:
    col_a, col_b = st.columns(2)
    with col_a:
        daily_c = leaf_chicken.groupby("tanggal", as_index=False)["qty"].sum()
        daily_c["tanggal"] = pd.to_datetime(daily_c["tanggal"])
        fig2 = px.line(
            daily_c,
            x="tanggal",
            y="qty",
            markers=True,
            title="Tren Penjualan Potongan Ayam Harian",
            labels={"tanggal": "Tanggal", "qty": "Potong Terjual"},
        )
        fig2.update_traces(
            line_color="#2c3e50",
            marker_size=7,
            hovertemplate="Tanggal: %{x|%d %b %Y}<br>Terjual: %{y:,} potong<extra></extra>",
        )
        fig2.update_layout(hovermode="x unified", margin=dict(l=20, r=20, t=50, b=20), height=390)
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        cut_tot = (
            leaf_chicken.groupby("potongan", as_index=False)["qty"]
            .sum()
            .sort_values("qty", ascending=True)
        )
        fig3 = px.bar(
            cut_tot,
            x="qty",
            y="potongan",
            orientation="h",
            text_auto=",",
            title="Total Penjualan per Jenis Potongan",
            labels={"qty": "Potong Terjual", "potongan": "Jenis Potongan"},
        )
        fig3.update_traces(
            marker_color="#27ae60",
            hovertemplate="%{y}: %{x:,} potong<extra></extra>",
        )
        fig3.update_layout(margin=dict(l=20, r=20, t=50, b=20), height=390)
        st.plotly_chart(fig3, use_container_width=True)

    pkg_tx = tx_f[tx_f["product_kode"].str.startswith("pkt-")]
    if not pkg_tx.empty:
        st.markdown("**Penjualan Menu Paket pada Periode Terpilih:**")
        pkg_summary = pkg_tx.groupby("produk", as_index=False)["qty"].sum().sort_values("qty", ascending=False)
        col_p1, col_p2 = st.columns([1.3, 1])
        with col_p1:
            fig_pkg = px.bar(
                pkg_summary.sort_values("qty", ascending=True),
                x="qty",
                y="produk",
                orientation="h",
                text_auto=",",
                title="Distribusi Penjualan Menu Paket",
                labels={"qty": "Paket Terjual", "produk": "Menu Paket"},
            )
            fig_pkg.update_traces(
                marker_color="#8e44ad",
                hovertemplate="%{y}: %{x:,} paket<extra></extra>",
            )
            fig_pkg.update_layout(margin=dict(l=20, r=20, t=45, b=20), height=300)
            st.plotly_chart(fig_pkg, use_container_width=True)
        with col_p2:
            st.dataframe(pkg_summary, use_container_width=True)

with tab3:
    alokasi_f = mov_f[mov_f["type"] == "alokasi_perkedel"].groupby("tanggal")["qty"].sum()
    sisa_day_f = sisa_f.groupby("tanggal")["qty"].sum()
    prod_f = mov_f[mov_f["type"] == "produksi_perkedel"].groupby("tanggal")["qty"].sum()
    perk_jual_f = tx_f[tx_f["product_kode"] == "side-perkedel"].groupby("tanggal")["qty"].sum()

    perk_tbl = pd.DataFrame({
        "Alokasi Pagi (Potong)": alokasi_f,
        "Sisa Etalase (Potong)": sisa_day_f,
        "Produksi Perkedel (Buah)": prod_f,
        "Perkedel Terjual (Buah)": perk_jual_f,
    }).fillna(0).astype(int)

    if not perk_tbl.empty:
        idx_dt = pd.to_datetime(perk_tbl.index)
        fig4 = go.Figure()
        fig4.add_trace(go.Bar(
            x=idx_dt,
            y=perk_tbl["Alokasi Pagi (Potong)"],
            name="Alokasi Pagi (Potong)",
            marker_color="#f39c12",
            hovertemplate="%{y:,} potong<extra>Alokasi Pagi</extra>",
        ))
        fig4.add_trace(go.Bar(
            x=idx_dt,
            y=perk_tbl["Sisa Etalase (Potong)"],
            name="Sisa Etalase (Potong)",
            marker_color="#c0392b",
            hovertemplate="%{y:,} potong<extra>Sisa Etalase</extra>",
        ))
        fig4.add_trace(go.Scatter(
            x=idx_dt,
            y=perk_tbl["Produksi Perkedel (Buah)"],
            name="Produksi Perkedel (Buah)",
            mode="lines+markers",
            line=dict(color="#27ae60", width=2.5),
            marker=dict(size=6),
            hovertemplate="%{y:,} buah<extra>Produksi Perkedel</extra>",
        ))
        fig4.update_layout(
            title="Alokasi Ayam, Sisa Etalase, & Produksi Perkedel Harian",
            xaxis_title="Tanggal",
            yaxis_title="Jumlah (Potong / Buah)",
            barmode="stack",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=60, b=20),
            height=410,
        )
        st.plotly_chart(fig4, use_container_width=True)
        st.dataframe(perk_tbl, use_container_width=True)
    else:
        st.info("Tidak ada mutasi perkedel pada periode/filter ini.")

with tab4:
    st.subheader("Proyeksi Kebutuhan Stok Harian (Model Ridge `ridge-v1`, DS-08)")
    if fc_df is not None and not fc_df.empty:
        fc_plot = fc_df.copy()
        if selected_cuts:
            fc_plot = fc_plot[fc_plot["product_kode"].isin(selected_cuts)]
        fc_plot["potongan"] = fc_plot["product_kode"].map(CUT_NAMES).fillna(fc_plot["product_kode"])
        fc_plot["forecast_date_dt"] = pd.to_datetime(fc_plot["forecast_date"])
        chart_mode = st.radio(
            "Mode grafik proyeksi:",
            ["Tren Garis", "Batang Bertumpuk"],
            horizontal=True,
        )
        if chart_mode == "Tren Garis":
            fig5 = px.line(
                fc_plot.sort_values("forecast_date_dt"),
                x="forecast_date_dt",
                y="predicted_qty",
                color="potongan",
                markers=True,
                title="Proyeksi Kebutuhan Stok Harian per Potongan (Desember 2026)",
                labels={"forecast_date_dt": "Tanggal", "predicted_qty": "Prediksi (Potong)", "potongan": "Potongan"},
            )
            fig5.update_layout(hovermode="x unified", margin=dict(l=20, r=20, t=55, b=20), height=420)
        else:
            fig5 = px.bar(
                fc_plot.sort_values("forecast_date_dt"),
                x="forecast_date_dt",
                y="predicted_qty",
                color="potongan",
                title="Proyeksi Kebutuhan Stok Harian per Potongan (Desember 2026)",
                labels={"forecast_date_dt": "Tanggal", "predicted_qty": "Prediksi (Potong)", "potongan": "Potongan"},
            )
            fig5.update_layout(barmode="stack", hovermode="x unified", margin=dict(l=20, r=20, t=55, b=20), height=420)
        st.plotly_chart(fig5, use_container_width=True)
        st.dataframe(fc_plot[["forecast_date", "potongan", "predicted_qty", "model_version"]], use_container_width=True)
    else:
        st.info("Belum ada data prediksi stok untuk ditampilkan.")

with tab5:
    st.subheader("Status Validasi Kualitas Data")
    st.success(
        f"Lolos validasi skema: {len(tx_f):,} baris item transaksi & {len(mov_f):,} baris mutasi stok "
        f"(0 missing value pada kolom wajib, seluruh qty > 0, subtotal = qty × harga_satuan)."
    )
    st.markdown("**Pratinjau 20 Baris Transaksi Teratas:**")
    st.dataframe(tx_f.head(20), use_container_width=True)
