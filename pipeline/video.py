"""Günün en ucuz 5 hissesi: dikey (1080x1920) kısa video + açıklama metni üretir.
Çıktı: site/video/gunun5.mp4, site/video/gunun5.txt
"""
import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI = os.path.join(KOK, "site", "video")
W, H, FPS = 1080, 1920, 30
BG, SARI, BEYAZ, GRI, YESIL, KIRMIZI = (11, 18, 32), (240, 165, 15), (245, 245, 245), (150, 160, 175), (52, 199, 89), (255, 90, 90)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f = lambda s, b=True: ImageFont.truetype(FB if b else FR, s)


def sec():
    h = json.load(open(os.path.join(KOK, "site/data/hisseler.json")))
    h = [x for x in h if not x.get("yip") and not x.get("banka") and x.get("pddd") and x["pddd"] > 0 and x.get("fiyat")]
    h.sort(key=lambda x: (-x.get("puan", 0), x["pddd"]))
    return h[:5]


def ortala(d, y, t, font, renk):
    w = d.textlength(t, font=font)
    d.text(((W - w) / 2, y), t, font=font, fill=renk)


AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
TARIH = ""


def uzun_tarih(t):
    import datetime
    g, a, y = map(int, t.split("."))
    return f"{g} {AYLAR[a-1]} {y} {GUNLER[datetime.date(y, a, g).weekday()]}"


def taban(ilerleme):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 90, 200, 230), 30, fill=SARI)
    d.text((88, 112), "₺?", font=f(78), fill=(17, 17, 17))
    d.text((225, 118), "Hisse Kaç Eder?", font=f(56), fill=BEYAZ)
    d.rounded_rectangle((60, 250, W - 60, 330), 24, fill=(22, 32, 52))
    ortala(d, 262, "📅 " if False else TARIH, f(50), SARI)
    d.rectangle((0, H - 14, int(W * ilerleme), H), fill=SARI)
    return im, d


def giris(t, tarih, ilk=None):
    im, d = taban(t)
    ortala(d, 520, "BUGÜN", f(90), SARI)
    ortala(d, 650, "Defterinin en altındaki", f(68), BEYAZ)
    ortala(d, 740, "5 BIST hissesi", f(110), BEYAZ)
    if ilk:
        d.rounded_rectangle((140, 1100, W - 140, 1330), 40, fill=(22, 32, 52))
        ortala(d, 1130, "1 numara: defterinin", f(52, False), GRI)
        ortala(d, 1200, f"%{round((1 - ilk['pddd']) * 100)} altında!", f(80), YESIL)
    ortala(d, 1500, "618 hisseyi her akşam tarıyoruz", f(44, False), GRI)
    return im


def kart(x, sira, t):
    im, d = taban(t)
    ortala(d, 370, f"#{sira}", f(90), SARI)
    ortala(d, 480, x["kod"], f(190), BEYAZ)
    ad = x["ad"][:28]
    ortala(d, 700, ad, f(54, False), GRI)
    alt = round((1 - x["pddd"]) * 100)
    satirlar = [
        ("Fiyat", f"{x['fiyat']:.2f} ₺", BEYAZ),
        ("PD/DD", f"{x['pddd']:.2f}", YESIL if x["pddd"] < 1 else BEYAZ),
        ("Defterine göre", f"%{alt} ucuz" if alt > 0 else f"%{-alt} pahalı", YESIL if alt > 0 else KIRMIZI),
        ("Fırsat puanı", f"{x.get('puan', 0)}/100", SARI),
    ]
    y = 880
    for et, de, r in satirlar:
        d.rounded_rectangle((90, y, W - 90, y + 140), 28, fill=(22, 32, 52))
        d.text((140, y + 40), et, font=f(52, False), fill=GRI)
        w = d.textlength(de, font=f(64))
        d.text((W - 140 - w, y + 34), de, font=f(64), fill=r)
        y += 170
    return im


def kapanis(t):
    im, d = taban(t)
    ortala(d, 600, "Tam liste ve 618 hisse", f(70), BEYAZ)
    ortala(d, 700, "ücretsiz:", f(70), BEYAZ)
    d.rounded_rectangle((110, 860, W - 110, 1040), 40, fill=SARI)
    ortala(d, 912, "hissekaceder.com", f(74), (17, 17, 17))
    ortala(d, 1200, "Takip et, her gün yeni liste", f(52, False), GRI)
    ortala(d, 1560, "Yatırım tavsiyesi değildir.", f(44, False), GRI)
    return im


