# Merithi - Online Food Delivery Analysis
*More Taste. Kwik Delivery !*

Cleaning, EDA, MySQL storage and a Streamlit dashboard for 100,000 food delivery orders.

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # Mac/Linux: cp .env.example .env  (then set MYSQL_PASSWORD)
```
Raw data: `data/raw/food_delivery.csv` (already in the zip; not committed to git).

## Run
```bash
python src/clean.py           # -> data/processed/food_delivery_clean.csv
python src/eda.py             # -> reports/*.png + key_findings.csv
python src/load_mysql.py      # needs MySQL running; creates merithi_db (see sql/schema.sql)
streamlit run app/streamlit_app.py
# read from MySQL instead of the CSV:  set USE_MYSQL=1 (Mac/Linux: USE_MYSQL=1 streamlit run ...)
```
Power BI: Get data -> **MySQL database** -> `vw_orders_flat`. Analysis queries are in `sql/analysis_queries.sql`.

## Cleaning decisions
- Cancelled orders have no delivery time/rating/partner by design; these stay blank.
- Real gaps (gender, distance, restaurant rating) imputed by mode / city median / restaurant median.
- Delivery time, distance and order value capped at 1.5xIQR; profit margin converted to %.
- Original `Peak_Hour` flag kept; added Age_Group, Delivery_Performance, Discount_Pct, Profit_Amount, Order_Month.
