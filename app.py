"""
Sales Dashboard — Streamlit + Plotly + VADER Sentiment
-------------------------------------------------------
NO pandas / numpy dependency, by design.

This version was rewritten to avoid pandas and numpy entirely, because
both rely on compiled C-extension DLLs — and on some locked-down corporate
Windows machines, an Application Control / AppLocker / WDAC policy blocks
any unsigned compiled DLL from loading, which crashes pandas/numpy on
import even if pip installed them successfully.

Instead, this app:
  - Loads data with Python's built-in `csv` module (list of dicts)
  - Aggregates with plain loops / collections.defaultdict
  - Charts with plotly.graph_objects, fed plain Python lists (no numpy arrays)
  - Scores sentiment with VADER (pure Python, no compiled dependencies)

Run with:  streamlit run app.py   (or: python -m streamlit run app.py)
"""

import csv
import io
from collections import defaultdict
from datetime import date, datetime
from html import escape

import plotly.graph_objects as go
import streamlit as st
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

SENTIMENT_COLORS = {"Positive": "#2ecc71", "Neutral": "#95a5a6", "Negative": "#e74c3c"}

# -----------------------------------------------------------------------
# Page config
# -----------------------------------------------------------------------
st.set_page_config(
    page_title="Sales Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------------------------------------------
# Data loading (pure Python — no pandas)
# -----------------------------------------------------------------------
@st.cache_data
def load_data(path: str = "data/sales_data.csv"):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r["OrderDate"] = datetime.strptime(r["OrderDate"], "%Y-%m-%d").date()
            r["Quantity"] = int(r["Quantity"])
            r["UnitPrice"] = float(r["UnitPrice"])
            r["DiscountPct"] = float(r["DiscountPct"])
            r["Revenue"] = float(r["Revenue"])
            rows.append(r)
    return rows


@st.cache_data
def add_sentiment(rows):
    """Score each customer review with VADER."""
    out = []
    for r in rows:
        r = dict(r)
        s = analyzer.polarity_scores(r["CustomerReview"])
        pol = s["compound"]
        subj = s["pos"] + s["neg"]
        r["Polarity"] = pol
        r["Subjectivity"] = subj
        if pol > 0.1:
            r["Sentiment"] = "Positive"
        elif pol < -0.1:
            r["Sentiment"] = "Negative"
        else:
            r["Sentiment"] = "Neutral"
        out.append(r)
    return out


def to_csv_bytes(rows, columns):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns)
    writer.writeheader()
    for r in rows:
        writer.writerow({c: r.get(c, "") for c in columns})
    return buf.getvalue().encode("utf-8")


def to_html_table(rows, columns, max_rows: int = 300):
    shown = rows[:max_rows]
    parts = ['<div style="max-height:420px; overflow:auto; border:1px solid #ddd; border-radius:8px;">']
    parts.append('<table style="width:100%; border-collapse:collapse; font-size:13px;">')
    parts.append(
        "<thead><tr>"
        + "".join(
            f'<th style="position:sticky;top:0;background:#f5f5f5;text-align:left;'
            f'padding:6px 10px;border-bottom:1px solid #ddd;">{escape(c)}</th>'
            for c in columns
        )
        + "</tr></thead>"
    )
    parts.append("<tbody>")
    for r in shown:
        parts.append(
            "<tr>"
            + "".join(
                f'<td style="padding:6px 10px;border-bottom:1px solid #eee;">{escape(str(r.get(c, "")))}</td>'
                for c in columns
            )
            + "</tr>"
        )
    parts.append("</tbody></table></div>")
    if len(rows) > max_rows:
        parts.append(
            f'<p style="font-size:12px;color:#888;margin-top:4px;">'
            f"Showing first {max_rows:,} of {len(rows):,} rows. Use the download button for the full dataset.</p>"
        )
    return "".join(parts)


data_raw = load_data()
data_raw = add_sentiment(data_raw)

# -----------------------------------------------------------------------
# Sidebar filters
# -----------------------------------------------------------------------
st.sidebar.title("🔎 Filters")

