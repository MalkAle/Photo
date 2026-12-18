#!/usr/bin/env python3
"""Split landscape photos into two halves for a seamless Instagram swipe.

Each photo is cut down the middle into a left and a right tile, both 4:5 or both
1:1, whichever needs less cropping. The tiles are saved without metadata next to
the photo as IG_bg/<name>_split_1.jpg (left) and IG_bg/<name>_split_2.jpg (right).

Example:
    python ig_split.py "E:\\Fotos\\a6500\\2026-12-13\\_DSC0001.jpg"
    python ig_split.py photo1.jpg photo2.jpg --ratio 1:1
"""

import argparse
import math
import sys

from PIL import Image, ImageFilter, ImageOps

from ig_prep import (
    COLOR_PRESETS, DEFAULT_SHARPEN, JPG_SUFFIXES, OUTPUT_DIR_NAME, SRGB_ICC_BYTES,
    fit_and_sharpen, parse_color, parse_sharpen, positive_int, resolve_path, to_srgb,
)

TILE_RATIOS = {"4:5": 4 / 5, "1:1": 1.0}


def choose_ratio(aspect):
    """Return the tile ratio whose two-tile strip is closest to the photo's aspect."""
    return min(TILE_RATIOS, key=lambda name: abs(math.log(aspect / (2 * TILE_RATIOS[name]))))


def crop_box(width, height, aspect):
    """Largest centered box with the given aspect ratio."""
    crop_w = min(width, height * aspect)
    crop_h = min(height, width / aspect)
    left, top = (width - crop_w) / 2, (height - crop_h) / 2
    return left, top, left + crop_w, top + crop_h


def split_image(src, cfg):
    with Image.open(src) as original:
        img = to_srgb(ImageOps.exif_transpose(original))
    if img.width <= img.height:
        raise ValueError(f"not a landscape photo ({img.width}x{img.height})")

    ratio = choose_ratio(img.width / img.height) if cfg.ratio == "auto" else cfg.ratio
    tile_w, tile_h = cfg.width, round(cfg.width / TILE_RATIOS[ratio])
    strip_w = 2 * tile_w

    # Resize and sharpen the whole strip before cutting, so the halves match at the seam.
    if cfg.pad:
        photo = fit_and_sharpen(img, strip_w, tile_h, cfg.sharpen)
        strip = Image.new("RGB", (strip_w, tile_h), cfg.bg)
        strip.paste(photo, ((strip_w - photo.width) // 2, (tile_h - photo.height) // 2))
        note = "padded"
    else:
        box = crop_box(img.width, img.height, strip_w / tile_h)
        strip = img.resize((strip_w, tile_h), Image.LANCZOS, box=box, reducing_gap=3.0)
        if cfg.sharpen:
            radius, percent, threshold = cfg.sharpen
            strip = strip.filter(ImageFilter.UnsharpMask(radius, percent, threshold))
        kept = (box[2] - box[0]) * (box[3] - box[1]) / (img.width * img.height)
        note = f"{1 - kept:.0%} cropped"

    out_dir = src.parent / OUTPUT_DIR_NAME
    out_dir.mkdir(exist_ok=True)
    for i in range(2):
        tile = strip.crop((i * tile_w, 0, (i + 1) * tile_w, tile_h))
        tile.save(
            out_dir / f"{src.stem}_split_{i + 1}.jpg", "JPEG",
            quality=cfg.quality, subsampling=0, optimize=True, icc_profile=SRGB_ICC_BYTES,
        )
    return f"{img.width}x{img.height} -> 2 x {tile_w}x{tile_h} ({ratio}, {note})  {out_dir}"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Split landscape JPGs into two tiles for Instagram. Output goes to IG_bg/ next to each photo.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("images", nargs="+", help="one or more landscape JPGs")
    parser.add_argument("--ratio", choices=["auto", *TILE_RATIOS], default="auto",
                        help="aspect ratio of each tile; auto picks the one that crops less")
    parser.add_argument("--width", type=positive_int, default=1080, help="width of each tile in px")
    parser.add_argument("--pad", action="store_true", help="fill with background color instead of cropping")
    parser.add_argument("--bg", type=parse_color, default="black",
                        help=f"background color for --pad: preset ({', '.join(COLOR_PRESETS)}), hex or CSS name")
    parser.add_argument("--quality", type=int, default=95, choices=range(1, 101), metavar="1-100",
                        help="JPEG quality")
    parser.add_argument("--sharpen", type=parse_sharpen, default=",".join(map(str, DEFAULT_SHARPEN)),
                        help="unsharp mask radius,percent,threshold")
    parser.add_argument("--no-sharpen", dest="sharpen", action="store_const", const=None,
                        help="disable sharpening")
    return parser.parse_args(argv)


def main(argv=None):
    cfg = parse_args(argv)
    failed = 0
    for raw in cfg.images:
        src = resolve_path(raw)
        try:
            if not src.is_file():
                raise ValueError("file not found")
            if src.suffix.lower() not in JPG_SUFFIXES:
                raise ValueError("not a JPG")
            print(f"  {src.name}  {split_image(src, cfg)}")
        except Exception as exc:  # keep going with the remaining photos
            failed += 1
            print(f"  {src.name}  FAILED: {exc}")
    print(f"Done: {len(cfg.images) - failed} ok, {failed} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
