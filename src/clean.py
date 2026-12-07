"""Step 3 + 5: cleaning, preprocessing and feature engineering."""
import numpy as np
import pandas as pd

from config import CLEAN_CSV, RAW_CSV

CAT_COLS = ["Customer_Gender", "City", "Area", "Restaurant_Name", "Cuisine_Type",
            "Payment_Mode", "Order_Status", "Cancellation_Reason"]


def cap_iqr(s: pd.Series, k: float = 1.5) -> pd.Series:
    q1, q3 = s.quantile([0.25, 0.75])
    iqr = q3 - q1
    return s.clip(q1 - k * iqr, q3 + k * iqr)


def fill_median(df, col, by=None):
    if by is not None:
        df[col] = df[col].fillna(df.groupby(by)[col].transform("median"))
    df[col] = df[col].fillna(df[col].median())


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().replace(" ", "_") for c in df.columns]
    log = {"raw_rows": len(df)}

    # --- duplicates / keys
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset="Order_ID", keep="first")
    df = df.dropna(subset=["Order_ID"])
    log["after_dedup"] = len(df)

    # --- standardise categoricals
    for c in CAT_COLS:
        if c in df:
            df[c] = df[c].astype("string").str.strip().str.title().replace({"": pd.NA, "Nan": pd.NA, "None": pd.NA})
    df["Customer_Gender"] = df["Customer_Gender"].replace(
        {"M": "Male", "F": "Female", "O": "Other", "Males": "Male", "Females": "Female"})
    df["Customer_Gender"] = df["Customer_Gender"].where(df["Customer_Gender"].isin(["Male", "Female", "Other"]))
    df["Payment_Mode"] = df["Payment_Mode"].replace(
        {"Upi": "UPI", "Cash On Delivery": "COD", "Cash": "COD", "Credit Card": "Card",
         "Debit Card": "Card", "Digital Wallet": "Wallet"})
    df["Order_Status"] = df["Order_Status"].replace({"Canceled": "Cancelled", "Complete": "Delivered",
                                                      "Completed": "Delivered"})

    # --- numerics: coerce text junk to NaN
    num = ["Customer_Age", "Delivery_Time_Min", "Distance_km", "Order_Value", "Discount_Applied",
           "Final_Amount", "Delivery_Rating", "Restaurant_Rating", "Profit_Margin"]
    for c in num:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # --- dates / time
    df["Order_Date"] = pd.to_datetime(df["Order_Date"], errors="coerce")
    df = df.dropna(subset=["Order_Date"])
    t = pd.to_datetime(df["Order_Time"].astype(str), format="%H:%M:%S", errors="coerce")
    df["Order_Hour"] = t.dt.hour
    df["Order_Time"] = t.dt.strftime("%H:%M:%S")
    fill_median(df, "Order_Hour")
    df["Order_Hour"] = df["Order_Hour"].astype(int)

    # --- invalid values -> NaN, then impute
    df.loc[~df["Customer_Age"].between(10, 100), "Customer_Age"] = np.nan
    df.loc[df["Distance_km"] <= 0, "Distance_km"] = np.nan
    df.loc[df["Delivery_Time_Min"] <= 0, "Delivery_Time_Min"] = np.nan
    df.loc[df["Order_Value"] <= 0, "Order_Value"] = np.nan
    df.loc[df["Discount_Applied"] < 0, "Discount_Applied"] = 0
    df.loc[~df["Delivery_Rating"].between(1, 5), "Delivery_Rating"] = np.nan
    df.loc[~df["Restaurant_Rating"].between(1, 5), "Restaurant_Rating"] = np.nan
    # profit margin stored as fraction? convert to %
    if df["Profit_Margin"].abs().median() <= 1:
        df["Profit_Margin"] *= 100
    df.loc[df["Profit_Margin"] < 0, "Profit_Margin"] = np.nan

    fill_median(df, "Customer_Age")
    fill_median(df, "Distance_km", "City")
    canc = df["Order_Status"].eq("Cancelled")  # cancelled orders legitimately have no delivery time
    m = df.loc[~canc].groupby("City")["Delivery_Time_Min"].transform("median")
    df.loc[~canc, "Delivery_Time_Min"] = df.loc[~canc, "Delivery_Time_Min"].fillna(m).fillna(df.loc[~canc, "Delivery_Time_Min"].median())
    fill_median(df, "Order_Value", "Cuisine_Type")
    fill_median(df, "Restaurant_Rating", "Restaurant_ID")
    fill_median(df, "Profit_Margin", "Cuisine_Type")
    for c in ["Customer_Gender", "City", "Area", "Cuisine_Type", "Payment_Mode", "Order_Status"]:
        df[c] = df[c].fillna(df[c].mode().iat[0])
    df["Order_Status"] = df["Order_Status"].where(df["Order_Status"].isin(["Delivered", "Cancelled"]), "Delivered")

    # --- outliers (cap, don't drop: keeps order counts honest)
    for c in ["Delivery_Time_Min", "Order_Value", "Distance_km"]:
        df[c] = cap_iqr(df[c])

    # --- financial consistency
    df["Discount_Applied"] = np.minimum(df["Discount_Applied"].fillna(0), df["Order_Value"])
    df["Final_Amount"] = (df["Order_Value"] - df["Discount_Applied"]).round(2)

    # --- logical consistency: cancellation vs rating / reason
    canc = df["Order_Status"].eq("Cancelled")
    df.loc[canc, "Delivery_Rating"] = np.nan
    df.loc[~canc, "Cancellation_Reason"] = "Not Applicable"
    df.loc[canc & df["Cancellation_Reason"].isna(), "Cancellation_Reason"] = "Unknown"
    df.loc[~canc & df["Delivery_Rating"].isna(), "Delivery_Rating"] = round(df.loc[~canc, "Delivery_Rating"].median())
    df["Delivery_Partner_ID"] = df["Delivery_Partner_ID"].fillna("Unassigned")

    df["Customer_Age"] = df["Customer_Age"].round().astype(int)
    df["Delivery_Time_Min"] = df["Delivery_Time_Min"].round().astype("Int64")

    # --- feature engineering
    df["Order_Day"] = np.where(df["Order_Date"].dt.dayofweek >= 5, "Weekend", "Weekday")
    df["Peak_Hour"] = df["Peak_Hour"].astype(bool)  # keep the dataset's own flag
    df["Order_Month"] = df["Order_Date"].dt.to_period("M").astype(str)
    df["Profit_Amount"] = (df["Final_Amount"] * df["Profit_Margin"] / 100).round(2)
    df["Discount_Pct"] = (df["Discount_Applied"] / df["Order_Value"] * 100).round(2)
    df["Age_Group"] = pd.cut(df["Customer_Age"], [0, 19, 29, 39, 49, 59, 120],
                             labels=["<20", "20-29", "30-39", "40-49", "50-59", "60+"]).astype(str)
    df["Delivery_Performance"] = pd.cut(df["Delivery_Time_Min"], [0, 30, 45, 10_000],
                                        labels=["Fast", "On-Time", "Delayed"]).astype(str)
    df["Delivery_Performance"] = df["Delivery_Performance"].where(~canc, "Cancelled")
    df["Delivery_Delay_Flag"] = (df["Delivery_Performance"] == "Delayed").astype(int)

    log["clean_rows"] = len(df)
    print("Cleaning summary:", log)
    return df.reset_index(drop=True)


if __name__ == "__main__":
    raw = pd.read_csv(RAW_CSV)
    out = clean(raw)
    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(CLEAN_CSV, index=False)
    print("Saved", CLEAN_CSV)
