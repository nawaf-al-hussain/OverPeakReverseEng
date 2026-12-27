# OverPeakReverseEng — GitHub Pages viewer

Static showcase for the extracted assets of **OverPeak : Action Game** (com.rusergames.overpeak,
R-USER Games, v0.6 / versionCode 2, XAPK sha256 9d5126b6…abc8e3). Served from the `gh-pages`
branch → https://nawaf-al-hussain.github.io/OverPeakReverseEng/

- `assets/overpeak-animations.glb` — the player rig (MC / Jason Fieldway, `MC_Rig_RedesignAvatar`,
  65 joints, 4 skinned meshes: Hair/Skin/Torso/Cape_01_H) with **99 character clips** from
  `PeakController`'s 105 bound references, exported end-to-end by `unity-asset-reader` 2.1.0 +
  `unity-asset-reader-animation` 2.0.1 (`sceneToGltf()`), then the root-motion pass baked
  `RootT × humanScale` (= 1.2363975, the Avatar's own `m_Scale`) body-COM placement +
  RootQ-rotated body→hips offset into a root translation track per clip; Khronos gltf-validator: 0 errors
- `assets/data.json` — clip catalog (durations, layers, per-clip root-motion flags) + library counts
- `assets/models/*.glb` — 501 of the 568 web-converted meshes (collision/rig-helpers excluded)
- build history: see the main branch README

Research/educational. OverPeak: Action Game © R-USER Games.
