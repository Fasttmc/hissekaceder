"""Kayan bant verisi: döviz, altın, gümüş, Brent, BIST 100 -> site/data/bant.json"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import borsapy as bp

OUT = Path(__file__).resolve().parent.parent / "site" / "data" / "bant.json"

FX = [("USD", "Dolar", "₺"), ("EUR", "Euro", "₺"), ("GBP", "Sterlin", "₺"),
      ("gram-altin", "Gram Altın", "₺"), ("ons-altin", "Ons Altın", "$"),
      ("gram-gumus", "Gümüş (gr)", "₺"), ("BRENT", "Brent", "$")]


def ch(last, ref):
    try:
        return round((float(last) / float(ref) - 1) * 100, 2) if ref else None
    except Exception:
        return None


def main():
    old = {}
    if OUT.exists():
        old = {i["kod"]: i for i in json.loads(OUT.read_text(encoding="utf-8")).get("veri", [])}
    items = []
    for code, name, unit in FX:
        try:
            c = bp.FX(code).current
            last = c.get("last")
            items.append({"kod": code, "ad": name, "birim": unit, "son": round(float(last), 4),
                          "degisim": ch(last, c.get("open"))})
        except Exception as e:
            print("hata", code, e)
            if code in old:
                items.append(old[code])
    try:
        info = bp.Index("XU100").info
        last = info.get("last") or info.get("close")
        prev = info.get("previous_close") or info.get("prev_close") or info.get("open")
        items.insert(0, {"kod": "XU100", "ad": "BIST 100", "birim": "", "son": round(float(last), 2),
                         "degisim": info.get("change_percent") or ch(last, prev)})
    except Exception as e:
        print("hata XU100", e)
        if "XU100" in old:
            items.insert(0, old["XU100"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tr = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).strftime("%d.%m.%Y %H:%M")
    OUT.write_text(json.dumps({"guncelleme": tr, "veri": items}, ensure_ascii=False), encoding="utf-8")
    print(f"{len(items)} kalem yazıldı")


if __name__ == "__main__":
    main()
