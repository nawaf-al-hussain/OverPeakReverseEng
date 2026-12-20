#!/usr/bin/env python3
"""op_damage_constants.py — sweep ALL MonoBehaviour typetree dumps for
combat/damage/economy constants and emit port_data/damage_constants.json.

Per class: numeric fields matching combat-ish names, aggregated values,
cross-checked against dump.cs field declarations (single pass over dump.cs
for all classes). Unity boilerplate fields are filtered.
"""
import json, os, re, glob, collections

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MB = os.path.join(WORK, 'assets/monobehaviours')
DUMP = os.path.join(WORK, 'code/il2cpp_dump/dump.cs')
OUT = os.path.join(WORK, 'port_data/damage_constants.json')
SUM = os.path.join(WORK, 'port_data/damage_summary.txt')

BOILER = ('m_GameObject', 'm_Script', 'm_Enabled', 'm_Name', 'm_ObjectHideFlags',
          'm_CorrespondingSourceObject', 'm_PrefabInstance', 'm_EditorHideFlags',
          'm_EditorClassIdentifier', 'm_Component', 'm_Layer', 'm_Tag',
          'm_TransformParent', 'm_Children', 'm_Father', 'm_LocalRotation',
          'm_LocalPosition', 'm_LocalScale', 'm_RootOrder', 'm_LocalEulerAnglesHint')
FIELD_RE = re.compile(r'^\t+(?:public|private|protected|internal) '
                      r'([\w<>\[\],\. ]+?) (\w+); // (0x[0-9A-Fa-f]+)$')
NAME_RE = re.compile(r'(damage|dmg|hit|attack|power|force|health|\bhp\b|'
                     r'energy|cost|heal|dead|kill|stun|knock|combo|score|'
                     r'reward|coin|gem|exp)', re.I)

def dump_all_fields():
    """single pass over dump.cs -> {class: {field: (type, offset)}}"""
    tables = {}
    cur = None
    cls_re = re.compile(r'^(?:[\w ]+?\s)?class (\w+)\b')
    for ln in open(DUMP, encoding='utf-8', errors='replace'):
        if not ln.startswith('\t'):
            m = cls_re.match(ln.strip())
            cur = m.group(1) if m else cur
            continue
        if cur:
            fm = FIELD_RE.match(ln.rstrip())
            if fm:
                tables.setdefault(cur, {})[fm.group(2)] = (fm.group(1).strip(), fm.group(3))
    return tables

def flatten(v, prefix=''):
    out = {}
    if isinstance(v, dict):
        if set(v.keys()) <= {'x', 'y', 'z', 'w'} and 'x' in v:
            out[prefix or 'value'] = ','.join(str(v.get(k)) for k in ('x', 'y', 'z', 'w') if k in v)
            return out
        for k, sub in v.items():
            out.update(flatten(sub, f'{prefix}.{k}' if prefix else k))
    elif isinstance(v, list):
        for i, sub in enumerate(v[:8]):
            out.update(flatten(sub, f'{prefix}[{i}]'))
    elif isinstance(v, (int, float, bool)):
        out[prefix or 'value'] = v
    return out

def main():
    tables = dump_all_fields()
    classes = sorted(d for d in os.listdir(MB) if os.path.isdir(os.path.join(MB, d)))
    result = {}
    hits = 0
    for cls in classes:
        files = sorted(glob.glob(os.path.join(MB, cls, '*.json')))
        vals = collections.defaultdict(collections.Counter)
        inst = 0
        for f in files:
            try:
                data = json.load(open(f, encoding='utf-8'))
            except Exception:
                continue
            inst += 1
            for k, v in flatten(data).items():
                leaf = k.split('.')[-1].split('[')[0]
                if k.startswith(BOILER) or not isinstance(v, (int, float)) or isinstance(v, bool):
                    continue
                if NAME_RE.search(leaf):
                    vals[k][v] += 1
        if not vals:
            continue
        hits += 1
        dt = tables.get(cls, {})
        fields = {}
        for k, counter in sorted(vals.items()):
            leaf = k.split('.')[-1].split('[')[0]
            uniq = sorted(counter.items(), key=lambda kv: -kv[1])
            fields[k] = {
                'values': [u[0] for u in uniq[:24]],
                'unique': len(uniq),
                'instances': sum(counter.values()),
                'dump_cs_type': dt.get(leaf, ('?', '?'))[0],
                'dump_cs_offset': dt.get(leaf, ('?', '?'))[1],
            }
        result[cls] = {'instances': inst, 'files': len(files), 'fields': fields}
    json.dump(result, open(OUT, 'w'), indent=1)
    with open(SUM, 'w', encoding='utf-8') as w:
        w.write(f'classes with combat-ish numeric fields: {hits}/{len(classes)}\n\n')
        for cls, r in sorted(result.items()):
            w.write(f'### {cls} ({r["instances"]} inst / {r["files"]} files)\n')
            for k, f in sorted(r['fields'].items()):
                vs = ', '.join(str(v) for v in f['values'][:8])
                w.write(f'  {k} [{f["dump_cs_type"]}@{f["dump_cs_offset"]}] '
                        f'unique={f["unique"]} values: {vs}\n')
            w.write('\n')
    print(f'{hits}/{len(classes)} classes with matches -> {OUT}')
    print(f'summary -> {SUM}')

if __name__ == '__main__':
    main()
