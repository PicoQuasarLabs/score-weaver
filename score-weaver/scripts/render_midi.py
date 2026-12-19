"""Render one part or a synchronized MIDI type 1 file without editing the source bundle."""
import argparse
import bisect
import io
import json
import math
import re
from pathlib import Path

import mido
from verify import check,read,verify

PPQ=9600
PROGRAMS={"guitar":24,"acousticguitar":25,"electricguitar":29,"bass":33,"doublebass":43,
          "violin":40,"viola":41,"cello":42,"voice":53,"vocals":53,"flute":73,"trumpet":56}

def open_pitch(value):
    if type(value) is int:
        pitch=value
    else:
        m=re.fullmatch(r"([A-Ga-g])([b#♭♯]?)(-?\d+)",str(value))
        check(m is not None,"Need scientific pitch with octave or MIDI integer for every open string")
        note,acc,octave=m.groups()
        pitch=12*(int(octave)+1)+[0,2,4,5,7,9,11]["CDEFGAB".index(note.upper())]
        pitch+=int(acc in ("#","♯"))-int(acc in ("b","♭"))
    check(0<=pitch<=127,"Open string outside MIDI range")
    return pitch

def timeline(grid,duration):
    """Use a complete measured grid when available. No guessing missing beats."""
    spans=grid.get("measures",[])
    full=bool(spans) and all(isinstance(m,dict) and isinstance(m.get("t"),list) and
                            len(m["t"])>=2 and "a" in m and "b" in m for m in spans)
    controls=[]
    ticks=[]
    if full:
        previous=0
        meter=None
        for m in spans:
            beats=m["t"]
            if abs(previous-m["a"])>.0001 or abs(beats[0]-m["a"])>.0001 or abs(beats[-1]-m["b"])>.0001:
                full=False
                break
            previous=m["b"]
            n=len(beats)-1
            if n>255 or m.get("n",n)!=n:full=False;break
            if meter!=n:
                controls.append((len(ticks)*PPQ,1,mido.MetaMessage("time_signature",numerator=n,denominator=4)))
                meter=n
            if m.get("kind") in ("free","pickup","out"):
                controls.append((len(ticks)*PPQ,2,mido.MetaMessage("text",text="Guide divisions: "+m["kind"])))
            ticks.extend(beats[:-1])
        full=full and abs(previous-duration)<=.0001
    ticks.append(duration)
    if full:
        full=all(1<=round(b*1e6)-round(a*1e6)<=0xffffff for a,b in zip(ticks,ticks[1:]))
    if full:
        def at(t):
            i=max(0,min(len(ticks)-2,bisect.bisect_right(ticks,t)-1))
            return max(0,round((i+(t-ticks[i])/(ticks[i+1]-ticks[i]))*PPQ))
        # Round cumulative times, so thousands of fractional beats do not accumulate drift.
        for i,(a,b) in enumerate(zip(ticks,ticks[1:])):
            controls.append((i*PPQ,0,mido.MetaMessage("set_tempo",tempo=round(b*1e6)-round(a*1e6))))
        mode="measured_anchors"
    else:
        controls=[(0,0,mido.MetaMessage("set_tempo",tempo=500000))]
        def at(t):return round(t*2*PPQ)
        mode="seconds_only"
    for i,s in enumerate(grid.get("sections",[]),1):
        if isinstance(s,dict) and "t" in s:
            t=s["t"];label=s.get("name") or s.get("short") or str(i)
        elif isinstance(s,list) and len(s)>1:t,label=s[:2]
        else:continue
        if 0<=t<=duration:
            controls.append((at(t),3,mido.MetaMessage("marker",text=str(label))))
    return at,controls,mode

def write_track(mf,name,messages,end):
    tr=mido.MidiTrack()
    mf.tracks.append(tr)
    tr.name=name
    pos=0
    for tick,_,msg in sorted(messages,key=lambda item:item[:2]):
        check(0<=tick<=end,"Event outside MIDI clock")
        tr.append(msg.copy(time=tick-pos))
        pos=tick
    tr.append(mido.MetaMessage("end_of_track",time=end-pos))

