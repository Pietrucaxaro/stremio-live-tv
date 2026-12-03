"""Add channels whose only free live stream is a daily YouTube broadcast (Stremio plays these by YouTube ID).

The broadcaster's own live page is read each run, so the addon follows the new video ID every day.
"""
import json
import re
import unicodedata
import urllib.request
from pathlib import Path

from catalogues import CHANNELS, key

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
# (country, channel) -> (broadcaster's live page, logo)
YOUTUBE_LIVE = {
    ("es", "La Séptima"): ("https://laseptima.com/la-septima-tv-directo/",
                           "https://www.google.com/s2/favicons?domain=laseptima.com&sz=256"),
}
ID = re.compile(r"(?:youtube\.com(?:\\?/|&#x5C;&#x2F;|/)+(?:embed(?:\\?/|&#x5C;&#x2F;|/)|watch(?:\?|&#x3F;)v(?:=|&#x3D;))|youtu\.be/)([A-Za-z0-9_-]{11})")


def live_id(page):
    html = urllib.request.urlopen(urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8", "ignore")
    found = ID.findall(html)
    return found[0] if found else None


def main():
    for (code, name), (page, logo) in YOUTUBE_LIVE.items():
        try:
            vid = live_id(page)
        except Exception as e:
            print(f"{name}: live page not reachable ({e}); keeping what is published")
            continue
        if not vid:
            print(f"{name}: no YouTube live found on {page}")
            continue
        plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
        cid = f"dlatv_{code}_" + re.sub(r"[^a-z0-9]+", "_", plain).strip("_")
        meta = {"id": cid, "type": "tv", "name": name, "poster": logo, "posterShape": "square", "logo": logo,
                "background": logo, "genres": ["General"], "description": f"{dict(mt='Malta', it='Italy', es='Spain', uk='United Kingdom')[code]} · official YouTube live"}
        (SITE / "meta/tv" / f"{cid}.json").write_text(json.dumps({"meta": meta}), encoding="utf-8")
        (SITE / "stream/tv" / f"{cid}.json").write_text(json.dumps({"streams": [
            {"ytId": vid, "name": "YouTube", "title": f"{name}\nOfficial live broadcast ({page})"}]}), encoding="utf-8")
        cat = SITE / "catalog/tv" / f"dlatv_{code}.json"
        metas = [m for m in json.loads(cat.read_text("utf-8"))["metas"] if m["id"] != cid] + [meta]
        order = {key(n): i for i, n in enumerate(CHANNELS[code])}
        metas.sort(key=lambda m: order.get(key(m["name"]), 999))
        cat.write_text(json.dumps({"metas": metas}, ensure_ascii=True), encoding="utf-8")
        print(f"{name}: YouTube live {vid}")


if __name__ == "__main__":
    main()
