# FILE FORMATS — OverPeak (com.rusergames.overpeak v0.6)

## Container layout

- Delivery: XAPK (APKPure) = base APK (all game data) + `config.arm64_v8a`
  (native libs). No asset-pack split; Unity data lives in base
  `assets/bin/Data/`.
- `data.unity3d`: standard UnityFS bundle, Unity **6000.3.20f1**; loads with
  UnityPy 1.25.4 (pure-Python reader).
- IL2CPP: `global-metadata.dat` 13,000,716 B, magic `0xFAB11BAF`,
  **version 39** — dumped with the SpideyReverseEng-patched Il2CppDumper
  (net8.0 build), strides re-verified independently against this game's raw
  header (all 31 tables `size == count × stride`, header 380 B, max table
  end == file size exactly).

## RUSRTEX1 — the encrypted texture pack (`assets/7nMInqmA6YzXrqkatyLJ5Q`)

53,422,260 B; magic `RUSRTEX1` + version u32=1. A R-USER Games in-house
container holding 475 textures as a streaming pack, referenced by the
`TextureBundle` static class (dump.cs TypeDefIndex 2872-2878).

### Header (96 B) [D]

| Offset | Size | Field |
|---|---|---|
| 0 | 8 | magic `RUSRTEX1` |
| 8 | 4 | FormatVersion = 1 |
| 12 | 12 | Nonce |
| 24 | 16 | Salt |
| 40 | 16 | KeyCheck |
| 56 | 8 | PayloadLength (stored value garbage = 229,446,447,978,997,896; actual payload = 53,422,164) |
| 64 | 32 | reserved zeros |

### Cipher: `TextureBundleCipher` [D-disasm, asm/TextureBundleCipher__*.asm]

ChaCha20 variant — standard quarter-round arithmetic (rotations encoded as
`ror` 16/20/24/25 = `rotl` 16/12/8/7), `expand 32-byte` constants built via
`movk 0x6170/0x3320/0x7962/0x6b20`, **10 double rounds** (`mov w25, #0xa`
loop counter), 64-bit block counter (`lsr #0x20` split), 12-byte nonce,
`KeySize 32 / BlockSize 64 / CheckSize 16 / HeaderSize 96 /
PayloadKeystreamOffset 64` (all dump.cs consts).

- `Transform(key, nonce, position, buffer, offset, count)`: block counter =
  `position >> 6`, in-block offset = `position & 0x3f`; XORs the keystream
  block into the caller's buffer (`asm/TextureBundleCipher__Transform.asm`,
  `and w28, w24, #0x3f` / `lsr x24, x24, #6` / block call at `0x2804b74`).
- `KeyCheck(key, nonce)` = first keystream block XOR 16-byte `CheckPlain`.
- `Unmask(masked)` @0x2804850: `plain[i] = masked[i] ^ (i*31+7) ^ KeyMask[i]`
  for i in 0..31.
- `TextureBundleBindings.Key()` @0x2803E8C: reads the SO field @0x30 and
  tail-calls `Unmask` → the 32-byte masked key ships in the
  `TextureBundleBindings` ScriptableObject.

### Key material [D]

Masked key (32 B) extracted from the bindings SO (data.unity3d
path_id 28324 in resources.assets):
`bfe81c6ac327afc71be0596c99ef525671baf69b40170bf739027abd5fa54a0c`
The SO also carries the full manifest (see ASSETS.md; JSON committed at
`assets/monobehaviours/TextureBundleBindings.json`).

### Status: PARTIAL BREAK

Algorithm 100% recovered; key material located; **`KeyMask` (32 B) and
`CheckPlain` (16 B) static arrays remain unresolved** — they are
`.cctor`-initialized via `InitializeArray` from runtime `FieldInfo` data
(verified absent from metadata `fieldDefaultValues` — binary-searched
fields 16150-16152, neighbors present — and absent from the .so raw and
UTF-16 scans and from string literals). Test-decryption of the payload with
mask=0 / i31+7-only / candidate masks did not produce a parseable container,
confirming the mask is non-trivial. Closing the last step requires a dynamic
run (emulator + frida hook on `Unmask` return) or recovering the il2cpp
runtime FieldInfo data blob.

## Protection inventory

No PairIP/jiagu/nesec/MSAOaidsec. ironSource mediation + Facebook Audience
Network (in `assets/audience_network/classes.dex`), Amazon attestation
permission, OMSDK JS. The only "protection" is the RUSRTEX1 cipher above.
