#!/usr/bin/env python3
"""
Generate a realistic synthetic Meta Ads Manager CSV export.

Usage:
    python generate_sample.py                     # writes sample_export.csv
    python generate_sample.py -o my_export.csv    # custom output path
    python generate_sample.py -n 20               # 20 ad sets

All brand names, ad set names, and metrics are fictional.
"""

import argparse
import csv
import random
from datetime import datetime, timedelta

FAKE_BRANDS = [
    "NovaBrew Coffee",
    "PeakForm Athletics",
    "GlowTide Skincare",
    "ZenLeaf Wellness",
    "UrbanThread Apparel",
]

CAMPAIGN_TEMPLATES = [
    "{brand} — CBO — Broad",
    "{brand} — CBO — Lookalike",
    "{brand} — Testing — New Concepts",
    "{brand} — Retargeting — 7d VC",
]

CONCEPT_NAMES = [
    "Morning Routine Hook",
    "Before & After Testimonial",
    "Founder Story TSL",
    "Problem-Solution CSL",
    "UGC Review Compilation",
    "Lifestyle Montage",
    "Comparison Ad",
    "Myth-Buster Hook",
    "Unboxing Experience",
    "Expert Endorsement",
    "Street Interview",
    "Recipe / How-To",
    "Challenge / 30-Day",
    "Behind the Scenes",
    "Objection Handler",
]

FORMATS = ["Video", "Static", "Carousel"]
AUDIENCES = ["Broad 25-45 F", "LAL 1% Purch", "LAL 3% ATC", "Interest Stack", "Broad 18-65"]


def generate_ad_sets(n: int, seed: int = 42) -> list:
    random.seed(seed)
    base_date = datetime(2026, 11, 1)
    rows = []

    for i in range(n):
        brand = random.choice(FAKE_BRANDS)
        campaign = random.choice(CAMPAIGN_TEMPLATES).format(brand=brand)
        concept = random.choice(CONCEPT_NAMES)
        fmt = random.choice(FORMATS)
        audience = random.choice(AUDIENCES)
        ad_set_name = f"{concept} — {fmt} — {audience}"

        days_running = random.choice([3, 4, 5, 6, 7, 8, 10, 12, 14, 21])
        start = base_date - timedelta(days=days_running - 1)
        end = base_date

        spend = round(random.uniform(5, 500), 2)

        if spend < 30:
            purchases = random.choices([0, 1], weights=[0.7, 0.3])[0]
        elif spend < 100:
            purchases = random.randint(0, 5)
        else:
            purchases = random.randint(1, 20)

        aov = round(random.uniform(25, 120), 2)
        revenue = round(purchases * aov, 2)
        add_to_carts = purchases + random.randint(0, max(1, purchases * 3))
        impressions = max(100, int(spend / random.uniform(0.005, 0.03)))
        clicks = max(0, int(impressions * random.uniform(0.005, 0.04)))

        rows.append({
            "Campaign name": campaign,
            "Ad set name": ad_set_name,
            "Amount spent (USD)": f"{spend:.2f}",
            "Impressions": str(impressions),
            "Link clicks": str(clicks),
            "Adds to cart": str(add_to_carts),
            "Purchases": str(purchases),
            "Purchase conversion value": f"{revenue:.2f}",
            "Reporting starts": start.strftime("%Y-%m-%d"),
            "Reporting ends": end.strftime("%Y-%m-%d"),
        })

    return rows


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic Meta Ads Manager CSV export.")
    parser.add_argument("-o", "--output", default="sample_export.csv", help="Output CSV path.")
    parser.add_argument("-n", "--num", type=int, default=12, help="Number of ad sets to generate.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    rows = generate_ad_sets(args.num, args.seed)

    fieldnames = [
        "Campaign name",
        "Ad set name",
        "Amount spent (USD)",
        "Impressions",
        "Link clicks",
        "Adds to cart",
        "Purchases",
        "Purchase conversion value",
        "Reporting starts",
        "Reporting ends",
    ]

    with open(args.output, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} ad sets → {args.output}")


if __name__ == "__main__":
    main()
