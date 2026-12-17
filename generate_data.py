"""Generates a SYNTHETIC e-commerce dataset (customers, products, orders, order_items).
Seeded so results are reproducible. Replace with a real public dataset (e.g. Kaggle Olist)
if you want to work on real-world data."""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)

regions = {"North":["Delhi","Chandigarh","Lucknow"],"South":["Bengaluru","Chennai","Hyderabad"],
           "West":["Mumbai","Pune","Ahmedabad"],"East":["Kolkata","Bhubaneswar","Patna"]}
cities = [(r,c) for r,cs in regions.items() for c in cs]
n_cust = 6000
cust = pd.DataFrame({"customer_id":[f"C{i:05d}" for i in range(1,n_cust+1)]})
pick = rng.choice(len(cities), n_cust, p=[.1,.05,.04, .12,.1,.09, .14,.12,.06, .06,.04,.08])
cust["region"] = [cities[i][0] for i in pick]; cust["city"] = [cities[i][1] for i in pick]
cust["signup_date"] = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0,730,n_cust), unit="D")

cats = {"Electronics":(800,25000),"Fashion":(300,4000),"Home & Kitchen":(250,8000),
        "Beauty":(150,2500),"Books":(100,900),"Sports":(400,9000)}
prods=[]
for cat,(lo,hi) in cats.items():
    for j in range(1,21):
        price = round(float(np.exp(rng.uniform(np.log(lo),np.log(hi)))),0)
        prods.append((f"P{len(prods)+1:04d}",f"{cat} Item {j}",cat,price))
prod = pd.DataFrame(prods,columns=["product_id","product_name","category","unit_price"])

# orders with seasonality (festive Oct-Nov peak) and growth over 2 years
days = pd.date_range("2024-01-01","2025-12-31")
base = np.linspace(1,1.6,len(days))
season = np.where(days.month.isin([10,11]),1.8,np.where(days.month.isin([12,1]),1.25,1.0))
weights = base*season; weights/=weights.sum()
n_orders = 9000
odates = rng.choice(days, n_orders, p=weights)
orders = pd.DataFrame({"order_id":[f"O{i:06d}" for i in range(1,n_orders+1)],
    "customer_id":rng.choice(cust.customer_id, n_orders),"order_date":pd.to_datetime(odates)})
orders["payment_method"] = rng.choice(["UPI","Credit Card","Debit Card","COD","Net Banking"],n_orders,p=[.38,.2,.15,.2,.07])
orders["order_status"] = rng.choice(["Delivered","Cancelled","Returned"],n_orders,p=[.88,.07,.05])
orders = orders.sort_values("order_date").reset_index(drop=True)

items=[]
catw = np.array([.22,.25,.18,.12,.1,.13])
for oid in orders.order_id:
    for _ in range(rng.choice([1,2,3,4],p=[.55,.28,.12,.05])):
        c = rng.choice(list(cats), p=catw)
        p = prod[prod.category==c].sample(1,random_state=int(rng.integers(1e9))).iloc[0]
        qty = int(rng.choice([1,2,3],p=[.8,.15,.05]))
        disc = float(rng.choice([0,0.05,0.1,0.2],p=[.5,.2,.2,.1]))
        items.append((oid,p.product_id,qty,p.unit_price,disc))
oi = pd.DataFrame(items,columns=["order_id","product_id","quantity","unit_price","discount"])

# introduce realistic data-quality issues to practise cleaning
dirty = orders.copy()
dirty.loc[rng.choice(len(dirty),60,replace=False),"payment_method"] = None
dirty.loc[rng.choice(len(dirty),40,replace=False),"order_status"] = dirty.order_status.str.lower()
dirty = pd.concat([dirty, dirty.sample(25,random_state=1)])   # duplicate rows

cust.to_csv("data/customers.csv",index=False); prod.to_csv("data/products.csv",index=False)
dirty.to_csv("data/orders_raw.csv",index=False); oi.to_csv("data/order_items.csv",index=False)
print("customers",len(cust),"products",len(prod),"orders_raw",len(dirty),"items",len(oi))
