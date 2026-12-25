# doodle/uzun/<id>.json + <id>/NN.mp3/.jpg -> doodle/cikti/<id>.mp4 (1920x1080 boyalı arka plan + turuncu bereli adam)
import json, os, sys, subprocess, math, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cairocffi as cairo, ciz
W, H, FPS, XF = 1920, 1080, 24, 0.5
K = os.path.dirname(os.path.abspath(__file__))
def sure(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
def kare(bg, i, t, d):
    z = 1.0 + 0.07 * (t / d); h, w = bg.shape[:2]; s = max(W / w, H / h) * z
    dx = (1 if i % 2 else -1) * 30 * (t / d)
    M = np.float32([[s, 0, W / 2 - w * s / 2 + dx], [0, s, H / 2 - h * s / 2]])
    return cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def main(vid):
    v = json.load(open(f'{K}/{vid}.json', encoding='utf-8')); d = f'{K}/{vid}'; S = v['sahneler'][:int(os.environ.get('LIM', 999))]
    durs = [sure(f'{d}/{i:02d}.mp3') + 0.6 for i in range(len(S))]
    subprocess.run(['ffmpeg','-v','error','-y'] + sum([['-i', f'{d}/{i:02d}.mp3'] for i in range(len(S))], []) + ['-filter_complex',
        ''.join(f'[{i}:a]apad=pad_dur=0.6[a{i}];' for i in range(len(S))) + ''.join(f'[a{i}]' for i in range(len(S))) + f'concat=n={len(S)}:v=0:a=1[a]',
        '-map','[a]','-ar','44100',f'/tmp/{vid}.wav'], check=True)
    os.makedirs(f'{K}/../cikti', exist_ok=True); out = f'{K}/../cikti/{vid}.mp4'
    p = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',f'/tmp/{vid}.wav',
        '-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest',out], stdin=subprocess.PIPE)
    bgs = [(lambda im: im[:int(im.shape[0]*0.93), :int(im.shape[1]*0.93)])(cv2.imread(f'{d}/{i:02d}.jpg' if os.path.exists(f'{d}/{i:02d}.jpg') else f'{d}/{i-1:02d}.jpg')) for i in range(len(S))]
    glow = np.zeros((H, W), np.float32)
    son = None
    for i, (s, dur) in enumerate(zip(S, durs)):
        metin, _, mood, kol, xf = s; x = int(xf * W)
        g = np.zeros((H, W), np.uint8); cv2.ellipse(g, (x, 640), (330, 470), 0, 0, 360, 255, -1); g = cv2.GaussianBlur(g, (0, 0), 90)
        ga = (g.astype(np.uint16) * 70 // 255).astype(np.uint8)
        baslik = metin.split('.')[0] + '.' if 'bölüm' in metin.split('.')[0].lower() else None
        n = int(dur * FPS)
        for f in range(n):
            t = f / FPS; fr = kare(bgs[i], i, t, dur)
            if son is not None and f < XF * FPS: fr = cv2.addWeighted(son, 1 - f / (XF * FPS), fr, f / (XF * FPS), 0)
            if f == n - 1: son = kare(bgs[i], i, t, dur)
            fr = cv2.add(fr, cv2.merge([ga, ga, ga]))
            b = cv2.cvtColor(fr, cv2.COLOR_BGR2BGRA)
            surf = cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
            ciz.adam(c, x, 1050, t, mood, kol, 1.25)
            if baslik and t < 3.5: ciz.text(c, baslik.upper(), W / 2, 120, 76, ciz.ORANGE, maxw=1700)
            ciz.text(c, metin, W / 2 if not baslik else W / 2, 905, 44, (1, 1, 1), maxw=1600)
            surf.flush(); p.stdin.write(b.tobytes())
    p.stdin.close(); p.wait(); print('hazır', out, round(sum(durs) / 60, 1), 'dk')
if __name__ == '__main__': main(sys.argv[1])
