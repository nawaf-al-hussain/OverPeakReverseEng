#!/usr/bin/env python3
"""Disassemble a single method from OverPeak's libil2cpp.so by dump.cs RVA.

Usage: python3 disasm_one.py <class-method-key> <rva-hex> <max-instr>
Maps VA->file offset via ELF PT_LOAD headers, follows one `b` thunk veneer,
disassembles with capstone, writes .asm with call annotations (from dump.cs
RVA->name map) to work/overpeak/asm/.
"""
import sys, os, re, json
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

SO = "/tmp/my-project/work/overpeak/merged/lib/arm64-v8a/libil2cpp.so"
DUMPCS = "/tmp/my-project/work/overpeak/dump_out/dump.cs"
OUT = "/tmp/my-project/work/overpeak/asm"
RVA_MAP = "/tmp/my-project/work/overpeak/dump_out/rva_map.json"

def build_rva_map():
    if os.path.exists(RVA_MAP):
        return json.load(open(RVA_MAP))
    m = {}
    cur = None
    for ln in open(DUMPCS, encoding="utf-8", errors="replace"):
        mm = re.search(r"// RVA: (0x[0-9A-Fa-f]+)", ln)
        if mm:
            cur = mm.group(1).lower(); continue
        sm = re.match(r"\t(?:public|private|internal|protected|.*protected).*(?:static )?[\w<>\[\],\. ]*? (\w+)\(", ln)
        if sm and cur:
            m[cur] = sm.group(1)
    json.dump(m, open(RVA_MAP, "w"))
    return m

def va_to_off(so, va):
    for seg in so.iter_segments():
        if seg["p_type"] == "PT_LOAD":
            start = seg["p_vaddr"]; end = start + seg["p_filesz"]
            if start <= va < end:
                return seg["p_offset"] + (va - start), None
    return None, "not in any PT_LOAD"

def main():
    key, rva, maxi = sys.argv[1], sys.argv[2], int(sys.argv[3])
    va = int(rva, 16)
    so = ELFFile(open(SO, "rb"))
    off, err = va_to_off(so, va)
    if err:
        print("VA not mapped:", rva); return
    f = open(SO, "rb")
    f.seek(off); code = f.read(4096 * 4)
    cs = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    cs.detail = False
    # thunk follow: leading unconditional b
    first = None
    for i in cs.disasm(code, va):
        first = i; break
    note = ""
    if first and first.mnemonic == "b":
        tgt = int(first.op_str.replace("#", ""), 16)
        off2, err2 = va_to_off(so, tgt)
        if not err2:
            note = f"; thunk {rva} -> {hex(tgt)}\n"
            va, off = tgt, off2
            f.seek(off); code = f.read(4096 * 4)
    rmap = build_rva_map()
    out = [f"; {key}", note, f"; va {hex(va)} file off {hex(off)}"]
    n = 0
    for i in cs.disasm(code, va):
        line = f"  {hex(i.address)}  {i.mnemonic:<10s} {i.op_str}"
        if i.mnemonic in ("bl", "b") and i.op_str.startswith("#"):
            t = i.op_str.lstrip("#")
            nm = rmap.get(t.lower())
            if nm:
                line += f"   ; -> {nm}"
        out.append(line)
        n += 1
        if i.mnemonic == "ret" and n > 8:
            break
        if n >= maxi:
            break
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, key + ".asm")
    open(path, "w").write("\n".join(out) + "\n")
    print(f"wrote {path} ({n} instrs)")
    print("\n".join(out[:20]))

if __name__ == "__main__":
    main()
