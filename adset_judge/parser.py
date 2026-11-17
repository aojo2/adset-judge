"""Parse a Meta Ads Manager CSV export into AdSetRow objects."""

from __future__ import annotations

from datetime import datetime
from typing import List

import pandas as pd

from .rules import AdSetRow


COLUMN_MAP = {
    "Ad set name": "ad_set_name",
    "Ad Set Name": "ad_set_name",
    "ad_set_name": "ad_set_name",
    "Campaign name": "campaign_name",
    "Campaign Name": "campaign_name",
    "campaign_name": "campaign_name",
    "Amount spent (USD)": "spend",
    "Amount Spent (USD)": "spend",
    "amount_spent": "spend",
    "spend": "spend",
    "Purchases": "purchases",
    "purchases": "purchases",
    "Website purchases": "purchases",
    "Adds to cart": "add_to_carts",
    "Adds to Cart": "add_to_carts",
    "Website adds to cart": "add_to_carts",
    "add_to_carts": "add_to_carts",
    "Purchase conversion value": "revenue",
    "Purchase Conversion Value": "revenue",
    "Website purchase conversion value": "revenue",
    "revenue": "revenue",
    "Impressions": "impressions",
    "impressions": "impressions",
    "Link clicks": "clicks",
    "Link Clicks": "clicks",
    "clicks": "clicks",
    "Reporting starts": "start_date",
    "Reporting Starts": "start_date",
    "start_date": "start_date",
    "Reporting ends": "end_date",
    "Reporting Ends": "end_date",
    "end_date": "end_date",
}

REQUIRED_FIELDS = {
    "ad_set_name",
    "campaign_name",
    "spend",
    "purchases",
    "add_to_carts",
    "revenue",
    "impressions",
    "clicks",
    "start_date",
    "end_date",
}


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename = {}
    for col in df.columns:
        normalized = COLUMN_MAP.get(col.strip())
        if normalized:
            rename[col] = normalized
    df = df.rename(columns=rename)
    return df


def _parse_date(val) -> datetime:
    if isinstance(val, datetime):
        return val
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return pd.to_datetime(s).to_pydatetime()


def parse_csv(path: str) -> List[AdSetRow]:
    """
    Read a Meta Ads Manager CSV and return one AdSetRow per ad set.

    If the CSV has multiple rows per ad set (e.g. per-ad breakdown),
    they are aggregated: spend/purchases/atc/revenue/impressions/clicks summed,
    dates take the min start and max end.
    """
    df = pd.read_csv(path)
    df = _normalize_columns(df)

    missing = REQUIRED_FIELDS - set(df.columns)
    if missing:
        raise ValueError(
            f"CSV is missing required columns: {', '.join(sorted(missing))}. "
            f"Found: {', '.join(sorted(df.columns))}"
        )

    for col in ("spend", "purchases", "add_to_carts", "revenue", "impressions", "clicks"):
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "").str.replace("$", ""), errors="coerce").fillna(0)

    df["purchases"] = df["purchases"].astype(int)
    df["add_to_carts"] = df["add_to_carts"].astype(int)
    df["impressions"] = df["impressions"].astype(int)
    df["clicks"] = df["clicks"].astype(int)

    df["start_date"] = df["start_date"].apply(_parse_date)
    df["end_date"] = df["end_date"].apply(_parse_date)

    grouped = df.groupby(["ad_set_name", "campaign_name"], as_index=False).agg(
        spend=("spend", "sum"),
        purchases=("purchases", "sum"),
        add_to_carts=("add_to_carts", "sum"),
        revenue=("revenue", "sum"),
        impressions=("impressions", "sum"),
        clicks=("clicks", "sum"),
        start_date=("start_date", "min"),
        end_date=("end_date", "max"),
    )

    rows = []
    for _, r in grouped.iterrows():
        rows.append(
            AdSetRow(
                ad_set_name=r["ad_set_name"],
                campaign_name=r["campaign_name"],
                spend=float(r["spend"]),
                purchases=int(r["purchases"]),
                add_to_carts=int(r["add_to_carts"]),
                revenue=float(r["revenue"]),
                impressions=int(r["impressions"]),
                clicks=int(r["clicks"]),
                start_date=r["start_date"],
                end_date=r["end_date"],
            )
        )

    return rows
