#!/usr/bin/env python3
"""op_ladder_attribute.py — attribute FLIGHT_BOOST_LEVEL / CHARGE_PUNCH_LEVEL
via the calibrated usage-encoding stub = 29 + 2*(fieldRow - 17732)
(3-point exact fit on TC CheckPlain/Magic/KeyMask: 17732->29, 17735->35,
17742->49). EC flight stub 0x21=33 -> row 17734; charge stub 0x3d=61 -> row
17750. Dump fdv rows 17725..17760 with field names + data to verify, then
read the two ladders' float[6].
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
fdv = {}
for j in range(fc):
    fi = struct.unpack('<i', meta[fo + j * 10: fo + j * 10 + 4])[0]
    di = struct.unpack('<i', meta[fo + j * 10 + 6: fo + j * 10 + 10])[0]
    fdv[fi] = di

# reverse: di -> field rows
by_di = {}
for fi, di in fdv.items():
    by_di.setdefault(di, []).append(fi)
print('known blob offsets -> rows:')
for off, lbl in ((6787056, 'float[6] 50..25'), (6787080, 'Magic'), (6787088, 'zeros8'),
                 (6787096, 'cp16?'), (6787112, 'int[36]'), (6787256, 'KeyMask')):
    di = off - dvo
    print(f'  {lbl} @blob di={di}: rows={by_di.get(di)}')

# predict rows from stubs
print('\n--- stub -> row -> data ---')
def row_for_stub(stub):
    d = stub - 29
    if d % 2:
        return None
    return 17732 + d // 2

out = {}
for stub, label in ((0x21, 'FLIGHT_BOOST_LEVEL'), (0x3d, 'CHARGE_PUNCH_LEVEL')):
    row = row_for_stub(stub)
    di = fdv.get(row)
    data = meta[dvo + di: dvo + di + 32] if di is not None else None
    fl = struct.unpack('<6f', data[:24]) if data and len(data) >= 24 else None
    print(f'{label}: stub 0x{stub:x} -> row {row} di {di}')
    print(f'   data32: {data.hex() if data else None}')
    print(f'   floats: {list(fl) if fl else None}')
    out[label] = {'stub': stub, 'row': row, 'dataIndex': di,
                  'data': data.hex() if data else None,
                  'floats': list(fl) if fl else None}

# also dump rows 17725..17760 for the full picture
print('\n--- fdv rows 17725..17760 ---')
fo2, _, fc2 = T['fields']
so_, ss_, sc_ = T['strings']
for row in range(17725, 17761):
    di = fdv.get(row)
    ni = struct.unpack('<I', meta[fo2 + row * 10: fo2 + row * 10 + 4])[0]
    e = meta.find(b'\0', so_ + ni)
    nm = meta[so_ + ni:e].decode('utf-8', 'replace')
    d = meta[dvo + di: dvo + di + 24] if di is not None else b''
    print(f'row {row}: name={nm!r} di={di} data24={d.hex()}')

json.dump(out, open(os.path.join(WORK, 'ladder_resolution.json'), 'w'), indent=1)
