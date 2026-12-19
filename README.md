# Photo – Instagram prep

`ig_prep.py` turns a folder of camera JPGs into Instagram-ready images:

- letterboxes each photo onto a solid background with a fixed aspect ratio (default **1:1**)
- scales to the target width (default **1080 px**) with Lanczos resampling
- applies output sharpening (unsharp mask, radius 0.8 / 70 % / threshold 2)
- removes all metadata (EXIF incl. camera/lens/GPS, XMP, comments); only the sRGB color profile is kept
- converts to sRGB, saves high-quality JPEG (q95, 4:4:4) into `<folder>/IG_bg/`

Originals are never modified. Re-running overwrites files in `IG_bg`.

## Setup

```
pip install -r requirements.txt
```

## Usage

```
python ig_prep.py "E:\Fotos\a6500\2026-12-13"
python ig_prep.py "E:\Fotos\a6500\2026-12-13" --ratio 4:5 --bg offwhite
python ig_prep.py "E:\Fotos\a6500\2026-12-13" --width 1440 --bg "#1C1C1C" --margin 40
```

Windows paths also work when run from WSL (`E:\...` → `/mnt/e/...`).

| Option | Default | Notes |
|---|---|---|
| `--ratio W:H` | `1:1` | Instagram supports `4:5` (portrait) to `1.91:1` (landscape) |
| `--width PX` | `1080` | height = width × H / W |
| `--bg COLOR` | `black` | presets: `black`, `white`, `offwhite` (#F5F5F0), `charcoal` (#1C1C1C), `grey`; or any hex / CSS color |
| `--margin PX` | `0` | minimum padding around the photo, for a framed look |
| `--quality N` | `95` | JPEG quality |
| `--sharpen R,P,T` | `0.8,70,2` | unsharp mask radius, percent, threshold |
| `--no-sharpen` | | disable sharpening |

# Split a landscape photo for swiping

`ig_split.py` cuts landscape photos down the middle into two tiles, so followers swipe to see the second half.

```
python ig_split.py "E:\Fotos\a6500\2026-12-13\_DSC0001.jpg"
python ig_split.py photo1.jpg photo2.jpg --ratio 1:1
python ig_split.py photo1.jpg --pad --bg offwhite
```

Output goes to `IG_bg/` next to each photo: `<name>_split_1.jpg` (left) and `<name>_split_2.jpg` (right).

| Option | Default | Notes |
|---|---|---|
| `--ratio` | `auto` | `4:5`, `1:1`, or `auto` (whichever crops less; 3:2 photos get 4:5) |
| `--width PX` | `1080` | width of each tile |
| `--pad` | | keep the whole photo and fill with `--bg` instead of cropping |

`--bg`, `--quality`, `--sharpen` and `--no-sharpen` work as in `ig_prep.py`.

# Merge two photos

`ig_merge.py` joins two photos into a single image, side by side (default) or stacked. The photos keep their original resolution: no resizing or sharpening. If their heights differ (widths when stacked), the larger photo is cropped equally on both sides to match.

```
python ig_merge.py "E:\Fotos\a6500\2026-12-13\a.jpg" "E:\Fotos\a6500\2026-12-13\b.jpg"
python ig_merge.py a.jpg b.jpg --vertical
python ig_merge.py a.jpg b.jpg --output "E:\Fotos\merged"
```

The first photo goes left (or on top). The result is saved without metadata as `<name1>_<name2>_merged.jpg` in the folder of the first photo.

| Option | Default | Notes |
|---|---|---|
| `-v`, `--vertical` | | stack top/bottom instead of side by side |
| `-o`, `--output` | folder of the first photo | another folder, or a full `.jpg` path |
| `--quality N` | `95` | JPEG quality |
