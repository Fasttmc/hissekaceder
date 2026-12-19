"""Hisse Kaç Eder? - değerleme ve fırsat puanı (ağ bağlantısı gerektirmez, test edilebilir)."""
from __future__ import annotations

import math
import unicodedata


def _norm(s: str) -> str:
    s = (s or "").strip().lower()
    s = s.replace("ı", "i").replace("İ", "i")
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def _num(v):
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def pick(rows: list[tuple[str, float | None]], *keys: str, total: bool = False, exclude: tuple[str, ...] = ()):
    """Bilanço satırlarından anahtar kelimeyle değer bulur.
    total=True ise eşleşen tüm satırları toplar (örn. kısa+uzun vadeli finansal borçlar)."""
    nk = [_norm(k) for k in keys]
    ne = [_norm(e) for e in exclude]
    found = []
    for label, val in rows:
        nl = _norm(label)
        if any(k in nl for k in nk) and not any(e in nl for e in ne) and val is not None:
            if not total:
                return val
            found.append(val)
    return sum(found) if found else None


def balance_metrics(rows: list[tuple[str, float | None]]) -> dict:
    """İş Yatırım XI_29 bilanço satırlarından ana kalemler (TL)."""
    total_assets = pick(rows, "toplam varlik", "aktif toplami")
    current_assets = pick(rows, "donen varlik")
    cash = pick(rows, "nakit ve nakit benzer")
    fin_inv = pick(rows, "finansal yatirim")  # ilk eşleşme = dönen varlıklardaki
    receivables = pick(rows, "ticari alacak")
    st_liab = pick(rows, "kisa vadeli yukumluluk")
    lt_liab = pick(rows, "uzun vadeli yukumluluk")
    fin_debt = pick(rows, "finansal borc", total=True)
    equity = pick(rows, "ana ortakliga ait ozkaynak") or pick(rows, "ozkaynaklar", exclude=("toplam kaynak",))
    paid_capital = pick(rows, "odenmis sermaye")
    total_liab = None
    if st_liab is not None or lt_liab is not None:
        total_liab = (st_liab or 0) + (lt_liab or 0)
    elif total_assets is not None and equity is not None:
        total_liab = total_assets - equity
    return dict(
        total_assets=total_assets, current_assets=current_assets, cash=cash, fin_inv=fin_inv,
        receivables=receivables, total_liab=total_liab, fin_debt=fin_debt,
        equity=equity, paid_capital=paid_capital,
    )


PIYASA_ORAN = 1.0  # scan.py piyasa medyanı (PD/DD ÷ tarihsel PD/DD) ile günceller


def per_share(bm: dict, shares: float | None) -> dict:
    if not shares or shares <= 0:
        return {}
    out = {}
    eq = bm.get("equity")
    if eq is not None:
        out["defter"] = eq / shares
    ca, tl = bm.get("current_assets"), bm.get("total_liab")
    if ca is not None and tl is not None:
        out["ncav"] = (ca - tl) / shares  # Graham: dönen varlık - tüm borç
    cash = (bm.get("cash") or 0) + (bm.get("fin_inv") or 0)
    if bm.get("cash") is not None:
        out["net_nakit"] = (cash - (bm.get("fin_debt") or 0)) / shares
    return out


def _lin(x, lo, hi, pts_lo, pts_hi):
    """x, lo..hi aralığında puanı doğrusal dağıtır."""
    if x is None:
        return 0.0
    t = (x - lo) / (hi - lo)  # azalan aralıkları da doğru işler
    t = max(0.0, min(1.0, t))
    return pts_lo + (pts_hi - pts_lo) * t


