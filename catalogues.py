"""Arrange Stremio's main and Discover rows using the saved Malta results."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COUNTRIES = {"mt": "Malta", "it": "Italy", "es": "Spain", "uk": "United Kingdom"}
PRIORITIES = {
    "mt": ["TVM", "TVM+", "ONE", "NET", "Parliament of Malta", "Med.TV", "Smash TV"],
    "it": ["Rai 1", "Rai 2", "Rai 3", "Canale 5", "Italia 1", "Rete 4", "LA7", "TV8", "Nove", "Rai News 24",
           "TGCom24", "Real Time", "DMAX", "Rai Movie", "Rai 5", "Rai Storia", "La7 Cinema", "Mediaset Extra",
           "Giallo", "Food Network", "HGTV", "Boing", "Cartoonito", "Super!"],
    "es": ["La 1", "Antena 3", "Telecinco", "Cuatro", "laSexta", "La 2", "24 Horas", "Teledeporte", "Clan",
           "Nova", "Mega", "Telemadrid", "Canal Sur Andalucia", "Trece", "DMAX", "3CatInfo", "A Punt",
           "Real Madrid TV", "La Séptima"],
    "uk": ["BBC One", "BBC Two", "ITV1", "Channel 4", "Channel 5", "Sky News", "TalkTV", "GB News", "Sky News Weather"],
}


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=True), encoding="utf-8")


def prepare(site, checks):
    manifest = read(site / "manifest.json")
    catalogues = []
    for country, label in COUNTRIES.items():
        key = "dlatv_" + country
        folder = site / "catalog/tv"
        home = folder / (key + ".json")
        other = folder / (key + "_review") / "genre=Unverified.json"
        records = read(home)["metas"]
        if other.exists():
            records += read(other)["metas"]
        popular = {name.casefold(): i for i, name in enumerate(PRIORITIES[country])}
        groups = [[], []]
        for cid, meta in {m["id"]: m for m in records}.items():
            streams = read(site / "stream/tv" / (cid + ".json"))["streams"]
            if not streams or read(site / "meta/tv" / (cid + ".json"))["meta"]["id"] != cid:
                raise ValueError(f"Incomplete channel {cid}")
            responded = any(checks.get(s["url"], {}).get("status") == "ok" for s in streams)
            groups[0 if responded else 1].append(meta)
        for group in groups:
            group.sort(key=lambda m: (popular.get(m["name"].casefold(), 999), m["name"].casefold()))
        save(home, {"metas": groups[0]})
        save(other, {"metas": groups[1]})
        catalogues.append({"id": key, "type": "tv", "name": label})
        catalogues.append({"id": key + "_review", "type": "tv", "name": label + " - other feeds",
                           "extra": [{"name": "genre", "options": ["Unverified"], "isRequired": True}]})
        print(f"{label}: {len(groups[0])} responded in saved Malta checks, {len(groups[1])} other")
    manifest.update(version="1.2.0", catalogs=catalogues,
                    description="Live TV from four countries. Main rows use saved Malta response checks. Other feeds are available in Discover.")
    save(site / "manifest.json", manifest)


if __name__ == "__main__":
    prepare(ROOT / "docs", read(ROOT / "checks_malta.json"))
