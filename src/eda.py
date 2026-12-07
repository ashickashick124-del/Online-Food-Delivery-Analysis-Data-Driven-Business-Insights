"""Step 4: EDA. Saves charts + a findings table to reports/."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from config import CLEAN_CSV, REPORT_DIR

sns.set_theme(style="whitegrid")


def save(name):
    plt.tight_layout()
    plt.savefig(REPORT_DIR / f"{name}.png", dpi=120)
    plt.close()


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    df = pd.read_csv(CLEAN_CSV, parse_dates=["Order_Date"])
    done = df[df.Order_Status == "Delivered"]
    f = {}

    f["orders"] = len(df)
    f["cancel_rate_%"] = round((df.Order_Status == "Cancelled").mean() * 100, 2)
    f["avg_order_value"] = round(df.Order_Value.mean(), 2)
    f["avg_delivery_min"] = round(done.Delivery_Time_Min.mean(), 1)
    f["dist_vs_time_corr"] = round(done.Distance_km.corr(done.Delivery_Time_Min), 3)
    f["delivery_time_vs_rating_corr"] = round(done.Delivery_Time_Min.corr(done.Delivery_Rating), 3)
    f["weekend_vs_weekday_orders_per_day"] = (df.groupby("Order_Day").Order_ID.count()
                                              / df.groupby("Order_Day").Order_Date.nunique()).round(1).to_dict()
    f["top_city_revenue"] = done.groupby("City").Final_Amount.sum().idxmax()
    f["top_cuisine_revenue"] = done.groupby("Cuisine_Type").Final_Amount.sum().idxmax()
    f["top_cancel_reason"] = df[df.Order_Status == "Cancelled"].Cancellation_Reason.mode().iat[0]
    f["discount_vs_margin_corr"] = round(df.Discount_Pct.corr(df.Profit_Margin), 3)
    pd.Series(f).to_csv(REPORT_DIR / "key_findings.csv", header=["value"])
    print(pd.Series(f).to_string())

    # distributions
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    sns.histplot(df.Order_Value, bins=40, ax=ax[0], color="#E23744"); ax[0].set_title("Order value")
    sns.histplot(df.Delivery_Time_Min, bins=40, ax=ax[1], color="#FFB400"); ax[1].set_title("Delivery time (min)")
    save("01_distributions")

    sns.barplot(done.groupby("City").Final_Amount.sum().sort_values(ascending=False).reset_index(),
                x="City", y="Final_Amount", color="#E23744"); plt.xticks(rotation=45); plt.title("Revenue by city")
    save("02_city_revenue")

    sns.barplot(done.groupby("Cuisine_Type").Final_Amount.sum().sort_values(ascending=False).reset_index(),
                x="Cuisine_Type", y="Final_Amount", color="#FFB400"); plt.xticks(rotation=45); plt.title("Revenue by cuisine")
    save("03_cuisine_revenue")

    sns.scatterplot(done.sample(min(5000, len(done)), random_state=1), x="Distance_km",
                    y="Delivery_Time_Min", alpha=.3, color="#7A1F2B"); plt.title("Distance vs delivery time")
    save("04_distance_vs_time")

    sns.countplot(df, x="Order_Hour", color="#E23744"); plt.title("Orders by hour")
    save("05_peak_hours")

    done.groupby("Order_Month").Final_Amount.sum().plot(marker="o", title="Monthly revenue")
    plt.xticks(rotation=45); save("06_monthly_revenue")

    sns.heatmap(df.select_dtypes("number").corr(), cmap="YlOrRd", annot=False); plt.title("Correlation")
    save("07_correlation")

    df[df.Order_Status == "Cancelled"].Cancellation_Reason.value_counts().plot.barh(title="Cancellation reasons", color="#FFB400")
    save("08_cancellations")
    print("Charts saved to", REPORT_DIR)


if __name__ == "__main__":
    main()