def opportunity(s: dict) -> dict:
    """Fırsat puanı 0-100 + karne notu + açıklama etiketleri.
    Değer (45) + Düşüş (15) + Sağlamlık (40). Negatif özkaynak veya YİP ağır ceza."""
    tags: list[str] = []
    uyari: list[str] = []
    price = s.get("fiyat")
    pb = s.get("pddd")
    ps = s.get("hisse_basi") or {}
    if s.get("finans"):  # aracı kurum/faktoring/sigorta: kasadaki nakdin bir kısmı müşteri parası
        ps = {k: v for k, v in ps.items() if k not in ("ncav", "net_nakit")}

    # --- Değer (45) ---
    v = 0.0
    if pb is not None and pb > 0:
        v += _lin(pb, 0.3, 3.0, 30, 0)
        if pb < 1:
            tags.append(f"Defter değerinin %{round((1 - pb) * 100)} altında")
    ncav = ps.get("ncav")
    if price and ncav and ncav > 0:
        r = ncav / price
        v += _lin(r, 0.3, 1.2, 0, 15)
        if r >= 1:
            tags.append("Dönen varlıkları borçları düşünce bile fiyattan fazla")
    value = min(v, 45)

    # --- Düşüş (15): zirveden uzaklık (dolar bazlı varsa onu kullan) ---
    dd = s.get("dusus_usd") if s.get("dusus_usd") is not None else s.get("dusus")
    drop = _lin(dd, 20, 85, 0, 15) if dd is not None else 0.0
    if dd is not None and dd >= 50:
        tags.append(f"5 yıllık zirvesinin %{round(dd)} altında" + (" (dolar bazında)" if s.get("dusus_usd") is not None else ""))

    # --- Sağlamlık (40) ---
    h = 0.0
    eq = (s.get("bilanco") or {}).get("equity")
    de = s.get("borc_ozkaynak")
    if de is not None:
        h += _lin(de, 3.0, 0.3, 0, 15)
        if de > 2:
            uyari.append("Borcu özkaynağına göre yüksek")
    elif s.get("banka"):
        h += 8
    pe = s.get("fk")
    roe = s.get("roe")
    if pe is not None and pe > 0:
        h += 12
    elif roe is not None and roe > 0:
        h += 8
    else:
        uyari.append("Son 12 ayda zarar ediyor")
    if s.get("ytd_net") is not None and s["ytd_net"] < 0 and pe is not None and pe > 0:
        h -= 8
        uyari.append("Bu yıl (son bilanço dönemi) zarar ediyor; son 12 ay kârı eski bir dönemden geliyor")
    if s.get("ytd_brut") is not None and s["ytd_brut"] < 0:
        uyari.append("Brüt zarar: ürününü maliyetinin altında satıyor")
    if s.get("ytd_isl_nakit") is not None and s["ytd_isl_nakit"] < 0:
        uyari.append("Esas faaliyetinden nakit üretemiyor (işletme nakit akışı eksi)")
    if s.get("toparlanma"):
        tags.append("Toparlanma işareti: son çeyrek bir öncekinden daha iyi")
    ha = s.get("halka_aciklik")
    if ha is not None and 0 < ha < 15:
        uyari.append(f"Halka açıklık düşük (%{round(ha)}): işlem hacmi az, alıp satması zor olabilir")
    if s.get("finans"):
        tags.append("Finans şirketi: nakit ve dönen varlık rakamları müşteri parası içerebilir")
    nn = ps.get("net_nakit")
    if nn is not None and nn > 0:
        h += 8
        tags.append("Net nakit pozisyonunda (nakdi borcundan fazla)")
    hpb = s.get("pddd_tarihsel")
    # Piyasa genel olarak düştüğünde herkes geçmişinin altındadır; sadece piyasadan da çok sapanı işaretle
    if pb is not None and pb > 0 and hpb and hpb > 0 and pb / hpb < PIYASA_ORAN * 0.3:
        uyari.append("PD/DD, piyasanın geneline göre bile kendi geçmişinin çok altında: bilançoda yeniden değerleme ya da veri hatası olabilir, KAP'tan kontrol edin")
    if pb is not None and pb > 0 and hpb and hpb > 0 and pb < hpb * 0.7:
        h += 5
        tags.append("Kendi tarihsel PD/DD ortalamasının belirgin altında")
    health = min(h, 40)

    score = value + drop + health
    risk = list(uyari)
    if eq is not None and eq <= 0:
        score *= 0.2
        risk.append("Özkaynağı eksi (borcu varlığından fazla)")
    if pb is not None and pb <= 0:
        score *= 0.3
    zararda = not ((pe is not None and pe > 0) or (roe is not None and roe > 0))
    if zararda:
        score *= 0.8
    if s.get("yip"):
        score *= 0.5
        risk.append("Yakın İzleme Pazarı'nda (yüksek risk)")
    # Her risk uyarısı puanı düşürür; uyarısı olan hisse A notu alamaz (en fazla 74 = B)
    if risk:
        score *= 0.85 ** len(risk)
        score = min(score, 74)
    score = round(max(0, min(100, score)))
    grade = "A" if score >= 75 else "B" if score >= 60 else "C" if score >= 45 else "D" if score >= 30 else "F"
    return {"puan": score, "not": grade, "deger": round(value), "dusus_p": round(drop),
            "saglam": round(health), "etiketler": tags, "riskler": risk}


def bedelsiz_potansiyel(bm: dict) -> float | None:
    eq, cap = bm.get("equity"), bm.get("paid_capital")
    if eq and cap and cap > 0:
        return eq / cap
    return None
