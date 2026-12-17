"""E-Commerce Sales & Orders Analytics: cleaning, KPIs, charts and Excel report."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

# 1. LOAD + CLEAN ---------------------------------------------------------
orders = pd.read_csv("data/orders_raw.csv", parse_dates=["order_date"])
items = pd.read_csv("data/order_items.csv"); cust = pd.read_csv("data/customers.csv")
prod = pd.read_csv("data/products.csv")
print("Raw orders:", len(orders))
orders = orders.drop_duplicates()
orders["order_status"] = orders["order_status"].str.title()
orders["payment_method"] = orders["payment_method"].fillna("Unknown")
orders.to_csv("data/orders.csv", index=False)
print("Clean orders:", len(orders), "| missing payment filled as 'Unknown'")

# 2. BUILD FACT TABLE -----------------------------------------------------
f = (items.merge(orders, on="order_id").merge(cust[["customer_id","region","city"]], on="customer_id")
          .merge(prod[["product_id","product_name","category"]], on="product_id"))
f["line_revenue"] = (f.quantity * f.unit_price * (1 - f.discount)).round(2)
f["month"] = f.order_date.dt.to_period("M").astype(str)
f["year"] = f.order_date.dt.year
f.to_csv("outputs/fact_sales_clean.csv", index=False)
d = f[f.order_status == "Delivered"]            # revenue counted on delivered orders only

# 3. KPIs -----------------------------------------------------------------
total_orders = orders.order_id.nunique()
kpi = {
 "Total Revenue (Delivered)": d.line_revenue.sum(),
 "Total Orders": total_orders,
 "Delivered Orders": d.order_id.nunique(),
 "Average Order Value": d.groupby("order_id").line_revenue.sum().mean(),
 "Cancellation Rate %": (orders.order_status.eq("Cancelled").mean()*100),
 "Return Rate %": (orders.order_status.eq("Returned").mean()*100),
 "Repeat Customer Rate %": (orders.groupby("customer_id").order_id.nunique().gt(1).mean()*100),
}
pd.Series(kpi).round(2).to_csv("outputs/kpis.csv", header=["value"])
print(pd.Series(kpi).round(2).to_string())

monthly = d.groupby("month").agg(revenue=("line_revenue","sum"), orders=("order_id","nunique")).reset_index()
monthly["mom_growth_%"] = (monthly.revenue.pct_change()*100).round(1)
by_cat = d.groupby("category").line_revenue.sum().sort_values(ascending=False).reset_index()
by_region = d.groupby("region").line_revenue.sum().sort_values(ascending=False).reset_index()
by_pay = orders.groupby("payment_method").order_id.count().sort_values(ascending=False).reset_index(name="orders")
top_prod = d.groupby(["product_name","category"]).line_revenue.sum().nlargest(10).reset_index()
cancel_cat = (f.assign(c=f.order_status.eq("Cancelled")).groupby("category").c.mean()*100).round(2).reset_index(name="cancel_rate_%")
for n,x in [("monthly",monthly),("by_category",by_cat),("by_region",by_region),("by_payment",by_pay),("top10_products",top_prod),("cancel_by_category",cancel_cat)]:
    x.to_csv(f"outputs/{n}.csv", index=False)

# 4. CHARTS ---------------------------------------------------------------
fig, ax = plt.subplots(2,2, figsize=(13,8))
ax[0,0].plot(monthly.month, monthly.revenue/1e5, marker="o"); ax[0,0].set_title("Monthly Revenue (₹ lakh)")
ax[0,0].tick_params(axis="x", rotation=90, labelsize=7)
ax[0,1].barh(by_cat.category, by_cat.line_revenue/1e5); ax[0,1].set_title("Revenue by Category (₹ lakh)"); ax[0,1].invert_yaxis()
ax[1,0].bar(by_region.region, by_region.line_revenue/1e5); ax[1,0].set_title("Revenue by Region (₹ lakh)")
ax[1,1].pie(by_pay.orders, labels=by_pay.payment_method, autopct="%1.0f%%"); ax[1,1].set_title("Orders by Payment Method")
plt.tight_layout(); plt.savefig("outputs/dashboard_overview.png", dpi=120)

# 5. EXCEL REPORT (live formulas so it recalculates) ---------------------
wb = Workbook(); hdr = PatternFill("solid", fgColor="1F4E78"); hf = Font(bold=True, color="FFFFFF")
ws = wb.active; ws.title = "Sales_Data"
cols = ["order_id","order_date","month","region","city","category","product_name","quantity","unit_price","discount","line_revenue","order_status"]
ws.append(cols)
for r in f[cols].itertuples(index=False):
    ws.append([x.strftime("%Y-%m-%d") if isinstance(x,pd.Timestamp) else x for x in r])
N = ws.max_row
for c in ws[1]: c.fill, c.font = hdr, hf
ws.freeze_panes = "A2"
for i,w in enumerate([11,12,9,8,12,15,20,9,10,9,13,12],1): ws.column_dimensions[get_column_letter(i)].width = w

s = wb.create_sheet("Summary")
s["A1"], s["A1"].font = "KPI Summary (Delivered orders only)", Font(bold=True, size=13)
s["A3"], s["B3"] = "Total Revenue", f'=SUMIFS(Sales_Data!K2:K{N},Sales_Data!L2:L{N},"Delivered")'
s["A4"], s["B4"] = "Units Sold", f'=SUMIFS(Sales_Data!H2:H{N},Sales_Data!L2:L{N},"Delivered")'
s["A5"], s["B5"] = "Delivered Line Items", f'=COUNTIFS(Sales_Data!L2:L{N},"Delivered")'
s["B3"].number_format = "#,##0"
def block(r0, title, keys, col):
    s.cell(r0,1,title).font = Font(bold=True)
    for j,h in enumerate([title.split(" by ")[-1],"Revenue","Share %"]):
        c = s.cell(r0+1,1+j,h); c.fill, c.font = hdr, hf
    for i,k in enumerate(keys):
        r = r0+2+i; s.cell(r,1,k)
        s.cell(r,2,f'=SUMIFS(Sales_Data!$K$2:$K${N},Sales_Data!${col}$2:${col}${N},A{r},Sales_Data!$L$2:$L${N},"Delivered")').number_format="#,##0"
        s.cell(r,3,f"=B{r}/$B$3*100").number_format="0.0"
    return r0+2+len(keys)+1
nr = block(7,"Revenue by Category", list(by_cat.category),"F")
nr = block(nr,"Revenue by Region", list(by_region.region),"D")
nr = block(nr,"Revenue by Month", list(monthly.month),"C")
s.column_dimensions["A"].width = 26; s.column_dimensions["B"].width = 16; s.column_dimensions["C"].width = 10
wb.save("outputs/ecommerce_sales_report.xlsx"); print("Saved outputs. Rows in fact table:", len(f))
