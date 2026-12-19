"""Build a self-contained review queue. Source audio stays separate and optional."""
import argparse
from collections import Counter
import hashlib
import json
import math
import re
import wave
from pathlib import Path
from urllib.parse import quote

import numpy as np
from scipy import signal
from scipy.fft import rfft,irfft

from detect_parts import audio
from fretted import allowed, annotate, open_pitch, positions, profile
from harmony import attacks, compare, link_endings
from verify import check,load,read,verify

RATE=16000
STEP=80

def probes(x,times,low):
    """Estimate a dominant period with normalized squared differences, in bounded batches."""
    n=round(RATE*max(.064,4/low))
    n+=n%2
    cap=round(RATE/low)
    lags=np.arange(8,cap)
    length=1<<(2*n-1).bit_length()
    out=[]
    for i in range(0,len(times),256):
        indices=np.rint(np.array(times[i:i+256])*RATE).astype(np.int64)
        valid=(indices>=n//2)&(indices<=len(x)-n//2)
        indices=np.where(valid,indices,n//2)
        frames=x[indices[:,None]+np.arange(-n//2,n//2)]
        frames=frames-frames.mean(1,keepdims=True)
        ft=rfft(frames,length,workers=1)
        ac=irfft(ft.real**2+ft.imag**2,length,workers=1)[:,:cap+1]
        power=np.c_[np.zeros(len(frames)),np.cumsum(frames**2,axis=1,dtype='d')]
        den=power[:,-1:]-power[:,:cap+1]+power[:,n-cap:n+1][:,::-1]
        ratio=2*ac/np.maximum(den,1e-9)
        centers=ratio[:,lags]
        peaks=(centers>ratio[:,lags-1])&(centers>ratio[:,lags+1])&(centers>.18)
        highest=(centers*peaks).max(1)
        picked=lags[(peaks&(centers>=highest[:,None]*.885)).argmax(1)]
        left,mid,right=[ratio[np.arange(len(frames)),picked+j] for j in (-1,0,1)]
        refined=picked+.5*(left-right)/np.minimum(-1e-7,left-2*mid+right)
        pitch=69+12*np.log2(RATE/np.maximum(refined,1)/440)
        out.extend(zip(pitch,np.where(valid&(highest>0),mid,0),np.sqrt(np.mean(frames**2,axis=1))))
    return np.array(out).reshape(-1,3,3)

def observe(data,stem,offset):
    check(math.isfinite(offset),"Invalid stem offset")
    x=stem if isinstance(stem,np.ndarray) else audio(stem,RATE)
    check(len(x)>=RATE//5 and np.isfinite(x).all(),"Invalid or short stem")
    deep=any(p<39 for row in data for p in row["p"])
    low=29 if deep else 69
    x=signal.sosfiltfilt(signal.butter(3,[26 if deep else 62,3900],fs=RATE,
                                   btype="bandpass",output="sos"),x).astype('f')
    work=[r for r in data if r["status"]=="unknown"]
    times=[r["t"]+offset+max(.025,min(.145,r["d"])*f) for r in work for f in (.28,.53,.77)]
    for row,samples in zip(work,probes(x,times,low)):
        p,v,rms=np.median(samples,axis=0)
        score=row["p"][0]
        # Conservative scope. No corrections are applied automatically.
        if row["t"]+offset<0 or row["t"]+offset+min(.145,row["d"])>len(x)/RATE:
            row["status"]="outside"
            continue
        usable=(25 if deep else 39)<=round(float(p),2)<=90 and abs(p-round(p))<=.38 and np.ptp(samples[:,0])<.7
        if not usable or v<=.57 or rms<=.009 or row["d"]<.045:
            row["status"]="weak"
            continue
        diff=abs(round(p)-score)
        row.update(observed=round(float(p),2),periodicity=round(float(v),2),
                   status="match" if not diff else "partial" if diff in (12,19,24,31) else "conflict")
    samples=x[:len(x)//(RATE//STEP)*(RATE//STEP)].reshape(-1,RATE//STEP)
    envelope=np.sqrt(np.mean(samples*samples,axis=1))
    ref=max(.0001,np.percentile(envelope,99.9))
    return np.rint(np.clip(envelope/ref,0,1)**.7*99).astype(int).tolist()

def inventory(part,score):
    opens=[open_pitch(v) for v in score.get("tuningHighToLow",[])]
    rows=[]
    for i,e in enumerate(score["events"]):
        frets=e.get("n",[])
        where=e.get("suggestedPosition")
        pitches=[opens[s-1]+f for s,f,*_ in frets if f>=0] if "n" in e else (
                 [e["midi"]] if "midi" in e and part["kind"]!="percussion" else [])
        check(all(0<=p<=127 for p in pitches),"MIDI pitch out of range")
        if where and not frets:frets=[[where["string"],where["fret"]]]
        k=e.get("k","")
        status=("unpitched" if not pitches else "chord" if len(pitches)>1 else
                "gesture" if k not in ("","mute","h","p","~") or e.get("z") else "unknown")
        item=dict(i=i,id=e.get("id",i+1),t=e["t"],d=e["d"],p=pitches,status=status)
        if k:item["tech"]=k
        if frets:item["tab"]=[[s,f] for s,f,*_ in frets]
        if e.get("q") or e.get("review"):item["flag"]=e.get("reviewReason") or "review"
        if e.get("slidePath"):item["slide"]=e["slidePath"]
        if e.get("m") is not None:item["bar"]=e["m"]
        rows.append(item)
    return rows

def synth_bank(rows,path):
    """One second per unique reference sound, including a silent seek margin."""
    slots={}
    for row in rows:
        for name,pitches in (("writtenSlot",row.get("group",row["p"])),
                              ("measuredSlot",[row["observed"]] if "observed" in row else []),
                              ("candidateSlot",row.get("voicing",{}).get("pitches",[]))):
            if pitches:
                key=tuple(sorted(pitches))
                row[name]=slots.setdefault(key,len(slots))
    if not slots:return None
    check(len(slots)<=2048,"Too many reference sounds. Omit --tone-bank or split by section.")
    rate=32000
    t=np.arange(rate)/rate
    gain=9800*np.clip(np.minimum(t/.014,(.75-t)/.085),0,1)*np.exp(-3.65*t)
    with path.open("xb") as handle,wave.open(handle,"wb") as w:
        w.setparams((1,2,rate,0,"NONE","NONE"))
        for notes in slots:
            y=np.zeros(rate)
            for midi in notes:
                a=2*np.pi*440*2**((midi-69)/12)*t
                for h,level in ((1,1),(2,.21),(3,.085)):
                    if 440*2**((midi-69)/12)*h<rate*.48:y+=level*np.sin(a*h)
            w.writeframesraw(np.rint(y*gain/len(notes)).astype("<i2").tobytes())
    return path.name

def build(root,part_id,stem=None,offset=0.,reference=None,focus=None,lang="en",title=None,tone_bank=False,
          regions=None,mix=None,mix_offset=0.,label=None,output=None):
    root=Path(root).resolve()
    verify(root)
    z=read(root,"ensemble.json")
    part=next((p for p in z["parts"] if p["id"]==part_id and p.get("events")),None)
    check(part is not None,"Choose a part with events")
    score=read(root,part["score"])
    events=inventory(part,score)
    check(stem is not None or not offset,"--stem-offset requires --stem")
    check(mix is not None or not mix_offset,"--mix-offset requires --mix")
    check(mix is None or stem is not None,"--mix needs a separate --stem")
    check(math.isfinite(offset) and math.isfinite(mix_offset),"Invalid audio offset")
    if mix is not None:
        check(Path(mix).resolve()!=Path(stem).resolve(),"Use distinct audio sources for the mix and stem")
    opens,limit=profile(part,score)
    windows=(positions(regions,opens,limit,z["duration"]) if regions is not None else part.get("positionWindows",[]))
    annotate(events,score["events"],opens,limit,windows)
    pitched=part.get("kind")!="percussion"
    groups=list(attacks(events)) if pitched else []
    target=Path(output).resolve() if output is not None else root
    media=[]
    for key in (reference,focus):
        if key is None:media.append(None);continue
        path=load(target,key)
        check(path.suffix.lower() in {".mp3",".m4a",".flac",".wav",".mp4",".ogg",".webm"},"Choose playable media")
        media.append(quote(path.relative_to(target).as_posix()))
    check(not focus or reference,"--focus requires --reference")
    check(label is None or re.fullmatch("[a-zA-Z0-9_-]{1,48}",label),"Use a simple --label")
    name=part["id"]+"-review"+("-"+label if label else "")
    dest,jpath=target/(name+".html"),target/(name+".json")
    check(not dest.exists() and not jpath.exists(),"Choose a fresh review destination")
    signature=hashlib.sha256(load(root,part["score"]).read_bytes()).hexdigest()
    analysis={}
    waveform=[]
    if stem is not None:
        x=audio(Path(stem),RATE)
        waveform=observe(events,x,offset)
        if pitched:
            secondary=audio(Path(mix),RATE) if mix is not None else None
            if secondary is not None:
                check(len(secondary)>=RATE//5 and np.isfinite(secondary).all(),"Invalid or short mix")
            analysis=compare(groups,x,offset,secondary,mix_offset,limit)
            link_endings(groups)
            for row in events:
                v=row.get("voicing",{})
                if "tab" in v and "window" in row:
                    if any(not allowed(windows[row["window"]],s,f) for s,f in v["tab"]):
                        v.pop("tab")
                        v.pop("fromTab")
                        row.setdefault("checks",[]).append("shape_outside_window")
    hand_samples=sum(1 for row in events if row.get("samplePosition"))
    checks=Counter(code for row in events for code in row.get("checks",()))
    target.mkdir(exist_ok=True,parents=True)
    bank=synth_bank(events,target/(name+"-tones.wav")) if tone_bank else None
    counts=Counter(row["status"] for row in events)
    priority=sum(bool(row.get("checks") or row["status"]=="conflict") for row in events)
    data=dict(schema="listening-review/1",scoreSha256=signature,part=part_id,events=events,
              duration=z["duration"],stemOffset=offset if stem is not None else None,counts=counts,
              mixOffset=mix_offset if mix is not None else None,positionWindows=windows,checks=checks,
              handSamples=hand_samples,polyphony=analysis,priority=priority)
    template=(Path(__file__).resolve().parents[1]/"assets"/"review.html").read_text("utf8")
    label_text=part["instrument"]
    if lang=="zh":
        label_text={"fretted":"有品弦乐器","guitar":"吉他","electricguitar":"电吉他","acousticguitar":"原声吉他",
                    "classicalguitar":"古典吉他","bass":"贝斯","piano":"钢琴","violin":"小提琴","flute":"长笛",
                    "drums":"鼓","percussion":"打击乐","voice":"人声","vocals":"人声"}.get(label_text,label_text)
    payload=dict(data,bank=quote(bank) if bank else None,lang=lang,title=title or z.get("title") or label_text,media=media,
                 wave=waveform,waveRate=STEP)
    raw=json.dumps(payload,separators=(",",":"),ensure_ascii=True,allow_nan=False).replace("<",r"\u003c")
    with jpath.open("x",encoding="utf8") as f:json.dump(data,f,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    with dest.open("x",encoding="utf8") as f:f.write(template.replace("__REVIEW__",raw))
    examples=[[row["id"],row["t"],row["voicing"]["shift"]] for row in events
              if row.get("voicing",{}).get("shift") and row.get("tech") not in ("mute","x")]
    return dict(html=dest.name,data=jpath.name,events=len(events),counts=counts,checks=checks,
                handSamples=hand_samples,polyphony=analysis,priority=priority,shiftExamples=examples[:6])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle",type=Path)
    p.add_argument("--part",required=True)
    p.add_argument("--stem",type=Path,help="Local isolated stem for optional pitch and multi-voice checks")
    p.add_argument("--stem-offset",type=float,default=0.,help="Stem seconds minus score seconds")
    p.add_argument("--mix",type=Path,help="Optional source mix to corroborate stem candidates")
    p.add_argument("--mix-offset",type=float,default=0.,help="Mix seconds minus score seconds")
    p.add_argument("--positions",type=Path,help="Observed hand regions in source seconds")
    p.add_argument("--label",help="Suffix for a fresh queue without overwriting previous reviews")
    p.add_argument("--output",type=Path,help="Keep review files in a separate directory. Defaults to bundle")
    p.add_argument("--reference",help="Existing media relative to the review output directory")
    p.add_argument("--focus",help="Second listening mix, also inside the review output directory")
    p.add_argument("--lang",choices=("en","zh"),default="en")
    p.add_argument("--title")
    p.add_argument("--tone-bank",action="store_true",help="Write additional local WAV for restricted browser audio playback")
    a=p.parse_args()
    print(json.dumps(build(a.bundle,a.part,a.stem,a.stem_offset,a.reference,a.focus,a.lang,a.title,a.tone_bank,
                           a.positions,a.mix,a.mix_offset,a.label,a.output)))
