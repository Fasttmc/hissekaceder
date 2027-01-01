"""Günün videosunu (site/video/gunun5.mp4) Hisse Kaç Eder YouTube kanalına Short olarak yükler.
Gizli anahtarlar (GitHub Secrets): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VID = os.path.join(KOK, "site", "video")


def istek(url, data=None, headers=None, method=None):
    r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=300) as y:
            return y.headers, y.read()
    except urllib.error.HTTPError as h:  # Google'ın asıl sebebini göster (invalid_grant, uploadLimitExceeded...)
        raise RuntimeError(f"{h.code} {' '.join(h.read().decode('utf-8', 'replace').split())[:300]}") from None


def main():
    cid, sec, ref = ((os.environ.get(k) or "").strip().split()[-1] if (os.environ.get(k) or "").strip() else "" for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if not (cid and sec and ref):
        print("YouTube anahtarları yok, atlanıyor."); return
    mp4, txt = os.path.join(VID, "gunun5.mp4"), os.path.join(VID, "gunun5.txt")
    if not os.path.exists(mp4):
        print("Video yok, atlanıyor."); return
    metin = open(txt, encoding="utf-8").read()
    tarih = metin.splitlines()[0].replace("📅", "").strip()
    import re
    kod = (re.search(r"^1\. (\S+)", metin, re.M) or [None, ""])[1]
    yuzde = (re.search(r"%(\d+) altında", metin) or [None, ""])[1]
    gun = " ".join(tarih.split()[:2])
    baslik = (f"{kod} defterinin %{yuzde} altında! 😳 {gun} en ucuz 5 BIST hissesi #Shorts" if kod and yuzde
              else f"Bugünün en ucuz 5 BIST hissesi 📉 {tarih} #Shorts")[:100]
    _, b = istek("https://oauth2.googleapis.com/token", urllib.parse.urlencode({
        "client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"}).encode())
    tok = json.loads(b)["access_token"]
    meta = {"snippet": {"title": baslik, "description": metin + " #Shorts", "categoryId": "27",
                        "tags": ["borsa", "borsa istanbul", "bist", "hisse", "pd/dd", "hisse kaç eder"],
                        "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    boyut = os.path.getsize(mp4)
    h, _ = istek("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                 json.dumps(meta).encode(), {"Authorization": "Bearer " + tok, "Content-Type": "application/json; charset=UTF-8",
                                             "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(boyut)})
    _, b = istek(h["Location"], open(mp4, "rb").read(), {"Authorization": "Bearer " + tok, "Content-Type": "video/mp4"}, "PUT")
    print("Yüklendi: https://youtu.be/" + json.loads(b)["id"])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("YouTube yükleme hatası:", e); sys.exit(1)
