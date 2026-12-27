"""Günlük tam tarama: tüm BIST hisseleri -> site/data/*.json
Çalıştırma: python pipeline/scan.py [--limit N] [--fin-yenile]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import borsapy as bp
import pandas as pd
from borsapy._providers.isyatirim_screener import get_screener_provider
from borsapy._providers.kap import get_kap_provider

sys.path.insert(0, str(Path(__file__).parent))
from score import _num, balance_metrics, bedelsiz_potansiyel, opportunity, per_share  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data"
CACHE = ROOT / "pipeline" / "cache" / "fin"
FIN_MAX_AGE_DAYS = 7
KAP_BUTCE = [150]  # bir çalıştırmada en fazla bu kadar KAP sorgusu (yavaş/limitli)
import threading
_kap_kilit = threading.Lock()

# İş Yatırım tarama kriter kodları
CRIT = {"fiyat": "7", "pd_mn": "8", "pd_usd_mn": "9", "halka_aciklik": "11", "fk": "28",
        "pddd": "30", "roe": "422", "net_marj": "119", "pddd_tarihsel": "127", "yil_getiri": "20"}
WIDE = {"7": (0, 10_000_000), "8": (0, 100_000_000), "9": (0, 10_000_000), "11": (0, 100),
        "28": (-100_000, 100_000), "30": (-10_000, 100_000), "422": (-10_000, 10_000),
        "119": (-10_000, 10_000), "127": (-10_000, 100_000), "20": (-1_000, 100_000)}


def tr_title(t: str) -> str:
    low = t.replace("I", "ı").replace("İ", "i").lower()
    return " ".join(w[:1].replace("i", "İ").replace("ı", "I").upper() + w[1:] for w in low.split())


def log(*a):
    print(dt.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def _val(row: dict, cid: str):
    for k, v in row.items():
        if k == f"criteria_{cid}" or k.endswith(f"_{cid}") or k == cid:
            return _num(v)
    return None


def screener_all() -> dict[str, dict]:
    """Her kriter ayrı sorgulanır: tek sorguda bir kriteri eksik olan hisse listeden düşüyordu."""
    prov = get_screener_provider()
    out: dict[str, dict] = {}
    for name, cid in [("fiyat", "7")] + [(n, c) for n, c in CRIT.items() if c != "7"]:
        lo, hi = WIDE[cid]
        rows = None
        for deneme in range(3):
            try:
                rows = prov.screen(criterias=[[cid, str(lo), str(hi), "False"]])
                break
            except Exception as e:
                log("kriter alınamadı", name, f"deneme {deneme + 1}", e)
                time.sleep(10 * (deneme + 1))
        if rows is None:
            continue
        for r in rows:
            sym = (r.get("symbol") or "").strip().upper()
            if not sym or (name != "fiyat" and sym not in out):
                continue
            d = out.setdefault(sym, {"kod": sym, "ad": r.get("name", ""), **{k: None for k in CRIT}})
            d[name] = _val(r, cid)
        log(f"kriter {name}: {len(rows)} satır")
    # sektör bilgisi: her sektör için ayrı tarama
    try:
        secs = prov.get_sectors()
        log("sektör örneği:", secs[:2])
        for sec in secs:
            sname = sec.get("name") or sec.get("label") or sec.get("value")
            sval = sec.get("value") or sec.get("id") or sname
            if not sname:
                continue
            try:
                for r in prov.screen(criterias=[["7", "0", "10000000", "False"]], sector=str(sval)):
                    sym = (r.get("symbol") or "").upper()
                    if sym in out:
                        out[sym]["sektor"] = sname
            except Exception:
                pass
    except Exception as e:
        log("sektör alınamadı:", e)
    return out


def yip_list() -> set[str]:
    f = ROOT / "pipeline" / "yip.txt"
    s = set()
    if f.exists():
        s |= {l.strip().upper() for l in f.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
    try:  # endeks listesinde Yakın İzleme varsa otomatik al
        prov = get_screener_provider()
        for ix in prov.get_indices():
            nm = str(ix.get("name") or ix.get("label") or "")
            if "İZLEME" in nm.upper() or "IZLEME" in nm.upper():
                for r in prov.screen(criterias=[["7", "0", "10000000", "False"]], index=str(ix.get("value") or nm)):
                    s.add((r.get("symbol") or "").upper())
    except Exception:
        pass
    return s


CEYREK_SATIR = {"satis": "Satış Gelirleri", "brut": "Ticari Faaliyetlerden Brüt Kar (Zarar)",
                "faaliyet": "Net Faaliyet Kar/Zararı", "net": "Dönem Net Kar/Zararı",
                "isl_nakit": "İşletme Faaliyetlerinden Kaynaklanan Net Nakit"}


def ceyreklik(df) -> dict | None:
    """İş Yatırım mali tablosu yıl içi kümülatiftir (Q3 = 9 ay). Tek tek çeyreklere çevirir.
    Dönüş: {donem:[yeni→eski], <alan>:[tek çeyrek], <alan>_kum: son dönemin yıl içi toplamı}"""
    if df is None or df.empty:
        return None
    cols = [str(c) for c in df.columns][:6]
    ad = {str(i).strip(): i for i in reversed(list(df.index))}  # aynı ad varsa ilkini al
    out = {"donem": cols}
    for k, satir in CEYREK_SATIR.items():
        i = ad.get(satir)
        if i is None:
            continue
        v = df.loc[i]
        v = v.iloc[0] if getattr(v, "ndim", 1) > 1 else v
        kum = [_num(x) for x in list(v)[:6]]
        tek = []
        for j, c in enumerate(cols):
            yil, q = c[:4], c[-1]
            if kum[j] is None:
                tek.append(None)
            elif q == "1":
                tek.append(kum[j])
            elif j + 1 < len(cols) and cols[j + 1][:4] == yil and kum[j + 1] is not None:
                tek.append(kum[j] - kum[j + 1])
            else:
                tek.append(None)
        out[k] = tek
        out[k + "_kum"] = kum[0]
    return out


BORC_PAZAR = ("KESIN ALIM", "BORCLANMA", "YAPILANDIRILMIS", "TAHVIL")


def _borc_pazari(m) -> bool:
    u = (m or "").upper().replace("İ", "I").replace("Ç", "C").replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U").replace("Ö", "O")
    return any(k in u for k in BORC_PAZAR)


def kap_detay(sym: str) -> dict:
    """KAP şirket sayfası: sektör ve HİSSENİN pazarı. Tahvili olan şirketlerde ilk pazar bağlantısı
    tahvil pazarı olabildiği için borçlanma araçları pazarlarını atlar."""
    import re
    p = get_kap_provider()
    oid = p.get_member_oid(sym)
    if not oid:
        return {}
    html = p._client.get(f"{p.COMPANY_INFO_URL}/{oid}", timeout=15).text
    sek = re.search(r'href="/tr/Sektorler\?sector=[^"]*">([^<]+)</a>', html)
    pazarlar = [m.strip() for m in re.findall(r'href="/tr/Pazarlar\?market=[^"]*">([^<]+)</a>', html)]
    hisse = [m for m in pazarlar if not _borc_pazari(m)]
    return {"sector": sek.group(1).strip() if sek else None, "market": (hisse or [None])[0]}


def financials(sym: str, refresh: bool) -> dict | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{sym}.json"
    if f.exists() and not refresh:
        c = json.loads(f.read_text(encoding="utf-8"))
        age = (dt.date.today() - dt.date.fromisoformat(c["tarih"])).days
        if age < FIN_MAX_AGE_DAYS and ((c.get("pazar") and not _borc_pazari(c.get("pazar"))) or KAP_BUTCE[0] <= 0) and ("ceyrek" in c or c.get("banka")):
            return c
    t = bp.Ticker(sym)
    banka = False
    try:
        df = t.get_balance_sheet(quarterly=True)
    except Exception:
        df = t.get_balance_sheet(quarterly=True, financial_group="UFRS")
        banka = True
    # en güncel dolu dönem sütunu
    col = None
    for c in df.columns:
        if df[c].notna().sum() > 5:
            col = c
            break
    if col is None:
        return None
    rows = [(str(i), _num(v)) for i, v in df[col].items()]
    bm = balance_metrics(rows) if not banka else {"equity": None}
    res = {"tarih": dt.date.today().isoformat(), "donem": str(col), "banka": banka, "bilanco": bm}
    if not banka:
        try:
            res["ceyrek"] = ceyreklik(t.get_income_stmt(quarterly=True))
        except Exception:
            res["ceyrek"] = None
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    izin = False
    if old.get("pazar") and not _borc_pazari(old.get("pazar")):
        res["sektor"], res["pazar"] = old.get("sektor"), old["pazar"]
    else:
        with _kap_kilit:
            izin = KAP_BUTCE[0] > 0
            KAP_BUTCE[0] -= 1
    for deneme in range(3 if izin else 0):  # KAP: sektör ve pazar (Yıldız / Ana / Alt / Yakın İzleme)
        try:
            k = kap_detay(sym) or {}
            if k.get("market") or k.get("sector"):
                res["sektor"], res["pazar"] = k.get("sector") or None, k.get("market") or None
                break
        except Exception:
            pass
        time.sleep(2 + 3 * deneme)
    f.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    return res


def usd_series():
    try:
        h = bp.FX("USD").history(period="5y", interval="1wk")
        return h["Close"]
    except Exception as e:
        log("USD geçmişi alınamadı:", e)
        return None


BOL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", "bolunme")


def bolunmeler(sym: str) -> list:
    """İş Yatırım sermaye artırımı geçmişi (7 gün önbellek): [[tarih, bedelsiz%, bedelli%], ...]"""
    os.makedirs(BOL_DIR, exist_ok=True)
    yol = os.path.join(BOL_DIR, f"{sym}.json")
    try:
        c = json.load(open(yol))
        if (dt.date.today() - dt.date.fromisoformat(c["tarih"])).days < 7:
            return c["liste"]
    except Exception:
        pass
    liste = []
    for _ in range(2):
        try:
            df = bp.Ticker(sym).splits
            for d, r in (df.iterrows() if df is not None else []):
                b = float(r.get("BonusFromCapital") or 0) + float(r.get("BonusFromDividend") or 0)
                rb = float(r.get("RightsIssue") or 0)
                if b > 0 or rb > 0:
                    liste.append([pd.Timestamp(d).strftime("%Y-%m-%d"), b, rb])
            json.dump({"tarih": dt.date.today().isoformat(), "liste": liste}, open(yol, "w"))
            return liste
        except Exception:
            time.sleep(1)
    return liste


def bolunme_duzelt(close: pd.Series, liste: list):
    """Bölünmeden önceki fiyatları teorik bölünme oranına böler. Seri zaten düzeltilmişse (tarihte sıçrama yoksa) dokunmaz."""
    close = close.copy()
    idx = pd.to_datetime(close.index).tz_localize(None).normalize()
    olaylar = []
    for d, b, rb in liste:
        t = pd.Timestamp(d)
        once, sonra = close[idx < t], close[idx >= t]
        if once.empty or sonra.empty:
            continue
        p = float(once.iloc[-1])
        teorik = (p + rb / 100 * 1.0) / (1 + (b + rb) / 100)
        k = p / teorik
        if k < 1.05:
            continue
        sicrama = p / float(sonra.iloc[0])
        if sicrama > 1 + (k - 1) * 0.5:  # fiyatta bölünme kadar düşüş var: düzeltilmemiş
            close[idx < t] = close[idx < t] / k
            olaylar.append([d, round(k, 2)])
    return close, olaylar


def history(sym: str, usd):
    h = bp.Ticker(sym).history(period="5y", interval="1wk")
    if h is None or h.empty:
        return None
    close = h["Close"].dropna()
    gecmis = bolunmeler(sym)
    close, bol = bolunme_duzelt(close, gecmis)
    out = {"seri": [[d.strftime("%Y-%m-%d"), round(float(v), 4)] for d, v in close.items()]}
    last = float(close.iloc[-1])
    out["bolunme"] = bol
    out["bolunme_gecmis"] = gecmis
    out["zirve"] = float(close.max())
    out["dusus"] = round((1 - last / out["zirve"]) * 100, 1) if out["zirve"] else None
    if usd is not None:
        try:
            c2 = close.copy()
            c2.index = pd.to_datetime(c2.index).tz_localize(None).normalize()
            u = usd.copy()
            u.index = pd.to_datetime(u.index).tz_localize(None).normalize()
            u = u[~u.index.duplicated()].sort_index()
            u = u.reindex(c2.index, method="nearest")
            cu = (c2 / u).dropna()
            out["dusus_usd"] = round((1 - float(cu.iloc[-1]) / float(cu.max())) * 100, 1)
        except Exception as e:
            log("dolar bazlı düşüş hesaplanamadı", sym, e)
    return out


def process(sym: str, base: dict, usd, refresh: bool, yip: set[str]) -> dict:
    s = dict(base)
    s["yip"] = sym in yip
    s.update(opportunity({}))  # yer tutucu
    try:
        fin = financials(sym, refresh)
    except Exception as e:
        fin = None
        s["hata_bilanco"] = str(e)[:120]
    if fin:
        s["banka"] = fin.get("banka", False)
        ad_u = (s.get("ad") or "").upper().replace("İ", "I")
        s["finans"] = bool(not s["banka"] and any(k in ad_u for k in ("MENKUL", "FAKTORING", "FINANSAL KIRALAMA", "SIGORTA", "EMEKLILIK", "VARLIK YONETIM")))
        s["donem"] = fin.get("donem")
        s["bilanco"] = fin["bilanco"]
        cy = fin.get("ceyrek")
        if cy:
            s["ceyrek"] = cy
            s["ytd_net"], s["ytd_brut"], s["ytd_isl_nakit"] = cy.get("net_kum"), cy.get("brut_kum"), cy.get("isl_nakit_kum")
            n, st = cy.get("net") or [], cy.get("satis") or []
            if len(n) >= 2 and n[0] is not None and n[1] is not None:
                iyilesme = n[0] > n[1] and (n[0] > 0 or n[0] > n[1] * 0.5)
                satis_ok = not (len(st) >= 2 and st[0] and st[1]) or st[0] >= st[1] * 0.9
                s["toparlanma"] = bool(iyilesme and satis_ok and (cy.get("brut") or [0])[0] and cy["brut"][0] > 0)
        if fin.get("sektor"):
            s["sektor"] = tr_title(fin["sektor"])
        if fin.get("pazar"):
            s["pazar"] = tr_title(fin["pazar"])
            pz = fin["pazar"].upper().replace("İ", "I").replace("Ö", "O")
            if "IZLEME" in pz or "ONCESI" in pz or "GOZALTI" in pz:  # YİP, Piyasa Öncesi İşlem Platformu, Gözaltı: yüksek risk
                s["yip"] = True
    try:
        hi = history(sym, usd)
    except Exception as e:
        hi = None
        s["hata_fiyat"] = str(e)[:120]
    seri = None
    if hi:
        seri = hi.pop("seri")
        s.update(hi)
    price = s.get("fiyat")
    shares = (s["pd_mn"] * 1e6 / price) if (s.get("pd_mn") and price) else None
    s["hisse_sayisi"] = shares
    bm = s.get("bilanco") or {}
    s["hisse_basi"] = per_share(bm, shares)
    eq, fd = bm.get("equity"), bm.get("fin_debt")
    s["borc_ozkaynak"] = round(bm["total_liab"] / eq, 2) if (bm.get("total_liab") is not None and eq and eq > 0) else None
    s["net_borc"] = (fd or 0) - ((bm.get("cash") or 0) + (bm.get("fin_inv") or 0)) if bm.get("cash") is not None else None
    s["bedelsiz_kat"] = bedelsiz_potansiyel(bm)
    cy2 = s.get("ceyrek") or {}
    n_c = len([x for x in (cy2.get("satis") or []) if x])
    s["pd_satis"] = round(s["pd_mn"] * 1e6 / (cy2["satis_kum"] * 4 / n_c), 2) if (s.get("pd_mn") and cy2.get("satis_kum") and n_c and cy2["satis_kum"] > 0) else None  # piyasa değeri / yıllık satış
    s.update(opportunity(s))
    return {"ozet": s, "seri": seri}


def compact(s: dict) -> dict:
    keys = ["kod", "ad", "sektor", "pazar", "fiyat", "pd_mn", "pddd", "fk", "roe", "dusus", "dusus_usd",
            "borc_ozkaynak", "bedelsiz_kat", "yip", "banka", "puan", "not", "etiketler", "riskler",
            "toparlanma", "ytd_net", "finans", "halka_aciklik", "pd_usd_mn", "pd_satis"]
    o = {k: s.get(k) for k in keys}
    hb = s.get("hisse_basi") or {}
    o["defter"] = hb.get("defter")
    o["ncav"] = hb.get("ncav")
    o["net_nakit"] = hb.get("net_nakit")
    for k, v in list(o.items()):
        if isinstance(v, float):
            o[k] = round(v, 2)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--fin-yenile", action="store_true")
    ap.add_argument("--isci", type=int, default=4)
    a = ap.parse_args()
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "h").mkdir(exist_ok=True)

    base = screener_all()
    log(f"taramada {len(base)} hisse")
    if not base:
        raise SystemExit("Tarama boş döndü - kaynak erişilemiyor olabilir")
    import statistics, score as _sc
    oran = [v["pddd"] / v["pddd_tarihsel"] for v in base.values()
            if (v.get("pddd") or 0) > 0 and (v.get("pddd_tarihsel") or 0) > 0]
    if len(oran) > 50:
        _sc.PIYASA_ORAN = statistics.median(oran)
    log(f"piyasa PD/DD ÷ tarihsel medyanı: {_sc.PIYASA_ORAN:.2f}")
    syms = sorted(base)[: a.limit] if a.limit else sorted(base)
    yip = yip_list()
    usd = usd_series()
    refresh = a.fin_yenile or dt.date.today().weekday() == 6  # pazar: bilançoları tazele

    results, errors = [], 0
    with ThreadPoolExecutor(max_workers=a.isci) as ex:
        futs = {ex.submit(process, s, base[s], usd, refresh, yip): s for s in syms}
        for i, f in enumerate(as_completed(futs), 1):
            sym = futs[f]
            try:
                r = f.result()
            except Exception:
                errors += 1
                log("HATA", sym, traceback.format_exc(limit=1))
                continue
            o = r["ozet"]
            results.append(compact(o))
            detail = {k: v for k, v in o.items()}
            detail["seri"] = r["seri"]
            (OUT / "h" / f"{sym}.json").write_text(json.dumps(detail, ensure_ascii=False, default=str), encoding="utf-8")
            if i % 50 == 0:
                log(f"{i}/{len(syms)}")

    if not a.limit:  # artık listede olmayan (ve örnek) hisse dosyalarını temizle
        keep = {r["kod"] for r in results}
        for f in (OUT / "h").glob("*.json"):
            if f.stem not in keep:
                f.unlink()
    results.sort(key=lambda x: x.get("puan") or 0, reverse=True)
    (OUT / "hisseler.json").write_text(json.dumps(results, ensure_ascii=False, default=str), encoding="utf-8")
    meta = {"guncelleme": dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).strftime("%d.%m.%Y %H:%M"),
            "hisse": len(results), "hata": errors, "sure_sn": round(time.time() - t0)}
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    log("bitti", meta)
    if len(results) < max(10, len(syms) * 0.5):
        raise SystemExit("Çok fazla hata - çıktı şüpheli")


if __name__ == "__main__":
    main()
