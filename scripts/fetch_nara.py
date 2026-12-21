#!/usr/bin/env python
"""
Download the page images of National Archives (NARA) catalog records.

For each NAID this script:
  1. reads the record metadata from the catalog,
  2. downloads every page image exactly as served (the originals),
  3. writes SHA256SUMS and record.json next to them,
  4. builds <naid>.pdf from the unmodified JPEG bytes (a derivative, via img2pdf).

Originals are never overwritten: an existing file with the same name is
kept and only re-checked.

Usage:
  python scripts/fetch_nara.py --out /Users/hsr/Projects/samar/sources/nara 78690200 78668266
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import httpx

API = "https://catalog.archives.gov/proxy/records/search?naId={naid}"
HEADERS = {"User-Agent": "Mozilla/5.0 (research; project samar)"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_record(client: httpx.Client, naid: str) -> dict:
    r = client.get(API.format(naid=naid))
    r.raise_for_status()
    hits = r.json()["body"]["hits"]["hits"]
    if not hits:
        raise SystemExit(f"NAID {naid}: no record found")
    return hits[0]["_source"]["record"]


def download_pages(client: httpx.Client, record: dict, folder: Path) -> list[Path]:
    paths = []
    objects = record.get("digitalObjects") or []
    for i, obj in enumerate(objects, 1):
        url = obj["objectUrl"]
        dest = folder / f"{i:03d}_{obj.get('objectFilename', 'page.jpg')}"
        if dest.exists() and dest.stat().st_size > 0:
            paths.append(dest)
            continue
        for attempt in range(3):
            try:
                resp = client.get(url)
                resp.raise_for_status()
                if not resp.content:
                    raise ValueError("empty response")
                dest.write_bytes(resp.content)
                break
            except Exception as exc:  # retry on any transient failure
                if attempt == 2:
                    raise SystemExit(f"failed {url}: {exc}")
                time.sleep(2)
        paths.append(dest)
        time.sleep(0.3)  # be polite to the archive
    return paths


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("naids", nargs="+")
    args = ap.parse_args()

    import img2pdf

    with httpx.Client(headers=HEADERS, timeout=60, follow_redirects=True) as client:
        for naid in args.naids:
            record = fetch_record(client, naid)
            folder = args.out / naid
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "record.json").write_text(json.dumps(record, indent=2, ensure_ascii=False))
            pages = download_pages(client, record, folder)
            sums = "\n".join(f"{sha256(p)}  {p.name}" for p in pages)
            (folder / "SHA256SUMS").write_text(sums + "\n")
            pdf = folder / f"{naid}.pdf"
            pdf.write_bytes(img2pdf.convert([str(p) for p in pages]))
            print(f"{naid}: {len(pages)} pages | {record.get('title')[:80]} | pdf {pdf.stat().st_size // 1024} KB")


if __name__ == "__main__":
    sys.exit(main())
