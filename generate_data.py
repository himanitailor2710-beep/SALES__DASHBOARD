"""
One-time script used to generate the sample dataset (data/sales_data.csv)
shipped with this project. You do NOT need to run this again unless you
want to regenerate fresh random data — the CSV is already included.

Uses only the Python standard library (csv, random, datetime) — no
pandas/numpy — so it also runs on locked-down machines where compiled
DLLs are blocked by an Application Control policy.
"""

import csv
import random
from datetime import datetime, timedelta

random.seed(42)

# ---- Config ----
N = 1200
start_date = datetime(2024, 1, 1)
end_date = datetime(2025, 12, 31)
regions = ["North", "South", "East", "West", "Central"]
categories = ["Electronics", "Apparel", "Home & Kitchen", "Sports", "Beauty", "Books"]
products = {
    "Electronics": ["Wireless Earbuds", "Smartwatch", "Bluetooth Speaker", "Laptop Stand", "Power Bank"],
    "Apparel": ["Denim Jacket", "Running Shoes", "Cotton T-Shirt", "Winter Hoodie", "Formal Shirt"],
    "Home & Kitchen": ["Air Fryer", "Coffee Maker", "Non-stick Pan Set", "Vacuum Cleaner", "Blender"],
    "Sports": ["Yoga Mat", "Dumbbell Set", "Cricket Bat", "Football", "Resistance Bands"],
    "Beauty": ["Face Serum", "Hair Dryer", "Lipstick Set", "Sunscreen", "Perfume"],
    "Books": ["Fiction Novel", "Self-Help Guide", "Cookbook", "Biography", "Comic Collection"],
}
sales_reps = ["Aarav Sharma", "Priya Nair", "Rohan Mehta", "Sneha Kapoor", "Vikram Singh", "Anjali Rao"]

positive_reviews = [
    "Absolutely love this product, exceeded my expectations!",
    "Great quality and fast delivery, highly recommend.",
    "Amazing value for money, will buy again.",
    "Excellent build quality and works perfectly.",
    "Superb experience, customer service was very helpful.",
    "Best purchase I've made this year, very happy.",
    "Fantastic product, exactly as described.",
    "Really impressed with the performance and design.",
]
neutral_reviews = [
    "The product is okay, does what it says.",
    "Average quality, nothing special but works fine.",
    "It's decent for the price, no complaints.",
    "Delivery was on time, product is as expected.",
    "Not bad, meets basic requirements.",
]
negative_reviews = [
    "Very disappointed with the quality, broke in a week.",
    "Poor packaging and the item arrived damaged.",
    "Not worth the money, would not recommend.",
    "Customer support was unhelpful and slow to respond.",
    "The product stopped working after a few days.",
    "Terrible experience, delivery was delayed by two weeks.",
]

rows = []
date_range_days = (end_date - start_date).days

for i in range(N):
    order_date = start_date + timedelta(days=random.randint(0, date_range_days))
    category = random.choice(categories)
    product = random.choice(products[category])
    region = random.choice(regions)
    rep = random.choice(sales_reps)
    quantity = random.randint(1, 9)
    unit_price = round(random.uniform(10, 500), 2)
    discount_pct = random.choice([0, 0, 0, 5, 10, 15, 20])
    revenue = round(quantity * unit_price * (1 - discount_pct / 100), 2)

    bucket = random.choices(["pos", "neu", "neg"], weights=[0.55, 0.25, 0.20])[0]
    if bucket == "pos":
        review = random.choice(positive_reviews)
    elif bucket == "neu":
        review = random.choice(neutral_reviews)
    else:
        review = random.choice(negative_reviews)

    rows.append({
        "OrderID": f"ORD{1000 + i}",
        "OrderDate": order_date.strftime("%Y-%m-%d"),
        "Region": region,
        "Category": category,
        "Product": product,
        "SalesRep": rep,
        "Quantity": quantity,
        "UnitPrice": unit_price,
        "DiscountPct": discount_pct,
        "Revenue": revenue,
        "CustomerReview": review,
    })

fieldnames = [
    "OrderID", "OrderDate", "Region", "Category", "Product", "SalesRep",
    "Quantity", "UnitPrice", "DiscountPct", "Revenue", "CustomerReview",
]
with open("data/sales_data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Generated {len(rows)} rows -> data/sales_data.csv")
