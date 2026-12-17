"""Loads the CSVs into an in-memory SQLite DB and runs every query in sql/queries.sql."""
import sqlite3, pandas as pd, re
con = sqlite3.connect(":memory:")
for t in ["customers","products","orders","order_items"]:
    pd.read_csv(f"data/{t}.csv").to_sql(t, con, index=False)
text = open("sql/queries.sql").read()
for block in re.split(r"(?m)^(?=-- Q\d+\.)", text)[1:]:
    title = block.splitlines()[0][3:]
    sql = "\n".join(l for l in block.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
    print("\n" + title); print(pd.read_sql(sql, con).head(8).to_string(index=False))
