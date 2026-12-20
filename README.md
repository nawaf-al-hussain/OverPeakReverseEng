# OverPeakReverseEng

Reverse engineering of **OverPeak : Action Game** (`com.rusergames.overpeak`,
R-USER Games) — Unity IL2CPP APK recon, IL2CPP code recovery, asset
extraction, animation mapping, and native disassembly of gameplay logic.

## Status
Session 1 in progress. See `logs/progress.log`.

## Layout
- `docs/` — APK_RECON, ASSETS, ANIMATIONS, GAMEPLAY_LOGIC, FILE_FORMATS
- `code/il2cpp_dump/` — dump.cs, script.json, DummyDlls
- `code/ghidra_project/` — native analysis (Ghidra scripts or capstone .asm)
- `assets/` — extracted assets by type
- `scripts/` — extractors, decryptors, verifiers
- `logs/progress.log` — action log
