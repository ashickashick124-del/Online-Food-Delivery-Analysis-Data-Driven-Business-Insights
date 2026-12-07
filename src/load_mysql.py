"""Step 6: load cleaned data into normalized MySQL tables via SQLAlchemy."""
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from config import CLEAN_CSV, ROOT, mysql_url


def main():
    df = pd.read_csv(CLEAN_CSV, parse_dates=["Order_Date"])
    df.columns = [c.lower() for c in df.columns]

    # create db + tables from schema.sql
    root_engine = create_engine(mysql_url(with_db=False))
    ddl = (ROOT / "sql" / "schema.sql").read_text()
    with root_engine.begin() as conn:
        for stmt in [s.strip() for s in ddl.split(";") if s.strip()]:
            conn.execute(text(stmt))

    engine = create_engine(mysql_url())
    customers = df[["customer_id"]].drop_duplicates()
    restaurants = (df.groupby("restaurant_id").agg(restaurant_name=("restaurant_name", "first"),
                   cuisine_type=("cuisine_type", "first"),
                   restaurant_rating=("restaurant_rating", "mean")).reset_index().round({"restaurant_rating": 2}))
    partners = df[["delivery_partner_id"]].drop_duplicates()
    orders = df.drop(columns=["restaurant_name",
                              "cuisine_type", "restaurant_rating", "delivery_delay_flag"], errors="ignore")
    orders["peak_hour"] = orders["peak_hour"].astype(int)

    for name, frame in [("customers", customers), ("restaurants", restaurants),
                        ("delivery_partners", partners), ("orders", orders)]:
        frame.to_sql(name, engine, if_exists="append", index=False, chunksize=5000, method="multi")
        print(f"Loaded {len(frame):,} rows into {name}")


if __name__ == "__main__":
    main()
