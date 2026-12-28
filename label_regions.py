"""Regional metadata labels. A broadcast area is not proof of geofencing."""
import re
from collections import Counter
from pathlib import Path

def region_label(stream, feed, channel):
    areas = (feed or {}).get("broadcast_area") or []
    countries = sorted({m.group(1).upper() for a in areas
                        if (m := re.match(r"^(?:c|s|ct)/([A-Z]{2})", a, re.I))})
    global_area = any(a.lower() == "r/int" for a in areas)
    country = (channel or {}).get("country") or "?"
    target = "/".join(countries[:3]) + ("+" if len(countries)>3 else "")
    if global_area: target = "INT"
    geo = any("geo-block" in x.lower() for x in (stream or {}).get("labels", []))
    if geo:
        return "[GEO " + (target if target and target!="INT" else country+"?") + "]"
    if target: return "[" + target + "]"
    return "[" + country + "?]"

def main():
    from generate import data
    channels = {c["id"]:c for c in data("channels")}
    feeds = {(f["channel"],f["id"]):f for f in data("feeds")}
    mains = {f["channel"]:f for f in feeds.values() if f.get("is_main")}
    streams = {(s.get("channel"),s["url"]):s for s in data("streams")}
    p = Path(__file__).with_name("playlist.m3u")
    lines = p.read_text(encoding="utf-8-sig").splitlines()
    counts = Counter()
    for i,line in enumerate(lines):
        if not line.startswith("#EXTINF:"): continue
        m=re.search(r'tvg-id="([^"]+)"',line)
        if not m: continue
        cid=m.group(1)
        url=next((x for x in lines[i+1:] if x and not x.startswith("#")), "")
        stream=streams.get((cid,url),{})
        feed=feeds.get((cid,stream.get("feed"))) or mains.get(cid)
        label=region_label(stream,feed,channels.get(cid))
        # Split after the metadata, not on commas inside quoted attributes.
        match=re.match(r'^(#EXTINF:[^"]*(?:"[^"]*"[^"]*)*?),([^,].*)$',line)
        # Existing generator always places the title after the group-title attribute.
        sep=re.search(r'group-title="[^"]*",',line)
        if not sep: continue
        pos=sep.end()
        name=re.sub(r'^\[(?:GEO )?[A-Z?+/]+\] ', "", line[pos:])
        lines[i]=line[:pos]+label+" "+name
        counts[label]+=1
    if not counts: raise SystemExit("No entries labelled")
    p.write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Labelled:",sum(counts.values()),"Geo-marked:",sum(n for l,n in counts.items() if l.startswith("[GEO ")))
    print("Top labels:",counts.most_common(15))
if __name__=="__main__": main()
