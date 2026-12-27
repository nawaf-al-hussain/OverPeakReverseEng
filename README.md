# OverPeakReverseEng

Reverse engineering of **OverPeak : Action Game** (`com.rusergames.overpeak`,
R-USER Games, v0.6 / versionCode 2 — APKPure latest; Google Play has 0.72,
documented delta).

## Key findings

1. **Engine**: Unity 6000.3.20f1, IL2CPP, arm64-v8a, metadata v39 — dumped
   with the patched Il2CppDumper; strides independently verified
   (`code/il2cpp_dump/`).
2. **RUSRTEX1 encrypted texture pack** (53 MB `assets/7nMInqmA6YzXrqkatyLJ5Q`):
   **FULLY BROKEN (static analysis, no emulator needed)** — ChaCha20-variant
   cipher + exact state layout from disassembly; `KeyMask` recovered from the
   metadata RVA blob (anchor: literal `RUSRTEX1` @6787080); `CheckPlain` =
   `"R-USER TEXTURES!"` (128-bit oracle hit); payload decrypts at keystream
   position 64 to a UnityFS bundle: **469 textures extracted, 0 failures**
   (docs/FILE_FORMATS.md §RUSRTEX1).
3. **Hero gameplay constants** (docs/GAMEPLAY_LOGIC.md): `MaxHealth=100`,
   Energy 0-100, `CHARGE_PUNCH=40`, `ENERGY_RECOVERY_SPEED=10`, laser types
   (Normal/Air/Fire/Freeze/Poison), lift-target enums, SWAT/crime constants
   (`SWAT_CALL_TIME=8`, `CRIME_RESET_DISTANCE=400`, `GRAVITY=20`); skill
   ladders attributed **[D]**: `FLIGHT_BOOST_LEVEL=[50,45,40,35,30,25]`,
   `CHARGE_PUNCH_LEVEL=[0.12..0.2]` (metadata RVA blob + usage-stub
   encoding calibrated on the cipher rows; scripts/op_ladder_attribute.py).
4. **Combat/economy constants** (port_data/damage_constants.json, from a
   98.1%-resolved typetree pass over 16,102 MonoBehaviours): prop HP tiers
   1/5/10 (5,118 destructibles), target HP tiers 10/20/100/500/600/1500,
   laser energy ladder 60→30, Nullem boss AI, daily coins 100→1000,
   health restore 250 coins, 18 skill costs.
5. **Animations**: `PeakController` (player) = 10 layers, 230 states, 195
   transitions; 11 controllers + 10 overrides mapped (docs/ANIMATIONS.md).
6. **Assets**: 386 PNGs, 753 WAVs, 592 OBJs + 469 pack textures + **46
   FractureCellVAT textures** (format 20 = RGBAFloat — vertex animation,
   width=cellCount, height=frameCount×2, verified 46/46 against their
   serialized assets; docs/ASSETS.md).
7. **Browser-port kit** (docs/BROWSER_PORT.md, port_data/, assets/web/):
   stack recommendation, dump.cs→TS module mapping, and a full web conversion —
   2,424 assets, 915 MB → 134 MB (568 GLB meshes, 750 OGG clips, 1,106 WebP
   textures/sprites incl. the decrypted RUSRTEX1 pack), with
   `assets_index.json`, `verify_report.json` (1:1 reconciliation + format
   spot checks) and a dependency-free static browser (`assets/web/index.html`).
8. **Skill economy distilled** (port_data/skills.json): 18 skills / 4 groups /
   54 upgrade levels — full cost ladders with effect-suffix tails
   (e.g. `_charge_punch` 1200→7000 across +5%/…/+25%), 156,400 coins total;
   see docs/PORT_DATA.md.

## Layout

- `docs/` — APK_RECON, ASSETS, ANIMATIONS, GAMEPLAY_LOGIC, FILE_FORMATS,
  BROWSER_PORT, PORT_DATA