def muzik(yol, sure):
    sr = 44100
    t = np.arange(int(sr * sure)) / sr
    akor = [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [196, 246.9, 329.6]]
    s = np.zeros_like(t)  # sessiz: müzik TikTok'ta eklenir
    for i, a in enumerate([]):
        b, e = i * 2.0, i * 2.0 + 2.0
        m = (t >= b) & (t < e)
        if not m.any():
            break
        tt = t[m] - b
        env = np.minimum(tt / 0.3, 1) * np.exp(-tt * 0.6)
        s[m] += sum(np.sin(2 * math.pi * fr * tt) for fr in a) * env
        s[m] += 0.6 * np.sin(2 * math.pi * a[0] / 2 * tt) * np.exp(-tt * 3)  # bas vuruşu
    s *= np.minimum(1, (sure - t) / 1.5)
    s = np.zeros(len(t), dtype=np.int16)
    with wave.open(yol, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(s.tobytes())


def main():
    os.makedirs(CIKTI, exist_ok=True)
    meta = json.load(open(os.path.join(KOK, "site/data/meta.json")))
    tarih = meta["guncelleme"].split()[0]
    global TARIH
    TARIH = uzun_tarih(tarih)
    hs = sec()
    sahneler = [("g", 3.0)] + [(x, 3.2) for x in hs] + [("k", 3.5)]
    sure = sum(s for _, s in sahneler)
    wav = os.path.join(CIKTI, "_m.wav")
    sabit = os.path.join(KOK, "pipeline", "muzik.mp3")
    if os.path.exists(sabit):  # sabit fon müziği: döngü, kısık ses, sonda yavaşça kısılır
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", sabit, "-t", str(sure),
                        "-af", f"volume=0.35,afade=t=in:d=0.5,afade=t=out:st={max(0, sure - 1.5)}:d=1.5",
                        "-ar", "44100", "-ac", "1", wav], check=True)
    else:
        muzik(wav, sure)
    mp4 = os.path.join(CIKTI, "gunun5.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                          "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    gecen, sira = 0.0, 0
    for sh, s in sahneler:
        if sh not in ("g", "k"):
            sira += 1
        n = int(s * FPS)
        for i in range(n):
            ilerleme = (gecen + i / FPS) / sure
            im = giris(ilerleme, tarih, hs[0]) if sh == "g" else kapanis(ilerleme) if sh == "k" else kart(sh, sira, ilerleme)
            k = 1 if sh == "g" else min(1, i / 8)  # giriş: aşağıdan kayarak ve kararmadan açılma
            if k < 1:
                kay = int((1 - k) * 120)
                yeni = Image.new("RGB", (W, H), BG)
                yeni.paste(im.crop((0, 0, W, H - kay)), (0, kay))
                im = Image.blend(Image.new("RGB", (W, H), BG), yeni, k)
            if sh == "g" and i == 0:
                im.save(os.path.join(CIKTI, "kapak.jpg"), quality=90)
            p.stdin.write(im.tobytes())
        gecen += s
    p.stdin.close(); p.wait(); os.remove(wav)
    kodlar = " ".join(f"#{x['kod']}" for x in hs)
    alt = round((1 - hs[0]["pddd"]) * 100)
    metin = (f"📅 {TARIH}\n" f"Bu hisse defterinin %{alt} altında işlem görüyor 😳\n\n"
             "Bugünün en ucuz 5 BIST hissesi:\n"
             + "\n".join(f"{i+1}. {x['kod']} – PD/DD {x['pddd']:.2f}" for i, x in enumerate(hs))
             + "\n\nSenin listende hangisi var? Yorumlara yaz 👇\n"
             "618 hissenin tam listesi ücretsiz: hissekaceder.com (profildeki bağlantı)\n"
             "Takip et, her akşam yeni liste 🔔\n\n"
             "⚠️ Yatırım tavsiyesi değildir.\n\n"
             "#borsa #borsaistanbul #bist100 #hisse #yatırım")
    open(os.path.join(CIKTI, "gunun5.txt"), "w").write(metin)
    print(mp4, os.path.getsize(mp4))


if __name__ == "__main__":
    main()
