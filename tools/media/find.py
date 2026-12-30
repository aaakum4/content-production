"""Finds photos and films that may be used in monetised videos, and lists them.

Runs on GitHub (find-media.yml). Reads assets/library/topics.csv and writes, for each topic,
assets/library/found/<topic>.csv and a numbered preview sheet <topic>.jpg. Look at the sheet,
then use keep.py to move the good ones into the catalogue.

    python3 tools/media/find.py            only topics that have no list yet
    python3 tools/media/find.py clutch     these topics again

Kept: public domain, CC0 and CC BY. Left out: anything non-commercial, no-derivatives or
share-alike, because those limit a monetised video. The licence is what the source page states,
so open that page before using something important. Needs Pillow.
"""
import csv
import html
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

LIBRARY = Path(__file__).resolve().parents[2] / "assets/library"
AGENT = "aaakuma-content-production/1.0 (https://github.com/aaakum4/content-production)"
COLUMNS = ["id", "kind", "title", "creator", "licence", "credit_needed", "width", "height", "source_url", "download_url"]
PER_TOPIC = 30
SMALLEST = 1400  # pixels wide; smaller photos look soft on a full screen


def get(url, attempts=5, patience=60):
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=patience) as reply:
                return reply.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or attempt == attempts - 1:
                raise
            time.sleep(min(patience, int(error.headers.get("Retry-After") or 0) or 6 * (attempt + 1)))
        except (urllib.error.URLError, TimeoutError):
            if attempt == attempts - 1:
                raise
            time.sleep(5)


def ask(base, **query):
    return json.loads(get(base + "?" + urllib.parse.urlencode(query)))


def plain(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(text or "")))).strip()[:160]


def allowed(licence):
    """Returns (may be used, credit needed)."""
    name = licence.lower()
    if re.search(r"\b(nc|nd|sa)\b|noncommercial|gfdl|fair", name.replace("-", " ")):
        return False, True
    if re.search(r"public domain|cc0|^pd|pdm|no restrictions", name):
        return True, False
    return bool(re.match(r"(cc )?by\b|cc-by\b", name)), True


# Wikimedia's codes for CC0, CC BY 2.0, 2.5, 3.0 and 4.0, and public domain.
USABLE = "haswbstatement:" + "|".join(["P275=Q6938433", "P275=Q19125117", "P275=Q18810333", "P275=Q14947546",
                                       "P275=Q20007257", "P6216=Q19652"])


def commons(words, films):
    size = "" if films else f" filew:>{SMALLEST}"
    reply = ask("https://commons.wikimedia.org/w/api.php", action="query", format="json", generator="search",
                gsrnamespace=6, gsrlimit=50, gsrsearch=f"{words} {USABLE} filetype:{'video' if films else 'bitmap'}{size}",
                prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=250)
    pages = sorted(reply.get("query", {}).get("pages", {}).values(), key=lambda page: page["index"])
    for page in pages:
        info = page["imageinfo"][0]
        meta = {key: value.get("value") for key, value in info.get("extmetadata", {}).items()}
        if info["mime"] not in ("image/jpeg", "image/png") and not films:
            continue
        yield {"kind": "film" if films else "photo", "title": plain(page["title"][5:].rsplit(".", 1)[0]),
               "creator": plain(meta.get("Artist")), "licence": plain(meta.get("LicenseShortName")),
               "width": info["width"], "height": info["height"], "source_url": info["descriptionurl"],
               "download_url": info["url"], "preview": info.get("thumburl")}


def flickr_small(url):
    match = re.match(r"(https://live\.staticflickr\.com/.+?_[0-9a-f]+)(_[a-z0-9]+)?\.jpg$", url)
    return f"{match[1]}_n.jpg" if match and match[2] != "_o" else None


def openverse(words):
    time.sleep(8)  # it allows few searches a minute
    reply = ask("https://api.openverse.org/v1/images/", q=words, license="by,cc0,pdm", page_size=20, size="large")
    for item in reply["results"]:
        if item.get("source") == "wikimedia" or (item.get("width") or 0) < SMALLEST:
            continue
        name = {"by": "CC BY", "cc0": "CC0", "pdm": "Public domain"}[item["license"]]
        yield {"kind": "photo", "title": plain(item["title"]), "creator": plain(item.get("creator")),
               "licence": f"{name} {item.get('license_version') or ''}".strip(), "width": item["width"], "height": item["height"],
               "source_url": item["foreign_landing_url"], "download_url": item["url"], "preview": flickr_small(item["url"]) or item["thumbnail"]}


