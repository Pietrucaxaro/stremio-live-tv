"""Validate all declared Stremio routes before publishing a TV catalogue."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit
from catalogues import COUNTRIES, ROOT, read


def inspect(site):
    manifest = read(site / "manifest.json")
    expected = {"dlatv_" + code for code in COUNTRIES}
    declared = [c["id"] for c in manifest["catalogs"]]
    if set(declared) != expected | {cid + "_review" for cid in expected} or len(declared) != 8:
        raise ValueError("Missing or repeated country catalogue")
    counts = dict.fromkeys(expected, 0)
    seen = set()
    for catalog in manifest["catalogs"]:
        cid = catalog["id"]
        base = cid.removesuffix("_review")
        route = cid + ("/genre=Unverified.json" if cid != base else ".json")
        for meta in read(site / "catalog/tv" / route)["metas"]:
            key = meta["id"]
            if key in seen or not key.startswith(base + "_") or "/" in key or "\\" in key:
                raise ValueError(f"Unexpected channel ID {key}")
            seen.add(key)
            if read(site / "meta/tv" / (key + ".json"))["meta"] != meta:
                raise ValueError(f"Metadata mismatch for {key}")
            feeds = read(site / "stream/tv" / (key + ".json"))["streams"]
            if not feeds or any(urlsplit(s["url"]).scheme not in {"https", "http"} for s in feeds):
                raise ValueError(f"Invalid sources for {key}")
            counts[base] += 1
    if not all(counts.values()) or not (site / "index.html").is_file():
        raise ValueError("Empty country or missing setup page")
    print(f"Validated {len(seen)} channels across {len(declared)} catalogue routes")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path, nargs="?", default=ROOT / "docs")
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    counts = inspect(args.site)
    if args.previous:
        for country, old in inspect(args.previous).items():
            if counts[country] < old * 0.8:
                raise SystemExit(f"Unexpected loss of channels in {country}. Keeping published snapshot.")
