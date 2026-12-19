"""Validate an ensemble bundle without modifying it. Python 3.10+."""
import argparse, json, math
from pathlib import Path
from collections import Counter

def check(ok,msg):
    if not ok:raise ValueError(msg)

def load(root,key):
    path=(root/key).resolve()
    check(path.is_relative_to(root) and path.is_file(),f"Missing or external file: {key}")
    return path

def read(root,key):
    return json.loads(load(root,key).read_text("utf-8-sig"))

def check_grid(grid,end):
    last=-1.
    for m in grid.get("measures",[]):
        if not isinstance(m,dict) or "a" not in m or "b" not in m:continue
        a,b=m["a"],m["b"]
        check(0<=a<b<=end+.081 and a>=last-.001,"Unordered or overlapping measures")
        last=b
        beats=m.get("t")
        if isinstance(beats,list):
            check(all(a-.001<=t<=b+.001 for t in beats) and
                  all(l<r for l,r in zip(beats,beats[1:])),"Invalid beat times")
    last=-1.
    for section in grid.get("sections",[]):
        if isinstance(section,dict) and "t" in section:t=section["t"]
        elif isinstance(section,list) and section:t=section[0]
        else:continue
        check(0<=t<=end+.081 and t>=last,"Invalid section times")
        last=t

def review_notes(events):
    """Flag suspicious TAB transitions for listening, without rejecting alternate techniques."""
    previous={}
    issues=[]
    for i,e in enumerate(events):
        if "n" not in e:continue
        for string,fret,*_ in e["n"]:
            if e.get("k") in ("h","p") and fret>=0:
                old=previous.get(string)
                if not old or e["t"]-old[0]>.5 or old[1]<0 or (
                    (fret-old[1])*(1 if e["k"]=="h" else -1)<=0):
                    issues.append([e.get("id",i),e["t"],"check_legato",string])
            previous[string]=(e["t"]+e["d"],fret)
    return issues

def review_summary(events,part,end):
    """Bound the console output even for long performances and dense percussion."""
    issues=review_notes(events)
    flags=[e for e in events if e.get("q") or e.get("review")]
    report=dict(marked=len(flags),warnings=len(issues),examples=issues[:8])
    if events:
        report.update(first=events[0]["t"],lastEnd=round(max(e["t"]+e["d"] for e in events),5))
    reasons=Counter(str(e["reviewReason"])[:64] for e in flags if e.get("reviewReason"))
    if reasons:report["reasons"]=dict(reasons.most_common(8))
    if flags and (len(flags)<len(events) or reasons):
        windows=Counter(int(e["t"]//8)*8 for e in flags)
        report["flaggedWindows"]=[[s,min(end,s+8),c] for s,c in windows.most_common(3)]
    if "quietFilter" in part:report["quietRemoved"]=part["quietFilter"].get("removed",0)
    if "outsideRemoved" in part:report["outsideRemoved"]=part["outsideRemoved"]
    return report

def verify(folder,review=False):
    root=Path(folder).resolve()
    z=read(root,"ensemble.json")
    end=z["duration"]
    check(math.isfinite(end) and end>0 and z["timeUnit"]=="seconds","Invalid timeline")
    if z.get("timeline"):
        grid=read(root,z["timeline"])
        check(abs(grid["duration"]-end)<.081,"Incompatible timeline")
        check_grid(grid,end)
    seen=set()
    result=[]
    findings={}
    for part in z["parts"]:
        k=part["id"]
        check(k and k not in seen and Path(k).name==k and k not in (".",".."),"Invalid or repeated part ID")
        seen.add(k)
        ref=read(root,k+"/part.json")
        check(all(ref.get(key)==part.get(key) for key in ("id","instrument","status","score","events","midi")),"Inconsistent part manifest "+k)
        check(abs(part['duration']-end)<.081,"Duration mismatch "+k)
        if part.get("audio"):load(root,part["audio"])
        if not part.get("score"):
            check(part["status"] in ("needs_isolation","unresolved"),"Missing score "+k)
            result.append([k,part["status"],0])
            continue
        score=read(root,part["score"])
        if "duration" in score:check(abs(score["duration"]-end)<.081,"Score duration mismatch "+k)
        check_grid(score,end)
        events=score["events"]
        check(len(events)==part["events"],"Count mismatch "+k)
        last=-1
        ids=set()
        for i,e in enumerate(events):
            msg=f"{k} event {i}"
            t=e["t"]
            check(0<=t<end and t>=last and e["d"]>0 and t+e["d"]<=end+.081,msg+" invalid times")
            last=t
            if "id" in e:
                check(e["id"] not in ids,msg+" duplicate ID")
                ids.add(e["id"])
            if "z" in e:
                check(isinstance(e["z"],list) and all(type(v) in (float,int) and math.isfinite(v)
                      for v in e["z"]),msg+" invalid pitch curve")
            if "n" in e:
                used=set()
                check(bool(e["n"]) or e.get("k") in ("fx","dip"),msg+" empty TAB without a gesture")
                for n in e["n"]:
                    check(len(n)>=2 and type(n[0]) is int and type(n[1]) is int and
                          1<=n[0]<=len(score["tuningHighToLow"]) and n[1]>=-1,msg+" invalid TAB")
                    check(n[0] not in used,msg+" duplicate string")
                    used.add(n[0])
            else:
                pitch=e.get("midi",e.get("midiHint"))
                check(type(pitch) is int and 0<=pitch<=127,msg+" invalid pitch")
            if "suggestedPosition" in e:
                pos=e["suggestedPosition"]
                opens=part["openMidiFromString1"]
                check(type(pos["string"]) is int and type(pos["fret"]) is int and 1<=pos["string"]<=len(opens) and 0<=pos["fret"]<=part['maxFret'] and opens[pos["string"]-1]+pos["fret"]==e["midi"],msg+" invalid suggested position")
        if review:
            findings[k]=review_summary(events,part,end)
        if part.get("midi"):
            import mido
            m=mido.MidiFile(load(root,part["midi"]))
            check(abs(m.length-end)<.081,"MIDI duration mismatch "+k)
            if part["status"]=="draft":
                now=0
                actual=[]
                for msg in m:
                    now+=msg.time
                    if msg.type=="note_on" and msg.velocity:actual.append((round(now*1000),msg.note))
                expected=[(round(e["t"]*1000),e.get("midi",e.get("midiHint"))) for e in events]
                check(sorted(actual)==sorted(expected),"MIDI event mismatch "+k)
        result.append([k,part["status"],len(events)])
    summary={"seconds":end,"parts":result,"has_events":any(row[2]>0 for row in result)}
    if review:summary["review"]=findings
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle")
    p.add_argument("--review",action="store_true",help="Summarize review flags and possible TAB legato issues")
    a=p.parse_args()
    print(json.dumps(verify(a.bundle,a.review),ensure_ascii=False))
