"""Keep only the chosen channels and arrange them in Stremio's country rows."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COUNTRIES = {"mt": "Malta", "it": "Italy", "es": "Spain", "uk": "United Kingdom"}
# The channel list, in display order. Names without a working free feed stay listed
# so they appear automatically if one turns up; everything else is left out.
CHANNELS = {
    "mt": ["TVM", "TVM+", "ONE", "NET", "Med.TV", "Smash TV"],
    "it": ["Rai 1", "Rai 2", "Rai 3", "Canale 5", "Italia 1", "Rete 4", "LA7", "TV8", "Nove", "20",
           "Rai News 24", "TGCom24", "DMAX", "Rai 4", "Rai Movie", "Rai 5", "La7 Cinema", "Mediaset Extra", "Giallo", "HGTV"],
    "es": ["La 1", "Antena 3", "Telecinco", "Cuatro", "laSexta", "La 2", "24 Horas", "Teledeporte", "Clan",
           "Nova", "Mega", "La Séptima", "DMAX", "Trece", "Telemadrid"],
    "uk": ["BBC One", "BBC Two", "ITV1", "Channel 4", "Channel 5", "Sky News", "BBC News", "GB News"],
}
PRIORITIES = CHANNELS   # name kept for older scripts


def key(name):
    """Compare names ignoring case, spaces and hyphens, so 'La Sexta' matches 'laSexta' and 'ITV 1' matches 'ITV1'."""
    return re.sub(r"[\s\-]+", "", name.casefold())


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=True), encoding="utf-8")


def prepare(site, checks):
    manifest = read(site / "manifest.json")
    catalogues, keep_ids = [], set()
    for country, label in COUNTRIES.items():
        cat_id = "dlatv_" + country
        folder = site / "catalog/tv"
        records = read(folder / (cat_id + ".json"))["metas"]
        other = folder / (cat_id + "_review") / "genre=Unverified.json"
        if other.exists():
            records += read(other)["metas"]
        order = {key(name): i for i, name in enumerate(CHANNELS[country])}
        chosen = {}
        for meta in records:
            n = key(meta["name"])
            if n not in order or n in chosen:
                continue
            streams = read(site / "stream/tv" / (meta["id"] + ".json"))["streams"]
            # Show a channel only once one of its feeds has actually responded from Malta.
            if any(checks.get(s["url"], {}).get("status") == "ok" for s in streams):
                chosen[n] = meta
        metas = sorted(chosen.values(), key=lambda m: order[key(m["name"])])
        for m in metas:
            streams = read(site / "stream/tv" / (m["id"] + ".json"))["streams"]
            if not streams:
                raise ValueError(f"Incomplete channel {m['id']}")
            keep_ids.add(m["id"])
        save(folder / (cat_id + ".json"), {"metas": metas})
        catalogues.append({"id": cat_id, "type": "tv", "name": label})
        missing = [n for n in CHANNELS[country] if key(n) not in chosen]
        print(f"{label}: {len(metas)} channels" + (f" (no working feed yet: {', '.join(missing)})" if missing else ""))
    # Drop everything that is not on the list, including the old 'other feeds' rows.
    for path in list((site / "catalog/tv").rglob("*.json")):
        if path.parent.name.endswith("_review"):
            path.unlink()
    for d in (site / "catalog/tv").glob("*_review"):
        d.rmdir()
    for kind in ("meta", "stream"):
        for path in (site / kind / "tv").glob("*.json"):
            if path.stem not in keep_ids:
                path.unlink()
    manifest.update(version="2.0.0", catalogs=catalogues,
                    description="Selected live TV channels from Malta, Italy, Spain and the UK.")
    save(site / "manifest.json", manifest)


if __name__ == "__main__":
    prepare(ROOT / "docs", read(ROOT / "checks_malta.json"))
