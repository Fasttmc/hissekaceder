# Doodle POV Short çizici: doodle/is.json + doodle/ses/<id>/NN.mp3 -> doodle/cikti/<id>.mp4
import json, math, os, random, subprocess, sys
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
INK, ORANGE, PAPER, PINK, BLUE, YEL = (0.1, 0.1, 0.12), (0.96, 0.5, 0.13), (0.985, 0.975, 0.95), (0.98, 0.7, 0.75), (0.35, 0.6, 0.95), (1, 0.85, 0.3)
FONT = "DejaVu Sans"
DIL = 'en'
KOK = os.path.dirname(os.path.abspath(__file__))


def sure(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)


def wob(cx, seed, t, a=2.0):
    r = random.Random(seed)
    return a * math.sin(t * 7 + r.random() * 6)


def line(c, pts, w=7, col=INK, seed=0, t=0):
    c.set_source_rgb(*col); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    r = random.Random(seed)
    c.move_to(*pts[0])
    for x, y in pts[1:]:
        c.line_to(x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5))
    c.stroke()


def circ(c, x, y, rad, w=7, fill=None, col=INK):
    c.arc(x, y, rad, 0, 2 * math.pi)
    if fill: c.set_source_rgb(*fill); c.fill_preserve()
    c.set_source_rgb(*col); c.set_line_width(w); c.stroke()


def rrect(c, x, y, w, h, r, fill=None, lw=7):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
    if fill: c.set_source_rgb(*fill); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()


