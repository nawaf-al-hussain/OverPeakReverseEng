#!/usr/bin/env python3
"""op_stub_calibrate.py — calibrate the FieldInfo usage-token encoding using
the three KNOWN TextureBundleCipher blobs, then attribute the EC ladders.

Known ground truth (by content, in defaultValueData 6633496..7444621):
  Magic      'RUSRTEX1'          @ blob di = 6787080-6633496 = 153584
  CheckPlain 'R-USER TEXTURES!'  @ di = 6745800-6633496 = 112304
  KeyMask    4bd9176e...         @ di = 6787256-6633496 = 153760
Known stub tokens (from .data.rel.ro): Magic=0x80000023, CheckPlain=0x8000001d,
KeyMask=0x80000031. Match dataIndex -> fieldIndex -> derive encoding, then
resolve EC stubs (0x80000021 flight / 0x8000003d charge) + scan all float[6]
RVA defaults.
"""
import struct, os, json

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')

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

fdv = []
for j in range(fc):
    fi = struct.unpack('<i', meta[fo + j * 10: fo + j * 10 + 4])[0]
    di = struct.unpack('<i', meta[fo + j * 10 + 6: fo + j * 10 + 10])[0]
    fdv.append((fi, di))

by_di = {}
for fi, di in fdv:
    by_di.setdefault(di, []).append(fi)

def blob(off):
    return meta[dvo + off: dvo + off + 40]

ground = {'Magic@153584': 153584, 'CheckPlain@112304': 112304, 'KeyMask@153760': 153760}
print('--- ground-truth fdv rows ---')
rows = {}
for label, di in ground.items():
    fis = by_di.get(di) or by_di.get(di - 1) or []
    print(f'{label}: fdv fieldIndex(es) = {fis}; data={blob(di)[:24].hex()}')
    rows[label] = fis

# stub tokens from the resolver run
stubs = {'Magic': 0x23, 'CheckPlain': 0x1d, 'KeyMask': 0x31}
print('\n--- encoding check ---')
for label, stub in stubs.items():
    fis = rows.get(f'{label}@' + {'Magic': '153584', 'CheckPlain': '112304', 'KeyMask': '153760'}[label], [])
    print(f'{label}: stub idx 0x{stub:x}={stub}; fdv rows {fis}')

# scan: all fdv entries whose 24-byte data = 6 sane floats
print('\n--- all float[6]-shaped RVA defaults ---')
seen = set()
ladders = []
for fi, di in fdv:
    if di in seen:
        continue
    seen.add(di)
    d = blob(di)[:24]
    if len(d) < 24:
        continue
    try:
        fl = struct.unpack('<6f', d)
    except Exception:
        continue
    if all(0.0 <= v <= 1000.0 and v == v and abs(v) != float('inf') for v in fl):
        ladders.append((fi, di, fl))
for fi, di, fl in ladders:
    print(f'fieldIndex={fi} dataIndex={di} floats={list(fl)}')

json.dump({'ladders': [(fi, di, list(fl)) for fi, di, fl in ladders]},
          open(os.path.join(WORK, 'ladder_scan.json'), 'w'))
