#!/usr/bin/env python3
"""op_rusrtex_break.py — systematic final-break attempt on RUSRTEX1.

Known facts (docs/FILE_FORMATS.md, asm/TextureBundleCipher__*.asm):
  header 96B: magic(8) ver(4) u32(4) nonce(12)@16 salt(16)@28 keycheck(16)@44
              payloadlen(8)@56 reserved(32)@64 ; payload @96
  cipher: ChaCha20 variant, 'expand 32-byte k', 10 double rounds,
          rotations ror 16/20/24/25 (= rotl 16/12/8/7, standard),
          64-bit counter (lsr #0x20 split), PayloadKeystreamOffset 64
  Unmask: plain[i] = masked[i] ^ (i*31+7) ^ KeyMask[i]
  KeyCheck: Transform(key, nonce, 0, CheckPlain, 0, 16)

Unknowns: KeyMask (32B), CheckPlain (16B) — .cctor InitializeArray from
runtime FieldInfo data. Strategy here:
  1. anchor hunt: scan metadata + libil2cpp.so raw for b'RUSRTEX1'
     (the Magic static array is also InitializeArray-initialized, so its
     8B data must live in the metadata default-value blob or .so rodata)
  2. oracle round-trip: for candidate masks (keymask.bin, zeros, and any
     32B blobs found near the anchor), derive CheckPlain = ks0[0:16]^keycheck
     and search the metadata/.so for it — a hit confirms (mask, layout) pair
  3. structural payload probe: decrypt first KB and look for texture-path
     strings (assets/, .png) or PNG signature
"""
import struct, sys, os

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOB = os.path.join(WORK, 'merged/assets/7nMInqmA6YzXrqkatyLJ5Q')
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')
SO   = os.path.join(WORK, 'merged/lib/arm64-v8a/libil2cpp.so')
KEYF = os.path.join(WORK, 'key.bin')
MASKF = os.path.join(WORK, 'keymask.bin')

SIGMA = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574]

def rotl(v, n):
    v &= 0xffffffff
    return ((v << n) | (v >> (32 - n))) & 0xffffffff

def qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = rotl(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = rotl(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = rotl(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = rotl(s[b] ^ s[c], 7)

def chacha_block(key_words, ctr_words, nonce_words):
    """state = sigma(4) + key(8) + ctr + nonce, 10 double rounds."""
    assert len(ctr_words) + len(nonce_words) == 4, '12 words after key'
    st = SIGMA + list(key_words) + list(ctr_words) + list(nonce_words)
    w = st[:]
    for _ in range(10):
        qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15)
        qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14)
    return struct.pack('<16I', *[(a + b) & 0xffffffff for a, b in zip(w, st)])

def words_le(b):
    return list(struct.unpack('<%dI' % (len(b) // 4), b))

def keystream(key_words, nonce_bytes, layout, n_blocks, ctr0=0):
    """layout 'rfc': ctr32 @12, nonce12 @13..15.
       layout 'ctr64': ctr64 @12..13, nonce[0:8] @14..15."""
    out = b''
    for i in range(n_blocks):
        ctr = ctr0 + i
        if layout == 'rfc':
            blk = chacha_block(key_words, [ctr & 0xffffffff], words_le(nonce_bytes))
        else:
            blk = chacha_block(key_words, [ctr & 0xffffffff, ctr >> 32], words_le(nonce_bytes[:8]))
        out += blk
    return out

def unmask(masked, mask):
    return bytes(m ^ ((i * 31 + 7) & 0xff) ^ mask[i] for i, m in enumerate(masked))

def scan(path, needles):
    """return dict needle -> [offsets] (max 5 each)"""
    hits = {n: [] for n in needles}
    with open(path, 'rb') as f:
        data = f.read()
    for n in needles:
        start = 0
        while True:
            i = data.find(n, start)
            if i < 0: break
            hits[n].append(i)
            start = i + 1
            if len(hits[n]) >= 5: break
    return hits

def main():
    hdr = open(BLOB, 'rb').read(96)
    assert hdr[:8] == b'RUSRTEX1'
    nonce = hdr[16:28]; salt = hdr[28:44]; keycheck = hdr[44:60]
    masked = open(KEYF, 'rb').read()
    mask_cand = open(MASKF, 'rb').read()
    print(f'nonce  = {nonce.hex()}')
    print(f'salt   = {salt.hex()}')
    print(f'keychk = {keycheck.hex()}')
    print(f'masked = {masked.hex()}')
    print(f'maskC  = {mask_cand.hex()}')

    # ---- step 1: anchor hunt ----
    needles = [b'RUSRTEX1', masked, mask_cand]
    for path in (META, SO):
        print(f'\n--- scan {os.path.basename(path)} ({os.path.getsize(path)} B) ---')
        hits = scan(path, needles)
        for n, offs in hits.items():
            print(f'  {n.hex()[:32]}{".." if len(n) > 16 else ""}: {offs}')

    # ---- step 2: mask candidates -> key -> CheckPlain -> search ----
    masks = {'keymask.bin': mask_cand, 'zeros': b'\0' * 32}
    # harvest extra 32B candidates: bytes surrounding any 'RUSRTEX1' anchor
    anchors = []
    for path in (META, SO):
        hits = scan(path, [b'RUSRTEX1'])
        anchors += [(path, o) for o in hits[b'RUSRTEX1']]
    for path, o in anchors:
        with open(path, 'rb') as f:
            f.seek(max(0, o - 64)); ctx = f.read(o - max(0, o - 64) + 160)
        print(f'\nanchor {os.path.basename(path)}@{o} context:\n  {ctx.hex()}')
        for j in range(0, 160 - 32):
            masks[f'anchor@{o}+{j}'] = ctx[j:j + 32]

    print(f'\n--- CheckPlain oracle over {len(masks)} mask candidates x 2 layouts ---')
    for mname, mask in masks.items():
        key = unmask(masked, mask)
        kw = words_le(key)
        for layout in ('rfc', 'ctr64'):
            ks0 = keystream(kw, nonce, layout, 1)
            cp = bytes(a ^ b for a, b in zip(ks0[:16], keycheck))
            for path in (META, SO):
                hits = scan(path, [cp])
                if hits[cp]:
                    print(f'  *** HIT mask={mname} layout={layout} CheckPlain={cp.hex()} '
                          f'in {os.path.basename(path)} @ {hits[cp]}')
    print('  (no line above = no CheckPlain hit)')

    # ---- step 3: structural payload probe ----
    payload = open(BLOB, 'rb')
    payload.seek(96); pfirst = payload.read(1024); payload.close()
    print('\n--- payload structural probe (first 1KB) ---')
    for mname in ('keymask.bin', 'zeros'):
        mask = masks[mname]
        key = unmask(masked, mask); kw = words_le(key)
        for layout in ('rfc', 'ctr64'):
            for off in (0, 64, 96):
                ks = keystream(kw, nonce, layout, (off + 1024 + 63) // 64, ctr0=0)
                dec = bytes(a ^ b for a, b in zip(pfirst, ks[off:off + 1024]))
                score = sum(1 for c in dec[:256] if 32 <= c < 127 or c in (9, 10, 13)) / 256
                probes = [p for p in (b'assets/', b'.png', b'.hdr', b'RUSR', b'\x89PNG') if p in dec]
                flag = '  <== INTERESTING' if probes or score > 0.85 else ''
                print(f'  mask={mname} layout={layout} off={off}: printable={score:.2f} probes={probes}{flag}')
                if flag:
                    print(f'    head: {dec[:96].hex()}')
                    print(f'    txt : {dec[:96]}')

    # salt-as-nonce variants for completeness
    print('\n--- salt-as-nonce variants (mask=keymask.bin) ---')
    key = unmask(masked, masks['keymask.bin']); kw = words_le(key)
    for nz, nlabel in ((salt, 'salt16'), (salt[:12], 'salt12'), (salt[:8], 'salt8')):
        for layout in ('rfc', 'ctr64'):
            ks = keystream(kw, nz, layout, 3, ctr0=0)
            dec = bytes(a ^ b for a, b in zip(pfirst, ks[64:64 + 1024]))
            score = sum(1 for c in dec[:256] if 32 <= c < 127 or c in (9, 10, 13)) / 256
            print(f'  nonce={nlabel} layout={layout}: printable={score:.2f}')

if __name__ == '__main__':
    main()