all_dates = [r["OrderDate"] for r in data_raw]
min_date, max_date = min(all_dates), max(all_dates)
date_range = st.sidebar.date_input(
    "Order Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

regions = sorted({r["Region"] for r in data_raw})
selected_regions = st.sidebar.multiselect("Region", regions, default=regions)

categories = sorted({r["Category"] for r in data_raw})
selected_categories = st.sidebar.multiselect("Category", categories, default=categories)

sentiments = sorted({r["Sentiment"] for r in data_raw})
selected_sentiments = st.sidebar.multiselect("Review Sentiment", sentiments, default=sentiments)

st.sidebar.markdown("---")
st.sidebar.caption("Sentiment powered by **VADER** · Charts powered by **Plotly** · Built with **Streamlit**")
st.sidebar.caption("⚙️ No pandas/numpy — pure Python data handling for compatibility with locked-down environments.")

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_d, end_d = date_range
else:
    start_d, end_d = min_date, max_date

data = [
    r
    for r in data_raw
    if start_d <= r["OrderDate"] <= end_d
    and r["Region"] in selected_regions
    and r["Category"] in selected_categories
    and r["Sentiment"] in selected_sentiments
]

# -----------------------------------------------------------------------
# Header + KPIs
# -----------------------------------------------------------------------
st.title("📊 Sales Performance Dashboard")
st.caption("Interactive sales analytics with customer review sentiment analysis")

if not data:
    st.warning("No data matches the selected filters. Please adjust your filters.")
    st.stop()

total_revenue = sum(r["Revenue"] for r in data)
total_orders = len({r["OrderID"] for r in data})
avg_order_value = total_revenue / total_orders if total_orders else 0
total_units = sum(r["Quantity"] for r in data)
pct_positive = 100 * sum(1 for r in data if r["Sentiment"] == "Positive") / len(data)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("💰 Total Revenue", f"${total_revenue:,.0f}")
k2.metric("🧾 Total Orders", f"{total_orders:,}")
k3.metric("📦 Units Sold", f"{total_units:,}")
k4.metric("🧮 Avg Order Value", f"${avg_order_value:,.2f}")
k5.metric("😊 Positive Reviews", f"{pct_positive:.1f}%")

st.markdown("---")

# -----------------------------------------------------------------------
# Row 1: Revenue trend + Revenue by Region
# -----------------------------------------------------------------------
col1, col2 = st.columns((2, 1))

with col1:
    st.subheader("Revenue Trend Over Time (Weekly)")
    weekly = defaultdict(float)
    for r in data:
        year, week, _ = r["OrderDate"].isocalendar()
        weekly[(year, week)] += r["Revenue"]
    keys_sorted = sorted(weekly.keys())
    x_trend = [date.fromisocalendar(y, w, 1) for (y, w) in keys_sorted]
    y_trend = [weekly[k] for k in keys_sorted]
    fig_trend = go.Figure(go.Scatter(x=x_trend, y=y_trend, mode="lines+markers", line=dict(color="#4c78a8")))
    fig_trend.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_trend, use_container_width=True)

with col2:
    st.subheader("Revenue by Region")
    region_rev = defaultdict(float)
    for r in data:
        region_rev[r["Region"]] += r["Revenue"]
    items = sorted(region_rev.items(), key=lambda kv: kv[1])
    fig_region = go.Figure(
        go.Bar(
            x=[v for _, v in items], y=[k for k, _ in items], orientation="h",
            marker=dict(color=[v for _, v in items], colorscale="Blues"),
        )
    )
    fig_region.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_region, use_container_width=True)

# -----------------------------------------------------------------------
# Row 2: Category share + Top products
# -----------------------------------------------------------------------
col3, col4 = st.columns(2)

with col3:
    st.subheader("Revenue Share by Category")
    cat_rev = defaultdict(float)
    for r in data:
        cat_rev[r["Category"]] += r["Revenue"]
    fig_cat = go.Figure(go.Pie(labels=list(cat_rev.keys()), values=list(cat_rev.values()), hole=0.45))
    fig_cat.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_cat, use_container_width=True)

with col4:
    st.subheader("Top 10 Products by Revenue")
    prod_rev = defaultdict(float)
    for r in data:
        prod_rev[r["Product"]] += r["Revenue"]
    top10 = sorted(prod_rev.items(), key=lambda kv: kv[1], reverse=True)[:10]
    top10_asc = sorted(top10, key=lambda kv: kv[1])
    fig_top = go.Figure(
        go.Bar(
            x=[v for _, v in top10_asc], y=[k for k, _ in top10_asc], orientation="h",
            marker=dict(color=[v for _, v in top10_asc], colorscale="Teal"),
        )
    )
    fig_top.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_top, use_container_width=True)

# -----------------------------------------------------------------------
# Row 3: Sales rep performance
# -----------------------------------------------------------------------
st.subheader("Sales Rep Performance")
rep_rev = defaultdict(float)
rep_orders = defaultdict(set)
for r in data:
    rep_rev[r["SalesRep"]] += r["Revenue"]
    rep_orders[r["SalesRep"]].add(r["OrderID"])
