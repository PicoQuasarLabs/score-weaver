"""Build a portable offline multi-part score viewer."""
import argparse,json,shutil
from pathlib import Path
from verify import verify,read

def build(a):
    root=a.bundle.resolve()
    if not verify(root)["has_events"]:raise ValueError("No scored tracks to preview")
    z=read(root,"ensemble.json")
    data=dict(title=a.title or Path(z["source"]).stem,duration=z["duration"],offset=a.offset,tracks=[])
    for p in z["parts"]:
        if not p.get("events"):continue
        s=read(root,p["score"])
        events=[]
        for e in s["events"]:
            if "n" in e:
                for n in e["n"]:
                    events.append([e["t"],e["d"],int(n[0]),str(n[1]) if n[1]>=0 else "×",bool(e.get("q"))])
            else:
                pos=e.get("suggestedPosition")
                extra=(str(pos['string'])+"/"+str(pos['fret'])) if pos else ""
                events.append([e["t"],e["d"],e.get("midi",e.get("midiHint")),extra,bool(e.get("review"))])
        kind="tab" if "n" in s["events"][0] else p["kind"]
        data["tracks"].append(dict(id=p["id"],instrument=p["instrument"],kind=kind,status=p["status"],events=events))
    dest=root/"index.html"
    if dest.exists():raise FileExistsError(dest)
    if a.media:
        ext=a.media.suffix.lower()
        if ext not in {".mp4",".webm",".mp3",".m4a",".wav",".ogg",".flac",".mov"}:raise ValueError("Use browser-compatible media")
        out=root/("reference"+ext)
        if out.resolve()!=a.media.resolve():
            with a.media.open("rb") as src,out.open("xb") as dst:shutil.copyfileobj(src,dst)
        data["source"]=out.name
    template=(Path(__file__).resolve().parents[1]/"assets"/"viewer.html").read_text("utf8")
    raw=json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False).replace("<",r"\u003c")
    dest.write_text(template.replace("__SCORE_DATA__",raw),encoding="utf8")
    print(dest)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle",type=Path)
    p.add_argument("--media",type=Path)
    p.add_argument("--title")
    p.add_argument("--offset",type=float,default=0)
    build(p.parse_args())
