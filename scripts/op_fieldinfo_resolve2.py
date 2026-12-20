#!/usr/bin/env python3
"""op_fieldinfo_resolve2.py — definitive InitializeArray data attribution.

v39 header (MetadataV39.cs): sanity(4)+version(4) then 31 (offset:u32,
size:i32, count:i32) triples in fixed order (fieldDefaultValues = #7,
defaultValueData = #8, fields = #11). fdv entry stride 10 (fi:i32,
ti:u16, dataIndex:i32); fields entry stride 10 (name:u32, ti:u16, token:u32).

Chain: cctor handle slot (VA) --R_AARCH64_RELATIVE(1027) or static--> P
       ; qword at P = encoded metadata token (FieldInfo usage)
       ; fieldIndex = token & 0x1ffffff (or & 0xffffff for raw 0x04 tokens)
       ; fdv[fieldIndex].dataIndex -> defaultValueData blob -> RVA data

Validate on TextureBundleCipher slots (Magic/CheckPlain/KeyMask known),
then resolve EnergyConsumption FLIGHT_BOOST_LEVEL / CHARGE_PUNCH_LEVEL.
"""
import struct, os, json

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SO   = os.path.join(WORK, 'merged/lib/arm64-v8a/libil2cpp.so')
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')

def va_to_off(segs, va):
    for vaddr, filesz, off in segs:
        if vaddr <= va < vaddr + filesz:
            return off + (va - vaddr)
    return None

def read_at(segs, va, n):
    o = va_to_off(segs, va)
    if o is None:
        return None
    f = open(SO, 'rb'); f.seek(o); b = f.read(n); f.close()
    return b

def read_qword(segs, va):
    b = read_at(segs, va, 8)
    return struct.unpack('<Q', b)[0] if b else None

def build_reloc_map(elf):
    from elftools.elf.relocation import RelocationSection
    m = {}
    for sec in elf.iter_sections():
        if isinstance(sec, RelocationSection):
            for r in sec.iter_relocations():
                if r['r_info_type'] == 1027:  # R_AARCH64_RELATIVE
                    m[r['r_offset']] = r['r_addend']
    return m

