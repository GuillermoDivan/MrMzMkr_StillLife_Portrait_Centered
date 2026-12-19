# Still Life & Pictures — Centered Viewfinder

**By MrMzMkr · The Sims 2 for Windows**

Start a still life with the green frame and crosshair in the middle of the screen. Drag the frame to refine the composition, press **C** to capture, or press **Esc** to cancel. The Artist career reward camera keeps both portrait and landscape photography. The easel keeps its vertical canvas.

## Legacy Collection screenshots

**Paint Still Life**

[![The centered green painting frame and crosshair around a Sim at an easel](docs/screenshots/paint-still-life.png)](docs/screenshots/paint-still-life.png)

| Shoot Picture → Portrait | Shoot Picture → Landscape |
| :---: | :---: |
| [![Vertical photo frame centered on the screen with two Sims and a tripod in view](docs/screenshots/portrait-photo.png)](docs/screenshots/portrait-photo.png) | [![Horizontal photo frame centered on a Sim behind a tripod camera](docs/screenshots/landscape-photo.png)](docs/screenshots/landscape-photo.png) |

Select any screenshot to see it at full size.

## Choose your edition

**Install one version only.** The files are specific to each edition. On GitHub, open the file in the table and select **Download raw file**.

| Edition | Download | What to install | Test status |
| --- | --- | --- | --- |
| Legacy Collection | [Legacy ASI](downloads/Legacy/MrMzMkr_StillLife_Pictures_Centered.asi) | One `.asi` in `EP9\TSBin` | Still Life and photography confirmed working in-game |
| Ultimate Collection | [Ultimate ZIP](downloads/Ultimate/MrMzMkr_StillLife_Pictures_Centered_UC.zip) | One `.package` matching your resolution in `Downloads` | Experimental. Offline emulation passed. In-game confirmation pending |

**Paint Portrait** uses the same easel viewfinder as **Paint Still Life**. It has not been separately confirmed in live play. The mod leaves ordinary screenshots, photo sales, inventory actions and existing paintings alone.

## Legacy Collection

1. Close the game. In the installation folder, open `EP9\TSBin`. You should see `Sims2EP9.exe` there.
2. Check whether you already use an ASI loader. If other ASI mods work, keep your existing loader. For a new setup, the tested configuration uses the **Win32** version of [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader#installation) as `winmm.dll` beside the executable. The loader is a separate dependency. Avoid overwriting an existing DLL or adding a second loader.
3. Copy `MrMzMkr_StillLife_Pictures_Centered.asi` beside `Sims2EP9.exe`.
4. Start the game and choose **Paint Still Life** on an easel. The plugin reads the available screen area each time the viewfinder opens. Changing resolution requires no file swap.

The plugin checks the executable build and the original viewfinder function before activating. If an update changes either, the plugin may remain inactive. See the [tested build and compatibility checks](docs/How-it-works.md#legacy-collection).

## Ultimate Collection

1. Close the game. Extract the ZIP to a temporary folder outside `Downloads`.
2. Check your **in-game resolution**. In windowed mode this can differ from the desktop resolution. At 1920 × 1080, choose `MrMzMkr_StillLife_Pictures_Centered_1920x1080.package`.
3. Copy **only that package** to `Documents\EA Games\The Sims 2 Ultimate Collection\Downloads`. Use the existing game folder if its name includes the ™ symbol. Create `Downloads` if needed.
4. Enable custom content in the game and restart if prompted. This edition needs no ASI loader. When changing resolution, remove the old package and select the new one.

Each package sets the starting position for a newly created viewfinder. A reused window may keep the position you dragged it to. The packages target the original UI scale. Other UI mods that replace these same layouts can affect positioning.

<details>
<summary>All 23 included resolutions</summary>

| Aspect ratio or group | Resolutions |
| --- | --- |
| 4:3 | 800×600, 1024×768, 1152×864, 1280×960, 1600×1200 |
| 5:4 | 1280×1024 |
| 16:10 | 1280×800, 1440×900, 1680×1050, 1920×1200, 2560×1600 |
| 16:9 and similar | 1280×720, 1360×768, 1366×768, 1536×864, 1600×900, 1920×1080, 2048×1152, 2560×1440, 3840×2160 |
| Ultrawide | 2560×1080, 3440×1440, 5120×1440 |

</details>

## Check the framing

1. Choose **Paint Still Life**. Put a recognizable object near an edge of the green frame and press **C**. Compare the painting with what was inside that edge.
2. Drag the frame and repeat. The captured area should follow the frame. Press **Esc** on a separate attempt to check cancellation.
3. With the **Luminous Pro Antique Camera**, try **Shoot Picture → Portrait → Normal** and **Shoot Picture → Landscape → Normal**. To keep a print, switch to Buy Mode and use the hand tool to take it from the side of the camera.

For an Ultimate Collection test report, include the game resolution, windowed or full-screen mode, UI replacements, the interaction used, and whether the frame and final crop matched. A screenshot of each makes an offset easier to identify.

## Remove the mod

Close the game and remove the single ASI or package you installed. Keep any shared loader used by other mods. No save conversion is required.

## How it works

The original painting frame sits off-center inside a larger invisible panel. Centering the panel alone would leave the frame displaced. Legacy measures the visible frame and moves the entire panel by the required distance. Ultimate uses a panel that fits the frame and places it at coordinates calculated for the selected resolution.

The [source walkthrough](docs/How-it-works.md) explains each step, including the crop calculation and the crosshair shadow. The [build and test guide](docs/Build-and-test.md) documents how to reproduce the packages and what the 552 offline crop comparisons covered.
