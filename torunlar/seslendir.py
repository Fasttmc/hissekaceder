# Taslak senaryoyu edge-tts ile sesli dinlenebilir hale getirir (torunlar/taslak/NNN.json -> NNN.mp3)
import json, os, glob, asyncio, subprocess, edge_tts
SES = {  # (ses, hız, perde)
 'Anlatıcı': ('tr-TR-AhmetNeural', '+0%', '-4Hz'), 'Filiz Dede': ('tr-TR-AhmetNeural', '-5%', '-8Hz'),
 'Tuana': ('tr-TR-EmelNeural', '+5%', '+6Hz'), 'Talha': ('tr-TR-AhmetNeural', '+8%', '+14Hz'),
 'Alperen': ('tr-TR-EmelNeural', '+10%', '+30Hz'), 'Antikacı': ('tr-TR-AhmetNeural', '-10%', '-18Hz'),
 'Pazarcı': ('tr-TR-AhmetNeural', '-8%', '-15Hz'), 'Baba': ('tr-TR-AhmetNeural', '+0%', '+0Hz')}
async def main():
    for f in sorted(glob.glob('torunlar/taslak/*.json')):
        mp3 = f[:-5] + '.mp3'
        if os.path.exists(mp3) and os.path.getmtime(mp3) > os.path.getmtime(f): continue
        js = json.load(open(f, encoding='utf-8')); parts = []
        for i, (kim, metin) in enumerate(js['satirlar']):
            v, r, p = SES.get(kim, SES['Anlatıcı']); out = f'/tmp/p{i:03d}.mp3'
            await edge_tts.Communicate(metin, v, rate=r, pitch=p).save(out); parts.append(out); print('✓', kim, metin[:40])
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-t', '0.5', '-i', 'anullsrc=r=24000:cl=mono', '/tmp/s.mp3'], check=True)
        open('/tmp/l.txt', 'w').write(''.join(f"file '{x}'\nfile '/tmp/s.mp3'\n" for x in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', '/tmp/l.txt', '-ar', '24000', '-ac', '1', '-b:a', '96k', mp3], check=True)
        print('Hazır:', mp3)
asyncio.run(main())
