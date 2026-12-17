# Power BI Dashboard: build steps

You build the `.pbix` yourself (this is the practice). Save it as `powerbi/ecommerce_dashboard.pbix`
and add a screenshot to `outputs/` for the README.

## 1. Load data
Get Data > Text/CSV: `data/customers.csv`, `data/products.csv`, `data/orders_raw.csv`, `data/order_items.csv`.

## 2. Clean in Power Query (Transform Data)
- `orders_raw`: Remove Duplicates, Replace Errors/Nulls in `payment_method` with "Unknown", Format > Capitalize Each Word on `order_status`, set `order_date` to Date type.
- Set `unit_price`, `discount`, `quantity` to numeric types.

## 3. Data model (Model view)
Star schema, one-to-many, single direction:
`customers[customer_id]` -> `orders[customer_id]`, `orders[order_id]` -> `order_items[order_id]`, `products[product_id]` -> `order_items[product_id]`.
Create a Date table: `Date = CALENDAR(DATE(2024,1,1), DATE(2025,12,31))`, relate `Date[Date]` to `orders[order_date]`.

## 4. DAX measures
```
Line Revenue = SUMX(order_items, order_items[quantity] * order_items[unit_price] * (1 - order_items[discount]))
Revenue (Delivered) = CALCULATE([Line Revenue], orders[order_status] = "Delivered")
Total Orders = DISTINCTCOUNT(orders[order_id])
Delivered Orders = CALCULATE([Total Orders], orders[order_status] = "Delivered")
Avg Order Value = DIVIDE([Revenue (Delivered)], [Delivered Orders])
Cancellation Rate = DIVIDE(CALCULATE([Total Orders], orders[order_status] = "Cancelled"), [Total Orders])
Revenue LM = CALCULATE([Revenue (Delivered)], DATEADD('Date'[Date], -1, MONTH))
MoM Growth % = DIVIDE([Revenue (Delivered)] - [Revenue LM], [Revenue LM])
```

## 5. Report page layout
- KPI cards: Revenue (Delivered), Delivered Orders, Avg Order Value, Cancellation Rate.
- Line chart: Revenue by Month. Bar chart: Revenue by Category. Map or bar: Revenue by Region.
- Table: Top 10 products. Slicers: Year, Region, Category.

## 6. Check your numbers
Revenue (Delivered) must equal `outputs/kpis.csv`. If it doesn't, your model or filters are wrong.
