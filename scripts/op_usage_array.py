#!/usr/bin/env python3
"""op_usage_array.py — locate the metadataUsages token array in the .so by
searching for the calibrated token run, then read entries 33/61 (EC ladders).

Expected (calibrated): usage[29]=0x0404544 (CheckPlain field 17732),
usage[35]=0x0404547 (Magic field 17735), usage[49]=0x040454E (KeyMask 17742).
"""
import struct, os, json

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SO   = os.path.join(WORK, 'merged/lib/arm64-v8a/libil2cpp.so')
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')

so = open(SO, 'rb').read()
meta = open(META, 'rb').read()

triples = [struct.unpack('<Iii', meta[8 + 12 * i: 20 + 12 * i]) for i in range(31)]
names = ['stringLiterals', 'stringLiteralData', 'strings', 'events', 'properties',
         'methods', 'parameterDefaultValues', 'fieldDefaultValues', 'defaultValueData',
         'fieldMarshaledSizes', 'parameters', 'fields', 'genericParameters',
         'genericParameterConstraints', 'genericContainers', 'nestedTypes',
         'interfaces', 'vtableMethods', 'interfaceOffsets', 'typeDefinitions',
         'images', 'assemblies', 'fieldRefs', 'referencedAssemblies', 'attributeData',
         'attributeDataRanges', 'unresolvedCallTypes', 'unresolvedCallRanges',
         'winRtTypeNames', 'winRtStrings', 'exportedTypes']
T = dict(zip(names, triples))
dvo = T['defaultValueData'][0]
fo, _, fc = T['fieldDefaultValues']
fdv = {}
for j in range(fc):
    fi = struct.unpack('<i', meta[fo + j * 10: fo + j * 10 + 4])[0]
    di = struct.unpack('<i', meta[fo + j * 10 + 6: fo + j * 10 + 10])[0]
    fdv[fi] = di

tok_magic = 0x04000000 | 17735      # 0x404547
tok_check = 0x04000000 | 17732      # 0x404544
tok_key   = 0x04000000 | 17742      # 0x40454e

pat = struct.pack('<Q', tok_magic)
idx = 0
found = []
while True:
    i = so.find(pat, idx)
    if i < 0:
        break
    found.append(i)
    idx = i + 1

print(f'token 0x{tok_magic:x} found at file offsets: {[hex(x) for x in found]}')
resolved = None
for off in found:
    # require usage[35-6]=check(29) and usage[35+14]=key(49) neighbors
    try:
        c = struct.unpack('<Q', so[off - 6 * 8: off - 6 * 8 + 8])[0]
        k = struct.unpack('<Q', so[off + 14 * 8: off + 14 * 8 + 8])[0]
    except Exception:
        continue
    if c == tok_check and k == tok_key:
        resolved = off
        print(f'ARRAY CONFIRMED @file 0x{off:x}: usage[29]=0x{c:x} usage[35]=0x{tok_magic:x} usage[49]=0x{k:x}')
        break

if resolved:
    base = resolved - 35 * 8          # usage[0] file offset
    for slot, label in ((0x21, 'FLIGHT_BOOST_LEVEL'), (0x3d, 'CHARGE_PUNCH_LEVEL')):
        tok = struct.unpack('<Q', so[base + slot * 8: base + slot * 8 + 8])[0]
        row = tok & 0x1FFFFFFF if tok >> 24 == 0x04 else tok & 0xFFFFFF
        di = fdv.get(row)
        data = meta[dvo + di: dvo + di + 24] if di is not None else None
        fl = struct.unpack('<6f', data) if data and len(data) == 24 else None
        print(f'{label}: slot 0x{slot:x} -> token 0x{tok:08x} field row {row} di {di} '
              f'floats {list(fl) if fl else None} data {data.hex() if data else None}')
    # dump a window for documentation
    lo = max(0, base - 16)
    print('\nusage array window (entries 21..63):')
    for i in range(21, 64):
        v = struct.unpack('<Q', so[base + i * 8: base + i * 8 + 8])[0]
        print(f'  usage[{i}] = 0x{v:08x}')
else:
    print('no array match — tokens not laid out as expected')
