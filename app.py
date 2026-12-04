from pathlib import Path
import sys

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="NARA Kitchen | Analytics", page_icon="🍽️",
                   layout="wide", initial_sidebar_state="expanded")

# Tampilkan pesan yang jelas jika library belum terpasang, alih-alih traceback.
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    import plotly.express as px
    import plotly.graph_objects as go
except ModuleNotFoundError as err:
    st.code("python -m pip install -r requirements.txt", language="bash")
    st.stop()

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
sys.path.append(str(BASE_DIR))
from src.data_generator import generate_data  # noqa: E402

BRAND = {
    "primary": "#B85C38", "secondary": "#23483F", "cream": "#F7F1E8",
    "success": "#32856E", "warning": "#E5A23B", "danger": "#C94C4C",
    "neutral": "#6B7280"
}
ALL_BRANCH = "Semua cabang"
ALL_CATEGORY = "Semua kategori"

st.markdown(f"""
<style>
.stApp {{ background: #FAF8F4; }}
[data-testid="stSidebar"] {{ background: #203F38; }}
/* Teks sidebar putih, tetapi isi kotak input tetap gelap agar terbaca */
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {{ color: #FFFFFF !important; }}
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-baseweb="input"] * {{ color: #1F2937 !important; }}
h1, h2, h3 {{ color: {BRAND['secondary']}; }}
div[data-testid="stMetric"] {{
  background: white; border: 1px solid #E9E2D8; padding: 14px; border-radius: 12px;
}}
div[data-testid="stMetricLabel"] {{ color: #68736D; }}
</style>
""", unsafe_allow_html=True)


# ---------- Helper tampilan (kompatibel dengan Streamlit lama & baru) ----------
def show_plot(fig):
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def show_table(df):
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def rupiah(value):
    return f"Rp {value:,.0f}".replace(",", ".")


# ---------- Data ----------
TABLES = ["orders", "order_items", "menu_cost", "inventory", "tables", "feedback", "branches"]


@st.cache_data
def load_data():
    if not all((RAW_DIR / f"{name}.csv").exists() for name in TABLES):
        generate_data(output_dir=RAW_DIR)
    data = {name: pd.read_csv(RAW_DIR / f"{name}.csv") for name in TABLES}
    orders = data["orders"]
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    orders["delayed"] = orders["delayed"].astype(str).str.lower().eq("true")
    orders["table_id"] = orders["table_id"].fillna("N/A")
    return data


try:
    data = load_data()
except Exception as err:  # data rusak / tidak bisa dibaca
    st.error(f"Gagal memuat data dari `{RAW_DIR}`: {err}")
    st.info("Hapus isi folder `data/raw` lalu muat ulang halaman; dataset akan dibuat ulang otomatis.")
    st.stop()

orders = data["orders"].copy()
items = data["order_items"].merge(
    data["menu_cost"][["menu_id", "menu_name", "category", "gross_margin"]], on="menu_id", how="left")
items = items.merge(
    orders[["order_id", "order_date", "branch_id", "channel", "status", "discount_rate"]],
    on="order_id", how="left")
items = items.merge(data["branches"][["branch_id", "branch_name"]], on="branch_id", how="left")
items["profit"] = items["line_revenue"] - items["line_cost"]
items["net_revenue"] = items["line_revenue"] * (1 - items["discount_rate"])

min_date = orders.order_date.min().date()
max_date = orders.order_date.max().date()

# ---------- Sidebar ----------
st.sidebar.title("🍽️ NARA Kitchen")
st.sidebar.caption("Restaurant Business Intelligence")
page = st.sidebar.radio("NAVIGASI", ["Overview", "Orders", "Kitchen", "Inventory",
                                      "Sales & Reports", "Food Cost & Profit"])
st.sidebar.markdown("---")

