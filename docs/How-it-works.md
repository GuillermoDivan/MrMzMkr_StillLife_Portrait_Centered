# How the viewfinder stays aligned

[Installation](../README.md) · [Build and tests](Build-and-test.md)

## Where the offset comes from

The green frame is a child of a larger draggable window. In the standard painting layout the window starts at (10, 10), and the frame starts another 350 pixels to its right. The original frame therefore begins at (360, 10), even when the screen is much wider. The crosshair has a separate position inside the window.

| Native layout | UI instance | Standard size | Small size |
| --- | --- | --- | --- |
| Easel | `0x3C605F90` | 340 × 590 | 245 × 422 |
| Portrait photo | `0x3C605F97` | 420 × 560 | 300 × 400 |
| Landscape photo | `0x3C605F95` | 560 × 420 | 400 × 300 |

The two UI groups are `0xA99D8A11` and `0x08000600`. Each layout identifies the capture frame as `0x6D3388D3`. The visible hand, crosshair and help text are separate children.

## A 1920 × 1080 example

For a screen area starting at (0, 0), subtract the frame size from the available space and divide the remainder equally between the two sides.

```text
left = (1920 − 340) / 2 = 790
top  = (1080 − 590) / 2 = 245

Original rectangle     (360,  10) to ( 700, 600)
Centered rectangle     (790, 245) to (1130, 835)
Window movement        (+430, +235)
Frame center           (960, 540)
```

On an odd pixel difference, integer division puts the spare pixel on the right or bottom. The frame keeps its size. In Legacy, a nonzero viewport origin is added back before calculating the movement.

## Legacy Collection

The [C plugin](../src/viewfinder.c) changes one entry in the running game's table of window functions. The executable on disk stays intact. The plugin does its work when the viewfinder opens, with no continuous polling or new keyboard shortcuts.

### Follow the code in execution order

| Lines | What happens |
| --- | --- |
| [6–26](../src/viewfinder.c#L6-L26) | Define the 32-bit window interfaces. `ScreenGrabber` exposes the overlay pointer at offset `0xBC` relative to this interface. The saved `native_show` pointer lets the plugin call the original method. |
| [96–101](../src/viewfinder.c#L96-L101) | On process attachment, `DllMain` gets the base address of the main executable and calls `install`. |
| [79–83](../src/viewfinder.c#L79-L83) | Read the executable header. Require timestamp `0x679A72F7` and image size `0x013FD000`. These are compatibility checks for the tested build. |
| [85–89](../src/viewfinder.c#L85-L89) | Locate the Show entry relative to the loaded base address. Check its original target and two neighboring entries. Stop if any differ. |
| [90–94](../src/viewfinder.c#L90-L94) | Temporarily allow writes to the table. An atomic comparison replaces the entry only if it still points to the original method. Restore the previous memory protection. |
| [73–77](../src/viewfinder.c#L73-L77) | Call the game's Show method with the original mode and flags. Align an existing overlay after success for modes 0, 1 and 2. Return the game's success value. |
| [47–56](../src/viewfinder.c#L47-L56) | Find the parent viewport and the frame by ID. Read their absolute rectangles using [screen_bounds](../src/viewfinder.c#L28-L30). Leave the overlay alone if either window is missing or the crop is empty or too large. |
| [32–38](../src/viewfinder.c#L32-L38) and [58–66](../src/viewfinder.c#L58-L66) | Find the unnamed 26 × 27 crosshair by size. Ignore its extra bottom row of shadow when centering the visible cross. If a custom UI changes that size, the frame can still be centered. |
| [40–45](../src/viewfinder.c#L40-L45) and [68–71](../src/viewfinder.c#L68-L71) | Compute the distance from the current frame to the centered rectangle. Move the entire draggable window by that distance, keeping the hand and instructions with it. |

### Why the crop follows the frame

When the player presses **C**, Legacy requests the current absolute rectangle of the child identified by `0x6D3388D3`. This happens after any dragging. The game converts the rectangle to fractional rendering coordinates with the origin at the bottom left. The plugin leaves that conversion and image creation to the game.

## Ultimate Collection

The [Python generator](../src/viewfinder_uc.py) prepares UI definitions in advance. Players install one package and need no Python runtime. This approach avoids using Legacy executable addresses in Ultimate.

| Lines | What happens |
| --- | --- |
| [7–21](../src/viewfinder_uc.py#L7-L21) | Define the three native frame sizes in both UI groups, the 23 resolutions and the distribution name. |
| [24–42](../src/viewfinder_uc.py#L24-L42) | Write each window as two corner coordinates. Reference the game's original graphics. Assign the crop ID only to the green frame. |
| [45–60](../src/viewfinder_uc.py#L45-L60) | Position the outer window at the calculated center. Give it the same dimensions as the frame, so the frame starts at local (0, 0). Center the 26-pixel visible cross and place the hand inside the frame. |
| [61–71](../src/viewfinder_uc.py#L61-L71) | Reference the original localized capture and cancel strings. Place each shadow one pixel below and to the right of its text. |
| [74–83](../src/viewfinder_uc.py#L74-L83) | Use the [DBPF writer](../src/dbpf.py) to put all six UI definitions in a single resolution-specific package. |
| [86–90](../src/viewfinder_uc.py#L86-L90) | Build one package per resolution and collect them in a ZIP. Installing multiple variants would create competing definitions for the same six resources. |

Each package sets the starting position when the game creates the window. In the offline simulation a cached panel kept its last dragged position. The Legacy plugin also recenters cached panels when opened.

## Why paintings remain vertical

The camera already has separate layouts for both orientations. Still Life and Paint Portrait share a vertical canvas. Adding a horizontal easel painting would require a suitable canvas model and texture mapping as well as a wider frame. This mod preserves the original canvas.
