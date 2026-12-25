# doodle/uzun/<id>.json -> doodle/uzun/<id>/NN.mp3 + NN.jpg (edge-tts + pollinations)
import json, os, sys, asyncio, time, urllib.request, urllib.parse, glob, edge_tts
async def ses(v, d):
    for i, s in enumerate(v['sahneler']):
        o = f"{d}/{i:02d}.mp3"
        if not os.path.exists(o): await edge_tts.Communicate(s[0], v['ses'], rate=v['hiz']).save(o)
for f in glob.glob('doodle/uzun/*.json'):
    v = json.load(open(f, encoding='utf-8')); d = f[:-5]; os.makedirs(d, exist_ok=True)
    asyncio.run(ses(v, d))
    for i, s in enumerate(v['sahneler']):
        o = f"{d}/{i:02d}.jpg"
        if os.path.exists(o): continue
        u = 'https://image.pollinations.ai/prompt/' + urllib.parse.quote(s[1] + ', ' + v['stil']) + f'?width=1920&height=1080&nologo=true&model=flux&seed={100+i}'
        for k in range(5):
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=180).read()
                if len(b) > 20000: open(o, 'wb').write(b); print('ok', o); break
            except Exception as e: print('hata', i, e)
            time.sleep(15 * (k + 1))
        time.sleep(4)