with st.sidebar:
    st.subheader("Filter Data")
    date_range = st.date_input("Rentang tanggal", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)
    branch_options = [ALL_BRANCH] + sorted(data["branches"].branch_name.tolist())
    selected_branch = st.selectbox("Cabang", branch_options)
    category_options = [ALL_CATEGORY] + sorted(data["menu_cost"].category.unique().tolist())
    selected_category = st.selectbox("Kategori menu", category_options)
    st.markdown("---")
    st.caption("Dashboard akademik • Data sintetis")

# Rentang tanggal: saat pengguna baru memilih satu tanggal, pakai tanggal itu saja.
if isinstance(date_range, (tuple, list)):
    if len(date_range) == 2:
        start_date, end_date = date_range
    elif len(date_range) == 1:
        start_date = end_date = date_range[0]
    else:
        start_date, end_date = min_date, max_date
else:
    start_date = end_date = date_range

st.title("NARA Kitchen")
st.caption(f"Dashboard Manajemen Restoran | Periode data {min_date:%d %b %Y} – {max_date:%d %b %Y}")

# ---------- Filter global ----------
f_orders = orders[(orders.order_date.dt.date >= start_date) &
                  (orders.order_date.dt.date <= end_date)].copy()
f_items = items[(items.order_date.dt.date >= start_date) &
                (items.order_date.dt.date <= end_date)].copy()
if selected_branch != ALL_BRANCH:
    branch_id = data["branches"].loc[data["branches"].branch_name == selected_branch, "branch_id"].iloc[0]
    f_orders = f_orders[f_orders.branch_id == branch_id]
    f_items = f_items[f_items.branch_id == branch_id]
if selected_category != ALL_CATEGORY:
    f_items = f_items[f_items.category == selected_category]
    f_orders = f_orders[f_orders.order_id.isin(f_items.order_id.unique())]

completed = f_orders[f_orders.status == "Completed"]
done_items = f_items[f_items.status == "Completed"]

# Pendapatan: seluruh nilai pesanan, atau hanya item kategori terpilih (setelah diskon).
if selected_category == ALL_CATEGORY:
    rev_source = completed[["order_id", "order_date", "branch_id", "total_amount"]].rename(
        columns={"total_amount": "revenue"})
else:
    rev_source = (done_items.groupby(["order_id", "order_date", "branch_id"], as_index=False)
                  .net_revenue.sum().rename(columns={"net_revenue": "revenue"}))

revenue = rev_source.revenue.sum()
order_count = completed.order_id.nunique()
avg_order = revenue / order_count if order_count else 0
avg_prep = completed.prep_time_min.mean() if len(completed) else 0
delayed_pct = completed.delayed.mean() * 100 if len(completed) else 0
profit = done_items.profit.sum()
gross_sales = done_items.line_revenue.sum()
margin = profit / gross_sales * 100 if gross_sales else 0


def show_kpis():
    cols = st.columns(6)
    metrics = [
        ("Revenue", rupiah(revenue)),
        ("Total Orders", f"{order_count:,}".replace(",", ".")),
        ("Avg. Order", rupiah(avg_order)),
        ("Avg. Prep Time", f"{avg_prep:.1f} menit"),
        ("Delayed Orders", f"{delayed_pct:.1f}%"),
        ("Profit Margin", f"{margin:.1f}%"),
    ]
    for col, (label, value) in zip(cols, metrics):
        col.metric(label, value)


def inventory_status():
    inv = data["inventory"].copy()
    inv["status"] = np.where(inv.stock_qty <= inv.minimum_stock, "Kritis", "Aman")
    return inv


