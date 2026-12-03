"""Validate all declared Stremio routes before publishing a TV catalogue."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit
from catalogues import CHANNELS, COUNTRIES, ROOT, key, read


def catalog_key_name(base, name):
    """True when a published channel is not on the chosen list (guards against an unfiltered build)."""
    code = base.removeprefix("dlatv_")
    return key(name) not in {key(n) for n in CHANNELS.get(code, [])}


def inspect(site):
    manifest = read(site / "manifest.json")
    expected = {"dlatv_" + code for code in COUNTRIES}
    declared = [c["id"] for c in manifest["catalogs"]]
    if set(declared) != expected or len(declared) != 4:
        raise ValueError("Missing or repeated country catalogue")
    counts = dict.fromkeys(expected, 0)
    seen = set()
    for catalog in manifest["catalogs"]:
        cid = catalog["id"]
        base = cid.removesuffix("_review")
        route = cid + ("/genre=Unverified.json" if cid != base else ".json")
        if cid != base:
            continue
        for meta in read(site / "catalog/tv" / route)["metas"]:
            key = meta["id"]
            if key in seen or not key.startswith(base + "_") or "/" in key or "\\" in key:
                raise ValueError(f"Unexpected channel ID {key}")
            seen.add(key)
            if catalog_key_name(base, meta["name"]):
                raise ValueError(f"Channel not on the list: {meta['name']}")
            if read(site / "meta/tv" / (key + ".json"))["meta"] != meta:
                raise ValueError(f"Metadata mismatch for {key}")
            feeds = read(site / "stream/tv" / (key + ".json"))["streams"]
            if not feeds or any(("ytId" not in s) and urlsplit(s.get("url", "")).scheme not in {"https", "http"} for s in feeds):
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
    inspect(args.site)
    if args.previous:
        # Compare only listed channels, so trimming the list is never mistaken for a failed refresh.
        def listed(site):
            out = {}
            for code in COUNTRIES:
                wanted = {key(n) for n in CHANNELS[code]}
                metas = read(site / "catalog/tv" / f"dlatv_{code}.json")["metas"]
                out[code] = {key(m["name"]) for m in metas} & wanted
            return out
        now, before = listed(args.site), listed(args.previous)
        for code in COUNTRIES:
            lost = before[code] - now[code]
            if before[code] and len(lost) > len(before[code]) * 0.2:
                raise SystemExit(f"Unexpected loss of channels in {code}: {sorted(lost)}. Keeping published snapshot.")
