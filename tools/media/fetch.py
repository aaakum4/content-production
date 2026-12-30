"""Downloads the photos a video uses, at screen size.

    python3 tools/media/fetch.py projects/clutch

Reads projects/NAME/credits.csv. A row with a download_url is saved as media/<file>, up to
2560 pixels wide. Files that are already there are kept. Needs Pillow.
"""
import csv
import io
import sys
from pathlib import Path

from PIL import Image, ImageOps

from find import allowed, get

project = Path(sys.argv[1])
with (project / "credits.csv").open(encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))
failed = False
for row in rows:
    output = project / "media" / row["file"]
    if output.exists() or not row.get("download_url"):
        continue
    if not allowed(row["licence"])[0]:
        sys.exit(f"Error: {row['file']} has the licence '{row['licence']}', which does not allow this use.")
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(get(row["download_url"])))).convert("RGB")
    except Exception as error:
        print(f"Error: could not fetch {row['file']}: {error}")
        failed = True
        continue
    image.thumbnail((2560, 2560))
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, quality=88)
    print(f"{row['file']}: {image.width} x {image.height}")
sys.exit(failed)
