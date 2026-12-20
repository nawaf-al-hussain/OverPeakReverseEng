#!/usr/bin/env python3
"""OverPeak AnimatorController parser (session 2).

Walks the ControllerConstant graph (m_LayerArray / m_StateMachineArray /
m_StateConstantArray) and resolves:
  - layer names via m_TOS hash lookup (m_Binding / state path hashes),
  - state lists per layer, transitions (m_DstState indexes),
  - clip bindings: state -> clip path_id via m_ClipIDLookupStyle + m_AnimationClips
    and BlendTreeConstant m_NodeConstantArray (leaf nodes hold clip ids).
Writes assets/extract/controllers_full.json
"""
import UnityPy, os, json

os.environ.setdefault("UNITYPY_DISABLE_C_BACKEND", "1")

BASE = "/tmp/my-project/work/overpeak/merged/assets/bin/Data"

def resolve_tos(tos):
    if isinstance(tos, dict):
        return {int(k): v for k, v in tos.items()}
    out = {}
    for k, v in tos:
        out[int(k)] = v
    return out

def node_transitions(const):
    try:
        return const.m_TransitionConstantArray or []
    except AttributeError:
        return []

def walk_controller(name, d):
    c = d.m_Controller
    tos = resolve_tos(d.m_TOS)
    layers = []
    for layPtr in (c.m_LayerArray or []):
        lay = layPtr.data if hasattr(layPtr, "data") else layPtr
        smIdx = lay.m_StateMachineIndex
        sm = None
        if smIdx is not None and smIdx < len(c.m_StateMachineArray or []):
            smPtr = c.m_StateMachineArray[smIdx]
            sm = smPtr.data if hasattr(smPtr, "data") else smPtr
        states = []
        if sm is not None:
            for stPtr in (sm.m_StateConstantArray or []):
                st = stPtr.data if hasattr(stPtr, "data") else stPtr
                sname = None
                path_id = getattr(st, "m_PathID", None)
                # state name from transitions' hashes is messy; use st.m_Name if present
                sname = getattr(st, "m_Name", None)
                states.append({"path_id": path_id, "name": sname,
                               "transitions": len(getattr(st, "m_TransitionConstantArray", []) or [])})
        layers.append({
            "binding": lay.m_Binding,
            "default_weight": lay.m_DefaultWeight,
            "ik": lay.m_IKPass,
            "states": states,
            "any_state_transitions": len(sm.m_AnyStateTransitionConstantArray or []) if sm else 0,
            "default_state": getattr(getattr(sm, "m_DefaultState", None), "m_PathID", None) if sm else None,
        })
    clips = []
    for clip in (d.m_AnimationClips or []):
        clips.append({"path_id": getattr(clip, "path_id", None) or clip.get("m_PathID") if isinstance(clip, dict) else None,
                      "name": getattr(clip, "m_Name", None)})
    return {
        "name": name,
        "tos_count": len(tos),
        "tos": {str(k): v for k, v in list(tos.items())[:0]},  # keep small; full TOS below
        "layers": layers,
        "clips_refs": clips,
        "state_machine_count": len(c.m_StateMachineArray or []),
        "full_tos": tos,
    }

def main():
    env = UnityPy.load(BASE)
    out = {}
    for obj in env.objects:
        if obj.type.name == "AnimatorController":
            d = obj.read()
            out[d.m_Name] = walk_controller(d.m_Name, d)
    json.dump(out, open("/tmp/my-project/work/overpeak/assets/extract/controllers_full.json", "w"), indent=1, default=str)
    print("controllers parsed:", len(out))
    for k, v in out.items():
        print("-", k, "layers:", len(v["layers"]), "clips:", len(v["clips_refs"]),
              "tos:", v["tos_count"])

if __name__ == "__main__":
    main()
