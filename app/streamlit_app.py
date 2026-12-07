"""Merithi - Online Food Delivery Dashboard (Streamlit). Run: streamlit run app/streamlit_app.py"""
import base64
import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import CLEAN_CSV, mysql_url  # noqa: E402

RED, YELLOW, DARK, CREAM = "#D7263D", "#FFC300", "#7A1020", "#FFF8E1"
PALETTE = [RED, YELLOW, DARK, "#FF8A00", "#F7B2AD", "#B8860B"]

st.set_page_config(page_title="Merithi Dashboard", page_icon="🍛", layout="wide")
st.markdown(f"""
<style>
.stApp {{ background:{CREAM}; }}
[data-testid=stSidebar] {{ background:{RED}; }}
[data-testid=stSidebar] * {{ color:white !important; }}
.hero {{ background:linear-gradient(90deg,{RED},{YELLOW}); padding:14px 22px; border-radius:14px;
        display:flex; align-items:center; gap:18px; margin-bottom:14px; }}
.hero img {{ height:64px; background:white; border-radius:10px; padding:4px 8px; }}
.hero h1 {{ margin:0; color:white; font-size:2.1rem; }} .hero p {{ margin:0; color:#fff; font-style:italic; }}
.kpi {{ background:white; border-left:6px solid {RED}; border-radius:10px; padding:10px 14px;
        box-shadow:0 1px 4px rgba(0,0,0,.12); }}
.kpi small {{ color:#777; }} .kpi h2 {{ margin:0; color:{DARK}; font-size:1.6rem; }}
</style>""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load() -> pd.DataFrame:
    if os.getenv("USE_MYSQL") == "1":
        from sqlalchemy import create_engine
        df = pd.read_sql("SELECT * FROM vw_orders_flat", create_engine(mysql_url()))
        canon = ["Order_ID", "Customer_ID", "Customer_Age", "Customer_Gender", "City", "Area", "Restaurant_ID",
                 "Restaurant_Name", "Cuisine_Type", "Order_Date", "Order_Time", "Order_Hour", "Order_Month",
                 "Order_Day", "Peak_Hour", "Delivery_Time_Min", "Distance_km", "Order_Value", "Discount_Applied",
                 "Discount_Pct", "Final_Amount", "Payment_Mode", "Order_Status", "Cancellation_Reason",
                 "Delivery_Partner_ID", "Delivery_Rating", "Restaurant_Rating", "Profit_Margin", "Profit_Amount",
                 "Age_Group", "Delivery_Performance"]
        df = df.rename(columns={c.lower(): c for c in canon})
    else:
        df = pd.read_csv(CLEAN_CSV)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    return df


def logo_html() -> str:
    for name, mime in [("logo.png", "image/png"), ("logo.svg", "image/svg+xml")]:
        p = ROOT / "app" / "assets" / name
        if p.exists():
            return f'<img src="data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}">'
    return ""


st.markdown(f"""<div class="hero">{logo_html()}<div><h1>Merithi</h1>
<p>More Taste. Kwik Delivery !</p></div></div>""", unsafe_allow_html=True)

if not CLEAN_CSV.exists() and os.getenv("USE_MYSQL") != "1":
    st.error("Cleaned data not found. Run `python src/clean.py` first.")
    st.stop()
df = load()

# ---------- sidebar filters
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(df.City.unique()), default=sorted(df.City.unique()))
cuisines = st.sidebar.multiselect("Cuisine", sorted(df.Cuisine_Type.unique()), default=sorted(df.Cuisine_Type.unique()))
status = st.sidebar.multiselect("Order status", ["Delivered", "Cancelled"], default=["Delivered", "Cancelled"])
d0, d1 = df.Order_Date.min().date(), df.Order_Date.max().date()
dr = st.sidebar.date_input("Date range", (d0, d1), min_value=d0, max_value=d1)
if len(dr) == 2:
    f = df[(df.City.isin(cities)) & (df.Cuisine_Type.isin(cuisines)) & (df.Order_Status.isin(status))
           & (df.Order_Date.dt.date >= dr[0]) & (df.Order_Date.dt.date <= dr[1])]
else:
    f = df
if f.empty:
    st.warning("No data for the selected filters.")
    st.stop()
done = f[f.Order_Status == "Delivered"]

# ---------- KPIs
kpis = [("Total Orders", f"{len(f):,}"),
        ("Total Revenue", f"₹{done.Final_Amount.sum():,.0f}"),
        ("Avg Order Value", f"₹{f.Final_Amount.mean():,.0f}"),
        ("Avg Delivery Time", f"{done.Delivery_Time_Min.mean():.1f} min"),
        ("Cancellation Rate", f"{(f.Order_Status == 'Cancelled').mean() * 100:.1f}%"),
        ("Avg Delivery Rating", f"{done.Delivery_Rating.mean():.2f} ★"),
        ("Profit Margin %", f"{f.Profit_Amount.sum() / f.Final_Amount.sum() * 100:.1f}%")]
for col, (label, val) in zip(st.columns(7), kpis):
    col.markdown(f'<div class="kpi"><small>{label}</small><h2>{val}</h2></div>', unsafe_allow_html=True)
st.write("")


def show(fig):
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=40, b=10),
                      colorway=PALETTE)
    st.plotly_chart(fig, width="stretch")


t1, t2, t3, t4, t5, t6 = st.tabs(["Overview", "Customers", "Delivery", "Restaurants", "Operations", "Menu 🍛"])

with t1:
    a, b = st.columns(2)
    m = done.groupby("Order_Month", as_index=False).Final_Amount.sum()
    with a: show(px.line(m, x="Order_Month", y="Final_Amount", markers=True, title="Monthly revenue", color_discrete_sequence=[RED]))
    c = done.groupby("City", as_index=False).Final_Amount.sum().sort_values("Final_Amount", ascending=False)
    with b: show(px.bar(c, x="City", y="Final_Amount", title="Revenue by city", color_discrete_sequence=[YELLOW]))
    a, b = st.columns(2)
    cu = done.groupby("Cuisine_Type", as_index=False).Final_Amount.sum()
    with a: show(px.pie(cu, names="Cuisine_Type", values="Final_Amount", hole=.45, title="Revenue share by cuisine"))
    dsc = f.assign(Band=pd.cut(f.Discount_Pct, [-1, 0, 10, 20, 100], labels=["0%", "<10%", "10-20%", "20%+"]))
    with b: show(px.bar(dsc.groupby("Band", observed=True, as_index=False).Profit_Margin.mean(), x="Band", y="Profit_Margin",
                        title="Discount band vs avg profit margin %", color_discrete_sequence=[RED]))

with t2:
    a, b = st.columns(2)
    top = done.groupby("Customer_ID", as_index=False).Final_Amount.sum().nlargest(10, "Final_Amount")
    with a: show(px.bar(top, x="Final_Amount", y="Customer_ID", orientation="h", title="Top 10 customers by spend", color_discrete_sequence=[RED]))
    ag = f.groupby("Age_Group", as_index=False).Order_Value.mean()
    with b: show(px.bar(ag, x="Age_Group", y="Order_Value", title="Avg order value by age group", color_discrete_sequence=[YELLOW]))
    wd = (f.groupby("Order_Day").Order_ID.count() / f.groupby("Order_Day").Order_Date.nunique()).reset_index(name="Orders per day")
    show(px.bar(wd, x="Order_Day", y="Orders per day", title="Weekday vs weekend demand (per day)", color_discrete_sequence=[RED]))

with t3:
    a, b = st.columns(2)
    dc = done.groupby("City", as_index=False).Delivery_Time_Min.mean()
    with a: show(px.bar(dc, x="City", y="Delivery_Time_Min", title="Avg delivery time by city (min)", color_discrete_sequence=[RED]))
    with b: show(px.scatter(done.sample(min(4000, len(done)), random_state=1), x="Distance_km", y="Delivery_Time_Min",
                            opacity=.35, trendline="ols", title="Distance vs delivery time", color_discrete_sequence=[RED]))
    rt = done.groupby("Delivery_Performance", as_index=False).Delivery_Rating.mean()
    show(px.bar(rt, x="Delivery_Performance", y="Delivery_Rating", title="Delivery rating by speed category", color_discrete_sequence=[YELLOW]))

with t4:
    r = f.groupby(["Restaurant_Name", "Cuisine_Type"], as_index=False).agg(
        Orders=("Order_ID", "count"), Rating=("Restaurant_Rating", "mean"),
        Cancel_Rate=("Order_Status", lambda s: (s == "Cancelled").mean() * 100))
    r = r[r.Orders >= 30]
    a, b = st.columns(2)
    with a: show(px.bar(r.nlargest(10, "Rating"), x="Rating", y="Restaurant_Name", orientation="h", title="Top-rated restaurants", color_discrete_sequence=[YELLOW]))
    with b: show(px.bar(r.nlargest(10, "Cancel_Rate"), x="Cancel_Rate", y="Restaurant_Name", orientation="h", title="Highest cancellation rate %", color_discrete_sequence=[RED]))
    cp = f.groupby("Cuisine_Type", as_index=False).agg(Rating=("Restaurant_Rating", "mean"), Revenue=("Final_Amount", "sum"))
    show(px.scatter(cp, x="Rating", y="Revenue", size="Revenue", text="Cuisine_Type", title="Cuisine performance", color_discrete_sequence=[RED]))

with t5:
    a, b = st.columns(2)
    with a: show(px.bar(f.groupby("Order_Hour", as_index=False).Order_ID.count(), x="Order_Hour", y="Order_ID", title="Orders by hour", color_discrete_sequence=[RED]))
    with b: show(px.pie(f, names="Payment_Mode", hole=.45, title="Payment mode preference"))
    cr = f[f.Order_Status == "Cancelled"].Cancellation_Reason.value_counts().reset_index()
    cr.columns = ["Reason", "Count"]
    show(px.bar(cr, x="Count", y="Reason", orientation="h", title="Cancellation reasons", color_discrete_sequence=[YELLOW]))

with t6:
    st.subheader("Merithi Signature Menu")
    menu = [("Hyderabadi Chicken Biryani", "₹320"), ("Butter Chicken & Naan", "₹350"), ("Masala Dosa", "₹120"),
            ("Paneer Tikka", "₹260"), ("Chole Bhature", "₹150"), ("Pav Bhaji", "₹140"), ("Idli Vada Sambar", "₹100"),
            ("Veg Thali", "₹220"), ("Gulab Jamun", "₹90"), ("Masala Chai", "₹40")]
    cols = st.columns(5)
    for i, (dish, price) in enumerate(menu):
        cols[i % 5].markdown(f'<div class="kpi" style="margin-bottom:10px"><b>{dish}</b><br>'
                             f'<span style="color:{RED}">{price}</span></div>', unsafe_allow_html=True)
