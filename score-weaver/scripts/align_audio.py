"""Compare two recordings by waveform. No edits or automatic retiming."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy import signal
from detect_parts import audio

RATE = 8000

def highpass(x):
    return signal.sosfilt(signal.butter(2,120,fs=RATE,btype="high",output="sos"),x).astype("f")

def window(x,y,start,length,center,radius):
    ref = x[start:start+length].astype(np.float64)
    ref -= ref.mean()
    row = {"reference":round(start/RATE,6)}
    if np.linalg.norm(ref)<1e-6:
        return dict(row,status="silent")
    low = max(0,start+center-radius)
    clip = y[low:max(0,start+center+radius+length)].astype(np.float64)
    if len(clip)<length:
        return dict(row,status="outside")
    # Zero-mean normalized cross-correlation, including gain and polarity changes.
    total = np.r_[0,np.cumsum(clip)]
    sq = np.r_[0,np.cumsum(clip*clip)]
    energy = sq[length:]-sq[:-length]-(total[length:]-total[:-length])**2/length
    corr = signal.correlate(clip,ref,mode="valid",method="fft")
    corr /= np.sqrt(np.maximum(energy,1e-12)*(ref@ref))
    k = int(np.argmax(abs(corr)))
    peak = float(corr[k])
    corr[max(0,k-RATE//10):k+RATE//10+1]=0
    runner = float(np.max(abs(corr),initial=0))
    status = "weak" if abs(peak)<.32 else "ambiguous" if abs(peak)-runner<.055 else "match"
    return dict(row,candidate=round((low+k)/RATE,6),offset=round((low+k-start)/RATE,6),
                correlation=round(peak,4),runnerUp=round(runner,4),status=status)

def compare(x,y,count=17,seconds=2.,center=0.,radius=15.):
    if not 3<=count<=501 or not .25<=seconds<=30 or not .1<=radius<=600 or not math.isfinite(center):
        raise ValueError("Check window count (3..501), length (0.25..30s), offset and search (0.1..600s)")
    n = round(seconds*RATE)
    if min(len(x),len(y))<n:raise ValueError("Use a shorter window")
    x,y = highpass(x),highpass(y)
    starts = np.unique(np.linspace(0,len(x)-n,count).round().astype(int))
    rows = [window(x,y,int(s),n,round(center*RATE),round(radius*RATE)) for s in starts]
    good = [r for r in rows if r["status"]=="match"]
    summary = dict(referenceSeconds=round(len(x)/RATE,6),candidateSeconds=round(len(y)/RATE,6),
                   rule="candidate = reference + offset",windowSeconds=seconds,searchSeconds=radius,
                   centerSeconds=center,examined=len(rows),matched=len(good),status="insufficient")
    if good:
        offsets = np.array([r["offset"] for r in good])
        offset = float(np.median(offsets))
        err = float(np.max(abs(offsets-offset)))
        span = good[-1]["reference"]-good[0]["reference"]
        summary.update(offset=round(offset,6),maxDeviationMs=round(err*1000,3),
                       firstMatch=good[0]["reference"],lastMatch=good[-1]["reference"])
        if len(good)>=3 and span>=max(2*seconds,.5*(len(x)/RATE-seconds)):
            if err>.02:summary["status"]="check_edits_or_drift"
            else:summary["status"]="consistent_samples" if len(good)==len(rows) else "partial_match"
    return dict(schema="audio-comparison/1",**summary,windows=rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("report",type=Path)
    p.add_argument("--windows",type=int,default=17)
    p.add_argument("--seconds",type=float,default=2.)
    p.add_argument("--center",type=float,default=0.,help="Estimated candidate minus reference seconds")
    p.add_argument("--search",type=float,default=15.,help="Search radius in seconds")
    a=p.parse_args()
    if a.report.exists():p.error("Choose a new report path")
    result=compare(audio(a.reference,RATE),audio(a.candidate,RATE),a.windows,a.seconds,a.center,a.search)
    with a.report.open("x",encoding="utf8") as f:json.dump(result,f,allow_nan=False,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!="windows"},allow_nan=False))

if __name__=="__main__":main()
