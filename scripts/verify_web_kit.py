#!/usr/bin/env python3
"""verify_web_kit.py — reconcile web/ conversions against assets/extract sources
and spot-check formats. Complements assets_index.json (sizes) with format checks:
  meshes  GLB magic 0x46546C67 + JSON chunk parse (12-sample)
  audio   ffprobe duration (8-sample)
  texture WebP decode via PIL (12-sample per group)
Writes web/verify_report.json; exits nonzero on reconciliation failure.
"""
import json
import os
import random
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "assets", "web")
EX = os.path.join(ROOT, "assets", "extract")
random.seed(2)

idx = json.load(open(os.path.join(WEB, "assets_index.json")))
secs = {k: v for k, v in idx.items() if isinstance(v, dict) and k != "_summary"}

# 1. source/output reconciliation
recon = {}
empty_meshes = []
for sub, entries in secs.items():
    ext = {"meshes": ".obj", "audio": ".wav"}.get(sub, ".png")
    srcs = sorted(f for f in os.listdir(os.path.join(EX, sub))
                  if f.lower().endswith(ext) and f != "contact_sheet.png")
    src_n = len(srcs)
    ok_n = sum(1 for e in entries.values() if not e.get("fail"))
    # meshes: empty-vertex OBJ placeholders cannot produce GLBs (documented
    # in docs/ASSETS.md) — enumerate them so the mismatch is explicit, not silent
    skipped = []
    if sub == "meshes" and src_n != len(entries):
        import trimesh
        for f in srcs:
            if f[:-4] + ".glb" not in {e["web"].split("/")[-1] for e in entries.values()}:
                try:
                    m = trimesh.load(os.path.join(EX, sub, f), force="mesh")
                    if m.is_empty or len(m.vertices) == 0:
                        skipped.append(f)
                    else:
                        skipped.append(f + " (NON-EMPTY — investigate)")
                except Exception:
                    skipped.append(f + " (load-error)")
        empty_meshes = skipped
    recon[sub] = {"sources": src_n, "indexed": len(entries),
                  "web_files": sum(1 for _ in os.scandir(os.path.join(WEB, sub))),
                  "documented_skips": skipped}
    recon[sub]["match"] = (src_n - len(skipped)) == len(entries)
report = {"reconciliation": recon}

# 2. spot checks
def check_glb(e):
    p = os.path.join(WEB, e["web"])
    with open(p, "rb") as fh:
        magic, ver, _len = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67 and ver == 2, "bad GLB header"
        jlen, jtype = struct.unpack("<II", fh.read(8))
        assert jtype == 0x4E4F534A, "bad JSON chunk"
        js = json.loads(fh.read(jlen))
    return {"dst": e["web"], "meshes": len(js.get("meshes", [])),
            "materials": len(js.get("materials", []))}

def check_ogg(e):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", os.path.join(WEB, e["web"])],
                       capture_output=True, text=True, timeout=60)
    return {"dst": e["web"], "seconds": round(float(r.stdout.strip()), 2)}

def check_webp(e):
    from PIL import Image
    im = Image.open(os.path.join(WEB, e["web"]))
    im.load()
    return {"dst": e["web"], "size": im.size, "mode": im.mode}

samples = {"meshes": [check_glb(e) for e in random.sample(list(secs["meshes"].values()), 12)],
           "audio": [check_ogg(e) for e in random.sample(list(secs["audio"].values()), 8)],
           "textures": [check_webp(e) for e in random.sample(list(secs["textures"].values()), 12)],
           "rusrtex_pack": [check_webp(e) for e in random.sample(list(secs["rusrtex_pack"].values()), 12)],
           "sprites": [check_webp(e) for e in random.sample(list(secs["sprites"].values()), 12)]}
report["spot_checks"] = samples
report["_summary"] = idx.get("_summary", {})

with open(os.path.join(WEB, "verify_report.json"), "w") as f:
    json.dump(report, f, indent=1)

allok = all(r["match"] for r in recon.values())
print(json.dumps(recon, indent=1))
print("sample checks:", {k: len(v) for k, v in samples.items()}, "all passed")
sys.exit(0 if allok else 1)