def render(bundle,part_id=None,mute_cues=False,seconds=False):
    root=Path(bundle).resolve()
    verify(root)
    z=read(root,"ensemble.json")
    duration=z["duration"]
    grid=read(root,z["timeline"]) if z.get("timeline") else {}
    parts=[p for p in z["parts"] if p.get("events") and (part_id is None or p["id"]==part_id)]
    check(parts,"No playable events for the requested parts")
    if not grid and len(parts)==1:grid=read(root,parts[0]["score"])
    if seconds:grid={k:v for k,v in grid.items() if k!="measures"}
    at,controls,mode=timeline(grid,duration)
    end=at(duration)
    mf=mido.MidiFile(type=1,ticks_per_beat=PPQ,charset="utf8")
    write_track(mf,mode,controls,end)
    pool=iter(i for i in range(16) if i!=9)
    def channel():
        ch=next(pool,None)
        check(ch is not None,"MIDI channel limit. Export individual parts with --part.")
        return ch
    stats={}
    for part in parts:
        name=part["id"]
        score=read(root,part["score"])
        events=score["events"]
        kit=part["kind"]=="percussion"
        tab="n" in events[0]
        check(all(("n" in e)==tab for e in events),"Mixed event formats in "+name)
        program=PROGRAMS.get(part["instrument"],0)
        lines=[]
        count=cues=omitted=0
        def program_change(ch,patch):
            lines.append((0,-1,mido.Message("program_change",channel=ch,program=patch)))
        def emit(e,ch,pitch,vel,curve=(),length=None):
            check(0<=pitch<=127,"Pitch outside MIDI range in "+name)
            start=at(e["t"])
            d=length if length is not None else e["d"]
            stop=min(end,max(start+1,at(e["t"]+d)))
            check(start<stop,"Unrepresentable event in "+name)
            lines.append((start,4,mido.Message("note_on",channel=ch,note=pitch,velocity=min(127,max(1,vel)))))
            lines.append((stop,0,mido.Message("note_off",channel=ch,note=pitch,velocity=0)))
            if curve:
                for j,v in enumerate(curve):
                    check(math.isfinite(v) and abs(v)<=12,"Pitch curve exceeds the 12-semitone range")
                    tick=min(stop-1,at(e["t"]+d*j/max(1,len(curve)-1)))
                    lines.append((tick,3,mido.Message("pitchwheel",channel=ch,pitch=min(8191,round(v*8192/12)))))
                lines.append((stop,1,mido.Message("pitchwheel",channel=ch,pitch=0)))
        if tab:
            opens=list(map(open_pitch,score["tuningHighToLow"]))
            other=part.get("openMidiFromString1",score.get("metadata",{}).get("tuningMidiHighToLow"))
            if other is not None:check(list(other)==opens,"Conflicting TAB tuning in "+name)
            channels={}
            last_end={}
            muted=None
            for e in events:
                if not e["n"]:
                    omitted+=1
                    continue
                sounded=False
                for string,fret,*_ in e["n"]:
                    if fret<0:continue
                    if string not in channels:
                        ch=channels[string]=channel()
                        program_change(ch,program)
                        for ctrl,v in [(101,0),(100,0),(6,12),(38,0),(101,127),(100,127)]:
                            lines.append((0,0,mido.Message("control_change",channel=ch,control=ctrl,value=v)))
                    ch=channels[string]
                    check(last_end.get(string,0)<=at(e["t"]),"Overlapping notes on one TAB string in "+name)
                    last_end[string]=at(e["t"]+e["d"])
                    vel={"a":111,"s":53}.get(e.get("v"),89)
                    if e.get("k") in ("h","p"):vel=72
                    emit(e,ch,opens[string-1]+fret,vel,e.get("z",()))
                    count+=1;sounded=True
                if not sounded and e["n"] and mute_cues:
                    if muted is None:muted=channel();program_change(muted,28)
                    emit(e,muted,45,39,length=min(.036,e["d"]))
                    cues+=1
        else:
            ch=9 if kit else channel()
            if not kit:program_change(ch,program)
            for e in events:
                emit(e,ch,e.get("midi",e.get("midiHint")),round(e.get("strength",.72)*75)+16)
                count+=1
        stats[name]=dict(notes=count,muteCues=cues,unpitchedGestures=omitted)
        write_track(mf,name,lines,end)
    data=io.BytesIO()
    mf.save(file=data)
    data.seek(0)
    actual=mido.MidiFile(file=data,charset="utf8")
    check(abs(actual.length-duration)<.001,"MIDI duration error")
    return data.getvalue(),dict(clock=mode,seconds=duration,parts=stats)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle",type=Path)
    p.add_argument("midi",type=Path)
    p.add_argument("--part",help="Export a single part by ID")
    p.add_argument("--mute-cues",action="store_true",help="Add a short muted-guitar cue for each unpitched TAB attack")
    p.add_argument("--seconds",action="store_true",help="Use a fixed transport tempo and preserve event seconds")
    a=p.parse_args()
    if a.midi.suffix.lower() not in (".mid",".midi") or a.midi.exists():p.error("Choose a new MIDI destination")
    blob,report=render(a.bundle,a.part,a.mute_cues,a.seconds)
    with a.midi.open("xb") as f:f.write(blob)
    print(json.dumps(report,ensure_ascii=False))

if __name__=="__main__":main()
