#!/usr/bin/env python3
"""op_vat_extract.py — decode *_Fracture_AnimTex textures as RGBAFloat VAT
data (TextureFormat 20 = RGBAFloat, 16 B/px — NOT DXT1 as previously
mislabelled). These are Vertex Animation Textures for FractureCellVATPlayer:
width = cellCount, height = frameCount, texel = per-cell transform data.

Outputs:
  assets/extract/vat/<name>.bin        raw float32 data (w*h*4 floats)
  assets/extract/vat/vat_meta.json     dims + matched SO metadata + stats
  assets/extract/vat/preview_<name>.png sign-normalized preview
  assets/extract/vat/contact_sheet.png
"""
import os, json, struct, math, glob
import UnityPy
from PIL import Image

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, 'merged/assets/bin/Data')
MB = os.path.join(WORK, 'assets/monobehaviours')
OUT = os.path.join(WORK, 'assets/extract/vat')

def main():
    os.makedirs(OUT, exist_ok=True)
    textures = {}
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
                try:
                    tex = obj.read()
                    nm = tex.m_Name or ''
                    if not nm.endswith('_Fracture_AnimTex'):
                        continue
                    key = (os.path.basename(p), obj.path_id)
                    if nm in textures:
                        continue
                    textures[nm] = {
                        'name': nm, 'file': os.path.basename(p),
                        'path_id': obj.path_id, 'w': tex.m_Width, 'h': tex.m_Height,
                        'raw': bytes(tex.get_image_data()),
                    }
                except Exception:
                    continue
    print(f'unique VAT textures: {len(textures)}')

    # load VAT asset SOs
    assets = []
    for f in sorted(glob.glob(os.path.join(MB, 'FractureCellVATAsset', '*.json'))):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        at = d.get('animationTexture') or {}
        assets.append({
            'name': d.get('m_Name', os.path.basename(f)[:-5]),
            'cellCount': d.get('cellCount'), 'frameCount': d.get('frameCount'),
            'fps': d.get('fps'), 'duration': d.get('duration'),
            'tex_path_id': at.get('m_PathID'),
        })

    meta = []
    thumbs = []
    ok = 0
    for nm in sorted(textures):
        t = textures[nm]
        w, h = t['w'], t['h']
        expect = w * h * 16
        rec = dict(t)
        rec.pop('raw')
        rec['bytes'] = len(t['raw'])
        rec['size_ok'] = len(t['raw']) == expect
        # match asset SO by texture path_id
        match = [a for a in assets if a['tex_path_id'] == t['path_id']]
        if match:
            a = match[0]
            rec['asset'] = a['name']
            rec['cellCount'] = a['cellCount']
            rec['frameCount'] = a['frameCount']
            rec['fps'] = a['fps']
            rec['duration'] = a['duration']
            rec['dims_match_so'] = (w == a['cellCount'] and h == a['frameCount'])
        # float stats
        n = w * h * 4
        if len(t['raw']) == expect:
            fl = struct.unpack('<%df' % n, t['raw'])
            finite = sum(1 for v in fl if math.isfinite(v))
            chans = []
            for c in range(4):
                vs = fl[c::4]
                chans.append({'min': min(vs), 'max': max(vs),
                              'mean': sum(vs) / len(vs)})
            rec['finite_frac'] = finite / n
            rec['channels'] = chans
            # VAT preview: map each channel via sign-preserving scale
            maxv = max(max(abs(c['min']), abs(c['max'])) for c in chans) or 1.0
            img = Image.new('RGB', (w, h))
            px = img.load()
            for y in range(h):
                for x in range(w):
                    i = (y * w + x) * 4
                    px[x, y] = tuple(
                        max(0, min(255, int(127 + 127 * fl[i + c] / maxv)))
                        for c in range(3))
            img.save(os.path.join(OUT, f'preview_{nm}.png'))
            thumbs.append(img.resize((64, 64)))
            open(os.path.join(OUT, f'{nm}.bin'), 'wb').write(t['raw'])
            ok += 1
        meta.append(rec)

    json.dump({'format': 'RGBAFloat (TextureFormat 20, 16 B/px) — VAT data',
               'count': len(textures), 'decoded': ok,
               'textures': meta},
              open(os.path.join(OUT, 'vat_meta.json'), 'w'), indent=1)
    dims_match = sum(1 for m in meta if m.get('dims_match_so'))
    print(f'decoded: {ok}/{len(textures)}; dims==SO(cellCount,frameCount): '
          f'{dims_match}/{sum(1 for m in meta if "cellCount" in m)}')
    for m in meta[:6]:
        print(' ', m['name'], f"{m['w']}x{m['h']}", 'SO:', m.get('asset'),
              m.get('cellCount'), m.get('frameCount'),
              'match:', m.get('dims_match_so'),
              'finite:', round(m.get('finite_frac', 0), 4))
    if thumbs:
        cols = 8
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 66, rows * 66), (18, 18, 18))
        for i, t in enumerate(thumbs):
            sheet.paste(t, ((i % cols) * 66 + 1, (i // cols) * 66 + 1))
        sheet.save(os.path.join(OUT, 'contact_sheet.png'))
        print('contact sheet:', OUT)

if __name__ == '__main__':
    main()