def make_insights():
    alerts = []
    if delayed_pct > 15:
        alerts.append(("🔴 Keterlambatan tinggi", f"{delayed_pct:.1f}% pesanan selesai terlambat. "
                       "Evaluasi kapasitas dapur pada jam sibuk."))
    if margin < 35:
        alerts.append(("🟠 Margin perlu diperhatikan", f"Margin gabungan {margin:.1f}%. "
                       "Tinjau harga jual dan biaya bahan menu."))
    inv = inventory_status()
    low_stock = inv[inv.status == "Kritis"]
    if len(low_stock):
        alerts.append(("🟠 Stok bahan kritis", f"{len(low_stock)} bahan berada pada atau di bawah stok "
                       f"minimum: {', '.join(low_stock.item_name.tolist())}."))
    if avg_prep > 20:
        alerts.append(("🟠 Waktu dapur meningkat", f"Rata-rata persiapan {avg_prep:.1f} menit. "
                       "Periksa pembagian tugas dan kesiapan bahan."))
    if not alerts:
        alerts.append(("🟢 Kondisi relatif terkendali",
                       "Tidak ada aturan peringatan utama yang terpicu pada filter saat ini."))
    return alerts


def require_data():
    """Hentikan halaman dengan pesan ramah jika filter tidak menyisakan data."""
    if completed.empty:
        st.warning("Tidak ada pesanan selesai untuk kombinasi filter ini. "
                   "Perluas rentang tanggal atau pilih cabang/kategori lain.")
        st.stop()


def branch_map(geo):
    """Peta cabang; memakai scatter_map (Plotly baru) atau scatter_mapbox (Plotly lama)."""
    geo = geo.copy()
    geo["bubble"] = geo["revenue"].clip(lower=1)
    kwargs = dict(lat="latitude", lon="longitude", size="bubble", size_max=40,
                  color="branch_name", hover_name="branch_name",
                  hover_data={"revenue": ":,.0f", "bubble": False,
                              "latitude": False, "longitude": False},
                  labels={"revenue": "Pendapatan (Rp)", "branch_name": "Cabang"},
                  zoom=11, height=430, title="Sebaran cabang dan pendapatan")
    if hasattr(px, "scatter_map"):
        return px.scatter_map(geo, map_style="open-street-map", **kwargs)
    return px.scatter_mapbox(geo, mapbox_style="open-street-map", **kwargs)


# ---------- Halaman ----------
if page == "Overview":
    st.header("Ringkasan Kinerja")
    require_data()
    show_kpis()
    st.subheader("Insight Otomatis")
    for title, detail in make_insights():
        st.info(f"**{title}** — {detail}")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Tren pendapatan harian")
        daily = (rev_source.assign(tanggal=rev_source.order_date.dt.date)
                 .groupby("tanggal", as_index=False).revenue.sum())
        fig = px.line(daily, x="tanggal", y="revenue", markers=True,
                      labels={"tanggal": "Tanggal", "revenue": "Pendapatan (Rp)"},
                      color_discrete_sequence=[BRAND["primary"]])
        show_plot(fig)
    with right:
        st.markdown("#### Penjualan berdasarkan kategori")
        cat = done_items.groupby("category", as_index=False).line_revenue.sum()
        fig = px.bar(cat, x="category", y="line_revenue", color="category",
                     labels={"category": "Kategori", "line_revenue": "Pendapatan (Rp)"})
        fig.update_layout(showlegend=False)
        show_plot(fig)
    st.markdown("#### Lokasi cabang NARA Kitchen")
    branch_sales = rev_source.groupby("branch_id", as_index=False).revenue.sum()
    geo = data["branches"].merge(branch_sales, on="branch_id", how="left").fillna({"revenue": 0})
    show_plot(branch_map(geo))

elif page == "Orders":
    st.header("Orders | Analisis Pesanan")
    require_data()
    show_kpis()
    a, b = st.columns(2)
    with a:
        st.subheader("Distribusi nilai transaksi")
        fig = px.histogram(completed, x="total_amount", nbins=25, marginal="box",
                           labels={"total_amount": "Nilai transaksi (Rp)"},
                           color_discrete_sequence=[BRAND["primary"]])
        show_plot(fig)
    with b:
        st.subheader("Pesanan menurut kanal")
        channel = completed.groupby("channel").size().reset_index(name="orders")
        fig = px.bar(channel, x="channel", y="orders", color="channel",
                     labels={"channel": "Kanal", "orders": "Jumlah pesanan"})
        fig.update_layout(showlegend=False)
        show_plot(fig)
    st.subheader("Data transaksi")
    show_table(f_orders.sort_values("order_date", ascending=False))

