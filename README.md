# Hisse Kaç Eder? (hissekaceder.com)

FAST TMC LLC · Borsa İstanbul hisselerinin fiyatını şirketin varlık değeriyle karşılaştıran site.

- `pipeline/scan.py` – her hafta içi 18:45 tüm hisseleri tarar (borsapy / İş Yatırım), puanlar, `site/data/` yazar
- `pipeline/bant.py` – 30 dakikada bir döviz/altın/Brent/BIST100 bandı
- `pipeline/score.py` – değerleme ve fırsat puanı (testler: `pytest pipeline`)
- `site/` – statik site + PWA (telefona yüklenebilir), GitHub Pages ile yayınlanır

Kurulum: Settings → Pages → Source: **GitHub Actions**. Alan adı: `site/CNAME` (Cloudflare DNS'te CNAME → `<kullanici>.github.io`, proxy kapalı).
Yatırım tavsiyesi değildir.
