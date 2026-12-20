# ASSETS — OverPeak (com.rusergames.overpeak v0.6)

Extraction: UnityPy 1.25.4, pure-Python reader (C-boost disabled — §4 checklist),
`merged/assets/bin/Data/data.unity3d` (150 MB UnityFS, Unity 6000.3.20f1) with the
full `bin/Data` directory loaded so external `.resource` streams resolve.
Inventory (from `assets/extract_inventory.json`): 33,371 GameObjects, 31,748
Transforms, 16,102 MonoBehaviours, 2,958 MonoScripts, 1,004 AnimationClips,
753 AudioClips, 724 Meshes, 483 Texture2D, 508 Materials, 278 Shaders, 285
Sprites, 4 Cubemaps, 33 VideoClips, 11 AnimatorControllers, 10
AnimatorOverrideControllers, 33 Avatars.

## Extracted (counts verified programmatically)

| Type | Count | Location | Notes |
|---|---|---|---|
| Texture2D → PNG | 386 files (403 decoded) | `assets/extract/textures/` | 17 same-name overwrites (case-dup: 1); `_meta.json` has all 403 with dims+format |
| AudioClip → WAV | 753 (536 MB) | `assets/extract/audio/` | all decodable; not committed to git (size) — extractor reproduces them |
| Mesh → OBJ | 592 (684 exported) | `assets/extract/meshes/` | 40 mesh failures (below); name collisions overwrote some |
| Sprite/Cubemap → PNG | 289 | `assets/extract/sprites/` | |
| AnimationClip (catalog) | 1,004 | `assets/extract/animations/_meta.json` | names + event counts |
| MonoScript (catalog) | 2,958 | `assets/extract/monoscripts.json` | name/ns/assembly |
| AnimatorControllers | 11 | `assets/extract/controllers_full.json` | see ANIMATIONS.md |
| TextureBundleBindings SO | 475 textures / 412 bindings | `assets/monobehaviours/TextureBundleBindings.json` | the RUSRTEX1 blob manifest (see FILE_FORMATS.md) |

Notable textures: `Splash Screen Unity Logo` (2048×1024), the NPC color-map
family (doctor/female_01-08/male_01-08/thug_01-02 — matches the hero's city
crowds), MC skins (`OP_Suit2`, `Mc_Skin1`, `Mc_Skin_LaserMask`, capes:
`HeroCape_D/N`, `HoloCape`, `WarriorCape`, `Doom_Upper/Lower`), enemy sets
(`AlienLarva`, `AlienMotherShip`, `InfantSkel`, `Nullem`), city atlases
(`BuildingAtlas`, `BuildingsLOD2`, `StoreFront`), `Signs_Atlas`,
`Billboard_Atlas` families, `FerrisWheel_D`, cubemaps (LiquidRef, Night,
Metalic).

Texture formats (`_meta.json`): 50=ETC2_RGB (170), 51=ETC2_RGBA8 (136),
1=Alpha8 (76), 4=RGBA32 (12), 3=RGB24 (7), 48=ASTC (2).

## Verified failure classes

1. **75 `*_Fracture_AnimTex` Texture2D (format 20)** — DXT1 flipbook anim
   textures with non-multiple-of-4 widths; UnityPy's DXT1 decoder rejects
   odd widths ("unknown raw mode"). Failure is a decoder limitation, data is
   present — recoverable with a padded DXT1 decoder if ever needed.
2. **40 mesh failures** — 16× "cannot iteratively unpack with a struct of
   length 0" (empty vertex streams — placeholder/LOD meshes with no data,
   same class as the heroes' empty Font textures) + 24× OBJ export wrote
   `bool` (meshes whose export yields an empty string object).
3. **8 TextAsset reads fine** (LICENSE etc.) — earlier `m_Script` attribute
   access failed in one pass; direct `.read().m_Script` works.

## Streaming/external data

`data.unity3d` objects pull audio/mesh data from `resources.resource` (42 MB),
`sharedassets0-2.resource` (99 KB / 2.1 MB / 6.7 MB) — resolved by loading
the whole `bin/Data` directory into UnityPy.

The 53 MB `assets/7nMInqmA6YzXrqkatyLJ5Q` RUSRTEX1 blob (the texture-pack
container, see FILE_FORMATS.md) is separate and still encrypted; its 475-texture
manifest is what `TextureBundleBindings.json` records.
