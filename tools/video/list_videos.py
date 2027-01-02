"""Writes VIDEOS.md, one page with every video, whether it is uploaded, and a link to its newest finished download.

Runs on GitHub after every build (list-videos.yml). Needs the gh command and GITHUB_REPOSITORY.
A video counts as uploaded once its publish.md has a line starting with **Uploaded:**, and as paused with **PAUSED.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parents[2]
REPO = os.environ.get("GITHUB_REPOSITORY", "aaakum4/content-production")


def downloads():
    """The newest download for every name, from GitHub's list of artifacts."""
    found = {}
    for page in range(1, 60):
        answer = subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts?per_page=100&page={page}"], capture_output=True, text=True, check=True)
        rows = json.loads(answer.stdout)["artifacts"]
        for row in rows:
            if not row["expired"] and not row["name"].startswith("scene-"):
                if row["name"] not in found or row["created_at"] > found[row["name"]]["created_at"]:
                    found[row["name"]] = row
        if len(rows) < 100:
            break
    return found


def main():
    files, groups = downloads(), {"Ready to upload": [], "Drafts to review": [], "Paused": [], "Not built yet": [], "Uploaded": []}
    for details in sorted((ROOT / "projects").glob("*/publish.md")):
        name, text = details.parent.name, details.read_text(encoding="utf-8")
        title = build.file_title(name)
        final, draft = files.get(title), files.get(f"{title} - DRAFT")
        link = lambda row, word: f"[{word}](https://github.com/{REPO}/actions/runs/{row['workflow_run']['id']}/artifacts/{row['id']}) ({row['size_in_bytes'] / 1e6:.0f} MB, until {row['expires_at'][:10]})"
        group = ("Uploaded" if re.search(r"^\*\*Uploaded:\*\*", text, re.M) else "Paused" if re.search(r"^\*\*PAUSED", text, re.M)
                 else "Ready to upload" if final else "Drafts to review" if draft else "Not built yet")
        get = link(final, "**Download**") if final else link(draft, "Draft") if draft else ""
        kind = "Short" if build.is_short(name) else "Long"
        groups[group].append((kind, title, f"| {build.title_of(name).replace('|', '/')} | {kind} | {get} | [Details](projects/{name}/publish.md) |"))
    lines = ["# Videos", "", "Made by GitHub after every build, so don't edit it by hand. Click **Download** to get the whole package",
             "(video, captions, thumbnails and upload details). You need to be signed in to GitHub.", "",
             "After uploading, tell Claude, or add a line like `**Uploaded:** 2 January 2027` to that video's details page.", ""]
    for group, rows in groups.items():
        if rows:
            lines += [f"## {group} ({len(rows)})", "", "| Video | Type | Get it | Upload details |", "| --- | --- | --- | --- |"]
            lines += [row for *_, row in sorted(rows)] + [""]
    (ROOT / "VIDEOS.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
