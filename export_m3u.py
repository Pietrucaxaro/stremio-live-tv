"""Write live-tv.m3u from the main (Malta-verified) rows, in catalogue order, for IPTV players and the M3U/EPG addon."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
COUNTRIES = [("mt", "Malta"), ("it", "Italy"), ("es", "Spain"), ("uk", "United Kingdom")]


def main():
    lines = ["#EXTM3U"]
    for code, label in COUNTRIES:
        for meta in json.loads((SITE / f"catalog/tv/dlatv_{code}.json").read_text("utf-8"))["metas"]:
            streams = json.loads((SITE / f"stream/tv/{meta['id']}.json").read_text("utf-8"))["streams"]
            if not streams:
                continue
            s = streams[0]
            logo = f' tvg-logo="{meta["logo"]}"' if meta.get("logo") else ""
            lines.append(f'#EXTINF:-1 tvg-id="{meta["id"]}"{logo} group-title="{label}",{meta["name"]}')
            for k, v in (s.get("behaviorHints", {}).get("proxyHeaders", {}).get("request", {}) or {}).items():
                opt = {"Referer": "http-referrer", "User-Agent": "http-user-agent"}.get(k)
                if opt:
                    lines.append(f"#EXTVLCOPT:{opt}={v}")
            lines.append(s["url"])
    (ROOT / "live-tv.m3u").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"live-tv.m3u: {sum(1 for l in lines if l.startswith('#EXTINF'))} channels")


if __name__ == "__main__":
    main()
