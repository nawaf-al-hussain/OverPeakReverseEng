#!/usr/bin/env python3
"""op_rusrtex_solve3.py — focused solve using asm-confirmed layout.

From asm (TextureBundleCipher__Block/KeyCheck/Unmask/cctor):
  Block state: sigma + key(8 LE words via ReadUInt) + [pos_lo, n0^pos_hi, n1, n2]
  KeyCheck: Transform(key, nonce, pos=0, CheckPlain, 0, 16) → block 0
  => ks0 = ChaCha20_RFC8439_block0(key, nonce); header_keycheck = CheckPlain ^ ks0[0:16]
  Unmask: key[j] = masked[j] ^ ((j*31+7)&0xff) ^ KeyMask[j]
  cctor: magic=byte[8]←global_6a8, checkplain=byte[16]←global_6b0, keymask=byte[32]←global_6b8

Oracle: cp = ks0[0:16] ^ keycheck must exist verbatim in the metadata
default-value blob (or .so rodata) — 128-bit exact, no false positives.
Endianness variants for ReadUInt included (LE primary, BE fallback).
"""
import struct, os, itertools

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

def rfc_block0(key_words, nonce_words):
    st = SIGMA + list(key_words) + [0] + list(nonce_words)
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
    print(f'anchor={anchor} keycheck={keycheck.hex()} nonce={nonce.hex()}')

    masks = {}
    ints = list(struct.unpack('<40I', meta[anchor + 32: anchor + 192]))
    for off in range(0, 9):
        masks[f'int_off{off}'] = bytes(v & 0xff for v in ints[off:off + 32])
    masks['highent'] = meta[anchor + 176: anchor + 208]
    masks['highent_rev'] = masks['highent'][::-1]
    masks['zeros'] = b'\0' * 32
    masks['old_keymask.bin'] = open(os.path.join(WORK, 'keymask.bin'), 'rb').read()
    region = meta[anchor - 128: anchor + 1024]
    for j in range(0, 1152 - 32):
        masks[f'reg+{j}'] = region[j:j + 32]
    uniq = {}
    for k, v in masks.items():
        uniq.setdefault(v.hex(), (k, v))
    print(f'{len(uniq)} unique masks')

    endians = ('<', '>')
    kws_by_endian = {}
    hits = []
    for hex_m, (mname, mask) in uniq.items():
        key = unmask(masked, mask)
        for ke in endians:
            kw = list(struct.unpack(ke + '8I', key))
            for ne in endians:
                nw = list(struct.unpack(ne + '3I', nonce))
                ks0 = rfc_block0(kw, nw)
                cp = bytes(a ^ b for a, b in zip(ks0[:16], keycheck))
                i = meta.find(cp)
                if i >= 0:
                    print(f'*** META HIT mask={mname} keyEnd={ke} nonceEnd={ne} cp={cp.hex()} @meta:{i}')
                    hits.append((mname, mask, ke, ne, cp, i))
                j = so.find(cp)
                if j >= 0:
                    print(f'*** SO HIT mask={mname} keyEnd={ke} nonceEnd={ne} cp={cp.hex()} @so:{j}')
                    hits.append((mname, mask, ke, ne, cp, ('so', j)))
    print('done,', len(hits), 'hits')
    if hits:
        mname, mask, ke, ne, cp, i = hits[0]
        key = unmask(masked, mask)
        open(os.path.join(WORK, 'keymask_real.bin'), 'wb').write(mask)
        open(os.path.join(WORK, 'key_real.bin'), 'wb').write(key)
        print(f'SAVED keymask_real.bin={mask.hex()}')
        print(f'SAVED key_real.bin={key.hex()}')

if __name__ == '__main__':
    main()