elif page == "Kitchen":
    st.header("Kitchen | Kinerja Dapur")
    require_data()
    show_kpis()
    st.subheader("Sebaran waktu persiapan (Seaborn + Matplotlib)")
    fig, ax = plt.subplots(figsize=(9, 3.5))
    sns.histplot(completed, x="prep_time_min", bins=18, kde=len(completed) > 2,
                 ax=ax, color=BRAND["primary"])
    ax.axvline(25, color=BRAND["danger"], linestyle="--", linewidth=1, label="Batas terlambat (25 menit)")
    ax.legend()
    ax.set_xlabel("Waktu persiapan (menit)")
    ax.set_ylabel("Jumlah pesanan")
    ax.set_title("Distribusi waktu persiapan pesanan")
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("Waktu persiapan vs nilai pesanan")
    prep_order = completed.merge(
        f_items.groupby("order_id").line_revenue.sum().rename("item_revenue"),
        on="order_id", how="left")
    fig = px.scatter(prep_order, x="prep_time_min", y="item_revenue", color="channel",
                     labels={"prep_time_min": "Persiapan (menit)", "item_revenue": "Nilai item (Rp)",
                             "channel": "Kanal"})
    show_plot(fig)

    st.subheader("Alur proses pesanan (visualisasi kualitatif)")
    total = len(f_orders)
    cancelled = int((f_orders.status == "Cancelled").sum())
    processed = total - cancelled
    late = int(completed.delayed.sum())
    on_time = processed - late
    labels = ["Pesanan masuk", "Dibatalkan", "Diproses dapur", "Tepat waktu", "Terlambat", "Selesai"]
    source = [0, 0, 2, 2, 3, 4]
    target = [1, 2, 3, 4, 5, 5]
    values = [cancelled, processed, on_time, late, on_time, late]
    keep = [i for i, v in enumerate(values) if v > 0]
    fig = go.Figure(go.Sankey(
        node=dict(label=labels, pad=18, thickness=18,
                  color=[BRAND["secondary"], BRAND["danger"], BRAND["primary"],
                         BRAND["success"], BRAND["warning"], BRAND["secondary"]]),
        link=dict(source=[source[i] for i in keep], target=[target[i] for i in keep],
                  value=[values[i] for i in keep])))
    fig.update_layout(height=330)
    show_plot(fig)

elif page == "Inventory":
    st.header("Inventory | Pengendalian Persediaan")
    inv = inventory_status()
    c1, c2 = st.columns(2)
    c1.metric("Jenis bahan", len(inv))
    c2.metric("Bahan stok kritis", int((inv.status == "Kritis").sum()))
    fig = px.bar(inv, x="item_name", y="stock_qty", color="status",
                 color_discrete_map={"Kritis": BRAND["danger"], "Aman": BRAND["success"]},
                 labels={"item_name": "Bahan", "stock_qty": "Stok tersedia", "status": "Status"})
    fig.add_trace(go.Scatter(x=inv.item_name, y=inv.minimum_stock, mode="markers",
                             name="Stok minimum",
                             marker=dict(symbol="line-ew", size=28, color="#111827",
                                         line=dict(width=3, color="#111827"))))
    show_plot(fig)
    show_table(inv)
    if (inv.status == "Kritis").any():
        st.warning("Tindak lanjut: lakukan pemeriksaan dan pemesanan ulang untuk bahan berstatus Kritis.")
    else:
        st.success("Semua bahan berada di atas stok minimum.")
    st.caption("Data persediaan adalah posisi stok saat ini dan tidak dipengaruhi filter tanggal/cabang/kategori.")

