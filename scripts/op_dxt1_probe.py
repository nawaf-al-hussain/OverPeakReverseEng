#!/usr/bin/env python3
"""op_dxt1_probe.py — disambiguate fracture flipbook encoding on one texture:
A) 32-frame DXT1 vertical strip (w, h*32)
B) 4-frame RGBA32 vertical strip (w, h*4)
Save both as side-by-side thumbnails and compare visually."""
import os, struct
import UnityPy
from PIL import Image

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, 'merged/assets/bin/Data')
TARGET = 'Building_11_Fracture_AnimTex'

def rgb565(v):
    return ((v >> 11) & 0x1F, (v >> 5) & 0x3F, v & 0x1F)

def dxt1(data, w, h):
    bw, bh = (w + 3) // 4, (h + 3) // 4
    canvas = bytearray(w * h * 3)
    for by in range((h + 3) // 4):
        for bx in range((w + 3) // 4):
            off = (by * bw + bx) * 8
            if off + 8 > len(data):
                break
            c0, c1 = struct.unpack_from('<HH', data, off)
            bits = struct.unpack_from('<I', data, off + 4)[0]
            r0, g0, b0 = rgb565(c0); r1, g1, b1 = rgb565(c1)
            pal = [((2*r0+r1)//3, (2*g0+g1)//3, (2*b0+b1)//3),
                   ((r0+2*r1)//3, (g0+2*g1)//3, (b0+2*b1)//3)]
            for py in range(4):
                y = by * 4 + py
                if y >= h:
                    break
                for px in range(4):
                    x = bx * 4 + px
                    if x >= w:
                        break
                    sel = (bits >> ((py * 4 + px) * 2)) & 3
                    r, g, b = {0: (r0, g0, b0), 1: (r1, g1, b1)}.get(sel, pal[sel - 2])
                    o = (y * w + x) * 3
                    canvas[o] = r; canvas[o+1] = g; canvas[o+2] = b
    return Image.frombytes('RGB', (w, h), bytes(canvas))

def rgba32(data, w, h):
    return Image.frombytes('RGBA', (w, h), data[:w*h*4]).convert('RGB')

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
                    got = (tex.get_image_data(), tex.m_Width, tex.m_Height)
                    break
            if got:
                break
        if got:
            break
    raw, w, h = got
    print(f'{TARGET}: {w}x{h} raw {len(raw)}')

    strip_h = h * 32
    A = dxt1(raw, w, strip_h)
    A_thumb = A.resize((w // 2, strip_h // 8))
    B = rgba32(raw, w, h * 4)
    B_thumb = B.resize((w // 2, h))
    sheet = Image.new('RGB', (w // 2 * 2 + 12, max(strip_h // 8, h) + 4), (20, 20, 20))
    sheet.paste(A_thumb, (2, 2))
    sheet.paste(B_thumb, (w // 2 + 10, 2))
    out = os.path.join(WORK, 'assets/extract/dxt1_probe.png')
    sheet.save(out)
    print('probe sheet:', out)

if __name__ == '__main__':
    main()
