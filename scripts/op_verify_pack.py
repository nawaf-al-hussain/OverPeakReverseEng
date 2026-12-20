#!/usr/bin/env python3
"""op_verify_pack.py — programmatic verification of the RUSRTEX1 texture pack
+ low-res contact sheet (single image, cheap to eyeball)."""
import os, json
from PIL import Image

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(WORK, 'assets/extract/rusrtex_pack')

def main():
    pngs = sorted(f for f in os.listdir(PACK) if f.endswith('.png'))
    bad = []
    stats = {'formats': {}, 'total_bytes': 0, 'min_dim': (9e9, 9e9), 'max_dim': (0, 0)}
    thumbs = []
    for fn in pngs:
        p = os.path.join(PACK, fn)
        try:
            im = Image.open(p)
            im.load()
            w, h = im.size
            if w == 0 or h == 0:
                bad.append((fn, 'zero-dim')); continue
            g = im.convert('L')
            hist = g.histogram()
            nonwhite = 1 - hist[255] / sum(hist)
            nonblack = 1 - hist[0] / sum(hist)
            if nonwhite < 0.001 and nonblack < 0.001:
                bad.append((fn, 'blank'))
                continue
            stats['total_bytes'] += os.path.getsize(p)
            stats['formats'][im.mode] = stats['formats'].get(im.mode, 0) + 1
            stats['min_dim'] = (min(stats['min_dim'][0], w), min(stats['min_dim'][1], h))
            stats['max_dim'] = (max(stats['max_dim'][0], w), max(stats['max_dim'][1], h))
            thumbs.append((fn, im.convert('RGB').resize((72, 72))))
        except Exception as e:
            bad.append((fn, str(e)[:80]))
    print(f'PNGs checked: {len(pngs)}, bad: {len(bad)}')
    for fn, why in bad[:15]:
        print(f'  BAD {fn}: {why}')
    print(f'formats: {stats["formats"]}')
    print(f'total {stats["total_bytes"] >> 20} MB, dims {stats["min_dim"]} .. {stats["max_dim"]}')
    json.dump({'checked': len(pngs), 'bad': len(bad), 'bad_list': [b[0] for b in bad],
               'formats': stats['formats'], 'total_mb': stats['total_bytes'] >> 20},
              open(os.path.join(PACK, 'verify.json'), 'w'), indent=1)
    # contact sheet 12x10 of first 120
    cols, rows, cell = 12, 10, 76
    sheet = Image.new('RGB', (cols * cell, rows * cell + 16), (24, 24, 24))
    for i, (fn, t) in enumerate(thumbs[:cols * rows]):
        x, y = (i % cols) * cell + 2, (i // cols) * cell + 2
        sheet.paste(t, (x, y))
    out = os.path.join(PACK, 'contact_sheet.png')
    sheet.save(out)
    print('contact sheet:', out)

if __name__ == '__main__':
    main()