elif page == "Sales & Reports":
    st.header("Sales & Reports | Laporan Penjualan")
    require_data()
    show_kpis()
    order_counts = completed.assign(tanggal=completed.order_date.dt.date).groupby("tanggal").order_id.nunique()
    daily = (rev_source.assign(tanggal=rev_source.order_date.dt.date)
             .groupby("tanggal").revenue.sum().to_frame()
             .join(order_counts.rename("orders"), how="outer").fillna(0).reset_index())
    st.subheader("Tren pendapatan dan jumlah pesanan")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily.tanggal, y=daily.revenue, name="Pendapatan",
                             mode="lines+markers", line=dict(color=BRAND["primary"])))
    fig.add_trace(go.Bar(x=daily.tanggal, y=daily.orders, name="Jumlah pesanan", yaxis="y2",
                         opacity=.35, marker_color=BRAND["secondary"]))
    fig.update_layout(yaxis=dict(title="Pendapatan (Rp)"),
                      yaxis2=dict(title="Jumlah pesanan", overlaying="y", side="right"),
                      legend=dict(orientation="h", y=1.1))
    show_plot(fig)

    st.subheader("Tema ulasan pelanggan (visualisasi kualitatif)")
    themes = data["feedback"][data["feedback"].order_id.isin(f_orders.order_id)]
    theme_counts = themes.theme.value_counts().reset_index()
    theme_counts.columns = ["theme", "jumlah"]
    fig = px.bar(theme_counts.sort_values("jumlah"), x="jumlah", y="theme", orientation="h",
                 labels={"jumlah": "Jumlah ulasan", "theme": "Tema ulasan"},
                 color_discrete_sequence=[BRAND["secondary"]])
    show_plot(fig)

    st.subheader("Unduh laporan")
    report = f_orders.sort_values("order_date").copy()
    st.download_button("⬇️ Unduh transaksi terfilter (CSV)",
                       report.to_csv(index=False).encode("utf-8"),
                       file_name=f"nara_transaksi_{start_date}_{end_date}.csv", mime="text/csv")

elif page == "Food Cost & Profit":
    st.header("Food Cost & Profit | Profitabilitas Menu")
    require_data()
    show_kpis()
    menu_perf = done_items.groupby(["menu_name", "category"]).agg(
        revenue=("line_revenue", "sum"), cost=("line_cost", "sum"),
        quantity=("quantity", "sum")).reset_index()
    menu_perf["profit"] = menu_perf.revenue - menu_perf.cost
    menu_perf["margin_pct"] = np.where(menu_perf.revenue > 0,
                                       menu_perf.profit / menu_perf.revenue * 100, 0)
    left, right = st.columns(2)
    with left:
        st.subheader("Margin keuntungan per menu")
        fig = px.bar(menu_perf.sort_values("margin_pct"), x="margin_pct", y="menu_name",
                     color="margin_pct", orientation="h", color_continuous_scale="RdYlGn",
                     labels={"margin_pct": "Margin (%)", "menu_name": "Menu"})
        fig.add_vline(x=35, line_dash="dot", annotation_text="35%")
        show_plot(fig)
    with right:
        st.subheader("Hubungan biaya dan pendapatan")
        fig = px.scatter(menu_perf, x="cost", y="revenue", size="quantity",
                         color="category", hover_name="menu_name",
                         labels={"cost": "Food cost (Rp)", "revenue": "Pendapatan (Rp)",
                                 "category": "Kategori"})
        show_plot(fig)
    show_table(menu_perf.sort_values("profit", ascending=False).round({"margin_pct": 1}))
    low_margin = menu_perf[menu_perf.margin_pct < 35]
    if len(low_margin):
        st.warning("Menu dengan margin di bawah 35%: " + ", ".join(low_margin.menu_name.tolist()))
    else:
        st.success("Semua menu memiliki margin minimal 35%.")

st.markdown("---")
st.caption("NARA Kitchen • Proyek Akhir Visualisasi Data • "
           "Seluruh data merupakan data sintetis untuk simulasi akademik.")
