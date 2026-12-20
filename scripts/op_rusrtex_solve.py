#!/usr/bin/env python3
"""op_rusrtex_solve.py — solve RUSRTEX1 key material + state layout.

Anchor: 'RUSRTEX1' magic byte[8] found in global-metadata.dat default-value
blob (initialized via RuntimeHelpers.InitializeArray from RVA data).
Region layout hypothesis:
  magic byte[8]='RUSRTEX1' | 8 zeros | cp byte[16] | int[] mask (LE ints)

Oracle (exact, 128-bit): CheckPlain_candidate == ChaCha_block0(key, nonce)[0:16]
                          XOR header_keycheck
key = unmask(masked): masked[i] ^ ((i*31+7)&0xff) ^ KeyMask[i]

State layout solved EXHAUSTIVELY: the post-key 4 words of the ChaCha state
are drawn from pool {ctr_lo, ctr_hi, n0, n1, n2, s0..s3} in every possible
arrangement (9P4 = 3024) — the oracle admits no false positives.
"""
import struct, os, itertools

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOB = os.path.join(WORK, 'merged/assets/7nMInqmA6YzXrqkatyLJ5Q')
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')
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

def chacha_words(key_words, tail_words):
    st = SIGMA + list(key_words) + list(tail_words)
    w = st[:]
    for _ in range(10):
        qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15)
        qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14)
    return [(a + b) & 0xffffffff for a, b in zip(w, st)]

def block0(key_words, tail_words):
    return struct.pack('<16I', *chacha_words(key_words, tail_words))

def unmask(masked, mask):
    return bytes(m ^ ((i * 31 + 7) & 0xff) ^ mask[i] for i, m in enumerate(masked))

def main():
    hdr = open(BLOB, 'rb').read(96)
    nonce = hdr[16:28]; salt = hdr[28:44]; keycheck = hdr[44:60]
    masked = open(KEYF, 'rb').read()
    meta = open(META, 'rb').read()

    anchor = meta.find(b'RUSRTEX1')
    assert anchor > 0, 'anchor missing'
    print(f'anchor @ {anchor}')
    ctx = meta[anchor - 96: anchor + 448]
    print(f'context (-96..+448): {ctx.hex()}')

    # candidates from the blob region
    cp_blob = meta[anchor + 16: anchor + 32]
    ints_raw = meta[anchor + 32: anchor + 32 + 160]
    ints = list(struct.unpack('<40I', ints_raw))
    print(f'cp_blob  = {cp_blob.hex()}')
    print(f'int[]    = {ints}')
    mask_blob = bytes(v & 0xff for v in ints[:32])
    print(f'mask_blob(bytes of first 32 ints) = {mask_blob.hex()}')

    keys = {
        'mask_blob': unmask(masked, mask_blob),
        'zeros': unmask(masked, b'\0' * 32),
        'rawstream': unmask(masked, meta[anchor + 32: anchor + 64]),
    }
    for k, v in keys.items():
        print(f'key[{k}] = {v.hex()}')

    # word pool for the 4 post-key state slots
    n = struct.unpack('<3I', nonce)
    s = struct.unpack('<4I', salt)
    c0 = 0            # block 0 low counter (Transform position 0)
    c1 = 0            # high half
    pool = [('ctr_lo', c0), ('ctr_hi', c1), ('n0', n[0]), ('n1', n[1]), ('n2', n[2]),
            ('s0', s[0]), ('s1', s[1]), ('s2', s[2]), ('s3', s[3])]

    print('\n--- exhaustive state-layout solve (9P4, oracle = CheckPlain) ---')
    hits = []
    for kname, key in keys.items():
        kw = list(struct.unpack('<8I', key))
        for combo in itertools.permutations(pool, 4):
            blk = block0(kw, [v for _, v in combo])
            cp = bytes(a ^ b for a, b in zip(blk[:16], keycheck))
            if cp == cp_blob:
                layout = [nm for nm, _ in combo]
                print(f'*** SOLVED key={kname} tail={layout}')
                print(f'    key = {key.hex()}')
                print(f'    CheckPlain = {cp.hex()} (matches blob)')
                hits.append((kname, layout))
    if not hits:
        print('no solution with blob candidates — trying mask permutations...')
        # maybe mask order reversed / offset within int array
        for off in range(0, 9):
            m2 = bytes(v & 0xff for v in ints[off:off + 32])
            k2 = unmask(masked, m2)
            kw = list(struct.unpack('<8I', k2))
            for combo in itertools.permutations(pool, 4):
                blk = block0(kw, [v for _, v in combo])
                cp = bytes(a ^ b for a, b in zip(blk[:16], keycheck))
                if cp == cp_blob:
                    print(f'*** SOLVED mask_off={off} tail={[nm for nm, _ in combo]} key={k2.hex()}')
                    hits.append((f'mask_off{off}', [nm for nm, _ in combo]))
    print('done' if hits else 'NO HIT')

    # sanity print: the float ladder before the magic
    fl = struct.unpack('<6f', meta[anchor - 24: anchor])
    print(f'\nfloat ladder before magic = {fl}')

if __name__ == '__main__':
    main()