def text(c, s, x, y, size, col=INK, bold=True, maxw=960, center=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    words, lines, cur = s.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if c.text_extents(t)[4] > maxw and cur: lines.append(cur); cur = wd
        else: cur = t
    lines.append(cur)
    for i, l in enumerate(lines):
        e = c.text_extents(l); xx = x - e[4] / 2 if center else x
        c.move_to(xx, y + i * size * 1.2); c.text_path(l)
        c.set_source_rgb(*((0.1, 0.12, 0.25) if sum(col) > 2.4 else (1, 1, 1))); c.set_line_width(size * 0.18); c.stroke_preserve(); c.set_source_rgb(*col); c.fill()
    return len(lines)


def adam(c, x, y, t, mood='normal', kol='down', s=1.0):
    """Turuncu bereli çöp adam. (x,y)=ayak ortası"""
    b = math.sin(t * 4) * 6 * s
    hx, hy = x, y - 520 * s + b
    # bacaklar
    line(c, [(x, y - 230 * s + b), (x - 70 * s, y)], 9, seed=1); line(c, [(x, y - 230 * s + b), (x + 70 * s, y)], 9, seed=2)
    line(c, [(x, y - 230 * s + b), (x, hy + 95 * s)], 9, seed=3)  # gövde
    sh = (x, hy + 150 * s)
    if kol == 'up': a1, a2 = (x - 120 * s, hy + 40 * s), (x + 120 * s, hy + 40 * s)
    elif kol == 'point': a1, a2 = (x - 90 * s, hy + 290 * s), (x + 190 * s, hy + 120 * s)
    elif kol == 'hold': a1, a2 = (x - 110 * s, hy + 230 * s), (x + 110 * s, hy + 230 * s)
    elif kol == 'head': a1, a2 = (x - 95 * s, hy - 10 * s), (x + 95 * s, hy - 10 * s)
    else: a1, a2 = (x - 90 * s, hy + 300 * s), (x + 90 * s, hy + 300 * s)
    line(c, [sh, a1], 9, seed=4); line(c, [sh, a2], 9, seed=5)
    circ(c, hx, hy, 95 * s, 9, fill=(1, 1, 1))
    # bere
    c.move_to(hx - 100 * s, hy - 35 * s); c.curve_to(hx - 90 * s, hy - 150 * s, hx + 90 * s, hy - 150 * s, hx + 100 * s, hy - 35 * s); c.close_path()
    c.set_source_rgb(*ORANGE); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(8); c.stroke()
    circ(c, hx, hy - 135 * s, 18 * s, 6, fill=ORANGE)
    # yüz
    blink = (t % 3.2) < 0.12
    for ex in (-32, 32):
        if blink: line(c, [(hx + ex * s - 10, hy + 5 * s), (hx + ex * s + 10, hy + 5 * s)], 6)
        else: circ(c, hx + ex * s, hy + 5 * s, 8 * s, 4, fill=INK)
    m = {'happy': (0.15, 0.85, 40), 'sad': (1.15, 1.85, -1), 'shock': None, 'normal': (0.2, 0.8, 22)}.get(mood, (0.2, 0.8, 22))
    if mood == 'shock': circ(c, hx, hy + 50 * s, 18 * s, 6, fill=INK)
    elif mood == 'sad':
        c.arc(hx, hy + 80 * s, 30 * s, 1.15 * math.pi, 1.85 * math.pi); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    else:
        c.arc(hx, hy + 25 * s, m[2] * s, m[0] * math.pi, m[1] * math.pi); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    return hx, hy


def telefon(c, x, y, ang=0, s=1.0):
    c.save(); c.translate(x, y); c.rotate(ang); rrect(c, -55 * s, -95 * s, 110 * s, 190 * s, 18 * s, fill=(0.25, 0.27, 0.32)); rrect(c, -42 * s, -78 * s, 84 * s, 140 * s, 8 * s, fill=BLUE, lw=3); c.restore()


def beyin(c, x, y, s=1.0, col=PINK):
    for dx, dy, r in [(-60, -20, 70), (0, -50, 75), (60, -20, 70), (-40, 35, 60), (40, 35, 60)]:
        circ(c, x + dx * s, y + dy * s, r * s, 7, fill=col)
    line(c, [(x, y - 110 * s), (x, y + 90 * s)], 5)


def saat(c, x, y, s, t, txt=None):
    circ(c, x, y, 120 * s, 9, fill=(1, 1, 1))
    for k in range(12):
        a = k * math.pi / 6; line(c, [(x + math.cos(a) * 100 * s, y + math.sin(a) * 100 * s), (x + math.cos(a) * 112 * s, y + math.sin(a) * 112 * s)], 5)
    a = t * 2; line(c, [(x, y), (x + math.cos(a) * 85 * s, y + math.sin(a) * 85 * s)], 7, col=ORANGE)
    line(c, [(x, y), (x, y - 60 * s)], 9)
    if txt: text(c, txt, x, y + 190 * s, 70)


def ay(c, x, y):
    c.arc(x, y, 90, 0, 2 * math.pi); c.set_source_rgb(*YEL); c.fill()
    c.arc(x + 45, y - 25, 85, 0, 2 * math.pi); c.set_source_rgb(0.16, 0.2, 0.36); c.fill()


def gunes(c, x, y, t):
    for k in range(12):
        a = k * math.pi / 6 + t * 0.4; line(c, [(x + math.cos(a) * 115, y + math.sin(a) * 115), (x + math.cos(a) * 165, y + math.sin(a) * 165)], 8, col=ORANGE)
    circ(c, x, y, 95, 8, fill=YEL)


def soru(c, x, y, t, n=1):
    for i in range(n):
        text(c, '?', x + i * 110 - (n - 1) * 55, y + math.sin(t * 5 + i) * 15, 170, ORANGE)


def sahne(c, key, t, cap):
    night = key in ('night', 'brain', 'big', 'write', 'sleep', 'bed')
    c.set_source_rgb(*((0.16, 0.2, 0.36) if night else PAPER)); c.paint()
    if not night:  # defter çizgileri
        c.set_source_rgba(0.55, 0.7, 0.9, 0.35); c.set_line_width(2)
        for yy in range(120, H, 70): c.move_to(0, yy); c.line_to(W, yy); c.stroke()
        c.set_source_rgba(0.95, 0.4, 0.4, 0.5); c.move_to(110, 0); c.line_to(110, H); c.stroke()
    X, Y = 540, 1500
    k = key
    if k == 'phone':
        adam(c, X - 170, Y, t, 'normal', 'point'); rrect(c, 640, 1100, 300, 260, 12, fill=(0.8, 0.6, 0.4)); telefon(c, 790, 1080 - abs(math.sin(t * 2)) * 30, 0.3)
    elif k == 'itch':
        adam(c, X - 120, Y, t, 'shock', 'point'); telefon(c, 820 + math.sin(t * 20) * 8, 1150, -0.2); text(c, 'x40', 820, 950, 90, ORANGE)
    elif k == 'bored':
        adam(c, X, Y, t, 'sad', 'down'); text(c, 'z z z', 760, 700 + math.sin(t * 3) * 20, 80, (0.5, 0.5, 0.55))
    elif k == 'notice':
        adam(c, X - 150, Y, t, 'happy', 'up'); gunes(c, 800, 780, t); line(c, [(700, 1100), (760, 1080), (820, 1110)], 6, col=BLUE)
    elif k == 'sleep':
        ay(c, 820, 650); rrect(c, 200, 1250, 680, 160, 30, fill=(0.9, 0.9, 1)); circ(c, 330, 1210, 70, 8, fill=(1, 1, 1)); text(c, 'Z', 520 + t * 30 % 150, 1050 - t * 40 % 200, 90, YEL)
    elif k in ('strong', 'morning'):
        adam(c, X, Y, t, 'happy', 'up'); gunes(c, 820, 650, t)
    elif k == 'ask':
        adam(c, X - 150, Y, t, 'happy', 'point'); soru(c, 800, 1050, t, 1); text(c, 'YORUMA YAZ ↓' if DIL == 'tr' else 'COMMENT ↓', 540, 1830, 80, ORANGE)
    elif k == 'night':
        ay(c, 820, 520); rrect(c, 200, 1300, 680, 150, 30, fill=(0.7, 0.72, 0.9)); circ(c, 330, 1250, 70, 8, fill=(1, 1, 1))
        circ(c, 315, 1245, 9, 3, fill=INK); circ(c, 350, 1245, 9, 3, fill=INK); saat(c, 760, 980, 0.8, t)
    elif k == 'brain':
        beyin(c, 540, 1050, 1.6 + math.sin(t * 3) * 0.03); text(c, 'zzz', 760, 820, 90, YEL)
    elif k == 'big':
        adam(c, X - 230, Y, t, 'shock', 'head', 0.8); circ(c, 720, 1050, 160 + math.sin(t * 2) * 30, 9, fill=(0.4, 0.4, 0.5)); text(c, '!', 720, 1100, 200, YEL)
    elif k == 'write':
        rrect(c, 260, 900, 560, 620, 20, fill=(1, 1, 1))
        for i in range(4): line(c, [(320, 1020 + i * 110), (320 + min(440, (t * 300 - i * 200)) if t * 300 > i * 200 else 320, 1020 + i * 110)], 6)
        line(c, [(840, 820), (700, 1150)], 16, col=ORANGE)
        if 'WRITE' in cap: text(c, 'TOMORROW', 540, 1640, 70, YEL)
    elif k == 'suspect':
        adam(c, X - 200, Y, t, 'normal', 'down', 0.9); adam(c, X + 230, Y, t + 1, 'sad', 'down', 0.9); text(c, '👀', 540, 900, 1)  # yer tutucu
        circ(c, 750, 780, 50, 6, fill=(0.4, 0.8, 0.4))
    elif k in ('one', 'two', 'three'):
        n = {'one': '1', 'two': '2', 'three': '3'}[k]
        circ(c, 540, 860, 150, 10, fill=ORANGE); text(c, n, 540, 920, 180, (1, 1, 1))
        adam(c, X - 200, Y + 80, t, 'happy' if k != 'three' else 'normal', 'up' if k == 'one' else 'down', 0.75)
        adam(c, X + 220, Y + 80, t + 1, 'sad' if k == 'one' else 'normal', 'hold' if k == 'two' else 'down', 0.75)
    elif k == 'calm':
        adam(c, X, Y, t, 'happy', 'down'); circ(c, 540, 980 - 520 + 520, 1, 1)
    elif k == 'alarm':
        saat(c, 540, 900, 1.2, t * 6, '5:00'); adam(c, X, Y + 120, t, 'shock', 'up', 0.7)
    elif k == 'tired':
        adam(c, X - 120, Y, t, 'sad', 'down'); rrect(c, 700, 1000, 220, 120, 20, fill=(0.9, 0.3, 0.3)); text(c, 'SNOOZE', 810, 1080, 42, (1, 1, 1))
    elif k == 'bed':
        ay(c, 820, 600); rrect(c, 200, 1250, 680, 160, 30, fill=(0.9, 0.9, 1)); circ(c, 330, 1210, 70, 8, fill=(1, 1, 1)); saat(c, 760, 950, 0.6, 0, '9 PM')
    elif k == 'coffee':
        adam(c, X - 150, Y, t, 'happy', 'hold'); rrect(c, 700, 1050, 160, 180, 20, fill=(1, 1, 1)); gunes(c, 830, 650, t * 0.3)
        for i in range(3): line(c, [(730 + i * 45, 1020), (745 + i * 45, 960 - math.sin(t * 3 + i) * 10)], 5, col=(0.5, 0.5, 0.5))
    elif k in ('shock', 'happy', 'sad'):
        adam(c, X, Y, t, k, {'shock': 'head', 'happy': 'up', 'sad': 'down'}[k])
    else:
        adam(c, X, Y, t, 'normal', 'down')
    # başlık kartı
    text(c, cap, 540, 330, 92, ORANGE if not night else YEL)


def main(vid):
    global DIL
    DIL = 'tr' if vid.startswith('tr-') else 'en'
    js = json.load(open(os.path.join(KOK, 'is.json'), encoding='utf-8'))
    v = next(x for x in js['videolar'] if x['id'] == vid)
    DIL = 'tr' if v.get('ses', '').startswith('tr') else 'en'
    sd = os.path.join(KOK, 'ses', vid); os.makedirs(os.path.join(KOK, 'cikti'), exist_ok=True)
    parcalar = [(s, os.path.join(sd, f'{i:02d}.mp3')) for i, s in enumerate(v['satirlar'])]
    durs = [sure(m) + 0.25 for _, m in parcalar]
    subprocess.run(['ffmpeg', '-v', 'error', '-y'] + sum([['-i', m] for _, m in parcalar], []) + ['-filter_complex',
        ''.join(f'[{i}:a]apad=pad_dur=0.25[a{i}];' for i in range(len(parcalar))) + ''.join(f'[a{i}]' for i in range(len(parcalar))) + f'concat=n={len(parcalar)}:v=0:a=1[a]',
        '-map', '[a]', '-ar', '44100', f'/tmp/{vid}.wav'], check=True)
    out = os.path.join(KOK, 'cikti', f'{vid}.mp4')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', f'/tmp/{vid}.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', out], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for (s, _), d in zip(parcalar, durs):
        for f in range(int(d * FPS)):
            t = f / FPS; c = cairo.Context(surf); sahne(c, s[1], t, s[2])
            # konuşma altyazısı
            c.set_source_rgba(0, 0, 0, 0.0); text(c, s[0], 540, 1650 if s[1] != 'ask' else 1600, 54, INK if s[1] not in ('night', 'brain', 'big', 'write', 'sleep', 'bed') else (1, 1, 1), maxw=900)
            surf.flush(); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait(); print('hazır', out, round(sum(durs), 1), 's')


if __name__ == '__main__':
    for vid in sys.argv[1:]: main(vid)
