# Build and test

[Installation](../README.md) · [Source walkthrough](How-it-works.md)

Run these commands from the repository root in PowerShell. The build commands write to `build`. The checked-in files in `downloads` are the tested distributions. No build or test command launches The Sims 2 or installs files.

## Build the Ultimate packages

Use Python 3.10 or newer. The generator uses only the standard library.

```powershell
python -B -m src.viewfinder_uc
python -B -m unittest -v tests.test_distribution
```

The generator writes `build\MrMzMkr_StillLife_Pictures_Centered_UC.zip`. The distribution test regenerates each package in memory and compares it byte for byte with the corresponding entry in the published ZIP. ZIP timestamps may vary.

For a custom resolution, add a width and height tuple to `RESOLUTIONS` in [viewfinder_uc.py](../src/viewfinder_uc.py) and run the generator again. The checked-in archive test expects the original resolution list until you update the distribution too.

## Build the Legacy plugin

Use the full [Zig 0.13.0](https://ziglang.org/download/) Windows toolchain. The script targets 32-bit Windows even on 64-bit hosts.

```powershell
.\build-legacy.ps1 -Zig 'C:\Tools\zig-0.13.0\zig.exe'
```

The output is `build\MrMzMkr_StillLife_Pictures_Centered.asi`. The DLL in the same directory is an intermediate build product. A rebuild can have a different PE timestamp.

## Run the offline integration tests

The complete suite was run with Python 3.14 on Windows, the dependencies in [requirements-test.txt](../requirements-test.txt), and a local Legacy Collection installation. Set `TS2_LEGACY_ROOT` to the directory containing `Base`, `EP1` and `EP9`. The executable must match the tested SHA-256 below because the emulation uses build-specific addresses.

The pixel comparison also uses the DBPF and UI readers from [lah7's 4K UI Patcher](https://github.com/lah7/sims2-4k-ui-patch/tree/03022519477f50877dd04797c1a2916dd2135ce7/sims2patcher). They are separate test dependencies. The example assumes a fresh checkout.

```powershell
python -B -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -B -m pip install -r requirements-test.txt
git clone https://github.com/lah7/sims2-4k-ui-patch.git build/ui-reader
git -C build/ui-reader checkout --detach 03022519477f50877dd04797c1a2916dd2135ce7
$env:PYTHONPATH = (Resolve-Path build/ui-reader).Path
$env:TS2_LEGACY_ROOT = 'D:\The Sims 2 Legacy Collection'
& $python -B -m unittest -v
```

A complete run has **seven passing tests and no skips**. Without the game path, only the distribution test runs. The readback test skips if the independent reader is unavailable. The tests use the files in `downloads` so they check exactly what players receive.

## What the results mean

| Check | Result |
| --- | --- |
| Live Legacy play | The player confirmed Still Life and photography. Paint Portrait shares the painting layout and awaits a separate live check. |
| Legacy emulation | Three layouts at nine viewport sizes. Centering, dragging, reopening, native layout selection and two compatibility guards passed. |
| Ultimate candidate | All 23 packages opened. Each contains three layouts in two size classes, giving 138 configurations. |
| Pixel comparison | All 552 comparisons matched the expected region of a synthetic grid. |
| Live Ultimate play | Pending. The Ultimate executable, UI load order and final rendered photos were not tested. |

The [pixel test](../tests/test_viewfinder_readback.py) gives every pixel a unique integer. It checks each layout on creation, after movement, when reusing the moved panel, and after recreating it. The test reads the crop rectangle and its conversion to rendering coordinates using emulated **Legacy** routines and synthetic windows. No Legacy plugin is activated for the Ultimate package checks.

## Published file checksums

| File | SHA-256 |
| --- | --- |
| Legacy ASI | `ad433701eaa9a74b79fab174f7cc0cda3b171820b4de718f781e639329a634a1` |
| Ultimate ZIP | `b5fca58adafafe91edc8390f9ce01a7fdfa941d4b1d1f8edc745c19b6040c32b` |
| Tested Legacy `Sims2EP9.exe` (supplied by the player) | `47f6a9d2617387f7714498f3663dc81a056eb3f93809842fc57914534361e720` |

```powershell
Get-FileHash downloads\Legacy\*.asi, downloads\Ultimate\*.zip -Algorithm SHA256
```