reps_sorted = sorted(rep_rev.items(), key=lambda kv: kv[1], reverse=True)
fig_rep = go.Figure(
    go.Bar(
        x=[k for k, _ in reps_sorted],
        y=[v for _, v in reps_sorted],
        marker=dict(
            color=[len(rep_orders[k]) for k, _ in reps_sorted],
            colorscale="Purples",
            showscale=True,
            colorbar=dict(title="Orders"),
        ),
        text=[f"${v:,.0f}" for _, v in reps_sorted],
        textposition="outside",
    )
)
fig_rep.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig_rep, use_container_width=True)

st.markdown("---")

# -----------------------------------------------------------------------
# Row 4: Sentiment analysis section (VADER)
# -----------------------------------------------------------------------
st.header("💬 Customer Review Sentiment Analysis")
st.caption("Polarity (compound) and intensity scores are computed live using VADER's lexicon-based model.")

s1, s2 = st.columns((1, 2))

with s1:
    st.subheader("Sentiment Distribution")
    sent_counts = defaultdict(int)
    for r in data:
        sent_counts[r["Sentiment"]] += 1
    labels = list(sent_counts.keys())
    fig_sent = go.Figure(
        go.Pie(
            labels=labels, values=[sent_counts[l] for l in labels], hole=0.45,
            marker=dict(colors=[SENTIMENT_COLORS.get(l, "#333333") for l in labels]),
        )
    )
    fig_sent.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_sent, use_container_width=True)

with s2:
    st.subheader("Polarity vs Subjectivity")
    fig_scatter = go.Figure()
    for sent, color in SENTIMENT_COLORS.items():
        pts = [r for r in data if r["Sentiment"] == sent]
        if not pts:
            continue
        fig_scatter.add_trace(
            go.Scatter(
                x=[r["Polarity"] for r in pts],
                y=[r["Subjectivity"] for r in pts],
                mode="markers",
                name=sent,
                marker=dict(color=color),
                text=[f"{r['Product']} ({r['Region']})<br>{r['CustomerReview']}" for r in pts],
                hoverinfo="text+x+y",
            )
        )
    fig_scatter.update_layout(
        template="plotly_white", margin=dict(l=10, r=10, t=10, b=10),
        xaxis_title="Polarity", yaxis_title="Subjectivity",
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

st.subheader("Average Sentiment Polarity by Category")
cat_pol = defaultdict(list)
for r in data:
    cat_pol[r["Category"]].append(r["Polarity"])
cat_avg = sorted(((k, sum(v) / len(v)) for k, v in cat_pol.items()), key=lambda kv: kv[1])
fig_cat_sent = go.Figure(
    go.Bar(
        x=[v for _, v in cat_avg], y=[k for k, _ in cat_avg], orientation="h",
        marker=dict(color=[v for _, v in cat_avg], colorscale="RdYlGn"),
    )
)
fig_cat_sent.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig_cat_sent, use_container_width=True)

# -----------------------------------------------------------------------
# Try-it-yourself: live VADER sentiment tester
# -----------------------------------------------------------------------
with st.expander("🧪 Try VADER live — type your own review"):
    user_text = st.text_area("Enter a customer review to analyze:", "This product is fantastic and works great!")
    if user_text.strip():
        s = analyzer.polarity_scores(user_text)
        pol = s["compound"]
        subj = s["pos"] + s["neg"]
        label = "Positive 😊" if pol > 0.1 else ("Negative 😞" if pol < -0.1 else "Neutral 😐")
        c1, c2, c3 = st.columns(3)
        c1.metric("Sentiment", label)
        c2.metric("Polarity (compound)", f"{pol:.2f}")
        c3.metric("Intensity (pos+neg)", f"{subj:.2f}")

# -----------------------------------------------------------------------
# Raw data table (custom HTML — no pandas/st.dataframe involved)
# -----------------------------------------------------------------------
with st.expander("📄 View Filtered Raw Data"):
    columns = [
        "OrderID", "OrderDate", "Region", "Category", "Product", "SalesRep",
        "Quantity", "UnitPrice", "DiscountPct", "Revenue",
        "CustomerReview", "Sentiment", "Polarity", "Subjectivity",
    ]
    display_rows = sorted(data, key=lambda r: r["OrderDate"], reverse=True)
    st.markdown(to_html_table(display_rows, columns), unsafe_allow_html=True)
    st.download_button(
        "⬇️ Download filtered data as CSV",
        to_csv_bytes(display_rows, columns),
        file_name="filtered_sales_data.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption("Built with Streamlit, Plotly, and VADER Sentiment — no pandas/numpy required.")
