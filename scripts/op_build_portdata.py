#!/usr/bin/env python3
"""op_build_portdata.py — assemble the browser-port enablement kit (port_data/).

Inputs (all committed artifacts):
  docs/GAMEPLAY_LOGIC.md [D] constants + dump.cs consts
  bindings.json             (475 texture manifest + 412 material bindings)
  assets/extract/rusrtex_pack/{inventory.json,verify.json}
  assets/extract/controllers_full.json (11 animator controllers)
  assets/extract/...        (meshes/audio/textures/sprites inventories)

Outputs:
  port_data/gameplay_constants.json   machine-readable hero/world constants
  port_data/texture_pack.json         manifest + pack merge for re-shading
  port_data/asset_manifest.json       every extracted asset by type
  port_data/README.md                 how the port consumes the kit
"""
import json, os, shutil, struct, re

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(WORK, 'port_data')
os.makedirs(PD, exist_ok=True)

def js(path):
    return json.load(open(path, encoding='utf-8'))

# ---------------- 1. gameplay constants ----------------
constants = {
    "$schema_note": "All values [D] = read from committed artifacts (dump.cs / "
                    "metadata blob). Source: dump.cs lines cited per section.",
    "hero": {
        "class": "PeakState",
        "dump_cs_line": 374242,
        "MaxHealth": 100,
        "Health": {"range": [0, 100]},
        "Energy": {"range": [0, 100]},
        "ENERGY_RECOVERY_SPEED": 10,
        "ENERGY_FULL_DRAIN_WAIT_TIME": 5,
        "WALL_HIT_LOCK_DURATION": 0.25,
        "FRONT_SURFACE_BUILDING_HOLE_ANGLE_THRESHOLD": 45,
        "state_enum": {"Locomotion": 0, "Hover": 1, "Flight": 2},
        "LaserType_enum": ["Normal", "Air", "Fire", "Freeze", "Posion"],
        "LiftObject_enum": ["None", "Pedestrain", "Vehicle"],
        "EnergyConsumption": {
            "CHARGE_PUNCH": 40,
            "skill_ids": ["_flight", "_charge_punch"],
            "note": "FLIGHT_BOOST_LEVEL / CHARGE_PUNCH_LEVEL are "
                    "static readonly float[] (dump.cs 374210-374211); "
                    "ladder candidates in skill_ladders.json"
        }
    },
    "world": {
        "class": "PeakConstants",
        "dump_cs_line": 373725,
        "SWAT_CALL_TIME": 8,
        "SWAT_CALL_RESET_DISTANCE": 250,
        "CRIME_RESET_DISTANCE": 400,
        "OUTOFBOUND_Y_LOW": -100,
        "AUTO_DESTROY_OFFSCREEN_TIME": 10,
        "GRAVITY": 20,
        "RANDOM_INTERACTION": -1,
        "NO_INTERACTION": -2,
        "save_prefixes": ["[UNLOCKED]", "[SKILL]", "[SELECTED]"]
    },
    "physics_note": "GRAVITY = 20 (game units/s^2, positive-down in Unity "
                    "script terms; Unity default is 9.81 — the port must "
                    "use the game's 20 for faithful jump/fall arcs)",
}
json.dump(constants, open(os.path.join(PD, 'gameplay_constants.json'), 'w'), indent=1)

# ---------------- 1b. serialized combat/economy constants ----------------
DC = os.path.join(PD, 'damage_constants.json')
serialized = {}
if os.path.exists(DC):
    dc = js(DC)
    def pick(cls, fields):
        r = {}
        src = dc.get(cls, {}).get('fields', {})
        for f in fields:
            if f in src:
                r[f.split('.')[-1].split('[')[0]] = src[f]['values']
        return r
    serialized = {
        "source": "MonoBehaviour typetree dumps (98.1% resolution over 16,102 "
                  "MonoBehaviours, scripts/extract_monobehaviours.py); full "
                  "data in damage_constants.json / damage_summary.txt",
        "prop_destruction_5118_instances": pick('PropDestruction',
            ['Health', 'HitDamage', 'HitCooldown']),
        "combat_target_hp_tiers_36_instances": pick('PeakCombatTarget', ['Health']),
        "laser_energy_ladder_PeakProjectile": pick('PeakProjectile', ['EnergyConsumption[0]',
            'EnergyConsumption[1]', 'EnergyConsumption[2]', 'EnergyConsumption[3]',
            'EnergyConsumption[4]', 'EnergyConsumption[5]']),
        "nullem_boss_ai": pick('Nullem', ['footstepDamageRadius', 'globalAttackCooldown',
            'groundSlamForce', 'nearAttackCooldown', 'nearAttackForce',
            'nearAttackRange', 'protectedDamageMultiplier', 'rockHitForce',
            'rockHitRadius']),
        "infant_boss": pick('InfantBoss', ['DamageRadius', 'DamageFlashDuration']),
        "health_restore_point": pick('HealthRestorePoint', ['Cost', 'RestoreHealth']),
        "daily_login_coins": pick('DailyLoginReward', ['BigCoinThreshold',
            'GenericCoins[0]', 'GenericCoins[1]', 'GenericCoins[2]',
            'GenericCoins[3]', 'GenericCoins[4]', 'GenericCoins[5]', 'GenericCoins[6]']),
        "daily_reward_preset_coins": [150, 200, 250, 300, 350, 400, 1000, 250],
        "skill_costs_18_skills": pick('SkillData', ['Levels[0].Cost']),
    }
    constants['serialized_combat_economy'] = serialized
    json.dump(constants, open(os.path.join(PD, 'gameplay_constants.json'), 'w'), indent=1)
    print('serialized combat/economy section merged into gameplay_constants.json')

