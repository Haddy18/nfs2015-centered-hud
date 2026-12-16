#!/usr/bin/env python3
"""Center the Need for Speed (2015) HUD on ultra-wide monitors.

NFS 2015 draws the HUD relative to the full screen, so on a 32:9 display the
minimap and the speedometer sit at the far left and right edges. The game has
a HUD safe area in its profile: the HUD is fitted inside a centered 16:9 box
whose size is ScreenSafeAreaHeight (fraction of screen height) and
ScreenSafeAreaWidth (fraction of screen width). To keep the box 16:9 while it
is centered, the width follows from the screen aspect ratio:

    width = height * (16 / 9) / (screen_width / screen_height)

At 5120x1440 with height 0.9: width = 0.9 * (16 / 9) / (5120 / 1440) = 0.45.

Usage:
  python apply.py            # apply the fix (game must be closed)
  python apply.py --status   # show current values
  python apply.py --restore  # restore the original profile
  python apply.py --force    # apply even if the game is running
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKUP = ROOT / "backup"
GAME = "Need for Speed (2015)"
EXE = "NFS16.exe"
SETTINGS = (
    Path(os.environ.get("USERPROFILE", str(Path.home())))
    / "Documents" / "Need For Speed" / "settings"
)
PROFILE = SETTINGS / "PROFILEOPTIONS_profile"
BACKUP_FILE = BACKUP / "PROFILEOPTIONS_profile.orig"
HUD_HEIGHT = 0.9

KEYS = (
    "GstRender.ResolutionWidth",
    "GstRender.ResolutionHeight",
    "GstRender.ScreenSafeAreaHasBeenSet",
    "GstRender.ScreenSafeAreaHeight",
    "GstRender.ScreenSafeAreaWidth",
)
DEFAULTS = {
    "GstRender.ScreenSafeAreaHasBeenSet": "1",
    "GstRender.ScreenSafeAreaHeight": "1.000000",
    "GstRender.ScreenSafeAreaWidth": "1.000000",
}


def is_running() -> bool:
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {EXE}", "/NH"],
            capture_output=True, text=True,
        ).stdout.lower()
    except OSError:
        return False
    return EXE.lower() in out


def read_values(path: Path) -> dict:
    values = {}
    text = path.read_bytes().decode("latin-1")
    for key in KEYS:
        match = re.search(rf"^{re.escape(key)} ([^\r\n]*)", text, re.MULTILINE)
        values[key] = match.group(1).strip() if match else None
    return values


def set_values(path: Path, values: dict) -> None:
    text = path.read_bytes().decode("latin-1")
    for key, value in values.items():
        pattern = rf"^{re.escape(key)} [^\r\n]*"
        if not re.search(pattern, text, re.MULTILINE):
            raise SystemExit(f"{path}: missing setting {key}")
        text = re.sub(pattern, f"{key} {value}", text, count=1, flags=re.MULTILINE)
    path.write_bytes(text.encode("latin-1"))


def hud_width(height: float, screen_w: int, screen_h: int) -> float:
    return height * (16.0 / 9.0) / (screen_w / screen_h)


def parse_size(text: str):
    match = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", text)
    if not match:
        raise SystemExit(f"Invalid resolution: {text!r} (use WIDTHxHEIGHT, e.g. 5120x1440)")
    width, height = int(match.group(1)), int(match.group(2))
    if width <= 0 or height <= 0:
        raise SystemExit(f"Invalid resolution: {text!r}")
    return width, height


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="show current values")
    parser.add_argument("--restore", action="store_true", help="restore the original profile")
    parser.add_argument("--force", action="store_true", help="apply while the game is running")
    parser.add_argument(
        "--height", type=float, default=HUD_HEIGHT,
        help=f"HUD height as a fraction of screen height (default: {HUD_HEIGHT})",
    )
    parser.add_argument(
        "--resolution", metavar="WxH",
        help="screen resolution (default: read from the profile)",
    )
    args = parser.parse_args()

    if not PROFILE.exists():
        print(f"{GAME}: profile not found at {PROFILE}")
        print("Launch the game once, then run this script again.")
        return 1

    if args.status:
        values = read_values(PROFILE)
        sw = int(values["GstRender.ResolutionWidth"])
        sh = int(values["GstRender.ResolutionHeight"])
        height = float(values["GstRender.ScreenSafeAreaHeight"])
        print(f"{GAME}: {PROFILE}")
        print(f"  resolution={sw}x{sh}")
        print(f"  ScreenSafeAreaHasBeenSet={values['GstRender.ScreenSafeAreaHasBeenSet']}")
        print(f"  ScreenSafeAreaHeight={values['GstRender.ScreenSafeAreaHeight']}  "
              f"ScreenSafeAreaWidth={values['GstRender.ScreenSafeAreaWidth']}")
        print(f"  expected width for a centered 16:9 box: {hud_width(height, sw, sh):.6f}")
        return 0

    if args.restore:
        if BACKUP_FILE.exists():
            shutil.copy2(BACKUP_FILE, PROFILE)
            print(f"{GAME}: restored {PROFILE} from {BACKUP_FILE.name}")
        else:
            set_values(PROFILE, DEFAULTS)
            print(f"{GAME}: no backup found; set the safe area to the default 1.0 / 1.0")
        return 0

    if is_running() and not args.force:
        print(f"{GAME}: is running. Close it first so the game does not overwrite the profile on exit.")
        return 1

    if args.height <= 0:
        raise SystemExit("--height must be greater than 0")

    values = read_values(PROFILE)
    if args.resolution:
        sw, sh = parse_size(args.resolution)
    else:
        sw = int(values["GstRender.ResolutionWidth"])
        sh = int(values["GstRender.ResolutionHeight"])

    if sw / sh <= 16.0 / 9.0:
        print(f"{GAME}: {sw}x{sh} is 16:9 or narrower; the HUD already fits. Nothing to do.")
        return 0

    width = round(hud_width(args.height, sw, sh), 6)
    wanted = {
        "GstRender.ScreenSafeAreaHasBeenSet": "1",
        "GstRender.ScreenSafeAreaHeight": f"{args.height:.6f}",
        "GstRender.ScreenSafeAreaWidth": f"{width:.6f}",
    }

    BACKUP.mkdir(exist_ok=True)
    if not BACKUP_FILE.exists():
        shutil.copy2(PROFILE, BACKUP_FILE)
        print(f"{GAME}: backed up the original profile to {BACKUP_FILE}")

    set_values(PROFILE, wanted)
    after = read_values(PROFILE)
    ok = all(after[key] == value for key, value in wanted.items())
    print(f"{GAME}: {sw}x{sh}  ScreenSafeAreaHeight={after['GstRender.ScreenSafeAreaHeight']}  "
          f"ScreenSafeAreaWidth={after['GstRender.ScreenSafeAreaWidth']}  {'OK' if ok else 'ERROR'}")
    if ok:
        print("Done. Start the game: the HUD should sit inside the centered 16:9 box.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