def main():
    from elftools.elf.elffile import ELFFile
    f = open(SO, 'rb')
    elf = ELFFile(f)
    segs = [(s['p_vaddr'], s['p_filesz'], s['p_offset']) for s in elf.iter_segments() if s['p_type'] == 'PT_LOAD']
    relmap = build_reloc_map(elf)
    print(f'relative relocs: {len(relmap)}')

    meta = open(META, 'rb').read()
    assert meta[:4] == struct.pack('<I', 0xFAB11BAF) and struct.unpack('<I', meta[4:8])[0] == 39
    triples = []
    for i in range(31):
        o, s, c = struct.unpack('<Iii', meta[8 + 12 * i: 20 + 12 * i])
        triples.append((o, s, c))
    names = ['stringLiterals', 'stringLiteralData', 'strings', 'events', 'properties',
             'methods', 'parameterDefaultValues', 'fieldDefaultValues', 'defaultValueData',
             'fieldMarshaledSizes', 'parameters', 'fields', 'genericParameters',
             'genericParameterConstraints', 'genericContainers', 'nestedTypes',
             'interfaces', 'vtableMethods', 'interfaceOffsets', 'typeDefinitions',
             'images', 'assemblies', 'fieldRefs', 'referencedAssemblies', 'attributeData',
             'attributeDataRanges', 'unresolvedCallTypes', 'unresolvedCallRanges',
             'winRtTypeNames', 'winRtStrings', 'exportedTypes']
    T = dict(zip(names, triples))
    for k in ('fieldDefaultValues', 'defaultValueData', 'fields', 'strings', 'typeDefinitions'):
        print(f'{k}: off={T[k][0]} size={T[k][1]} count={T[k][2]}')

    # strings
    str_off, str_sz, _ = T['strings']
    def cstr(idx):
        e = meta.find(b'\0', str_off + idx)
        return meta[str_off + idx:e].decode('utf-8', 'replace')

    # fieldDefaultValues: stride 10 (ti u16) fallback 12 (ti i32)
    fo, fs, fc = T['fieldDefaultValues']
    stride = 10
    ok = True
    last = -1
    for j in range(min(fc, 2000)):
        fi, di = struct.unpack('<ii', meta[fo + j * stride: fo + j * stride + 8])
        if fi <= last or fi > 500000 or di < 0:
            ok = False; break
        last = fi
    if not ok:
        stride = 12
    fdv = {}
    for j in range(fc):
        fi = struct.unpack('<i', meta[fo + j * stride: fo + j * stride + 4])[0]
        di = struct.unpack('<i', meta[fo + j * stride + stride - 4: fo + j * stride + stride])[0]
        fdv[fi] = di
    print(f'fdv stride {stride}, {len(fdv)} entries')

    # fields: stride 4 + tis + 4; tis from fdv stride (2 if 10 else 4)
    tis = 2 if stride == 10 else 4
    fo2, fs2, fc2 = T['fields']
    fstride = 4 + tis + 4
    fields = {}
    for j in range(fc2):
        ni = struct.unpack('<I', meta[fo2 + j * fstride: fo2 + j * fstride + 4])[0]
        tok = struct.unpack('<I', meta[fo2 + j * fstride + 4 + tis: fo2 + j * fstride + 8 + tis])[0]
        fields[j] = (ni, tok)
    print(f'fields stride {fstride}, {len(fields)} entries')

    dvo, dvs, dvc = T['defaultValueData']
    print(f'defaultValueData blob: {dvo}..{dvo + dvs}')

    def resolve(slot_va, label, nbytes=32, expect=None):
        v = read_qword(segs, slot_va)
        if not v:
            v = relmap.get(slot_va)
        if not v:
            print(f'{label}: slot 0x{slot_va:x} empty, no reloc')
            return None
        stub = read_qword(segs, v)
        tok = stub if stub is not None and stub < (1 << 32) else v
        tok &= 0xFFFFFFFF
        if tok >> 24 == 0x04:
            fi = tok & 0xFFFFFF
        elif (tok >> 29) in (1, 2, 3, 4, 5):
            fi = tok & 0x1FFFFFFF
        else:
            fi = tok & 0xFFFFFF
        di = fdv.get(fi)
        data = meta[dvo + di: dvo + di + nbytes] if di is not None else None
        ni, ftok = fields.get(fi, (0, 0))
        name = cstr(ni) if ni else '?'
        verdict = ''
        if expect is not None and data is not None:
            verdict = '  <== OK' if data.startswith(expect) else f'  <== MISMATCH (expect {expect.hex()})'
        print(f'{label}: slot 0x{slot_va:x} -> P 0x{v:x} stub {stub} tok 0x{tok:08x} '
              f'fieldIndex={fi} name={name!r} ftoken=0x{ftok:08x} di={di} '
              f'data={data.hex() if data else None}{verdict}')
        return {'fieldIndex': fi, 'name': name, 'token': tok, 'dataIndex': di,
                'data': data.hex() if data else None}

    out = {}
    out['tc_magic'] = resolve(0x561f6a8, 'TC Magic  ', 16, b'RUSRTEX1')
    out['tc_checkplain'] = resolve(0x561f6b0, 'TC CheckPl', 16, b'R-USER TEXTURES!')
    out['tc_keymask'] = resolve(0x561f6b8, 'TC KeyMask', 32, bytes.fromhex('4bd9176ea230fc85'))
    out['ec_flight'] = resolve(0x561afc0, 'EC FLIGHT ', 24)
    out['ec_charge'] = resolve(0x561afc8, 'EC CHARGE ', 24)
    for k in ('ec_flight', 'ec_charge'):
        if out[k] and out[k]['data']:
            fl = struct.unpack('<6f', bytes.fromhex(out[k]['data']))
            print(f'{k} floats: {list(fl)}')
            out[k]['floats'] = list(fl)
    json.dump(out, open(os.path.join(WORK, 'ladder_resolution.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
