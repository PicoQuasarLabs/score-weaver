"""Create independent, time-aligned instrument resources from chosen and/or detected parts."""
import argparse, json, re, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
from detect_parts import tags, session, audio, cached, DEFAULT_MODELS

from fretted import positions, profile, tab_positions

def read(p):return json.loads(Path(p).read_text("utf-8-sig"))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")

def filter_quiet(events,x,db):
    """Reject very quiet pitched onsets relative to this stem, at 22050 Hz."""
    if db==0 or not events:return events
    if not len(x):return []
    # A 20 ms envelope. Keep brief solo passages even when p99 is near silence.
    blocks=np.pad(x,(0,(-len(x))%441)).reshape(-1,441)
    env=np.sqrt(np.mean(np.square(blocks),axis=1,dtype=np.float64))
    ref=max(np.percentile(env,99),env.max()*.05)
    if not np.isfinite(ref):raise ValueError("Non-finite audio")
    if ref==0:return []
    floor=ref*10**(-db/20)
    keep=[]
    for e in events:
        start=int(e["t"]*50)
        stop=int(np.ceil((e["t"]+min(.16,e["d"]))*50))
        if np.max(env[start:stop],initial=0)>=floor:keep.append(e)
    return keep

def pitched(sound,model,label,quiet_db=45,report=None,polyphonic=False):
    x=audio(sound,22050)
    net=session(model)
    sig=np.pad(x,(22*256,43844))
    windows=np.lib.stride_tricks.sliding_window_view(sig,43844)[::128*256,:,None]
    result=[]
    for i in range(0,len(windows),8):
        b=net.run(None,{net.get_inputs()[0].name:np.ascontiguousarray(windows[i:i+8])})
        result.append([z[:,22:150,:].reshape(-1,88) for z in b[:2]])
    step=256/22050
    attacks,notes=[np.concatenate(items)[:int(len(x)/256)] for items in zip(*result)]
    notes=np.nan_to_num(notes)
    if label in ("bass","voice","vocals","doublebass"):
        lo,hi=(27,68) if label in ("bass","doublebass") else (36,92)
        notes[:,:lo-21]=0
        notes[:,hi-20:]=0
        if not polyphonic:notes[notes<notes.max(axis=1,keepdims=True)]=0
    out=[]
    for k,row in enumerate(notes.T):
        mask=row>.32
        edges=np.diff(np.r_[0,mask,0])
        for start,end in zip(np.where(edges==1)[0],np.where(edges==-1)[0]):
            if end-start<5:continue
            peaks=find_peaks(attacks[start:end,k],height=.44,prominence=.18,distance=6)[0]+start
            cut=[start]+[int(j) for j in peaks if j>=start+5 and j<=end-5]+[end]
            for a,b in zip(cut,cut[1:]):
                val=float(row[a:b].max())
                if val>=.46:
                    out.append(dict(t=round(a*step,4),d=round((b-a)*step,4),midi=k+21,
                                    strength=round(val,3),review=True))
    kept=filter_quiet(out,x,quiet_db)
    if report is not None:
        report["quietFilter"]=dict(dbBelowReference=quiet_db,before=len(out),removed=len(out)-len(kept))
    return sorted(kept,key=lambda e:e["t"])

def percussion(sound):
    x=audio(sound,16000)
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,256),512)[::160]
    bands=[(1,5,"low",36),(5,66,"mid",38),(150,254,"high",42)]
    levels=[]
    for i in range(0,len(frames),1500):
        amp=abs(np.fft.rfft(frames[i:i+1500]*np.hanning(512)))
        levels.append(np.stack([np.sqrt((amp[:,a:b]**2).sum(axis=1)) for a,b,_,_ in bands],axis=1))
    out=[]
    for env,(_,_,band,key) in zip(np.concatenate(levels).T,bands):
        flux=np.maximum(0,env-np.roll(env,2))
        scale=max(np.percentile(flux,99.8),.05)
        for j in find_peaks(flux/scale,height=.19,distance=7,prominence=.12)[0]:
            out.append(dict(t=round(float(j)*.01,3),d=.045,band=band,midiHint=key,
                            strength=round(min(1.,float(flux[j]/scale)),3),review=True))
    return sorted(out,key=lambda e:e["t"])

