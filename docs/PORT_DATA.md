# Port Data — OverPeak : Action Game

Web-port enablement kit distilled from the already-extracted MonoBehaviour
typetree dumps (`assets/monobehaviours/`, 98.1% resolution over 16,102
MonoBehaviours) and the disassembly-confirmed findings in
`docs/GAMEPLAY_LOGIC.md`. Nothing in `port_data/` required new reverse
engineering at port time: every serialized value carries provenance back to a
committed dump or an annotated disassembly (`[D]` in GAMEPLAY_LOGIC.md).

Regenerate with:

```bash
python3 scripts/op_portdata_skills.py   # skills.json from SkillData/SkillGroupData
python3 scripts/convert_to_web.py       # assets/web/ from assets/extract (resume-safe)
python3 scripts/verify_web_kit.py       # reconciliation + format spot checks
python3 scripts/make_web_viewer.py      # assets/web/index.html static browser
```

## port_data/

| File | Contents | Source |
| --- | --- | --- |
| `gameplay_constants.json` | Hero core (`MaxHealth=100`, Energy 0–100, `ENERGY_RECOVERY_SPEED=10`, wall-hit lock 0.25 s), world constants (`GRAVITY=20`, `SWAT_CALL_TIME=8`, `CRIME_RESET_DISTANCE=400`, out-of-bounds Y=-100, auto-destroy 10 s), laser types, lift targets + the serialized combat/economy merge | `PeakState`/`PeakConstants` disassembly [D] + `damage_constants.json` |
| `damage_constants.json` (+ `damage_summary.txt`) | PropDestruction 5,118 instances HP tiers 1/5/10, HitDamage 1.0, HitCooldown 0.1; PeakCombatTarget HP tiers 10/20/100/500/600/1500; PeakProjectile laser energy ladder 60→30; Nullem boss AI (footstepDamageRadius 5, globalAttackCooldown 5, groundSlamForce 35, nearAttackCooldown 2, nearAttackForce 22, nearAttackRange 3.25, protectedDamageMultiplier 0.1, rockHitForce 25, rockHitRadius 2); InfantBoss DamageRadius 35 / flash 0.15; HealthRestorePoint 250 coins → 100 HP; DailyLoginReward [100,150,200,250,300,500,1000], BigCoinThreshold 500 | typetree sweep (`op_damage_constants.py`, 400 classes → 41 with numerics) |
| `skill_ladders.json` | Runtime `FLIGHT_BOOST_LEVEL=[50,45,40,35,30,25]`, `CHARGE_PUNCH_LEVEL=[0.12,0.135,0.145,0.16,0.18,0.2]` — attributed [D] via the usage-stub encoding calibrated on the RUSRTEX1 oracle rows | `EnergyConsumption$$.cctor` @0x2756b6c, metadata FieldInfo RVA blob |
| `skills.json` | The 18 serialized `SkillData` instances (unique_id, Title/Icon/PreviewVideo PPtrs, per-level `Cost` + effect-suffix `Tail`) and 4 `SkillGroupData` groups. Total upgrade cost 156,400 coins; e.g. `_charge_punch` [1200, 2000, 3200, 4800, 7000] ↔ +5%…+25%; `_fire_blow` [2600, 1400, 2100, 3000, 4200, 5700]. Title/Description PPtrs point at scene objects outside the MB dump and are kept verbatim | `assets/monobehaviours/SkillData/`, `SkillGroupData/` |
| `texture_pack.json` | RUSRTEX1 pack inventory: 469 textures (437 unique PNGs), bindings (412 material→texture), cipher artifacts | `op_rusrtex_extract.py`, `TextureBundleBindings.json` |
| `asset_manifest.json` | Extraction totals + per-type paths | `op_extract_all.py` |
| `animation_controllers.json` | 11 controllers; player `PeakController` = 10 layers / 230 states / 195 transitions + 10 crowd overrides | `op_controllers.py` |

### Health/economy model (what a port must reproduce)

Base HP is a constant (100); healing is coin-gated (250 coins → full HP at a
HealthRestorePoint); survival scaling happens through the 18-skill shop
(skills.json cost ladders) and the [D] runtime ladders (skill_ladders.json).
Prop destruction uses only three HP tiers + a flat 1.0 hit — the combat feel
comes from cooldowns and forces (Nullem boss AI block), not per-hit damage
rolls. Physics must use `GRAVITY=20`, not 9.81 (GAMEPLAY_LOGIC.md).

## assets/web/

| Group | Sources → outputs | Size (MiB src → web) |
| --- | --- | --- |
| `meshes/` | 592 OBJ → 568 GLB (24 `cs_*` empty rig helpers skipped, enumerated) | 167 → 36 |
| `audio/` | 750 WAV → 750 OGG (libvorbis q4) | 535 → 42 |
| `textures/` | 386 PNG → 386 WebP (lossless for normal/mask/emissive names) | 28 → 5 |
| `rusrtex_pack/` | 437 unique decrypted RUSRTEX1 PNGs → WebP | 164 → 48 |
| `sprites/` | 283 PNG → 283 WebP | 19 → 2 |

`assets_index.json` — 2,424 entries, **915 MiB → 134 MiB**, per-file
`{web, bytes_src, bytes_web}` (+ `_summary`). `verify_report.json` — 1:1
reconciliation per group (the only gap: the 24 empty-mesh OBJs, explicitly
enumerated) + random spot checks (12 GLB headers parsed, 8 OGG probed, 36
WebP decoded across groups). `index.html` — dependency-free static browser
(textures/pack/sprites previews, audio player, mesh list); serve `assets/web/`
over HTTP.

## Known gaps

1. Skill Title/Description strings live in scene/localization objects outside
   the typetree dump — resolve via the PPtrs kept in skills.json (needs a
   scene-bundle pass or the localization tables).
2. VAT (`*_Fracture_AnimTex`) textures are web-hostile by nature (RGBAFloat
   vertex-animation data): shipped as raw float32 `.bin` + sign-normalized
   previews + `vat_meta.json`; the FractureCellVAT shader consumes them.
3. 469 pack textures → 437 unique files: 32 same-name collisions in the pack
   manifest (documented in FILE_FORMATS.md §RUSRTEX1).
4. The original extraction also dropped 16 OBJs whose vertex streams were
   length 0 (they are not among the 592 sources; see ASSETS.md). The 24
   conversion skips above are placeholder rig primitives that DO ship but
   contain no vertices.
