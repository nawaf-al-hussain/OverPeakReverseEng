#!/usr/bin/env python3
"""op_vat_meta_fix.py — recompute dims checks with the verified layout
(h == frameCount*2, w == cellCount) and annotate vat_meta.json."""
import json, os, glob

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(WORK, 'assets/extract/vat')

p = os.path.join(OUT, 'vat_meta.json')
d = json.load(open(p))
d['layout'] = ('Combined FractureCellVAT: width=cellCount, '
               'height=frameCount*2 (two texel rows per frame: position/rotation), '
               'RGBAFloat 16B/px, consumed by FractureCellVATPlayer via '
               'AnimTex/CellCount/FrameCount/AnimFrame material properties')
n_match = 0
n_have = 0
for t in d['textures']:
    if 'cellCount' in t:
        n_have += 1
        t['dims_match_so'] = (t['w'] == t['cellCount'] and t['h'] == t['frameCount'] * 2)
        if t['dims_match_so']:
            n_match += 1
d['dims_match_so_count'] = n_match
d['assets_matched'] = n_have
json.dump(d, open(p, 'w'), indent=1)
bins = glob.glob(os.path.join(OUT, '*.bin'))
total = sum(os.path.getsize(b) for b in bins)
print(f'dims w==cellCount && h==frameCount*2: {n_match}/{n_have}')
print(f'{len(bins)} .bin files, {total >> 10} KB total')
