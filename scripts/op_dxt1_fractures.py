#!/usr/bin/env python3
"""op_dxt1_fractures.py — decode the 75 *_Fracture_AnimTex Texture2D
(format 20 = DXT1, non-multiple-of-4 widths) that UnityPy's decoder rejects.

DXT1: 8-byte block = c0,c1 (RGB565 LE) + 16 2-bit indices; blocks cover
ceil(w/4) x ceil(h/4) even at edges. Decode padded canvas, crop to w x h.
Output: assets/extract/textures/<name>.png + verify.json + contact sheet.
"""
import os, struct, json
import UnityPy
from PIL import Image

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, 'merged/assets/bin/Data')
OUT = os.path.join(WORK, 'assets/extract/textures')

def rgb565(v):
    r = (v >> 11) & 0x1F; g = (v >> 5) & 0x3F; b = v & 0x1F
    return ((r * 255 // 31), (g * 255 // 63), (b * 255 // 31))

def dxt1_decode(data, w, h):
    bw, bh = (w + 3) // 4, (h + 3) // 4
    canvas = bytearray(bw * 4 * bh * 4 * 3)
    for by in range(bh):
        for bx in range(bw):
            off = (by * bw + bx) * 8
            if off + 8 > len(data):
                continue
            c0, c1 = struct.unpack_from('<HH', data, off)
            bits = struct.unpack_from('<I', data, off + 4)[0]
            r0, g0, b0 = rgb565(c0)
            r1, g1, b1 = rgb565(c1)
            alpha_mode = c0 <= c1
            pal = [(r0, g0, b0), (r1, g1, b1),
                   ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
                   ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3)]
            if alpha_mode:
                pal[3] = (0, 0, 0)  # transparent (RGBA path would use alpha)
            for py in range(4):
                for px in range(4):
                    i = (py * 4 + px) * 2
                    sel = (bits >> i) & 3
                    x = bx * 4 + px
                    y = by * 4 + py
                    o = ((y * bw * 4) + x) * 3
                    canvas[o:o + 3] = bytes(pal[sel])
    im = Image.frombytes('RGB', (bw * 4, bh * 4), bytes(canvas))
    return im.crop((0, 0, w, h)), alpha_mode

def raw_of(tex):
    try:
        v = tex.get_image_data()
        if v:
            return bytes(v)
    except Exception:
        pass
    for attr in ('image_data', 'm_TextureData'):
        v = getattr(tex, attr, None)
        if v is None:
            continue
        if isinstance(v, (bytes, bytearray, memoryview)):
            return bytes(v)
        if hasattr(v, 'bytes'):
            try:
                return bytes(v.bytes)
            except Exception:
                pass
    return None

def main():
    found = {}
    for root, _, fns in os.walk(DATA):
        for fn in fns:
            p = os.path.join(root, fn)
            if fn.endswith('.resource'):
                continue
            try:
                env = UnityPy.load(p)
            except Exception:
                continue
            done = False
            for obj in env.objects:
                if obj.type.name != 'Texture2D':
                    continue
                try:
                    tex = obj.read()
                    nm = tex.m_Name or ''
                    if not nm.endswith('_Fracture_AnimTex') or nm in found:
                        continue
                    raw = raw_of(tex)
                    if raw is None:
                        continue
                    w, h = tex.m_Width, tex.m_Height
                    fmt = tex.m_TextureFormat
                    if fmt != 20:
                        continue
                    found[nm] = (raw, w, h)
                except Exception:
                    continue
            if done:
                break
        if len(found) >= 75:
            break
    print(f'fracture textures found: {len(found)}')

    ok, bad = 0, []
    modes = {}
    thumbs = []
    for nm in sorted(found):
        raw, w, h, = found[nm]
        expect = ((w + 3) // 4) * ((h + 3) // 4) * 8
        if len(raw) < expect:
            bad.append((nm, f'short data {len(raw)} < {expect}'))
            continue
        try:
            im, am = dxt1_decode(raw, w, h)
            im.save(os.path.join(OUT, nm + '.png'))
            ok += 1
            modes['alpha' if am else 'opaque'] = modes.get('alpha' if am else 'opaque', 0) + 1
            thumbs.append((nm, im.convert('RGB').resize((72, 72))))
        except Exception as e:
            bad.append((nm, str(e)[:80]))
    print(f'decoded OK: {ok}, bad: {len(bad)}, modes: {modes}')
    for nm, e in bad[:10]:
        print(f'  BAD {nm}: {e}')
    json.dump({'decoded': ok, 'bad': len(bad), 'bad_list': [b[0] for b in bad],
               'modes': modes}, open(os.path.join(WORK, 'assets/extract/dxt1_verify.json'), 'w'), indent=1)
    if thumbs:
        cols, rows, cell = 10, (len(thumbs) + 9) // 10, 76
        sheet = Image.new('RGB', (cols * cell, rows * cell), (24, 24, 24))
        for i, (nm, t) in enumerate(thumbs[:cols * rows]):
            sheet.paste(t, ((i % cols) * cell + 2, (i // cols) * cell + 2))
        out = os.path.join(WORK, 'assets/extract/dxt1_contact_sheet.png')
        sheet.save(out)
        print('contact sheet:', out)

if __name__ == '__main__':
    main()
