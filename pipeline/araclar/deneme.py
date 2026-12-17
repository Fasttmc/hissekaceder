import borsapy as bp, sys
for s in sys.argv[1:]:
    t = bp.Ticker(s)
    for ad, df in (("GELIR", t.get_income_stmt(quarterly=True)), ("NAKIT", t.get_cashflow(quarterly=True))):
        print(ad, s, len(df.index), list(df.columns))
        for i in df.index:
            if any(k in str(i) for k in ("Satış", "Brüt", "Faaliyet", "Dönem", "DÖNEM", "FAVÖK", "Esas", "Nakit Akış", "İşletme")):
                v = df.loc[i]
                v = v.iloc[0] if hasattr(v, "ndim") and v.ndim > 1 else v
                print("  ", repr(i), [float(x) if x == x else None for x in list(v)[:8]])
