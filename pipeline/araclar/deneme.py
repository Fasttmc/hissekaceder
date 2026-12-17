import borsapy as bp, sys
for s in sys.argv[1:]:
    t = bp.Ticker(s)
    df = t.get_income_stmt(quarterly=True)
    print(s, list(df.columns)[:8])
    for i in df.index[:60]:
        print("  ", repr(i), [df.loc[i, c] for c in list(df.columns)[:6]])
    cf = t.get_cashflow(quarterly=True)
    print("CF", list(cf.columns)[:6])
    for i in cf.index[:12]:
        print("  ", repr(i), [cf.loc[i, c] for c in list(cf.columns)[:6]])