- `code/il2cpp_dump/` — dump.cs, script.json.gz, stringliteral.json,
  il2cpp.h.gz, rva_map.json, DummyDlls
- `asm/` — capstone disassemblies (TextureBundleCipher chain, cctors)
- `assets/monobehaviours/` — per-class typetree dumps (~15k JSONs, committed)
  + TextureBundleBindings.json
- `assets/extract/` — extraction outputs + inventories (committed: meshes,
  audio, textures, rusrtex_pack PNGs, sprites, VAT bins, controllers JSON)
- `assets/web/` — web conversion kit (GLB/OGG/WebP + index + verify report +
  static browser)
- `port_data/` — port-ready constants: gameplay_constants, damage_constants
  (+ summary), skill_ladders, skills, texture_pack, asset_manifest,
  animation_controllers
- `scripts/` — extractors, cipher solvers, typetree pass, port-kit pipeline
  (`convert_to_web.py`, `op_portdata_skills.py`, `make_web_viewer.py`,
  `verify_web_kit.py`)
- `logs/progress.log` — full session narrative

## Reproduction

```bash
apkeep -a com.rusergames.overpeak -d apk-pure -o 'acknowledge_dangers=true' .  # XAPK
unzip <xapk> && merge splits into merged/ (base + config.arm64_v8a)
dotnet Il2CppDumper.dll merged/lib/arm64-v8a/libil2cpp.so \
  merged/assets/bin/Data/Managed/Metadata/global-metadata.dat out/
python3 scripts/op_extract_all.py     # textures/audio/meshes/clips/scripts
python3 scripts/op_controllers.py      # animator state machines
python3 scripts/extract_monobehaviours.py   # typetree pass (needs DummyDlls)
# port kit (runs on the committed extraction, no APK needed):
python3 scripts/op_rusrtex_decrypt.py && python3 scripts/op_rusrtex_extract.py
python3 scripts/convert_to_web.py      # full GLB/OGG/WebP kit -> assets/web/
python3 scripts/verify_web_kit.py      # reconciliation + format spot checks
python3 scripts/make_web_viewer.py     # assets/web/index.html
python3 scripts/op_portdata_skills.py  # port_data/skills.json
```

## Limitations

- Analyzed v0.6 (APKPure latest), not Google Play 0.72 — acquisition route
  needs a Google account; delta documented in APK_RECON.
- Skill Title/Description PPtrs reference scene objects outside the
  MonoBehaviour dump (kept verbatim in skills.json for later resolution).
- 24 `cs_*` OBJ rig helpers are empty-vertex placeholders (no GLB; enumerated
  in assets/web/verify_report.json). 32 RUSRTEX1 textures share names with
  others (437 unique PNGs of 469).
- 32 pack textures resolve to 6 cubemap manifest names without a flat PNG
  (LiquidRef/Night/… — cubemaps, see FILE_FORMATS.md).
- VAT textures ship as raw float32 `.bin` + previews (format 20 RGBAFloat is
  not web-native); the FractureCellVAT shader must interpret them (layout in
  ASSETS.md).

## LFS

None used — large extraction outputs are committed as plain git blobs.


## Build history — viewer (v2, 2026-12-26)