def nasa(words):
    reply = ask("https://images-api.nasa.gov/search", q=words, media_type="image", page_size=20)
    for item in reply["collection"]["items"]:
        data, preview = item["data"][0], item["links"][0]["href"]
        yield {"kind": "photo", "title": plain(data["title"]), "creator": "NASA", "licence": "Public domain (NASA)",
               "width": "", "height": "", "source_url": f"https://images.nasa.gov/details/{data['nasa_id']}",
               "download_url": re.sub(r"~\w+\.jpg$", "~orig.jpg", preview), "preview": preview}


def old_films(words):
    reply = ask("https://archive.org/advancedsearch.php", q=f"collection:prelinger AND mediatype:movies AND ({words})",
                rows=24, output="json", **{"fl[]": "identifier,title,creator,licenseurl,year"})
    for item in reply["response"]["docs"]:
        name = item["identifier"]
        if "publicdomain" not in str(item.get("licenseurl", "")):
            continue
        yield {"kind": "film", "title": plain(f"{item['title']} ({item.get('year', 'no date')})"),
               "creator": plain(item.get("creator")), "licence": "Public domain", "width": "", "height": "",
               "source_url": f"https://archive.org/details/{name}", "download_url": f"https://archive.org/download/{name}",
               "preview": f"https://archive.org/services/img/{name}"}


SOURCES = {"commons": lambda words: commons(words, False), "commons-film": lambda words: commons(words, True),
           "openverse": openverse, "nasa": nasa, "old-films": old_films}


def find(topic, searches):
    rows, seen = [], set()
    batches = []
    for source, words in searches:
        try:
            batches.append(list(SOURCES[source](words)))
        except Exception as error:  # one source being down should not lose the rest
            print(f"  {topic}: {source} failed for '{words}': {error}")
        time.sleep(1.5)
    # Take turns between searches, so that one of them does not fill the list.
    for place in range(max(map(len, batches), default=0)):
        for batch in batches:
            if place >= len(batch) or len(rows) >= PER_TOPIC:
                continue
            row = batch[place]
            usable, credit = allowed(row["licence"])
            if not usable or row["source_url"] in seen:
                continue
            seen.add(row["source_url"])
            rows.append({**row, "credit_needed": "yes" if credit else "no"})

    def preview(row):
        try:
            return Image.open(io.BytesIO(get(row["preview"], 2, 12))).convert("RGB")
        except Exception as error:
            print(f"  {topic}: no preview for {row['source_url']}: {error}", flush=True)

    with ThreadPoolExecutor(4) as pool:
        images = list(pool.map(preview, rows))
    kept = [{**row, "image": image} for row, image in zip(rows, images) if image]
    for number, row in enumerate(kept, 1):
        row["id"] = f"{topic}-{number:02d}"
    return kept


def sheet(rows, output):
    width, height, across = 250, 190, 6
    page = Image.new("RGB", (across * width, -(-len(rows) // across) * height), "#15191d")
    draw = ImageDraw.Draw(page)
    for index, row in enumerate(rows):
        image = row["image"]
        image.thumbnail((width - 8, height - 26))
        x, y = index % across * width, index // across * height
        page.paste(image, (x + (width - image.width) // 2, y + 22 + (height - 26 - image.height) // 2))
        draw.text((x + 6, y + 4), f"{row['id'].rsplit('-', 1)[1]}  {row['licence'][:18]}  {row['width']}", fill="white", font_size=14)
    page.save(output, quality=62)


def main():
    wanted, topics = sys.argv[1:], {}
    with (LIBRARY / "topics.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            topics.setdefault(row["topic"], []).append((row["source"], row["search"]))
    found, catalogue = LIBRARY / "found", LIBRARY / "catalogue.csv"
    done = set()  # topics already sorted into the catalogue
    if catalogue.exists():
        with catalogue.open(encoding="utf-8", newline="") as file:
            done = {row["id"].rsplit("-", 1)[0] for row in csv.DictReader(file)}
    found.mkdir(exist_ok=True)
    share, of = int(os.environ.get("SHARE", 0)), int(os.environ.get("SHARES", 1))  # one machine's part of the work
    for topic, searches in list(topics.items())[share::of]:
        if topic not in wanted if wanted else topic in done or (found / f"{topic}.csv").exists():
            continue
        rows = find(topic, searches)
        print(f"{topic}: {len(rows)}", flush=True)
        if not rows:
            continue
        sheet(rows, found / f"{topic}.jpg")
        with (found / f"{topic}.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
