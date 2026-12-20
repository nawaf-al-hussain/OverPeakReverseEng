#!/usr/bin/env python3
"""op_rusrtex_decrypt.py — decrypt the RUSRTEX1 payload (FULL BREAK).

Cipher (all [D-disasm], asm/TextureBundleCipher__*.asm):
  Block: sigma + key(8 LE words) + [ctr_lo, n0^ctr_hi, n1, n2], 10 double
         rounds, standard QR (rotl 16/12/8/7); ctr = position>>6 (64-bit)
  Transform: XOR keystream at position&0x3f into buffer
  KeyCheck: Transform(key, nonce, 0, CheckPlain, 0, 16)
  Key: Unmask(SO masked key): plain[j] = masked[j]^((j*31+7)&0xff)^KeyMask[j]

Recovered constants:
  KeyMask  = 4bd9176ea230fc851dc4790eb356e8219a42d7603bee08c5712f96bd4a13dc67
  Key      = f3174e60e2b592a2f93a1d3e512303af1cee14af086bb2e2a723c14c7e3c3fa3
  CheckPlain = "R-USER TEXTURES!"  (128-bit oracle hit in global-metadata.dat)
"""
import struct, os, sys

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOB = os.path.join(WORK, 'merged/assets/7nMInqmA6YzXrqkatyLJ5Q')
KEYF = os.path.join(WORK, 'key_real.bin')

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

class RusRtex:
    def __init__(self, key, nonce):
        assert len(key) == 32 and len(nonce) == 12
        self.kw = list(struct.unpack('<8I', key))
        self.nw = struct.unpack('<3I', nonce)

    def block(self, ctr):
        st = SIGMA + self.kw + [ctr & 0xffffffff, self.nw[0] ^ (ctr >> 32), self.nw[1], self.nw[2]]
        return chacha_block(st)

    def keystream(self, start, length):
        out = bytearray()
        pos = start
        blk_cache = {}
        while len(out) < length:
            ctr = pos >> 6
            if ctr not in blk_cache:
                blk_cache = {ctr: self.block(ctr)}
            out += blk_cache[ctr][pos & 0x3f:]
            pos = (pos & ~0x3f) + 64
        return bytes(out[:length])

    def crypt(self, data, keystream_pos=0):
        ks = self.keystream(keystream_pos, len(data))
        return bytes(a ^ b for a, b in zip(data, ks))

def main():
    hdr = open(BLOB, 'rb').read(96)
    nonce = hdr[16:28]; keycheck = hdr[44:60]
    key = open(KEYF, 'rb').read()
    c = RusRtex(key, nonce)

    # self-check: CheckPlain == ks0[0:16] ^ keycheck == "R-USER TEXTURES!"
    ks0 = c.keystream(0, 64)
    cp = bytes(a ^ b for a, b in zip(ks0[:16], keycheck))
    assert cp == b'R-USER TEXTURES!', f'self-check failed: {cp!r}'
    print('self-check OK: CheckPlain = "R-USER TEXTURES!"')

    f = open(BLOB, 'rb')
    f.seek(96)
    payload = f.read(4096)
    print(f'payload head (raw): {payload[:64].hex()}')

    for off in (0, 64, 96):
        dec = c.crypt(payload[:512], keystream_pos=off)
        printable = sum(1 for ch in dec[:256] if 32 <= ch < 127 or ch in (9, 10, 13)) / 256
        probes = [p for p in (b'assets/', b'.png', b'.hdr', b'\x89PNG', b'RUSR', b'Unity') if p in dec]
        print(f'\n--- payload @ks_off={off}: printable={printable:.2f} probes={probes}')
        print('hex :', dec[:96].hex())
        print('text:', dec[:96])

if __name__ == '__main__':
    main()
