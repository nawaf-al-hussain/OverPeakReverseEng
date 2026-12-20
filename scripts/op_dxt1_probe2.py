#!/usr/bin/env python3
"""op_dxt1_probe2.py — Building_11 decoded 4 ways at readable scale:
  1. texture2ddecoder.decode_bc1 on (w, h*32) strip
  2. my pure-python DXT1 on (w, h*32)
  3. RGBA32 4-frame strip, frame 0 at native size (56x82)
  4. raw bytes as RGB565 (sanity: what if not block-compressed at all)
"""
import os, struct
import UnityPy
from PIL import Image
import texture2ddecoder

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, 'merged/assets/bin/Data')
TARGET = 'Building_11_Fracture_AnimTex'

def main():
    got = None
    for root, _, fns in os.walk(DATA):
        for fn in fns:
            p = os.path.join(root, fn)
            if fn.endswith('.resource'):
                continue
            try:
                env = UnityPy.load(p)
            except Exception:
                continue
            for obj in env.objects:
                if obj.type.name != 'Texture2D':
                    continue
                tex = obj.read()
                if (tex.m_Name or '') == TARGET:
                    got = (tex, tex.get_image_data(), tex.m_Width, tex.m_Height)
                    break
            if got:
                break
        if got:
            break
    tex, raw, w, h = got
    print(f'{TARGET}: {w}x{h} raw {len(raw)}')
    try:
        im = tex.image
        print('tex.image OK:', im.size, im.mode)
        im.save(os.path.join(WORK, 'assets/extract/dxt1_unitypy.png'))
    except Exception as e:
        print('tex.image FAILS:', type(e).__name__, str(e)[:120])

    W, H = w, h * 32
    buf = texture2ddecoder.decode_bc1(raw, W, H)
    img = Image.frombytes('RGBA', (W, H), bytes(buf), 'raw', 'BGRA')
    img.convert('RGB').save(os.path.join(WORK, 'assets/extract/dxt1_t2d_strip.png'))
    f0 = img.convert('RGB').crop((0, 0, W, h))
    f0.resize((W * 3, h * 3), Image.NEAREST).save(os.path.join(WORK, 'assets/extract/dxt1_t2d_f0.png'))
    print('t2d strip + frame0 saved', f0.size)

    # RGBA32 frame 0 at native
    rgba = Image.frombytes('RGBA', (w, h), raw[:w * h * 4], 'raw', 'BGRA').convert('RGB')
    rgba.resize((w * 3, h * 3), Image.NEAREST).save(os.path.join(WORK, 'assets/extract/dxt1_rgba_f0.png'))
    print('rgba32 frame0 saved', rgba.size)

if __name__ == '__main__':
    main()
