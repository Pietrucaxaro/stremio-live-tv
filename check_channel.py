"""Report current feed responses for one channel without overwriting the Malta snapshot."""
import argparse
from build import check, LABEL
from catalogues import ROOT, COUNTRIES, read

parser = argparse.ArgumentParser()
parser.add_argument("country", choices=COUNTRIES)
parser.add_argument("name")
args = parser.parse_args()
catalog = ROOT / "docs/catalog/tv"
key = "dlatv_" + args.country
entries = read(catalog / (key + ".json"))["metas"] + read(catalog / (key + "_review/genre=Unverified.json"))["metas"]
matches = [row for row in entries if row["name"].casefold() == args.name.casefold()]
if not matches:
    parser.exit(1, "Channel name not found in this country.\n")
oks = []
for row in matches:
    for stream in read(ROOT / "docs/stream/tv" / (row["id"] + ".json"))["streams"]:
        headers = stream.get("behaviorHints", {}).get("proxyHeaders", {}).get("request", {})
        _, status = check({"url": stream["url"], "headers": headers})
        print(row["name"], stream["name"], LABEL[status], sep=" | ")
        oks.append(status == "ok")
raise SystemExit(0 if any(oks) else 1)
