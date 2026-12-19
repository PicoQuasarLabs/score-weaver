"""Validate an ensemble bundle without modifying it. Python 3.10+."""
import argparse, json, math
from pathlib import Path

def check(ok,msg):
    if not ok:raise ValueError(msg)

def load(root,key):
    path=(root/key).resolve()
    check(path.is_relative_to(root) and path.is_file(),f"Missing or external file: {key}")
    return path

def read(root,key):
    return json.loads(load(root,key).read_text("utf-8-sig"))

def verify(folder):
    root=Path(folder).resolve()
    z=read(root,"ensemble.json")
    end=z["duration"]
    check(math.isfinite(end) and end>0 and z["timeUnit"]=="seconds","Invalid timeline")
    if z.get("timeline"):
        grid=read(root,z["timeline"])
        check(abs(grid["duration"]-end)<.081,"Incompatible timeline")
    seen=set()
    result=[]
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
        events=score["events"]
        check(len(events)==part["events"],"Count mismatch "+k)
        last=-1
        ids=set()
        for i,e in enumerate(events):
            msg=f"{k} event {i}"
            t=e["t"]
            check(0<=t<=end and t>=last and e["d"]>0 and t+e["d"]<=end+.081,msg+" invalid times")
            last=t
            if "id" in e:
                check(e["id"] not in ids,msg+" duplicate ID")
                ids.add(e["id"])
            if "n" in e:
                for n in e["n"]:check(1<=n[0]<=len(score["tuningHighToLow"]) and n[1]>=-1,msg+" invalid TAB")
            else:
                pitch=e.get("midi",e.get("midiHint"))
                check(isinstance(pitch,int) and 0<=pitch<=127,msg+" invalid pitch")
            if "suggestedPosition" in e:
                pos=e["suggestedPosition"]
                opens=part["openMidiFromString1"]
                check(1<=pos["string"]<=len(opens) and 0<=pos["fret"]<=part['maxFret'] and opens[pos["string"]-1]+pos["fret"]==e["midi"],msg+" invalid suggested position")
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
    return {"seconds":end,"parts":result,"has_events":any(row[2]>0 for row in result)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle")
    a=p.parse_args()
    print(json.dumps(verify(a.bundle),ensure_ascii=False))
