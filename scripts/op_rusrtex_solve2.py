#!/usr/bin/env python3
"""op_rusrtex_solve2.py — RUSRTEX1 solve, general search variant.

Oracle flipped: for each mask candidate x each state arrangement, compute
cp = ChaCha_block0(key,nonce)[0:16] ^ header_keycheck  and SEARCH the
metadata/.so for those exact 16 bytes. If the mask is right, the real
CheckPlain (an InitializeArray'd byte[16]) MUST exist in the metadata
default-value blob — hit => (mask, layout) confirmed, no false positives.

Mask candidates: every 32B window in the blob region + int[] derivations.
"""
import struct, os, itertools, sys

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOB = os.path.join(WORK, 'merged/assets/7nMInqmA6YzXrqkatyLJ5Q')
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')
SO   = os.path.join(WORK, 'merged/lib/arm64-v8a/libil2cpp.so')
KEYF = os.path.join(WORK, 'key.bin')

SIGMA = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574]

def rotl(v, n):
    v &= 0xffffffff
    return ((v << n) | (v >> (32 - n))) & 0xffffffff

def qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = rotl(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = rotl(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = rotl(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = rotl(s[b] ^ s[c], 7)

def block0(key_words, tail_words):
    st = SIGMA + list(key_words) + list(tail_words)
    w = st[:]
    for _ in range(10):
        qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15)
        qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14)
    return struct.pack('<16I', *[(a + b) & 0xffffffff for a, b in zip(w, st)])

def unmask(masked, mask):
    return bytes(m ^ ((i * 31 + 7) & 0xff) ^ mask[i] for i, m in enumerate(masked))

def main():
    hdr = open(BLOB, 'rb').read(96)
    nonce = hdr[16:28]; salt = hdr[28:44]; keycheck = hdr[44:60]
    masked = open(KEYF, 'rb').read()
    meta = open(META, 'rb').read()
    so = open(SO, 'rb').read()
    anchor = meta.find(b'RUSRTEX1')

    region = meta[anchor - 128: anchor + 1024]
    RBASE = anchor - 128

    # ---- mask candidates ----
    masks = {}
    ints = list(struct.unpack('<40I', meta[anchor + 32: anchor + 32 + 160]))
    for off in range(0, 9):
        masks[f'int_off{off}'] = bytes(v & 0xff for v in ints[off:off + 32])
    masks['highent'] = meta[anchor + 176: anchor + 208]
    masks['highent_rev'] = masks['highent'][::-1]
    masks['zeros'] = b'\0' * 32
    for j in range(0, 1152 - 32):
        masks[f'region+{j}'] = region[j:j + 32]

    # dedupe
    uniq = {}
    for k, v in masks.items():
        uniq.setdefault(v.hex(), (k, v))
    print(f'{len(uniq)} unique mask candidates')

    n = struct.unpack('<3I', nonce)
    s = struct.unpack('<4I', salt)
    pools = []
    for clo in (0, 1):
        pools.append([('ctr_lo', clo), ('ctr_hi', 0), ('n0', n[0]), ('n1', n[1]), ('n2', n[2]),
                      ('s0', s[0]), ('s1', s[1]), ('s2', s[2]), ('s3', s[3])])
    perms = []
    for pool in pools:
        perms += list(itertools.permutations(pool, 4))
    print(f'{len(perms)} state arrangements')

    # fast search: region first (whole meta fallback flag)
    hits = []
    for hex_m, (mname, mask) in uniq.items():
        key = unmask(masked, mask)
        kw = list(struct.unpack('<8I', key))
        for combo in perms:
            blk = block0(kw, [v for _, v in combo])
            cp = bytes(a ^ b for a, b in zip(blk[:16], keycheck))
            i = meta.find(cp)
            if i >= 0:
                layout = [nm for nm, _ in combo]
                print(f'*** HIT mask={mname} tail={layout} cp={cp.hex()} @meta:{i}')
                hits.append((mname, mask, layout, i))
    print('search done,', len(hits), 'hits')

    if hits:
        mname, mask, layout, i = hits[0]
        key = unmask(masked, mask)
        open(os.path.join(WORK, 'keymask_real.bin'), 'wb').write(mask)
        open(os.path.join(WORK, 'key_real.bin'), 'wb').write(key)
        print(f'\nkeymask_real.bin = {mask.hex()}')
        print(f'key_real.bin     = {key.hex()}')
        # map the region entry the mask came from
        print(f'mask candidate "{mname}"')

if __name__ == '__main__':
    main()
