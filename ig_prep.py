#!/usr/bin/env python3
"""Prepare photos for Instagram.

Every JPG in the given folder is letterboxed onto a solid background so it has
a fixed aspect ratio (default 1:1), scaled to the target width (default 1080 px),
sharpened for screen output, and saved to <folder>/IG_bg/.

Example:
    python ig_prep.py "E:\\Fotos\\a6500\\2026-12-13"
    python ig_prep.py "E:\\Fotos\\a6500\\2026-12-13" --ratio 4:5 --bg offwhite
"""

import argparse
import io
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageCms, ImageColor, ImageFilter, ImageOps

OUTPUT_DIR_NAME = "IG_bg"
JPG_SUFFIXES = {".jpg", ".jpeg"}
EXIF_ORIENTATION = 0x0112

COLOR_PRESETS = {
    "black": "#000000",
    "white": "#FFFFFF",
    "offwhite": "#F5F5F0",  # gallery look, softer than pure white
    "charcoal": "#1C1C1C",  # softer than pure black, blends with IG dark mode
    "grey": "#808080",
    "gray": "#808080",
}

# Unsharp mask for screen output after downscaling: small radius restores
# micro-contrast, moderate amount avoids halos after Instagram recompression,
# threshold keeps smooth areas (skies, skin) from getting noisy.
DEFAULT_SHARPEN = (0.8, 70, 2)

SRGB_PROFILE = ImageCms.createProfile("sRGB")
SRGB_ICC_BYTES = ImageCms.ImageCmsProfile(SRGB_PROFILE).tobytes()


def parse_ratio(value):
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[:x/]\s*(\d+(?:\.\d+)?)\s*", value)
    if not match:
        raise argparse.ArgumentTypeError(f"invalid ratio '{value}', expected e.g. 1:1, 4:5, 1.91:1")
    w, h = float(match.group(1)), float(match.group(2))
    if w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError("ratio parts must be positive")
    return w, h


def parse_color(value):
    spec = COLOR_PRESETS.get(value.lower(), value)
    if re.fullmatch(r"[0-9a-fA-F]{6}", spec):  # allow hex without '#'
        spec = "#" + spec
    try:
        return ImageColor.getrgb(spec)[:3]
    except ValueError:
        presets = ", ".join(sorted(COLOR_PRESETS))
        raise argparse.ArgumentTypeError(
            f"invalid color '{value}'. Use a preset ({presets}), a hex code like #1C1C1C, or a CSS color name"
        )


def parse_sharpen(value):
    try:
        radius, percent, threshold = (p.strip() for p in value.split(","))
        return float(radius), int(percent), int(threshold)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid sharpen '{value}', expected radius,percent,threshold e.g. 0.8,70,2")


def positive_int(value):
    n = int(value)
    if n <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return n


def resolve_path(raw):
    """Accept Windows paths (E:\\...) also when running under Linux/WSL."""
    match = re.match(r"^([A-Za-z]):[\\/](.*)$", raw)
    if match and os.name != "nt":
        drive, rest = match.group(1).lower(), match.group(2).replace("\\", "/")
        return Path(f"/mnt/{drive}") / rest
    return Path(raw)


def to_srgb(img):
    """Convert to RGB in the sRGB color space (Instagram assumes sRGB)."""
    icc = img.info.get("icc_profile")
    if icc:
        try:
            src_profile = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            img = ImageCms.profileToProfile(
                img, src_profile, SRGB_PROFILE, renderingIntent=ImageCms.INTENT_PERCEPTUAL, outputMode="RGB"
            )
        except (ImageCms.PyCMSError, OSError) as exc:
            print(f"    warning: could not apply embedded color profile ({exc}), assuming sRGB")
    return img.convert("RGB")