1. **v0.6 baseline (recon, 2026-12-20/21)** — this repo's five recon sessions: Unity 6000.3.20f1 / IL2CPP v39 dumped, RUSRTEX1 texture pack fully broken (ChaCha20-variant + KeyMask oracle, 469/469 textures), PeakController controller graph parsed (10 layers / 230 states / 195 transitions), 16,102 MonoBehaviours typetree-passed, full asset extraction + web kit (568 GLB meshes).
2. **v1 (export, 2026-12-26)** — player rig `MC_Rig_Redesign` (Avatar `MC_Rig_RedesignAvatar`, 65 joints, 4 skinned meshes) + 99 unique clips of PeakController's 105 bound references exported end-to-end by `unity-asset-reader@2.1.0` + `unity-asset-reader-animation@2.0.1` (`sceneToGltf()`); Khronos validator 0 errors; render-sanity screenshots green. GLB sha256 `fefbeda9…711d35`.
3. **v2 (root motion + textures + deploy, 2026-12-26)** — the v16 RootT=COM recipe re-derived for this build: body anchor = **upper-legs midpoint** (Idle RootT.y·hs vs pelvis height: 0.6 mm agreement), `m_Scale` = 1.2363975, d_body from the GLB rest hierarchy; root translation baked into all 99 clips (validator 0 errors). Foot validation: Idle planted +5…+13 mm, walk2 −1 mm (6 cm swing), HeroLand impact −4.8 cm, Hover +16–21 cm; side views + series in the workspace. IK goals re-extracted fresh: 3 keys/clip (static targets), goal tracking 8–31 cm on ground clips vs FK 5–25 mm — **two-bone pass ships disabled by evidence**. Textures: 314/501 shipped models textured via the game's own `Material/_MainTex` bindings + the RUSRTEX1 binding manifest (Material PPtr → texture id); hero parts bound by name evidence (OP_Suit2 / HeroCape_D / Hair_D / Mc_Skin1). The hero's cape is cloth-simulated in-game (ClothCollider) — clips carry no cape motion; viewer ships it behind a `cape*` toggle. Live: gh-pages @ 5cedf22, build v2-e5d00b07; publish gate (validator + size + fetch-list 831 files) passed; post-deploy live check 0 console errors.

Research/educational. OverPeak: Action Game © R-USER Games.

3. **v3 (enemy/NPC rigs + costumes + flight page, 2026-12-26)** — per-rig pipeline (`stage8_rig_pipeline.mjs`) generalized the v16 recipe to any rig: Nullem (7 clips, UE4 pelvis/thigh skeleton, Avatar m_Scale 3.868), SkinlessMutant (15 clips, m_Scale 1.441), SWAT/BasePed (62 clips, Mixamo family, m_Scale 101.2 cm-scale rig) — each exported by `sceneToGltf()`, validator 0 errors, anchors derived per rig from the GLB's own hierarchy. Non-MC rigs ship **in-place** (their UE4-family root frames need per-rig reconciliation before the baked track is safe — disclosed in the viewer); catalogs + playback + RM census unaffected. Hero costume picker (6 outfits bound by name evidence from the pack manifest: OP_Suit2/Peaky_Casual/MightyPeak_D/GloryMc_Skin/PeakburnMC_Skin/DoomedMc_Skin). Flight & vehicle mechanic page (`flight.html`, recreation-labeled): flight/lift clip families, boost-ladder meter, CarLift→ThrowingCar chain. Live: gh-pages @ b0696a1; gate (validator + 88.2 MB + fetch-list 831 files) passed; live check 0 console errors. v0.72 rerun: APKPure still lists only 0.6 — 0.72 stays Google-Play-only (account-gated), pipeline re-runs end-to-end when an APK lands.

4. **v4 (root-motion reconciled on ALL rigs, 2026-12-26)** — the v16 recipe now generalizes fully: the pipeline zeros the authored level placement on every node between the animator root and the hips (the offset can sit anywhere on that chain), re-walks, and derives a per-rig root scale `s_root = rest-hips-height / RootT.y(t=0 of idle)` — fixing two failure classes found empirically: (a) the viewer rest-pose framing fighting the baked track (mesh thrown off-frame), (b) cm-authored crowd avatars (SWAT m_Scale=101.2) whose RootT is in real meters — root track y was 95 units, now 0.06. RM verified live: Nullem_Walk_F frame-delta 2.4 (walking), SWAT Walk visible+grounded, Mutant RM idle. Costumes visually verified coherent (Peaky Casual, Peakburn — no UV scramble). Deploy 81acaaf after a publish-gate incident: the sandbox recycle lost 6 model-kit sources + 4 textures from the web-kit dir; the gate caught it (gate exit-code must never be piped away), sources restored from the v3 gh-pages backup, re-gated 831 files 0 missing.