def midi(path,events,kind,label,duration):
    import mido
    mf=mido.MidiFile(ticks_per_beat=500)
    tr=mido.MidiTrack()
    mf.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo",tempo=500000))
    if kind!="percussion":
        tr.append(mido.Message("program_change",program={"bass":33,"voice":53,"violin":40,"flute":73,"trumpet":56}.get(label,0)))
    msgs=[]
    for e in events:
        key=e.get("midi",e.get("midiHint"))
        start=round(e["t"]*1000)
        end=max(start+1,round((e["t"]+e["d"])*1000))
        msgs.extend([(start,1,key,round(e["strength"]*95)+25),(end,0,key,0)])
    now=0
    for t,on,k,v in sorted(msgs):
        tr.append(mido.Message("note_on" if on else "note_off",channel=9 if kind=="percussion" else 0,
                               note=k,velocity=min(v,127),time=t-now))
        now=t
    tr.append(mido.MetaMessage("end_of_track",time=max(0,round(duration*1000)-now)))
    mf.save(str(path))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("media",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--part",action="append",default=[],help="key=instrument or key=instrument:percussion")
    p.add_argument("--auto",action="store_true",help="Also detect other instrument families")
    p.add_argument("--threshold",type=float,default=.2)
    p.add_argument("--models",type=Path,default=DEFAULT_MODELS)
    p.add_argument("--device", choices=["auto","cpu","cuda"], default="auto",help="Device for Demucs separation")
    p.add_argument("--stems",type=Path,help="Separated WAVs named by part key or common stem")
    p.add_argument("--stem",action="append",default=[],help="key=aligned isolated audio path")
    p.add_argument("--active",action="append",default=[],metavar="ID=START:END",
                   help="Keep draft onsets inside a confirmed interval in source seconds. Repeatable.")
    p.add_argument("--score",action="append",default=[],help="key=existing performance JSON")
    p.add_argument("--strings",action="append",default=[],help="key=effective open MIDI pitches from string 1, comma separated")
    p.add_argument("--positions",action="append",default=[],metavar="ID=FILE",
                   help="Time-coded hand regions for a generated --strings part")
    p.add_argument("--polyphonic",action="append",default=[],metavar="ID",
                   help="Retain overlapping pitch candidates for a normally single-voice part")
    p.add_argument("--quiet-db",type=float,default=45,
                   help="Filter pitched onsets this many dB below each stem's reference RMS (0 disables)")
    p.add_argument("--frets",type=int,default=20)
    p.add_argument("--timeline",type=Path,help="Shared measures and sections from an aligned score")
    p.add_argument("--split",action="store_true",help="Run Demucs for supported missing stems")
    p.add_argument("--solo",action="store_true",help="Use the recording directly for a single isolated part")
    a=p.parse_args()
    if not 0<=a.quiet_db<=160:p.error("--quiet-db must be in [0,160]")
    if not 0<=a.frets<=127:p.error("--frets must be in [0,127]")
    def mapping(args):
        items={}
        for opt in args:
            k,sep,value=opt.partition("=")
            if not sep or not value or not re.fullmatch("[a-z][a-z0-9_-]{0,47}",k) or k in items:
                p.error("Expected unique lowercase id=value")
            items[k]=value
        return items
    parts=mapping(a.part)
    stems=mapping(a.stem)
    scores=mapping(a.score)
    tuning=mapping(a.strings)
    regions=mapping(a.positions)
    if set(regions)-set(tuning):p.error("--positions requires matching --strings")
    if set(scores)&set(tuning):p.error("For imported scores use review.py --positions")
    manual=set(parts)
    detect=a.auto or not parts
    r=tags(a.media,a.models) if detect else None
    dur=r["duration"] if r else len(audio(a.media,16000))/16000
    alias={"electricguitar":"guitar","acousticguitar":"guitar","classicalguitar":"guitar","voice":"vocals"}
    family=lambda x:alias.get(x,x)
    if r:
        occupied={family(v.split(":")[0]) for v in parts.values()}
        for hit in r["ranking"]:
            name=hit["label"]
            if hit["mean"]<a.threshold or family(name) in occupied or name in parts:continue
            if name in ("beat","computer","orchestra","sampler"):continue
            if name=="guitar" and any(h["label"] in ("electricguitar","acousticguitar","classicalguitar") and h["mean"]>=a.threshold for h in r["ranking"]):continue
            parts[name]=name
            occupied.add(family(name))
    if (set(stems)|set(scores)|set(tuning))-set(parts):p.error("Unknown part key. Specify it with --part.")
    for k in a.polyphonic:
        if k not in parts or k in scores or parts[k].split(":")[0] not in ("bass","voice","vocals","doublebass") or parts[k].endswith(":percussion"):
            p.error("--polyphonic expects a generated bass, doublebass or voice ID")
    windows={}
    for k,value in tuning.items():
        if parts[k].endswith(":percussion") or parts[k] in ("drums","percussion","bongo","drummachine"):
            p.error("--strings requires pitched notes")
        try:
            opens=[int(s) for s in value.split(",")]
            if not all(0<=n<=127 for n in opens):raise ValueError("Open MIDI pitches must be in [0,127]")
            tuning[k]=opens
            if k in regions:windows[k]=positions(regions[k],opens,a.frets,dur)
        except (OSError,ValueError) as exc:p.error(str(exc))
    intervals={}
    for arg in a.active:
        key,_,value=arg.partition("=")
        try:start,stop=map(float,value.split(":"))
        except ValueError:p.error("Use --active id=start:end in seconds")
        if key not in parts or key in scores or not 0<=start<stop<=dur+.0001:
            p.error("Active intervals require a generated part and valid source times")
        intervals.setdefault(key,[]).append([start,min(stop,dur)])
    for ranges in intervals.values():
        ranges.sort()
        if any(a1>b0 for (_,a1),(b0,_) in zip(ranges,ranges[1:])):p.error("Overlapping active intervals")
    if a.solo and len(parts)!=1:p.error("--solo requires one part")
    if a.solo:stems[next(iter(parts))]=str(a.media)
    root=a.output
    root.mkdir(parents=True,exist_ok=False)
    mode="hybrid" if detect and manual else "automatic" if detect else "specified"
    index=dict(schema="ensemble/1",source=a.media.name,duration=dur,timeUnit="seconds",mode=mode,parts=[])
    if r:save(root/"detection.json",r)
    if a.timeline:
        grid=read(a.timeline)
        if abs(grid["duration"]-dur)>.08:raise ValueError("Timeline length mismatch")
        save(root/"timeline.json",{k:grid[k] for k in ("duration","measures","sections")})
        index["timeline"]="timeline.json"
    families=[family(v.split(":")[0]) for v in parts.values()]
    supported={"bass","drums","guitar","piano","vocals"}
    if a.stems:
        for key,fam in zip(parts,families):
            if key in stems or key in scores:continue
            for candidate in [key]+([fam] if families.count(fam)==1 and fam in supported else []):
                source=a.stems/(candidate+".wav")
                if source.is_file():
                    stems[key]=str(source)
                    break
    if a.split and "audio" in parts:p.error("Use a part key other than audio when splitting")
    if a.split:
        wanted={f for k,f in zip(parts,families) if f in supported and families.count(f)==1 and k not in scores and k not in stems}
        if wanted:
            split_cmd=[sys.executable,str(Path(__file__).with_name("split_parts.py")),str(a.media),str(root/"audio")]
            status=subprocess.run(split_cmd+["--only",*sorted(wanted),"--device",a.device])
            if status.returncode and a.device=="auto" and not (root/"audio").exists() and status.returncode not in (-2,130,3221225786):
                print("Separation failed. Retrying once on CPU with one thread.",file=sys.stderr)
                status=subprocess.run(split_cmd+["--only",*sorted(wanted),"--device","cpu","--threads","1"])
            if status.returncode:
                raise SystemExit("Separation failed (exit %s). Use a CPU build or provide isolated audio with --stems. No finished bundle."%status.returncode)
            for k,f in zip(parts,families):
                if f in wanted:stems[k]=str(root/"audio"/(f+".wav"))
    for (k,spec),fam in zip(parts.items(),families):
        label,_,kind=spec.partition(":")
        kind=kind or ("percussion" if label in ("drums","percussion","bongo","drummachine") else "pitched")
        if kind not in ("pitched","percussion"):p.error("Unknown note representation")
        directory=root/k
        directory.mkdir()
        info=dict(id=k,instrument=label,selection="specified" if k in manual else "candidate",kind=kind,
                  duration=dur,timeUnit="seconds",status="needs_isolation")
        sound=Path(stems[k]) if k in stems else None
        if sound and sound.resolve().is_relative_to(root.resolve()):
            info["audio"]=sound.resolve().relative_to(root.resolve()).as_posix()
        if k in scores:
            s=read(scores[k])
            if abs(s["duration"]-dur)>.08:raise ValueError("Score length mismatch: "+k)
            # Preserve the physical profile when reusing a generated timed score.
            # Never reuse old media paths, flags or the original part identity.
            original=s.get("part") or {}
            if s.get("schema")=="performance-part/1" and "openMidiFromString1" in original:
                opens,limit=profile(original,s)
                info.update(openMidiFromString1=opens,maxFret=limit)
                if "positionWindows" in original:
                    info["positionWindows"]=positions({"windows":original["positionWindows"]},opens,limit,dur)
            save(directory/"score.json",s)
            info.update(status="imported",events=len(s["events"]),score=k+"/score.json")
        elif sound:
            if abs(len(audio(sound,16000))/16000-dur)>.08:raise ValueError("Stem length mismatch: "+k)
            if kind=="percussion":
                events=percussion(sound)
                method="frequency_band_onsets"
            else:
                url="https://raw.githubusercontent.com/spotify/basic-pitch/main/basic_pitch/saved_models/icassp_2022/nmp.onnx"
                model=cached(a.models,url,"2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec")
                if k in a.polyphonic:info["preservePolyphony"]=True
                events=pitched(sound,model,label,a.quiet_db,info,polyphonic=k in a.polyphonic)
                method="basic_pitch_candidates"
            events=[e for e in events if e["t"]<dur-.0001]
            if k in intervals:
                before=len(events)
                for e in events:
                    for start,stop in intervals[k]:
                        if start<=e["t"]<stop:
                            e["d"]=min(e["d"],round(stop-e["t"],6))
                            break
                    else:e["d"]=0
                events=[e for e in events if e["d"]>0]
                info.update(activeSeconds=intervals[k],outsideRemoved=before-len(events))
            for i,e in enumerate(events,1):
                e["id"]=f"{k}-{i:05}"
                e["d"]=min(e["d"],round(dur-e["t"],4))
            if k in tuning:
                opens=tuning[k]
                info.update(openMidiFromString1=opens,maxFret=a.frets)
                if k in windows:info["positionWindows"]=windows[k]
                tab_positions(events,opens,a.frets,windows.get(k,()))
            info.update(status="draft" if events else "no_events",method=method,events=len(events),score=k+"/score.json")
            if events:
                midi(directory/"preview.mid",events,kind,label,dur)
                info["midi"]=k+"/preview.mid"
            save(directory/"score.json",dict(schema="performance-part/1",part=info,events=events))
        save(directory/"part.json",info)
        print(k,info["status"],info.get("events",""),flush=True)
        index["parts"].append(info)
    save(root/"ensemble.json",index)

if __name__=="__main__":main()
