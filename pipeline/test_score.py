from score import _lin, balance_metrics, opportunity, per_share

ROWS = [("TOPLAM VARLIKLAR", 1000.0), ("Dönen Varlıklar", 600.0), ("  Nakit ve Nakit Benzerleri", 200.0),
        ("  Finansal Yatırımlar", 50.0), ("Kısa Vadeli Yükümlülükler", 150.0), ("  Finansal Borçlar", 80.0),
        ("Uzun Vadeli Yükümlülükler", 100.0), ("  Finansal Borçlar", 40.0), ("Özkaynaklar", 750.0),
        ("  Ana Ortaklığa Ait Özkaynaklar", 740.0), ("  Ödenmiş Sermaye", 100.0)]


def test_lin_both_directions():
    assert _lin(1.65, 3.0, 0.3, 0, 15) == 7.5
    assert _lin(0.1, 3.0, 0.3, 0, 15) == 15
    assert _lin(5, 3.0, 0.3, 0, 15) == 0
    assert _lin(0.3, 0.3, 3.0, 30, 0) == 30


def test_balance_and_per_share():
    bm = balance_metrics(ROWS)
    assert bm["equity"] == 740 and bm["total_liab"] == 250 and bm["fin_debt"] == 120
    ps = per_share(bm, 100)
    assert ps == {"defter": 7.4, "ncav": 3.5, "net_nakit": 1.3}


def test_cheap_healthy_beats_broken():
    bm = balance_metrics(ROWS)
    good = opportunity({"fiyat": 2, "pddd": 0.27, "fk": 5, "dusus_usd": 90, "bilanco": bm,
                        "hisse_basi": per_share(bm, 100), "borc_ozkaynak": 0.34, "pddd_tarihsel": 0.5})
    bad = opportunity({"fiyat": 2, "pddd": -1, "fk": -3, "dusus": 90, "bilanco": {"equity": -5},
                       "hisse_basi": {}, "borc_ozkaynak": None, "yip": True, "pddd_tarihsel": 1})
    assert good["puan"] >= 90 and good["not"] == "A"
    assert bad["puan"] < 10 and bad["riskler"]
    assert not any("tarihsel" in t for t in bad["etiketler"])
    assert "Son 12 ayda zarar ediyor" in bad["riskler"] and "Son 12 ayda zarar ediyor" not in bad["etiketler"]
