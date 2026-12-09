"""Önizleme için UYDURMA örnek veri üretir (meta.ornek=true). Gerçek tarama bunun üstüne yazar."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from score import opportunity  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "site" / "data"
random.seed(7)
AD = ["Örnek Çimento", "Deneme Tekstil", "Hayali Gıda", "Model Enerji", "Taslak Holding", "Prova Demir Çelik",
      "Kurgu GYO", "Misal Kimya", "Numune Otomotiv", "Temsili Şeker", "Varsayım Cam", "Tasarı İnşaat",
      "Örnek Kağıt", "Demo Lojistik", "Simülasyon Tarım", "Hayal Turizm", "Örnek Madencilik", "Prototip Yazılım"]
SEK = ["Çimento", "Tekstil", "Gıda", "Enerji", "Holding", "Metal", "GYO", "Kimya", "Otomotiv", "Gıda", "Cam",
       "İnşaat", "Kağıt", "Ulaştırma", "Tarım", "Turizm", "Madencilik", "Teknoloji"]


def main():
    (OUT / "h").mkdir(parents=True, exist_ok=True)
    rows = []
    for i, (ad, sek) in enumerate(zip(AD, SEK)):
        kod = "ORN" + chr(65 + i) + chr(65 + (i * 7) % 26)
        fiyat = round(random.uniform(0.8, 60), 2)
        pb = round(random.uniform(0.2, 3.5), 2)
        defter = fiyat / pb
        eq_neg = i == 5
        s = {"kod": kod, "ad": ad + " A.Ş. (örnek)", "sektor": sek, "fiyat": fiyat, "pd_mn": round(random.uniform(300, 40000)),
             "pddd": -0.5 if eq_neg else pb, "fk": random.choice([round(random.uniform(3, 30), 1), -4.0]),
             "roe": round(random.uniform(-10, 40), 1), "dusus": round(random.uniform(5, 92), 1),
             "dusus_usd": round(random.uniform(10, 95), 1), "borc_ozkaynak": round(random.uniform(0.1, 4), 2),
             "pddd_tarihsel": round(random.uniform(0.6, 3), 2), "yip": i == 9, "banka": False,
             "bilanco": {"equity": -1 if eq_neg else 1}, "bedelsiz_kat": round(random.uniform(1, 40), 1), "donem": "2026/9",
             "hisse_basi": {"defter": None if eq_neg else round(defter, 2), "ncav": round(defter * random.uniform(-0.3, 0.9), 2),
                            "net_nakit": round(defter * random.uniform(-0.5, 0.5), 2)}}
        s.update(opportunity(s))
        p, seri = fiyat * random.uniform(2, 8), []
        for w in range(260):
            p = max(0.2, p * (1 + random.gauss(-0.003, 0.05)))
            seri.append([f"2021-12-{(w % 28) + 1:02d}" if w < 1 else f"W{w}", round(p, 2)])
        seri[-1][1] = fiyat
        seri[0][0], seri[-1][0] = "2021-12-10", "2026-12-07"
        (OUT / "h" / f"{kod}.json").write_text(json.dumps({**s, "seri": seri}, ensure_ascii=False), encoding="utf-8")
        hb = s["hisse_basi"]
        rows.append({k: s.get(k) for k in ["kod", "ad", "sektor", "fiyat", "pd_mn", "pddd", "fk", "roe", "dusus", "dusus_usd",
                                           "borc_ozkaynak", "bedelsiz_kat", "yip", "banka", "puan", "not", "etiketler", "riskler"]}
                    | {"defter": hb["defter"], "ncav": hb["ncav"], "net_nakit": hb["net_nakit"]})
    rows.sort(key=lambda x: x["puan"], reverse=True)
    (OUT / "hisseler.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    (OUT / "meta.json").write_text(json.dumps({"guncelleme": "örnek veri", "hisse": len(rows), "ornek": True}), encoding="utf-8")
    bant = [{"kod": "XU100", "ad": "BIST 100", "birim": "", "son": 10234.5, "degisim": 1.2},
            {"kod": "USD", "ad": "Dolar", "birim": "₺", "son": 42.1234, "degisim": 0.15},
            {"kod": "EUR", "ad": "Euro", "birim": "₺", "son": 48.9, "degisim": -0.2},
            {"kod": "gram-altin", "ad": "Gram Altın", "birim": "₺", "son": 5650, "degisim": 0.8},
            {"kod": "BRENT", "ad": "Brent", "birim": "$", "son": 64.2, "degisim": -1.1}]
    (OUT / "bant.json").write_text(json.dumps({"guncelleme": "örnek", "veri": bant}, ensure_ascii=False), encoding="utf-8")
    print(len(rows), "örnek hisse yazıldı")


if __name__ == "__main__":
    main()
