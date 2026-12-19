"""Validate an ensemble bundle without modifying it. Python 3.10+."""
import argparse, json, math
from pathlib import Path
from collections import Counter
from fretted import TIME_EPS, positions, profile, scan
from revisions import compare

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

def review_summary(events,part,end,opens=(),limit=None,windows=()):
    """Bound the console output even for long performances and dense percussion."""
    cues=scan(events,opens,limit,windows)
    issues=[[events[i].get("id",i),events[i]["t"],code] for i,codes in cues.items() for code in codes]
    flags=[e for e in events if e.get("q") or e.get("review")]
    report=dict(marked=len(flags),warnings=len(issues),examples=issues[:8])
    if issues:report["checks"]=dict(Counter(i[2] for i in issues))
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

def verify(folder,review=False,against=None,part_id=None,positions_only=False):
    root=Path(folder).resolve()
    z=read(root,"ensemble.json")
    if part_id is not None or positions_only:check(against is not None,"Choose --against BASE for a revision audit")
    edits={}
    if against is not None:
        base=Path(against).resolve()
        verify(base)
        prev=read(base,"ensemble.json")
        old_parts={p["id"]:p for p in prev["parts"] if p.get("score")}
        current={p["id"] for p in z["parts"] if p.get("score")}
        if part_id is not None:
            check(part_id in current and part_id in old_parts,"Choose a scored part in both revisions")
        else:check(current and current==set(old_parts),"Scored parts differ. Compare a shared --part")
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
        check(all(ref.get(key)==part.get(key) for key in ("id","instrument","status","score","events","midi","openMidiFromString1","maxFret","positionWindows")),"Inconsistent part manifest "+k)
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
        opens,limit=profile(part,score)
        windows=positions({"windows":part["positionWindows"]},opens,limit,end) if "positionWindows" in part else ()
        last=-1
        ids=set()
        held={}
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
                check(bool(score.get("tuningHighToLow")),msg+" missing TAB tuning")
                used=set()
                check(bool(e["n"]) or e.get("k") in ("fx","dip"),msg+" empty TAB without a gesture")
                for n in e["n"]:
                    check(len(n)>=2 and type(n[0]) is int and type(n[1]) is int and
                          1<=n[0]<=len(score["tuningHighToLow"]) and n[1]>=-1,msg+" invalid TAB")
                    check(n[0] not in used,msg+" duplicate string")
                    check((limit is None or n[1]<=limit) and opens[n[0]-1]+n[1]<=127,msg+" fret outside range")
                    used.add(n[0])
            else:
                pitch=e.get("midi",e.get("midiHint"))
                check(type(pitch) is int and 0<=pitch<=127,msg+" invalid pitch")
            if "suggestedPosition" in e:
                pos=e["suggestedPosition"]
                check("n" not in e and opens and limit is not None and "midi" in e and isinstance(pos,dict)
                      and "string" in pos and "fret" in pos,msg+" incomplete suggested position")
                check(type(pos["string"]) is int and type(pos["fret"]) is int and 1<=pos["string"]<=len(opens) and 0<=pos["fret"]<=limit and opens[pos["string"]-1]+pos["fret"]==e["midi"],msg+" invalid suggested position")
                check(held.get(pos["string"],0)<=t+TIME_EPS,msg+" overlapping suggested string")
                held[pos["string"]]=t+max(e["d"],2*TIME_EPS)
        if against is not None and part_id in (None,k):
            prev_part=old_parts[k]
            edits[k]=compare(prev_part,read(base,prev_part["score"]),part,score)
            if positions_only and not edits[k]["positionsOnly"]:
                raise ValueError("Revision exceeds position changes: "+k+" "+str(edits[k]["counts"]))
        if review:
            findings[k]=review_summary(events,part,end,opens,limit,windows)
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
    if edits:summary["revisions"]=edits
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle")
    p.add_argument("--review",action="store_true",help="Summarize review flags, hand motion, repeated attacks and TAB issues")
    p.add_argument("--against",type=Path,help="Previous bundle with stable IDs to compare")
    p.add_argument("--part",help="Restrict revision comparison to this part")
    p.add_argument("--positions-only",action="store_true",help="Fail on pitch, time, gesture, tuning or event membership changes")
    a=p.parse_args()
    print(json.dumps(verify(a.bundle,a.review,a.against,a.part,a.positions_only),ensure_ascii=False))
