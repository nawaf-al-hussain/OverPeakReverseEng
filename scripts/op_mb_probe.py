#!/usr/bin/env python3
"""op_mb_probe.py — probe MonoBehaviour typetree availability in OverPeak data."""
import os, sys, json

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, 'merged/assets/bin/Data')

import UnityPy

def main():
    files = []
    for root, _, fns in os.walk(DATA):
        for fn in fns:
            if fn.endswith(('.assets', '.bundle', '.unity3d', '.resource')) or fn.startswith(('level', 'sharedassets')):
                files.append(os.path.join(root, fn))
    print(f'{len(files)} candidate files')
    total_mb = 0
    tt_ok = 0
    tt_fail = 0
    sample = None
    script_counts = {}
    for p in files:
        try:
            env = UnityPy.load(p)
        except Exception as e:
            print(f'  load fail {os.path.basename(p)}: {e}')
            continue
        for obj in env.objects:
            if obj.type.name == 'MonoBehaviour':
                total_mb += 1
                if total_mb % 500 == 0 and sample is None:
                    pass
                if tt_fail == 0 and tt_ok == 0:
                    try:
                        tt = obj.read_typetree()
                        tt_ok += 1
                        if sample is None:
                            sample = (os.path.basename(p), obj.path_id, list(tt.keys())[:14])
                    except Exception as e:
                        tt_fail += 1
                        print(f'  typetree fail: {os.path.basename(p)} path_id={obj.path_id}: {str(e)[:80]}')
    print(f'MonoBehaviours: {total_mb}, typetree sample ok={tt_ok} fail={tt_fail}')
    if sample:
        print('sample:', sample)

if __name__ == '__main__':
    main()
