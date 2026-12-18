#!/usr/bin/env python3
"""Print a metadata summary of the JPGs in a photo folder (for writing captions).

Usage: python photo_info.py "E:\\Fotos\\a6500\\2026-09-11"
Shows capture time, timezone offset, camera/lens, focal length and GPS per photo,
plus the date range and weekday. Works with Windows paths under WSL.
"""

import datetime
import os
import re
import sys
from pathlib import Path

from PIL import Image

EXIF_IFD, GPS_IFD = 0x8769, 0x8825
JPG = {".jpg", ".jpeg"}


def resolve_path(raw):
    m = re.match(r"^([A-Za-z]):[\\/](.*)$", raw)
    if m and os.name != "nt":
        return Path(f"/mnt/{m.group(1).lower()}") / m.group(2).replace("\\", "/")
    return Path(raw)


def gps_to_decimal(gps):
    try:
        def conv(vals, ref):
            d = float(vals[0]) + float(vals[1]) / 60 + float(vals[2]) / 3600
            return -d if ref in ("S", "W") else d
        return round(conv(gps[2], gps[1]), 5), round(conv(gps[4], gps[3]), 5)
    except (KeyError, IndexError, TypeError, ZeroDivisionError):
        return None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = resolve_path(sys.argv[1])
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in JPG)
    if not files:
        sys.exit(f"no JPGs in {folder}")

    times = []
    for f in files:
        with Image.open(f) as im:
            exif = im.getexif()
            ex = exif.get_ifd(EXIF_IFD)
            gps = gps_to_decimal(exif.get_ifd(GPS_IFD))
            taken = ex.get(36867)  # DateTimeOriginal
            offset = ex.get(36881) or ""
            lens = ex.get(42036) or ""
            focal = ex.get(37386)
            focal = f"{float(focal):.0f}mm" if focal else ""
            orient = "portrait" if im.height > im.width else "landscape" if im.width > im.height else "square"
            print(f"{f.name}\t{taken} {offset}\t{exif.get(272, '')} {lens} {focal}\t{orient}\t"
                  f"{'GPS ' + str(gps) if gps else 'no GPS'}")
            if taken:
                times.append(datetime.datetime.strptime(taken, "%Y:%m:%d %H:%M:%S"))

    if times:
        first, last = min(times), max(times)
        print(f"\n{len(files)} photos, {first:%A %Y-%m-%d %H:%M} -> {last:%A %Y-%m-%d %H:%M} (camera clock)")
    if (folder / "IG_bg").is_dir():
        print(f"Downscaled previews available in {folder / 'IG_bg'}")


if __name__ == "__main__":
    main()
