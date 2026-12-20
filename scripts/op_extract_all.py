#!/usr/bin/env python3
"""OverPeak asset extraction (session 2): all asset types from data.unity3d."""
import UnityPy, os, json
from collections import Counter

os.environ.setdefault("UNITYPY_DISABLE_C_BACKEND", "1")
BUNDLE = "/tmp/my-project/work/overpeak/merged/assets/bin/Data/data.unity3d"
BASE = "/tmp/my-project/work/overpeak/assets/extract"

def main():
    env = UnityPy.load(BUNDLE)
    counts = Counter()
    for obj in env.objects:
        counts[obj.type.name] += 1
    json.dump(counts, open(BASE + "_inventory.json", "w"), indent=1)

    fails = []
    texmeta = []
    tdir = os.path.join(BASE, "textures")
    os.makedirs(tdir, exist_ok=True)
    for obj in env.objects:
        if obj.type.name != "Texture2D":
            continue
        try:
            d = obj.read()
            name = d.m_Name or f"tex_{obj.path_id}"
            img = d.image
            img.save(os.path.join(tdir, name + ".png"))
            texmeta.append({
                "name": name, "w": d.m_Width, "h": d.m_Height,
                "fmt": str(getattr(d, "m_TextureFormat", "")),
            })
        except Exception as e:
            fails.append(["Texture2D", obj.path_id, str(e)[:120]])

    json.dump(texmeta, open(os.path.join(tdir, "_meta.json"), "w"), indent=1)
    print("textures ok:", len(texmeta), "fails:", len(fails))
    for f in fails[:8]:
        print("  fail:", f)

    # AudioClip: names + duration info only (wav decode optional)
    adir = os.path.join(BASE, "audio")
    os.makedirs(adir, exist_ok=True)
    ameta = []
    for obj in env.objects:
        if obj.type.name != "AudioClip":
            continue
        try:
            d = obj.read()
            ameta.append({"name": d.m_Name, "samples": getattr(d, "m_Samples", None),
                          "channels": getattr(d, "m_Channels", None),
                          "freq": getattr(d, "m_Frequency", None)})
        except Exception as e:
            fails.append(["AudioClip", obj.path_id, str(e)[:120]])
    json.dump(ameta, open(os.path.join(adir, "_meta.json"), "w"), indent=1)
    print("audio clips:", len(ameta))

    # Cubemap + Sprite
    sdir = os.path.join(BASE, "sprites")
    os.makedirs(sdir, exist_ok=True)
    smeta = []
    for obj in env.objects:
        if obj.type.name == "Sprite":
            try:
                d = obj.read()
                img = d.image
                name = d.m_Name or f"sprite_{obj.path_id}"
                img.save(os.path.join(sdir, name + ".png"))
                smeta.append(name)
            except Exception as e:
                fails.append(["Sprite", obj.path_id, str(e)[:120]])
        elif obj.type.name == "Cubemap":
            try:
                d = obj.read()
                img = d.image
                name = d.m_Name or f"cube_{obj.path_id}"
                img.save(os.path.join(sdir, name + ".png"))
                smeta.append(name)
            except Exception as e:
                fails.append(["Cubemap", obj.path_id, str(e)[:120]])
    json.dump(smeta, open(os.path.join(sdir, "_meta.json"), "w"), indent=1)
    print("sprites+cubemaps:", len(smeta))

    # TextAsset raw
    tdir2 = os.path.join(BASE, "textassets")
    os.makedirs(tdir2, exist_ok=True)
    tmeta = []
    for obj in env.objects:
        if obj.type.name == "TextAsset":
            try:
                d = obj.read()
                raw = d.m_Script
                name = d.m_Name or f"ta_{obj.path_id}"
                with open(os.path.join(tdir2, name + ".bytes"), "wb") as w:
                    w.write(raw)
                tmeta.append(name)
            except Exception as e:
                fails.append(["TextAsset", obj.path_id, str(e)[:120]])
    print("textassets:", len(tmeta))

    # Mesh: export OBJ (vertices/triangles) summary + counts
    mdir = os.path.join(BASE, "meshes")
    os.makedirs(mdir, exist_ok=True)
    mmeta = []
    for obj in env.objects:
        if obj.type.name != "Mesh":
            continue
        try:
            d = obj.read()
            v = len(d.m_VertexData) if hasattr(d, "m_VertexData") else None
            name = d.m_Name or f"mesh_{obj.path_id}"
            try:
                obj_export = d.export()  # obj string in UnityPy
                open(os.path.join(mdir, name + ".obj"), "w").write(obj_export)
                mmeta.append(name)
            except Exception:
                mmeta.append(name + " [no-export]")
        except Exception as e:
            fails.append(["Mesh", obj.path_id, str(e)[:120]])
    json.dump(mmeta, open(os.path.join(mdir, "_meta.json"), "w"), indent=1)
    print("meshes:", len(mmeta))

    # AnimationClip: name + duration + events
    adir2 = os.path.join(BASE, "animations")
    os.makedirs(adir2, exist_ok=True)
    ameta2 = []
    for obj in env.objects:
        if obj.type.name != "AnimationClip":
            continue
        try:
            d = obj.read()
            name = d.m_Name or f"clip_{obj.path_id}"
            # Save m_ClipBindings? just summary
            ameta2.append({"name": name, "events": len(d.m_Events) if hasattr(d, "m_Events") else 0})
        except Exception as e:
            fails.append(["AnimationClip", obj.path_id, str(e)[:120]])
    json.dump(ameta2, open(os.path.join(adir2, "_meta.json"), "w"), indent=1)
    print("clips:", len(ameta2))

    # MonoScript: name + namespace + assembly
    ms = []
    for obj in env.objects:
        if obj.type.name == "MonoScript":
            try:
                d = obj.read()
                ms.append({"name": d.m_Name, "ns": getattr(d, "m_Namespace", ""),
                           "asm": getattr(d, "m_AssemblyName", "")})
            except Exception as e:
                fails.append(["MonoScript", obj.path_id, str(e)[:120]])
    json.dump(ms, open(os.path.join(BASE, "monoscripts.json"), "w"), indent=1)
    print("monoscripts:", len(ms))

    json.dump(fails, open("/tmp/my-project/work/overpeak/extract_failures.log", "w"), indent=1)
    print("FAILURES:", len(fails))
    for f in fails[:10]:
        print("  ", f)

if __name__ == "__main__":
    main()
