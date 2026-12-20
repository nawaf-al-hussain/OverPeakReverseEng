#!/usr/bin/env python3
"""op_rusrtex_extract.py — decrypt the full RUSRTEX1 payload and extract textures.

Payload (blob bytes 96..) XOR keystream starting at position 64 (the
PayloadKeystreamOffset=64 const) = a UnityFS bundle (Unity 6000.3.20f1).
Extract all Texture2D as PNG, verify programmatically, cross-check against
the 475-entry TextureBundleBindings manifest.
"""
import struct, os, sys, time, json

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOB = os.path.join(WORK, 'merged/assets/7nMInqmA6YzXrqkatyLJ5Q')
KEYF = os.path.join(WORK, 'key_real.bin')
OUTBUNDLE = os.path.join(WORK, 'assets/extract/rusrtex_pack/decrypted.unity3d')
OUTDIR = os.path.join(WORK, 'assets/extract/rusrtex_pack')

SIGMA = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574]

def rotl(v, n):
    v &= 0xffffffff
    return ((v << n) | (v >> (32 - n))) & 0xffffffff

def qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = rotl(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = rotl(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = rotl(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = rotl(s[b] ^ s[c], 7)

def chacha_block(state16):
    w = list(state16)
    for _ in range(10):
        qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15)
        qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14)
    return struct.pack('<16I', *[(a + b) & 0xffffffff for a, b in zip(w, state16)])

def decrypt_stream(data, key, nonce, ks_start=64):
    kw = list(struct.unpack('<8I', key))
    n0, n1, n2 = struct.unpack('<3I', nonce)
    out = bytearray(len(data))
    pos = ks_start
    done = 0
    t0 = time.time()
    while done < len(data):
        ctr = pos >> 6
        st = SIGMA + kw + [ctr & 0xffffffff, n0 ^ (ctr >> 32), n1, n2]
        blk = chacha_block(st)
        off = pos & 0x3f
        n = min(64 - off, len(data) - done)
        seg = blk[off:off + n]
        for i in range(n):
            out[done + i] = data[done + i] ^ seg[i]
        pos += n
        done += n
        if done % (8 << 20) < 64:
            print(f'  {done >> 20}/{len(data) >> 20} MB {time.time()-t0:.0f}s', flush=True)
    return bytes(out)

def main():
    key = open(KEYF, 'rb').read()
    hdr = open(BLOB, 'rb').read(96)
    nonce = hdr[16:28]
    f = open(BLOB, 'rb')
    f.seek(96)
    payload = f.read()
    f.close()
    print(f'payload: {len(payload)} B')
    if os.path.exists(OUTBUNDLE) and os.path.getsize(OUTBUNDLE) == 96 + len(payload):
        print('decrypted bundle already on disk — skipping decrypt')
    else:
        dec = decrypt_stream(payload, key, nonce, ks_start=64)
        assert dec[:7] == b'UnityFS', dec[:16]
        os.makedirs(os.path.dirname(OUTBUNDLE), exist_ok=True)
        open(OUTBUNDLE, 'wb').write(dec)
        print(f'decrypted UnityFS written: {OUTBUNDLE} ({len(dec)} B)')

    import UnityPy
    env = UnityPy.load(OUTBUNDLE)
    os.makedirs(OUTDIR, exist_ok=True)
    n_tex = 0
    n_ok = 0
    failures = []
    manifest_names = set()
    bj = os.path.join(WORK, 'bindings.json')
    if os.path.exists(bj):
        manifest_names = set(json.load(open(bj)).get('texture_names', []))
    for obj in env.objects:
        if obj.type.name == 'Texture2D':
            n_tex += 1
            try:
                tex = obj.read()
                img = tex.image
                name = tex.m_Name or f'tex_{obj.path_id}'
                img.save(os.path.join(OUTDIR, f'{name}.png'))
                n_ok += 1
            except Exception as e:
                failures.append((getattr(obj, 'path_id', '?'), str(e)[:100]))
    print(f'Texture2D objects: {n_tex}, saved: {n_ok}, failed: {len(failures)}')
    for p, e in failures[:20]:
        print(f'  FAIL path_id={p}: {e}')
    # inventory
    inv = []
    for fn in sorted(os.listdir(OUTDIR)):
        if fn.endswith('.png'):
            inv.append({'file': fn, 'size': os.path.getsize(os.path.join(OUTDIR, fn))})
    json.dump({'bundle': 'decrypted.unity3d', 'texture_count': n_tex,
               'saved_png': n_ok, 'manifest_names': len(manifest_names),
               'files': inv},
              open(os.path.join(OUTDIR, 'inventory.json'), 'w'), indent=1)
    name_hits = sum(1 for fn in inv if fn['file'][:-4] in manifest_names)
    print(f'PNGs whose name matches the bindings manifest: {name_hits}/{len(inv)}')

if __name__ == '__main__':
    main()