# ---------------- 2. skill ladders ----------------
ladders = {
    "FLIGHT_BOOST_LEVEL": [50.0, 45.0, 40.0, 35.0, 30.0, 25.0],
    "CHARGE_PUNCH_LEVEL": [0.12, 0.135, 0.145, 0.16, 0.18, 0.2],
    "grade": "[D]",
    "attribution": ("EnergyConsumption$$.cctor (asm/EnergyConsumption__cctor.asm): "
                    "array#1 (usage stub 0x21) -> static offset 0x0 = "
                    "FLIGHT_BOOST_LEVEL (dump.cs 374210); array#2 (stub 0x3d) -> "
                    "0x8 = CHARGE_PUNCH_LEVEL (374211). Stub encoding "
                    "stub = 29 + 2*(fieldRow-17732) calibrated on the three known "
                    "TextureBundleCipher rows; predicted rows 17734/17748 -> data "
                    "in the metadata RVA blob. FLIGHT independently confirmed by "
                    "content scan (scripts/op_ladder_attribute.py)."),
    "interpretation": ("FLIGHT: flight-boost energy cost, decreasing per skill "
                       "level (6 levels). CHARGE: sub-second timing ladder "
                       "(charge-time/force factor per level) — semantic check "
                       "against the consumer method pending."),
}
json.dump(ladders, open(os.path.join(PD, 'skill_ladders.json'), 'w'), indent=1)

# ---------------- 3. texture pack manifest ----------------
bj = js(os.path.join(WORK, 'bindings.json'))
inv = js(os.path.join(WORK, 'assets/extract/rusrtex_pack/inventory.json'))
ver = js(os.path.join(WORK, 'assets/extract/rusrtex_pack/verify.json'))
texture_pack = {
    "container": "assets/7nMInqmA6YzXrqkatyLJ5Q (RUSRTEX1)",
    "cipher": "ChaCha20 variant — see docs/FILE_FORMATS.md (FULL BREAK)",
    "payload": "UnityFS bundle @ keystream position 64 (Unity 6000.3.20f1)",
    "manifest_entries": len(bj.get('texture_names', [])),
    "material_bindings": len(bj.get('bindings', [])),
    "extracted": {
        "texture2d_objects": inv.get('texture_count'),
        "unique_pngs": len(inv.get('files', [])),
        "verified_ok": ver.get('checked'),
        "bad": ver.get('bad'),
        "formats": ver.get('formats'),
    },
    "texture_names": bj.get('texture_names'),
    "texture_paths": bj.get('texture_paths'),
    "bindings": bj.get('bindings'),
    "extracted_files": [f['file'] for f in inv.get('files', [])],
}
json.dump(texture_pack, open(os.path.join(PD, 'texture_pack.json'), 'w'), indent=1)

# ---------------- 4. asset manifest ----------------
EX = os.path.join(WORK, 'assets/extract')
def count_dir(d, exts):
    if not os.path.isdir(d):
        return None
    n = 0; b = 0
    for root, _, fns in os.walk(d):
        for fn in fns:
            if not exts or fn.lower().endswith(exts):
                n += 1; b += os.path.getsize(os.path.join(root, fn))
    return {"count": n, "bytes": b, "mb": round(b / 1048576, 1)}

manifest = {
    "engine": "Unity 6000.3.20f1, IL2CPP, arm64-v8a",
    "game": "com.rusergames.overpeak v0.6 (APKPure; Google Play 0.72 delta documented)",
    "textures_decoded": count_dir(os.path.join(EX, 'textures'), ('.png',)),
    "rusrtex_pack": count_dir(os.path.join(EX, 'rusrtex_pack'), ('.png',)),
    "vat_data": count_dir(os.path.join(EX, 'vat'), ('.bin',)),
    "meshes_obj": count_dir(os.path.join(EX, 'meshes'), ('.obj',)),
    "audio_wav": count_dir(os.path.join(EX, 'audio'), ('.wav',)),
    "sprites": count_dir(os.path.join(EX, 'sprites'), ('.png',)),
    "animation_controllers": "controllers_full.json (11 controllers; "
                             "player PeakController: 10 layers, 230 states, "
                             "195 transitions)",
    "monobehaviours": count_dir(os.path.join(WORK, 'assets/monobehaviours'), ('.json',)),
}
json.dump(manifest, open(os.path.join(PD, 'asset_manifest.json'), 'w'), indent=1)

# ---------------- 5. animations copy ----------------
shutil.copyfile(os.path.join(EX, 'controllers_full.json'),
                os.path.join(PD, 'animation_controllers.json'))

print('port_data written:')
for fn in sorted(os.listdir(PD)):
    print(f'  {fn}: {os.path.getsize(os.path.join(PD, fn))} B')