def fit_and_sharpen(img, box_w, box_h, sharpen):
    """Downscale img to fit within box (keeping aspect ratio), then sharpen."""
    scale = min(box_w / img.width, box_h / img.height)
    target = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
    # Fast integer box-reduce to ~2x target first, then high-quality Lanczos.
    factor = int(min(img.width / target[0], img.height / target[1]) // 2)
    if factor >= 2:
        img = img.reduce(factor)
    img = img.resize(target, Image.LANCZOS)
    if sharpen:
        radius, percent, threshold = sharpen
        img = img.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold))
    return img


def process_image(src, dst, cfg):
    with Image.open(src) as original:
        exif = original.getexif()
        exif.pop(EXIF_ORIENTATION, None)  # rotation gets baked into the pixels
        original_size = original.size
        img = ImageOps.exif_transpose(original)
        img = to_srgb(img)

    canvas_w = cfg.width
    canvas_h = round(cfg.width * cfg.ratio[1] / cfg.ratio[0])
    box_w, box_h = canvas_w - 2 * cfg.margin, canvas_h - 2 * cfg.margin
    if box_w <= 0 or box_h <= 0:
        raise ValueError(f"margin {cfg.margin}px is too large for a {canvas_w}x{canvas_h} canvas")

    photo = fit_and_sharpen(img, box_w, box_h, cfg.sharpen)
    canvas = Image.new("RGB", (canvas_w, canvas_h), cfg.bg)
    canvas.paste(photo, ((canvas_w - photo.width) // 2, (canvas_h - photo.height) // 2))

    canvas.save(
        dst,
        "JPEG",
        quality=cfg.quality,
        subsampling=0,  # 4:4:4 chroma, keeps colors crisp before IG recompresses
        optimize=True,
        icc_profile=SRGB_ICC_BYTES,
        exif=exif.tobytes(),
    )
    return original_size, canvas.size


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Letterbox, resize and sharpen JPG photos for Instagram. Output goes to <folder>/IG_bg/.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("folder", help=r'folder with JPGs, e.g. "E:\Fotos\a6500\2026-12-13"')
    parser.add_argument("--ratio", type=parse_ratio, default="1:1",
                        help="output aspect ratio W:H (IG supports 4:5 up to 1.91:1)")
    parser.add_argument("--width", type=positive_int, default=1080, help="output width in px")
    parser.add_argument("--bg", type=parse_color, default="black",
                        help=f"background color: preset ({', '.join(COLOR_PRESETS)}), hex (#1C1C1C) or CSS name")
    parser.add_argument("--margin", type=int, default=0, help="minimum padding around the photo in px")
    parser.add_argument("--quality", type=int, default=95, choices=range(1, 101), metavar="1-100",
                        help="JPEG quality")
    parser.add_argument("--sharpen", type=parse_sharpen, default=",".join(map(str, DEFAULT_SHARPEN)),
                        help="unsharp mask radius,percent,threshold")
    parser.add_argument("--no-sharpen", dest="sharpen", action="store_const", const=None,
                        help="disable sharpening")
    return parser.parse_args(argv)


def main(argv=None):
    cfg = parse_args(argv)
    if cfg.margin < 0:
        sys.exit("error: --margin must be >= 0")

    folder = resolve_path(cfg.folder)
    if not folder.is_dir():
        sys.exit(f"error: folder not found: {folder}")

    sources = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in JPG_SUFFIXES)
    if not sources:
        sys.exit(f"error: no JPG files in {folder}")

    out_dir = folder / OUTPUT_DIR_NAME
    out_dir.mkdir(exist_ok=True)
    print(f"Processing {len(sources)} photo(s) -> {out_dir}")

    failed = []
    for src in sources:
        dst = out_dir / (src.stem + ".jpg")
        try:
            (sw, sh), (dw, dh) = process_image(src, dst, cfg)
            print(f"  {src.name}  {sw}x{sh} -> {dw}x{dh}")
        except Exception as exc:  # keep going with the remaining photos
            failed.append(src.name)
            print(f"  {src.name}  FAILED: {exc}")

    print(f"Done: {len(sources) - len(failed)} ok, {len(failed)} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
