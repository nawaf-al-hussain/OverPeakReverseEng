#!/usr/bin/env python3
"""op_fieldinfo_resolve.py — bind cctor InitializeArray handle globals to
their RVA data via statically-initialized FieldInfo pointers in the .so.

Chain: handle global (adrp page:off) --RELATIVE reloc or .data.rel.ro-->
FieldInfo* {name*, type*, parent*, offset:i32, token:i32}
  token = 0x04000000 | fieldIndex  ->  metadata fieldDefs[fieldIndex]
        -> fieldDefaultValues (sorted by fieldIndex) -> dataIndex
        -> fieldAndParameterDefaultValueData = the raw RVA data

Validation: TextureBundleCipher globals 0x561f6a8 (Magic='RUSRTEX1'),
0x561f6b0 (CheckPlain='R-USER TEXTURES!'), 0x561f6b8 (KeyMask=4bd9176e...)
are already known — the resolver must reproduce them. Then applies to
EnergyConsumption globals 0x561afc0 (FLIGHT_BOOST_LEVEL) / 0x561afc8
(CHARGE_PUNCH_LEVEL).
"""
import struct, os, sys

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SO   = os.path.join(WORK, 'merged/lib/arm64-v8a/libil2cpp.so')
META = os.path.join(WORK, 'merged/assets/bin/Data/Managed/Metadata/global-metadata.dat')

def load_segments():
    from elftools.elf.elffile import ELFFile
    f = open(SO, 'rb')
    elf = ELFFile(f)
    segs = []
    for seg in elf.iter_segments():
        if seg['p_type'] == 'PT_LOAD':
            segs.append((seg['p_vaddr'], seg['p_filesz'], seg['p_offset']))
    return f, elf, segs

def va_to_off(segs, va):
    for vaddr, filesz, off in segs:
        if vaddr <= va < vaddr + filesz:
            return off + (va - vaddr)
    return None

def read_qword(elf, segs, va):
    o = va_to_off(segs, va)
    if o is None:
        return None
    f = open(SO, 'rb')
    f.seek(o); v = struct.unpack('<Q', f.read(8))[0]
    f.close()
    return v

def read_reloc(elf, va):
    """find RELATIVE reloc addend for va in .rela.dyn"""
    from elftools.elf.relocation import RelocationSection
    for sec in elf.iter_sections():
        if isinstance(sec, RelocationSection):
            for r in sec.iter_relocations():
                if r['r_offset'] == va and r['r_info_type'] == 0x102:  # R_AARCH64_RELATIVE
                    return r['r_addend']
    return None

def read_cstr(va, segs):
    o = va_to_off(segs, va)
    if o is None:
        return None
    f = open(SO, 'rb')
    f.seek(o); b = f.read(120)
    f.close()
    return b.split(b'\0')[0].decode('utf-8', 'replace')

def main():
    f, elf, segs = load_segments()
    meta = open(META, 'rb').read()

    # --- metadata v39 header walk ---
    # header is 380B; fieldDefaultValues + fieldAndParameterDefaultValueData
    # offsets: scan header qwords for a plausible pair. Use known offsets from
    # the heroes parser approach: find tables by count*stride sanity.
    # v39 Il2CppGlobalMetadataHeader: sequential int32 fields. We locate
    # fieldDefaultValueCount/Offset and fieldAndParameterDefaultValueData
    # by matching a sorted (fieldIndex, dataIndex) int32-pair table.
    hdr = meta[:380]
    vals = struct.unpack('<95I', hdr)
    fdv_off = fdv_cnt = fpdv_off = fpdv_sz = None
    # heuristic: fieldDefaultValues entries are {fieldIndex, typeIndex, dataIndex}
    # 12B each, strictly increasing fieldIndex. Try every (off, count) pair.
    for i in range(0, 94, 2):
        off, cnt = vals[i], vals[i + 1]
        if 0 < cnt < 200000 and 0 < off < len(meta) and off + cnt * 12 < len(meta):
            b = meta[off:off + min(cnt, 6) * 12]
            ok = True
            last = -1
            for j in range(min(cnt, 6)):
                fi, ti, di = struct.unpack('<iii', b[j * 12:j * 12 + 12])
                if fi <= last or fi > 400000 or di < 0:
                    ok = False; break
                last = fi
            if ok and cnt > 10000:
                fdv_off, fdv_cnt = off, cnt
                print(f'fieldDefaultValues @ {off} count {cnt} (sanity: first entries sorted)')
                break
    assert fdv_off, 'fieldDefaultValues table not located'

    # locate fieldAndParameterDefaultValueData: header has offset+size pair
    # after fieldDefaultValues entries in header order; find via largest
    # plausible blob that contains our known anchors
    anchor = meta.find(b'RUSRTEX1')
    best = None
    for i in range(0, 94, 2):
        off, sz = vals[i], vals[i + 1]
        if 0 < sz < len(meta) and 0 < off < len(meta) and off <= anchor < off + sz:
            if best is None or sz > best[1]:
                best = (off, sz)
    fpdv_off, fpdv_sz = best
    print(f'fieldAndParameterDefaultValueData @ {fpdv_off} size {fpdv_sz}')

    fdv = {}
    b = meta[fdv_off:fdv_off + fdv_cnt * 12]
    for j in range(fdv_cnt):
        fi, ti, di = struct.unpack('<iii', b[j * 12:j * 12 + 12])
        fdv[fi] = di

    def field_name(fi):
        """fieldDefs: stride from dump verification = 0x0A? compute by known
        neighbors; use header-derived: find fieldDefs via token approach not
        needed if we use dataIndex directly. Try name via string table using
        known v39 strides (fields 12B: nameIndex int32, typeIndex int32...)."""
        return None

    def resolve(slot_va, label):
        v = read_qword(elf, segs, slot_va)
        if v in (0, None):
            v = read_reloc(elf, slot_va)
        if not v or v < 0x1000:
            print(f'{label}: handle @0x{slot_va:x} -> not statically initialized ({v})')
            return None
        fi_off = va_to_off(segs, v)
        f2 = open(SO, 'rb')
        f2.seek(fi_off)
        info = f2.read(40)
        f2.close()
        name_p, type_p, parent_p, off32, token = struct.unpack('<QQQii', info[:32])
        name = read_cstr(name_p, segs)
        fi = token & 0x1ffffff if (token >> 25) == 2 else token & 0xffffff
        di = fdv.get(fi)
        data = meta[fpdv_off + di:fpdv_off + di + 24] if di is not None else None
        print(f'{label}: handle @0x{slot_va:x} -> FieldInfo @0x{v:x} name={name!r} '
              f'token=0x{token:08x} fieldIndex={fi} dataIndex={di}')
        if data:
            floats = struct.unpack('<6f', data)
            print(f'    data[0:24] = {data.hex()}  floats={floats}')
        return {'name': name, 'token': token, 'fieldIndex': fi, 'dataIndex': di,
                'data_hex': data.hex() if data else None}

    out = {}
    out['tc_magic'] = resolve(0x561f6a8, 'TC Magic   (expect RUSRTEX1)')
    out['tc_checkplain'] = resolve(0x561f6b0, 'TC CheckPl (expect R-USER TEXTURES!)')
    out['tc_keymask'] = resolve(0x561f6b8, 'TC KeyMask (expect 4bd9176e...)')
    out['ec_flight'] = resolve(0x561afc0, 'EC FLIGHT_BOOST_LEVEL')
    out['ec_charge'] = resolve(0x561afc8, 'EC CHARGE_PUNCH_LEVEL')
    import json
    json.dump(out, open(os.path.join(WORK, 'ladder_resolution.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
