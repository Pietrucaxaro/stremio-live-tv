"""Build epg.xml.gz: the TV guide for the channels in live-tv.m3u, cut down from epgshare01 country guides."""
import gzip
import io
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = "https://epgshare01.online/epgshare01/epg_ripper_{}.xml.gz"
# (country, channel name as shown in Stremio) -> (guide file, guide channel id)
GUIDE = {
    ("mt", "TVM"): ("MT1", "TVM.HD.mt"),
    ("mt", "TVM+"): ("MT1", "TVMNEWS+.mt"),
    ("mt", "ONE"): ("MT1", "ONE.HD.mt"),
    ("mt", "NET"): ("MT1", "NET.HD.mt"),
    ("mt", "Parliament of Malta"): ("MT1", "Parliament.Channel.mt"),
    ("mt", "TVMsport+"): ("MT1", "TVMSport+.mt"),
    ("mt", "Smash TV"): ("MT1", "Smash.TV.mt"),
    ("it", "Rai 1"): ("IT1", "Rai1.it"),
    ("it", "Rai 2"): ("IT1", "Rai2.it"),
    ("it", "Rai 3"): ("IT1", "Rai3.it"),
    ("it", "Canale 5"): ("IT1", "Canale.5.it"),
    ("it", "Italia 1"): ("IT1", "Italia.1.it"),
    ("it", "Rete 4"): ("IT1", "Rete.4.it"),
    ("it", "LA7"): ("IT1", "LA7.HD.it"),
    ("it", "TV8"): ("IT1", "TV8.HD.it"),
    ("it", "Nove"): ("IT1", "Nove.it"),
    ("it", "Rai News 24"): ("IT1", "RaiNews24.it"),
    ("it", "TGCom24"): ("IT1", "TGCom.it"),
    ("it", "DMAX"): ("IT1", "DMAX.it"),
    ("it", "Rai Movie"): ("IT1", "RaiMovie.it"),
    ("it", "Rai 5"): ("IT1", "Rai5.it"),
    ("it", "La7 Cinema"): ("IT1", "LA7.CINEMA.it"),
    ("it", "Mediaset Extra"): ("IT1", "Mediaset.Extra.it"),
    ("it", "Giallo"): ("IT1", "Giallo.TV.it"),
    ("it", "HGTV"): ("IT1", "HGTV.it"),
    ("es", "La 1"): ("ES1", "La.1.es"),
    ("es", "La 2"): ("ES1", "La.2.es"),
    ("es", "24 Horas"): ("ES1", "Canal.24.horas.es"),
    ("es", "Teledeporte"): ("ES1", "Teledeporte.es"),
    ("es", "Clan"): ("ES1", "Clan.TVE.es"),
    ("es", "DMAX"): ("ES1", "DMAX.es"),
    ("es", "Trece"): ("ES1", "TRECE.es"),
    ("es", "Telemadrid"): ("ES1", "Telemadrid.es"),
    ("uk", "BBC One"): ("UK1", "BBC.One.Lon.HD.uk"),
    ("uk", "BBC Two"): ("UK1", "BBC.Two.HD.uk"),
    ("uk", "Channel 4"): ("UK1", "Channel.4.HD.uk"),
    ("uk", "Sky News"): ("UK1", "Sky.News.HD.uk"),
    ("uk", "BBC News"): ("UK1", "BBC.NEWS.HD.uk"),
    ("uk", "GB News"): ("UK1", "GB.News.HD.uk"),
}


def guide_id(country, name):
    hit = GUIDE.get((country, name))
    return hit[1] if hit else ""


def main():
    wanted = {}
    for (_, _), (src, gid) in GUIDE.items():
        wanted.setdefault(src, set()).add(gid)
    out = ET.Element("tv", {"generator-info-name": "stremio-live-tv"})
    channels, programmes = [], []
    for src, ids in wanted.items():
        data = urllib.request.urlopen(urllib.request.Request(SOURCE.format(src), headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
        for _, el in ET.iterparse(io.BytesIO(gzip.decompress(data))):
            if el.tag == "channel" and el.get("id") in ids:
                channels.append(el)
            elif el.tag == "programme":
                if el.get("channel") in ids:
                    programmes.append(el)
                else:
                    el.clear()
    out.extend(channels)
    out.extend(programmes)
    raw = ET.tostring(out, encoding="utf-8", xml_declaration=True)
    (ROOT / "epg.xml.gz").write_bytes(gzip.compress(raw, mtime=0))
    (ROOT / "epg.xml").write_bytes(raw)   # plain copy for players that cannot unpack .gz (e.g. the M3U/EPG addon)
    print(f"epg.xml(.gz): {len(channels)} channels, {len(programmes)} programmes")
    if len(channels) < len({g for _, g in GUIDE.values()}) * 0.7:
        raise SystemExit("Guide source lost too many channels")


if __name__ == "__main__":
    main()
