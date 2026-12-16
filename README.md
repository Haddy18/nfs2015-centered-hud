# Need for Speed (2015) — Centered HUD for ultra-wide

![Before / after](comparison.gif?v=2)

Need for Speed (2015) renders the world across the full ultra-wide screen, but
the HUD stays anchored to the screen edges: on a 32:9 display the minimap sits
in the bottom-left corner and the speedometer in the bottom-right, far away
from the car. This repo uses the game's own HUD safe area to fit the HUD inside
a **centered 16:9 box**, while the world keeps using the full screen and the
FOV stays unchanged.

Tested at **5120x1440** (Samsung 32:9) on Need for Speed (2015) PC.

## How it works

The game stores the HUD safe area in
`Documents\Need For Speed\settings\PROFILEOPTIONS_profile`. The HUD is fitted
inside a centered box sized by two fractions of the screen:

| Setting | Value | Meaning |
|---|---|---|
| `GstRender.ScreenSafeAreaHasBeenSet` | `1` | use the safe area below |
| `GstRender.ScreenSafeAreaHeight` | `0.900000` | HUD height as a fraction of screen height |
| `GstRender.ScreenSafeAreaWidth` | `0.450000` | HUD width as a fraction of screen width |

To keep the box 16:9 and centered, the width is calculated from the screen
aspect ratio:

```
width = height × (16 / 9) ÷ (screen width / screen height)
```

At 5120x1440 with height `0.9`:

```
0.9 × (16 / 9) ÷ (5120 / 1440) = 0.45
```

So the safe area is `0.45 × 5120 = 2304` px wide and `0.9 × 1440 = 1296` px
tall: a centered 16:9 box (2304 / 1296 = 16 / 9). The minimap and speedometer
move inside that box. At 16:9 or narrower, the width equals the height and the
HUD stays where it was.

No DLL, no ASI loader, no third-party plugin. Only those three values in the
game profile.

## Requirements

- Windows
- Python 3.8+ (only for the helper script; no pip packages)
- Need for Speed (2015) launched at least once (so `PROFILEOPTIONS_profile`
  exists)

## Usage

Close the game, then:

```bash
python apply.py            # apply the fix (creates a backup)
python apply.py --status   # show the current values
python apply.py --restore  # restore the original profile
```

The resolution is read from the profile (`GstRender.ResolutionWidth` /
`GstRender.ResolutionHeight`). You can override it:

```bash
python apply.py --resolution 5120x1440
```

`--height` changes the HUD size as a fraction of screen height (default `0.9`).
The script recalculates the width for you:

```bash
python apply.py --height 1.0   # HUD fills the whole screen height inside the 16:9 box
```

Profile location:

```
%USERPROFILE%\Documents\Need For Speed\settings\PROFILEOPTIONS_profile
```

The original profile is copied to `backup/PROFILEOPTIONS_profile.orig` the
first time you run the script. `--restore` puts it back (or sets the default
safe area `1.0 / 1.0` if there is no backup).

### Manual installation

Close the game and edit
`Documents\Need For Speed\settings\PROFILEOPTIONS_profile`:

1. Set `GstRender.ScreenSafeAreaHasBeenSet` to `1`.
2. Set `GstRender.ScreenSafeAreaHeight` to `0.900000`.
3. Set `GstRender.ScreenSafeAreaWidth` to the calculated width, with six
   decimals (`0.450000` at 5120x1440).

## Will the game overwrite it?

Changing unrelated options keeps the values. If you change the screen safe
area or the resolution in the video menu, close the game and run
`python apply.py` again.

Do **not** make the profile read-only: the game would be unable to save any
setting. Re-running the script is the safe option.

## Verification

Real in-game captures at 5120x1440:

- `shots/before.jpg` — default safe area (`1.0 / 1.0`): minimap in the
  bottom-left corner and speedometer in the bottom-right corner of the screen
- `shots/after.jpg` — safe area `0.9 / 0.45`: minimap and speedometer inside
  the centered 16:9 box

The GIF above alternates both frames.

## Known limits

- This moves and scales the HUD only. The world view and the FOV are not
  changed.
- Menus and loading screens are not affected.
- The safe area is a 16:9 box; there is no 21:9 option in the game.

## Uninstall

```bash
python apply.py --restore
```

## License

MIT — see [LICENSE](LICENSE).
