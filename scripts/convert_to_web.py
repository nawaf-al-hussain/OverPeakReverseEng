#!/usr/bin/env python3
"""convert_to_web.py — OverPeak asset pipeline: extracted assets → web-ready.

  meshes  OBJ  → GLB    (trimesh, Y-up preserved from Unity extraction)
  audio   WAV  → OGG    (ffmpeg, -q 4; keep WAV with --keep-audio)
  texture PNG  → WebP   (Pillow; lossless for alpha/normal/emissive names,
                         quality 85 lossy otherwise; --keep-png to skip)

Output layout mirrors assets/extract into web/:
  web/meshes/*.glb  web/audio/*.ogg  web/textures/*.webp  web/pack/*.webp
  web/assets_index.json  {type: {src: {web, bytes_src, bytes_web}}}

Usage:
  python3 convert_to_web.py [--src assets/extract] [--out web]
      [--types meshes,audio,textures,pack] [--limit N] [--keep-png] [--keep-audio]

The browser loads GLB (three.js GLTFLoader), OGG (WebAudio decodeAudioData),
WebP/PNG (TextureLoader / ImageBitmapLoader) natively — no further tooling.
"""
import argparse, json, os, shutil, subprocess, sys

EX_DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets/extract')

LOSSLESS_HINTS = ('normal', 'mask', 'emission', 'emissive', 'alpha', 'outline')

def convert_meshes(src, out, index, limit):
    import trimesh
    src_d = os.path.join(src, 'meshes'); out_d = os.path.join(out, 'meshes')
    if not os.path.isdir(src_d):
        return
    os.makedirs(out_d, exist_ok=True)
    files = sorted(f for f in os.listdir(src_d) if f.lower().endswith('.obj'))[:limit or None]
    for i, fn in enumerate(files):
        try:
            m = trimesh.load(os.path.join(src_d, fn), force='mesh')
            if m.is_empty or len(m.vertices) == 0:
                continue
            glb = os.path.join(out_d, fn[:-4] + '.glb')
            m.export(glb)
            index.setdefault('meshes', {})[fn] = {
                'web': f'meshes/{fn[:-4]}.glb',
                'bytes_src': os.path.getsize(os.path.join(src_d, fn)),
                'bytes_web': os.path.getsize(glb),
            }
        except Exception as e:
            print(f'  mesh fail {fn}: {e}', file=sys.stderr)
        if (i + 1) % 100 == 0:
            print(f'  meshes {i + 1}/{len(files)}')

def convert_audio(src, out, index, limit, keep):
    src_d = os.path.join(src, 'audio'); out_d = os.path.join(out, 'audio')
    if not os.path.isdir(src_d):
        return
    os.makedirs(out_d, exist_ok=True)
    files = sorted(f for f in os.listdir(src_d) if f.lower().endswith('.wav'))[:limit or None]
    for i, fn in enumerate(files):
        dst = os.path.join(out_d, fn[:-4] + '.ogg')
        if keep:
            shutil.copyfile(os.path.join(src_d, fn), os.path.join(out_d, fn))
            index.setdefault('audio', {})[fn] = {'web': f'audio/{fn}',
                                                 'bytes_src': os.path.getsize(os.path.join(src_d, fn)),
                                                 'bytes_web': os.path.getsize(os.path.join(src_d, fn))}
            continue
        try:
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i',
                            os.path.join(src_d, fn), '-c:a', 'libvorbis', '-q:a', '4', dst],
                           check=True)
            index.setdefault('audio', {})[fn] = {
                'web': f'audio/{fn[:-4]}.ogg',
                'bytes_src': os.path.getsize(os.path.join(src_d, fn)),
                'bytes_web': os.path.getsize(dst),
            }
        except Exception as e:
            print(f'  audio fail {fn}: {e}', file=sys.stderr)
        if (i + 1) % 200 == 0:
            print(f'  audio {i + 1}/{len(files)}')

def convert_textures(src, out, index, limit, keep, sub):
    src_d = os.path.join(src, sub); out_d = os.path.join(out, 'pack' if sub == 'rusrtex_pack' else sub)
    if not os.path.isdir(src_d):
        return
    os.makedirs(out_d, exist_ok=True)
    from PIL import Image
    files = sorted(f for f in os.listdir(src_d) if f.lower().endswith('.png')
                   and not f.endswith('contact_sheet.png'))[:limit or None]
    for i, fn in enumerate(files):
        dst = os.path.join(out_d, fn[:-4] + '.webp')
        if keep:
            shutil.copyfile(os.path.join(src_d, fn), os.path.join(out_d, fn))
            web = f'{os.path.basename(out_d)}/{fn}'
        else:
            low = fn.lower()
            lossless = any(h in low for h in LOSSLESS_HINTS)
            try:
                im = Image.open(os.path.join(src_d, fn))
                if lossless:
                    im.save(dst, 'WEBP', lossless=True)
                else:
                    im.save(dst, 'WEBP', quality=85, method=4)
                web = f'{os.path.basename(out_d)}/{fn[:-4]}.webp'
            except Exception as e:
                print(f'  tex fail {fn}: {e}', file=sys.stderr)
                continue
        index.setdefault(sub, {})[fn] = {
            'web': web,
            'bytes_src': os.path.getsize(os.path.join(src_d, fn)),
            'bytes_web': os.path.getsize(os.path.join(out_d, os.path.basename(web))),
        }
        if (i + 1) % 100 == 0:
            print(f'  {sub} {i + 1}/{len(files)}')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=EX_DEFAULT)
    ap.add_argument('--out', default=None)
    ap.add_argument('--types', default='meshes,audio,textures,rusrtex_pack')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--keep-png', action='store_true')
    ap.add_argument('--keep-audio', action='store_true')
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(a.src.rstrip('/')), 'web')
    os.makedirs(out, exist_ok=True)
    idx_path = os.path.join(out, 'assets_index.json')
    index = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    types = [t.strip() for t in a.types.split(',') if t.strip()]
    if 'meshes' in types:
        convert_meshes(a.src, out, index, a.limit)
    if 'audio' in types:
        convert_audio(a.src, out, index, a.limit, a.keep_audio)
    if 'textures' in types:
        convert_textures(a.src, out, index, a.limit, a.keep_png, 'textures')
    if 'rusrtex_pack' in types:
        convert_textures(a.src, out, index, a.limit, a.keep_png, 'rusrtex_pack')
    json.dump(index, open(idx_path, 'w'), indent=1)
    tot_s = sum(v['bytes_src'] for g in index.values() for v in g.values())
    tot_w = sum(v['bytes_web'] for g in index.values() for v in g.values())
    print(f'assets_index.json: {sum(len(g) for g in index.values())} entries, '
          f'{tot_s >> 20} MB src -> {tot_w >> 20} MB web ({out})')

if __name__ == '__main__':
    main()
