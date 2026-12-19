#!/usr/bin/env python3
"""Merge two photos into a single image, side by side (default) or stacked.

The photos are joined at their original resolution, without resizing or
sharpening. If the edges to be joined differ in length, the longer one is cropped
equally on both sides to match the other. The result is saved without metadata as
<name1>_<name2>_merged.jpg in the folder of the first photo, or at --output.

Example:
    python ig_merge.py "E:\\Fotos\\a6500\\2026-12-13\\a.jpg" "E:\\Fotos\\a6500\\2026-12-13\\b.jpg"
    python ig_merge.py a.jpg b.jpg --vertical --output "E:\\Fotos\\merged"
"""

import argparse
import sys

from PIL import Image, ImageOps

from ig_prep import JPG_SUFFIXES, SRGB_ICC_BYTES, resolve_path, to_srgb


def load_pair(paths):
    """Load both photos upright and in one shared color space; return (images, icc_profile)."""
    images = []
    for path in paths:
        with Image.open(path) as original:
            images.append(ImageOps.exif_transpose(original))
    profiles = [img.info.get("icc_profile") for img in images]
    if profiles[0] == profiles[1] and all(img.mode == "RGB" for img in images):
        return images, profiles[0]  # same color space: leave the pixels untouched
    return [to_srgb(img) for img in images], SRGB_ICC_BYTES


def center_crop(img, width, height):
    left, top = (img.width - width) // 2, (img.height - height) // 2
    return img.crop((left, top, left + width, top + height))


def merge(first, second, vertical):
    """Join the photos, cropping the longer joining edge to match the shorter one."""
    if vertical:
        width = min(first.width, second.width)
        first, second = (center_crop(img, width, img.height) for img in (first, second))
        size, offset = (width, first.height + second.height), (0, first.height)
    else:
        height = min(first.height, second.height)
        first, second = (center_crop(img, img.width, height) for img in (first, second))
        size, offset = (first.width + second.width, height), (first.width, 0)
    result = Image.new("RGB", size)
    result.paste(first, (0, 0))
    result.paste(second, offset)
    return result


def output_path(raw, sources):
    """Default: next to the first photo. --output may be a folder or a .jpg file."""
    name = f"{sources[0].stem}_{sources[1].stem}_merged.jpg"
    if raw is None:
        return sources[0].parent / name
    path = resolve_path(raw)
    return path if path.suffix.lower() in JPG_SUFFIXES else path / name


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Merge two JPGs into one image at their original resolution.")
    parser.add_argument("images", nargs=2, metavar="image", help="the two JPGs: left and right, or top and bottom")
    parser.add_argument("-v", "--vertical", action="store_true", help="stack top/bottom instead of side by side")
    parser.add_argument("-o", "--output", help="output folder or .jpg file (default: folder of the first photo)")
    parser.add_argument("--quality", type=int, default=95, choices=range(1, 101), metavar="1-100",
                        help="JPEG quality (default: 95)")
    return parser.parse_args(argv)


def main(argv=None):
    cfg = parse_args(argv)
    sources = [resolve_path(raw) for raw in cfg.images]
    for src in sources:
        if not src.is_file():
            sys.exit(f"error: file not found: {src}")
        if src.suffix.lower() not in JPG_SUFFIXES:
            sys.exit(f"error: not a JPG: {src}")

    dst = output_path(cfg.output, sources)
    if dst.exists() and any(dst.samefile(src) for src in sources):
        sys.exit(f"error: output would overwrite an input photo: {dst}")

    try:
        (first, second), icc = load_pair(sources)
        result = merge(first, second, cfg.vertical)
        dst.parent.mkdir(parents=True, exist_ok=True)
        result.save(dst, "JPEG", quality=cfg.quality, subsampling=0, optimize=True, icc_profile=icc)
    except (OSError, ValueError) as exc:
        sys.exit(f"error: {exc}")
    print(f"{first.width}x{first.height} + {second.width}x{second.height} -> {result.width}x{result.height}  {dst}")


if __name__ == "__main__":
    main()
