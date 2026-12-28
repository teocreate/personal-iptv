import concurrent.futures as cf
import json, re, os, time, urllib.request, urllib.parse
from collections import defaultdict, Counter
from pathlib import Path
from label_regions import region_label

BASE = "https://iptv-org.github.io/api/"
OUT = Path(__file__).resolve().parent
LANG = {"eng":"English","rus":"Русский","spa":"Español (España)"}
CATS = {"animation":"Animation","kids":"Kids & Cartoons","classic":"Classic TV","series":"Series & Sitcoms","comedy":"Comedy","movies":"Movies","culture":"Art & Culture","documentary":"Documentary","music":"Music","family":"Family","xxx":"Adult"}
PRIORITY = list(CATS)
def data(name):
    with urllib.request.urlopen(BASE + name + ".json", timeout=60) as r:
        return json.load(r)
def get(url, headers, n=65536):
    if urllib.parse.urlsplit(url).scheme not in ("http","https"):
        raise ValueError("unsupported URL")
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=7) as r:
        return r.read(n), r.geturl(), r.headers.get("Content-Type","")
def media(url, headers, depth=0):
    if depth > 3: return False
    b, actual, typ = get(url,headers)
    if b.lstrip().startswith(b"#EXTM3U"):
        lines=b.decode("utf-8-sig",errors="replace").splitlines()
        if any(x.startswith("#EXT-X-STREAM-INF") for x in lines):
            for i,x in enumerate(lines):
                if x.startswith("#EXT-X-STREAM-INF") and i+1<len(lines):
                    if media(urllib.parse.urljoin(actual,lines[i+1].strip()),headers,depth+1): return True
            return False
        segments=[x.strip() for x in lines if x.strip() and not x.startswith("#")]
        if not segments: return False
        b,_,typ=get(urllib.parse.urljoin(actual,segments[-1]),{**headers,"Range":"bytes=0-4095"},4096)
    return len(b)>=188 and ("video/" in typ.lower() or "audio/" in typ.lower() or b[:1]==b"\x47" or b[4:8] in (b"ftyp",b"styp",b"moof") or b[:3] in (b"FLV",b"ID3"))
def probe(s):
    h={"User-Agent":s.get("user_agent") or "Mozilla/5.0","Accept":"*/*"}
    if s.get("referrer"): h["Referer"]=s["referrer"]
    try: return media(s["url"],h)
    except Exception: return False
def rank(s):
    q=int(re.search(r"\d+",s.get("quality") or "0").group())
    return (any("geo" in x.lower() for x in s.get("labels",[])), q>1080, -min(q,1080), not s["url"].startswith("https://"))
def clean(x): return str(x or "").replace('"',"'").replace("\n"," ").replace("\r"," ")
def main():
    with cf.ThreadPoolExecutor(max_workers=5) as pool:
        channels,feeds,streams,logos=list(pool.map(data,["channels","feeds","streams","logos"]))
    channels={c["id"]:c for c in channels if not c.get("closed")}
    fidx={(f["channel"],f["id"]):f for f in feeds}
    mainfeeds={f["channel"]:f for f in feeds if f.get("is_main")}
    logo={}
    for l in logos:
        if l.get("in_use"): logo[(l["channel"],l.get("feed"))]=l["url"]
    groups=defaultdict(list)
    for s in streams:
        c=channels.get(s.get("channel"))
        if not c: continue
        f=fidx.get((c["id"],s.get("feed"))) or (mainfeeds.get(c["id"]) if not s.get("feed") else None)
        if not f: continue
        cats=set(c.get("categories") or [])
        cat="xxx" if c.get("is_nsfw") or "xxx" in cats else next((x for x in PRIORITY if x in cats),None)
        if not cat: continue
        for lang in f.get("languages") or []:
            if lang not in LANG: continue
            if lang=="spa" and c.get("country")!="ES": continue
            groups[(lang,cat,c["id"])].append((s,f,c))
    print("Candidate channels:",len(groups),flush=True)
    def choose(item):
        key, rows=item
        seen=set()
        for s,f,c in sorted(rows,key=lambda x:rank(x[0])):
            if s["url"] in seen: continue
            seen.add(s["url"])
            if probe(s): return key,s,f,c
            if len(seen)>=3: break
        return None
    with cf.ThreadPoolExecutor(max_workers=36) as pool:
        results=[]
        jobs=[pool.submit(choose,x) for x in groups.items()]
        for i,j in enumerate(cf.as_completed(jobs),1):
            row=j.result()
            if row: results.append(row)
            if i%100==0: print(f"Checked {i}/{len(jobs)}; working {len(results)}",flush=True)
    if not results: raise SystemExit("No working streams; previous playlist retained")
    lines=["#EXTM3U"]; counts=Counter()
    for (lang,cat,cid),s,f,c in sorted(results,key=lambda x:(list(LANG).index(x[0][0]),PRIORITY.index(x[0][1]),x[3]["name"].casefold())):
        group=LANG[lang]+" | "+CATS[cat]; counts[group]+=1
        icon=logo.get((cid,f.get("id"))) or logo.get((cid,None),"")
        lines.append(f'#EXTINF:-1 tvg-id="{clean(cid)}" tvg-name="{clean(c["name"])}" tvg-logo="{clean(icon)}" group-title="{clean(group)}",{region_label(s,f,c)} {clean(c["name"])}')
        if s.get("referrer"): lines.append("#EXTVLCOPT:http-referrer="+clean(s["referrer"]))
        if s.get("user_agent"): lines.append("#EXTVLCOPT:http-user-agent="+clean(s["user_agent"]))
        lines.append(s["url"])
    tmp=OUT/"playlist.tmp"
    tmp.write_text("\n".join(lines)+"\n",encoding="utf-8")
    tmp.replace(OUT/"playlist.m3u")
    (OUT/"status.json").write_text(json.dumps({"checked":len(groups),"working":len(results),"groups":dict(counts),"updated_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Working:",len(results),flush=True)
if __name__=="__main__": main()
