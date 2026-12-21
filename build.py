#!/usr/bin/env python3
"""Builds a static Stremio TV addon (Malta, Italy, Spain, UK) from iptv-org playlists."""
import datetime, json, os, re, sys, urllib.request, urllib.error, concurrent.futures as cf
from pathlib import Path
from catalogues import prepare
from public_feeds import fingerprint, shareable

OUT = sys.argv[1] if len(sys.argv) > 1 else "docs"
COUNTRIES = [("mt", "Malta", "mt"), ("it", "Italy", "it"), ("es", "Spain", "es"), ("uk", "United Kingdom", "uk")]
SRC = "https://iptv-org.github.io/iptv/countries/{}.m3u"
INDEX = "https://iptv-org.github.io/iptv/index.m3u"
FREETV = "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8"
FREETV_GROUP = {"mt": "Malta", "it": "Italy", "es": "Spain", "uk": "UK"}
# Further single-country lists searched for the chosen channels (official broadcaster links / public FTA feeds).
MORE_SOURCES = {"es": ["https://www.tdtchannels.com/lists/tv.m3u8"],
                "it": ["https://raw.githubusercontent.com/Tundrak/IPTV-Italia/main/iptvitaplus.m3u"]}
BUILD_FROM = os.environ.get("BUILD_FROM", "build host")
TODAY = datetime.date.today().isoformat()
MALTA_FILE = "checks_malta.json"   # results of the last run from a Malta connection
# Channels filed under another country in iptv-org, or missing from the country list.
EXTRA = {"es": ["24Horas.es", "24HorasCatalunya.es"], "uk": ["SkyNews.ie"]}
# Feeds proven from Malta that the public lists have dropped; kept here so a channel does not vanish.
MANUAL = {"it": [{"name": "Rai 5", "url": "http://team-tv.co:81/rai5/index.m3u8", "group": "", "tvgid": "",
                  "logo": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f8/Rai_5_-_Logo_2017.svg/960px-Rai_5_-_Logo_2017.svg.png"}]}
RENAME = {"TVMnews+": "TVM+", "One": "ONE"}

# Pay-TV brands are left out; free-to-air and free ad-supported channels stay.
PAY = re.compile(r"\bsky (cinema|sport|sports|atlantic|uno|arte|serie|documentaries|nature|crime|comedy|witness|showcase|max|mix|kids|history)|"
                 r"\bdazn\b|eurosport|\btnt sports?\b|\bbt sport|premier sports|\bbein\b|movistar|\bm\+|laliga tv|setanta|"
                 r"discovery channel|discovery turbo|nat ?geo|history channel|\bcrime ?\+ ?investigation|cartoon network|"
                 r"nickelodeon|nick jr|boomerang|disney|\bhbo\b|\bamc\b|\baxn\b|\bsyfy\b|comedy central|\bmtv\b|\bfox\b", re.I)

def parse(text):
    items, cur, opts = [], None, {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            cur = {"name": line.rsplit(",", 1)[1].strip(), "logo": attrs.get("tvg-logo", ""),
                   "group": attrs.get("group-title", ""), "tvgid": attrs.get("tvg-id", "")}
            opts = {}
        elif line.startswith("#EXTVLCOPT:") and cur is not None:
            k, _, v = line[11:].partition("=")
            if k == "http-referrer": opts["Referer"] = v
            elif k == "http-user-agent": opts["User-Agent"] = v
        elif line and not line.startswith("#") and cur is not None:
            cur["url"], cur["headers"] = line, opts
            items.append(cur); cur = None
    return items

def clean(name):
    name = re.sub(r"[\u24b6-\u24e9]", "", name)   # Free-TV markers such as Ⓢ (SD) and Ⓖ (geo-blocked)

    n = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", name)
    n = re.sub(r"\s+(HD|SD|FHD|UHD)$", "", n.strip(), flags=re.I)
    n = re.sub(r"\s+", " ", n).strip()
    return RENAME.get(n, n)

def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower().replace("+", " plus")).strip("_")

def check(item):
    headers = {"User-Agent": "Mozilla/5.0", **item["headers"]}
    try:
        with urllib.request.urlopen(urllib.request.Request(item["url"], headers=headers), timeout=12) as response:
            body = response.read(2048)
    except urllib.error.HTTPError as error:
        return (1, "region") if error.code in (401, 403, 451) else (3, "failed")
    except (OSError, ValueError, EOFError):
        return 2, "unverified"
    if body.lstrip().startswith(b"#EXTM3U") or re.search(br"<MPD(?:\s|>)", body) or body[0:377:188] == b"GGG":
        return 0, "ok"
    return 3, "failed"

def fetch(url):
    for attempt in range(3):   # the playlist host sometimes drops a large download mid-way
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read().decode("utf-8", "ignore")
        except Exception:
            if attempt == 2:
                raise
            __import__("time").sleep(10)

LABEL = {"ok": "Responded", "region": "Access restricted", "unverified": "No answer", "failed": "Failed"}

def main():
    public = os.environ.get("PUBLIC_EDITION") == "1"
    for d in ("catalog/tv", "meta/tv", "stream/tv"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
    malta = json.load(open(MALTA_FILE)) if not public and os.path.exists(MALTA_FILE) else {}
    public_checks = json.loads(Path("public_checks.json").read_bytes()) if public else {}
    in_malta = BUILD_FROM.lower().startswith("malta")
    index = parse(fetch(INDEX)) if any(EXTRA.values()) else []
    freetv = parse(fetch(FREETV))
    catalogs, report, new_malta = [], ["country\tchannel\tsource\thost\tresult\tchecked_from\tdate\tmalta_result\tmalta_date"], {}
    for code, label, path in COUNTRIES:
        items = parse(fetch(SRC.format(path)))
        known = {i["url"] for i in items}
        items += [i for i in freetv if i["group"] == FREETV_GROUP[code] and i["url"] not in known]
        for extra_url in MORE_SOURCES.get(code, []):
            try:
                extra = parse(fetch(extra_url))
            except Exception:
                extra = []          # a missing optional list never stops the refresh
            known = {i["url"] for i in items}
            items += [i for i in extra if i["url"] not in known]
        want = EXTRA.get(code, [])
        seen = {i["url"] for i in items}
        items += [i for i in index if i["tvgid"].split("@")[0] in want and i["url"] not in seen]
        seen = {i["url"] for i in items}
        items += [dict(m, headers={}) for m in MANUAL.get(code, []) if m["url"] not in seen]
        items = [i for i in items if not PAY.search(i["name"])]
        if public:
            items = [i for i in items if shareable(i["url"])]
            for item in items:
                status = public_checks.get(fingerprint(item["url"]))
                if status:
                    malta[item["url"]] = status
        if not items:
            raise ValueError(f"No usable entries for {label}")
        with cf.ThreadPoolExecutor(32) as ex:
            for i, (rank, status) in zip(items, ex.map(check, items)):
                i["rank"], i["status"] = rank, status
                m = malta.get(i["url"])
                if in_malta:
                    new_malta[i["url"]] = {"status": status, "date": TODAY}
                    i["malta"] = new_malta[i["url"]]
                else:
                    i["malta"] = m
                    if m and m["status"] == "ok":
                        i["rank"] = 0           # proven from Malta outranks a foreign check
        chans = {}
        for i in items:
            chans.setdefault(slug(clean(i["name"])), []).append(i)
        metas = []
        for key, srcs in chans.items():
            srcs.sort(key=lambda s: (not (s.get("malta") or {}).get("status") == "ok", s["status"] != "ok", s["rank"]))
            if public:
                # Publish only feeds proven from Malta: at most four, different providers first.
                ok = [x for x in srcs if (x.get("malta") or {}).get("status") == "ok"]
                host = lambda x: re.sub(r"^https?://([^/:]+).*", r"\1", x["url"]).split(".", 1)[-1]
                picked, hosts = [], set()
                for x in ok:
                    if host(x) not in hosts:
                        picked.append(x); hosts.add(host(x))
                picked += [x for x in ok if x not in picked]
                srcs = picked[:4] or srcs[:1]   # a channel with no proven feed is dropped later in catalogues.py
            cid = f"dlatv_{code}_{key}"
            logo = next((s["logo"] for s in srcs if s["logo"]), "")
            name = clean(srcs[0]["name"])
            best = srcs[0]["rank"]
            meta = {"id": cid, "type": "tv", "name": name, "poster": logo, "posterShape": "square", "logo": logo,
                    "background": logo, "genres": [g for g in srcs[0]["group"].split(";") if g and g != "Undefined"],
                    "description": f"{label} · {srcs[0]['group'] or 'TV'}"}
            metas.append((best, name.lower(), meta))
            streams = []
            for n, s in enumerate(srcs, 1):
                line = f"{LABEL[s['status']]} from {BUILD_FROM}, {TODAY}"
                if s.get("malta") and not in_malta:
                    line += f" · Malta: {LABEL[s['malta']['status']]} ({s['malta']['date']})"
                st = {"url": s["url"], "name": f"Source {n}", "title": f"{s['name']}\n{line}"}
                if s["headers"]:
                    st["behaviorHints"] = {"notWebReady": True, "proxyHeaders": {"request": s["headers"]}}
                elif s["url"].startswith("http://"):
                    st["behaviorHints"] = {"notWebReady": True}   # plain-HTTP feeds go through Stremio's local player
                streams.append(st)
            json.dump({"meta": meta}, open(f"{OUT}/meta/tv/{cid}.json", "w"))
            json.dump({"streams": streams}, open(f"{OUT}/stream/tv/{cid}.json", "w"))
            for n, s in enumerate(srcs, 1):
                host = re.sub(r"^https?://([^/]+).*", r"\1", s["url"])
                m = s.get("malta") or {}
                report.append(f"{code}\t{name}\t{n}\t{host}\t{LABEL[s['status']]}\t{BUILD_FROM}\t{TODAY}\t{LABEL.get(m.get('status'),'')}\t{m.get('date','')}")
        metas.sort(key=lambda m: (m[0] > 0, m[1]))   # working channels first, then A–Z
        json.dump({"metas": [m[2] for m in metas]}, open(f"{OUT}/catalog/tv/dlatv_{code}.json", "w"))
        catalogs.append({"type": "tv", "id": f"dlatv_{code}", "name": label})
    manifest = {"id": "org.personal.tvmtiteuk", "version": "1.1.0", "name": "TV MT·IT·ES·UK",
                "description": "Free-to-air and free channels from Malta, Italy, Spain and the UK. Channels that respond from Malta are listed first.",
                "types": ["tv"], "catalogs": catalogs, "resources": ["catalog", "meta", "stream"],
                "idPrefixes": ["dlatv_"], "behaviorHints": {"configurable": False}}
    json.dump(manifest, open(f"{OUT}/manifest.json", "w"), indent=1)
    open(f"{OUT}/.nojekyll", "w").close()
    open("channels.tsv", "w").write("\n".join(report) + "\n")
    if in_malta:
        malta.update(new_malta)
        json.dump(malta, open(MALTA_FILE, "w"), indent=0)
    prepare(Path(OUT), malta)

if __name__ == "__main__":
    main()
