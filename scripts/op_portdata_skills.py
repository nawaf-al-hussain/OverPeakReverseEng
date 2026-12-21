#!/usr/bin/env python3
"""op_portdata_skills.py — distill skill purchase/upgrade ladders from the
serialized SkillData / SkillGroupData MonoBehaviours into port_data/skills.json.

SkillData: unique_id + Title/Icon/PreviewVideo PPtrs + Levels[{Description PPtr,
Tail, Cost}] (upgrade cost ladder + effect-suffix text).
SkillGroupData: GroupTitle PPtr + Skills PPtr list (menu grouping).

Title/Description PPtrs reference scene objects not present in the MB dump
(m_FileID 0, same container); they are kept verbatim with their path_id for
later resolution. Output: port_data/skills.json with _src provenance.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MB = os.path.join(ROOT, "assets", "monobehaviours")
OUT = os.path.join(ROOT, "port_data", "skills.json")


def pid_of(path):
    m = re.search(r"_(\d+)\.json$", path)
    return int(m.group(1)) if m else None


def src(path):
    return {"path_id": pid_of(path), "script": os.path.basename(os.path.dirname(path))}


def main():
    skills = []
    for p in sorted(glob.glob(os.path.join(MB, "SkillData", "*.json"))):
        d = json.load(open(p))
        levels = []
        for lv in d.get("Levels") or []:
            levels.append({
                "cost": lv.get("Cost"),
                "tail": lv.get("Tail"),
                "description_ptr": lv.get("Description"),
            })
        skills.append({
            "_src": src(p),
            "unique_id": d.get("unique_id"),
            "title_ptr": d.get("Title"),
            "icon_ptr": d.get("Icon"),
            "preview_video_ptr": d.get("PreviewVideo"),
            "levels": levels,
        })
    skills.sort(key=lambda s: (s["unique_id"] or ""))

    groups = []
    for p in sorted(glob.glob(os.path.join(MB, "SkillGroupData", "*.json"))):
        d = json.load(open(p))
        groups.append({
            "_src": src(p),
            "group_title_ptr": d.get("GroupTitle"),
            "skills": [{"path_id": (x or {}).get("m_PathID")} for x in d.get("Skills") or []],
        })

    doc = {
        "_provenance": "Serialized SkillData/SkillGroupData ScriptableObjects "
                       "(assets/monobehaviours/). Level costs and effect-suffix "
                       "tails are serialized values; Title/Description PPtrs "
                       "reference scene/text objects outside the MB dump and are "
                       "kept for later resolution. Static [D] skill constants "
                       "(CHARGE_PUNCH=40 energy etc.) live in "
                       "port_data/gameplay_constants.json; runtime ladders in "
                       "port_data/skill_ladders.json.",
        "skill_count": len(skills),
        "group_count": len(groups),
        "skills": skills,
        "groups": groups,
    }
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
    total_cost = sum((lv.get("cost") or 0) for s in skills for lv in s["levels"])
    print(f"skills.json: {len(skills)} skills, {len(groups)} groups, "
          f"{sum(len(s['levels']) for s in skills)} levels, total upgrade cost {total_cost}")
    for s in skills[:4]:
        ladder = [lv.get("cost") for lv in s["levels"]]
        tails = [lv.get("tail") for lv in s["levels"]]
        print(f"  {s['unique_id']}: costs {ladder} tails {tails}")


if __name__ == "__main__":
    main()
