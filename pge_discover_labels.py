"""Discover what line items PG&E reports in its 10-K XBRL filings.

This is the exploratory script used to find the specific labels/concepts
to extract. Run it to see every label on each financial statement + the
XBRL concept tag behind it (us-gaap_* = standard taxonomy, pcg_* = PG&E's
own extension).

For another utility, just change the ticker — e.g. "EIX" (Edison / SCE),
"SRE" (Sempra), "D" (Dominion).
"""
import os
os.environ.setdefault("EDGAR_IDENTITY", "Research Script research@example.com")

import pandas as pd
from edgar import Company
from edgar.xbrl import XBRLS

OUT = os.path.dirname(os.path.abspath(__file__))

TICKER = "PCG"
N_YEARS = 10

company = Company(TICKER)
print(f"{company.name}  CIK={company.cik}")

filings = company.get_filings(form="10-K").filter(amendments=False).head(N_YEARS)
print(f"{len(filings)} 10-K filings:")
for f in filings:
    print(f"  {f.filing_date}  acc={f.accession_no}  period={f.period_of_report}")

xbrls = XBRLS.from_filings(filings)

# ---------------- Pull each statement as a dataframe ----------------
inc = xbrls.statements.income_statement(max_periods=N_YEARS).to_dataframe()
cf  = xbrls.statements.cash_flow_statement(max_periods=N_YEARS).to_dataframe()
bs  = xbrls.statements.balance_sheet(max_periods=N_YEARS).to_dataframe()

inc.to_csv(f"{OUT}/pge_income_raw.csv", index=False)
cf.to_csv(f"{OUT}/pge_cashflow_raw.csv", index=False)
bs.to_csv(f"{OUT}/pge_balance_raw.csv", index=False)

# ---------------- Print every label with its XBRL concept ----------------
def dump_labels(df, statement_name):
    print(f"\n{'=' * 70}\n{statement_name}  ({len(df)} rows)\n{'=' * 70}")
    keep = df[["label", "concept", "standard_concept"]].drop_duplicates()
    for _, r in keep.iterrows():
        label = (r["label"] or "")[:70]
        concept = r["concept"] or ""
        std = r["standard_concept"] or ""
        print(f"  {label:<72}  {concept:<70}  {std}")

dump_labels(inc, "INCOME STATEMENT")
dump_labels(cf,  "CASH FLOW STATEMENT")
dump_labels(bs,  "BALANCE SHEET")

# ---------------- Example: grep for a topic across all three ----------------
print(f"\n{'=' * 70}\nTopic search: 'regulatory' or 'balancing'\n{'=' * 70}")
for name, df in [("income", inc), ("cashflow", cf), ("balance", bs)]:
    mask = df["label"].str.contains("regulatory|balancing", case=False, na=False)
    hits = df[mask][["label", "concept"]].drop_duplicates()
    if not hits.empty:
        print(f"\n[{name}]")
        for _, r in hits.iterrows():
            print(f"  {r['label']}  --  {r['concept']}")
