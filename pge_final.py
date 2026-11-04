"""PG&E financials 2016-2025
"""
import os
os.environ.setdefault("EDGAR_IDENTITY", "Research Script research@example.com")

import pandas as pd
from edgar import Company
from edgar.xbrl import XBRLS

OUT = os.path.dirname(os.path.abspath(__file__))

company = Company("PCG")
filings = company.get_filings(form="10-K").filter(amendments=False).head(10)
xbrls = XBRLS.from_filings(filings)

inc = xbrls.statements.income_statement(max_periods=10).to_dataframe()
cf  = xbrls.statements.cash_flow_statement(max_periods=10).to_dataframe()

def period_cols(df):
    return sorted([c for c in df.columns if c.startswith("20") and c.endswith("-12-31")])

METRICS = {
    "operating_revenues": {
        "statement": "income",
        "concepts": ["us-gaap_Revenues",
                     "us-gaap_RevenueFromContractWithCustomerExcludingAssessedTax"],
    },
    "operating_expenses": {
        "statement": "income",
        "concepts": ["us-gaap_OperatingCostsAndExpenses"],
    },
    "net_income": {
        "statement": "income",
        "concepts": ["us-gaap_ProfitLoss"],
    },
    "regulatory_accounts_net": {
        "statement": "cash_flow",
        "concepts": ["pcg_RegulatoryAssetsLiabilitiesAndBalancingAccountsNet"],
    },
}

def pull(df, concepts, pcols):
    sub = df[df["concept"].isin(concepts)].copy()
    out = {}
    for pc in pcols:
        for concept in concepts:
            row = sub[sub["concept"] == concept]
            if row.empty: continue
            v = row.iloc[0].get(pc)
            if pd.notna(v):
                out[pc] = v
                break
        else:
            out[pc] = pd.NA
    return out

rows = []
for metric, spec in METRICS.items():
    df = inc if spec["statement"] == "income" else cf
    pcols = period_cols(df)
    vals = pull(df, spec["concepts"], pcols)
    for pc, v in vals.items():
        rows.append({
            "metric": metric,
            "fiscal_year": int(pc[:4]),
            "period_end": pd.to_datetime(pc),
            "value_usd": v,
            "statement": spec["statement"],
            "source_concepts": "|".join(spec["concepts"]),
        })

tidy = pd.DataFrame(rows).sort_values(["metric", "fiscal_year"]).reset_index(drop=True)
tidy.to_parquet(f"{OUT}/pge_financials.parquet", index=False)
tidy.to_csv(f"{OUT}/pge_financials.csv", index=False)

wide = tidy.pivot(index="fiscal_year", columns="metric", values="value_usd").sort_index()
wide["operating_margin"] = (wide["operating_revenues"] - wide["operating_expenses"]) / wide["operating_revenues"]
wide["net_margin"] = wide["net_income"] / wide["operating_revenues"]
wide["reg_assets_pct_of_rev"] = wide["regulatory_accounts_net"] / wide["operating_revenues"]
wide.to_csv(f"{OUT}/pge_financials_summary.csv")

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 20)
pd.set_option("display.float_format", lambda x: f"{x:,.0f}" if pd.notna(x) and abs(x) >= 1 else (f"{x:.3f}" if pd.notna(x) else ""))

print("=== Tidy dataframe (first 20 rows) ===")
print(f"\nSaved {len(tidy)} rows to pge_financials.parquet")
print(wide)
