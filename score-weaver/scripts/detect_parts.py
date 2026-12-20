"""Audio-only shortlist of instrument tags, not a separation or a score."""
from pathlib import Path
import time
import argparse, json, shutil, subprocess, urllib.request, hashlib, tempfile, os
import numpy as np
import onnxruntime as ort
from runtime_paths import enable_media

enable_media()

DEFAULT_MODELS=Path(os.environ.get("SCORE_WEAVER_CACHE") or Path.home()/".cache"/"score-weaver").expanduser()/"models"
base="https://essentia.upf.edu/models/"
assets=[
 ("feature-extractors/discogs-effnet/discogs-effnet-bsdynamic-1.onnx","a280825b334797cf677939db8cd5762c0392aedd0ca6415dbc1cd083f045e43c"),
 ("classification-heads/mtg_jamendo_instrument/mtg_jamendo_instrument-discogs-effnet-1.onnx","9ae2d9e763d66bd8eed654d1ac3aa171e6539cb8a0e11f3dcd53df1428980802"),
 ("classification-heads/mtg_jamendo_instrument/mtg_jamendo_instrument-discogs-effnet-1.json","7d02204c6451b5615e2968ec6364bbae3b915c886e608f05f00d3a38dc5177c4")]

def download(url):
    """Python HTTPS first; system curl as fallback (OS trust store, proxies). Caller verifies the hash."""
    try:
        return urllib.request.urlopen(url,timeout=90).read()
    except OSError as error:
        curl=shutil.which("curl")
        if not curl:raise
        proc=subprocess.run([curl,"-fsSL","--max-time","600",url],capture_output=True)
        if proc.returncode:raise error
        return proc.stdout

def _use_cache(path, digest, staged=None):
    """Reuse verified bytes or publish a verified download after a short sharing conflict."""
    for attempt in range(6):
        try:
            # On Windows a competing replace can block even the verification read.
            # Recheck first, so a successful peer never needs another replacement.
            try:
                current = hashlib.sha256(path.read_bytes()).hexdigest()
            except FileNotFoundError:
                current = None
            if current == digest:
                return True
            if staged is None:
                return False
            staged.replace(path)
            return True
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.01 * 2**attempt)


def cached(folder,url,digest):
    folder=Path(folder).expanduser()
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/url.split("/")[-1]
    if _use_cache(path, digest):
        return path
    blob=download(url)
    if hashlib.sha256(blob).hexdigest()!=digest:raise ValueError("Check model version: "+path.name)
    with tempfile.NamedTemporaryFile(dir=folder, prefix=path.name+".",suffix=".part",delete=False) as handle:
        part=Path(handle.name)
    try:
        part.write_bytes(blob)
        _use_cache(path, digest, part)
    finally:
        part.unlink(missing_ok=True)
    return path

def session(path):
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    return ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])

def audio(path,sr):
    a=subprocess.check_output(["ffmpeg","-v","error","-i",str(path.resolve()),"-map","0:a:0","-ac","1","-ar",str(sr),"-f","f32le","-"])
    return np.frombuffer(a,dtype="<f4")

def tags(path,folder):
    files=[cached(folder,base+url,h) for url,h in assets]
    net,head=map(session,files[:2])
    labels=json.loads(files[2].read_text("utf8"))["classes"]
    x=audio(path,16000)
    if len(x)<512 or not np.any(x):raise ValueError("Empty or silent audio")
    # Slaney mel triangles, 96 bins, 512-sample Hann window and 256-sample hop.
    mel=np.linspace(0,15+27*np.log(8)/np.log(6.4),98)
    edges=np.where(mel<15,mel*200/3,1000*np.exp((mel-15)*np.log(6.4)/27))
    ramps=(edges[:,None]-np.linspace(0,8000,257))
    d=np.diff(edges)[:,None]
    bank=np.maximum(0,np.minimum(-ramps[:-2]/d[:-1],ramps[2:]/d[1:]))*2/(edges[2:]-edges[:-2])[:,None]
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,256),512)[::256]
    seq=[]
    for i in range(0,len(frames),2048):
        power=abs(np.fft.rfft(frames[i:i+2048]*np.hanning(512)))**2
        seq.append(np.log10(1+10000*power@bank.T).astype('f'))
    features=np.concatenate(seq)
    if len(features)<128:features=np.pad(features,((0,128-len(features)),(0,0)))
    starts=sorted(set(range(0,len(features)-127,64))|{len(features)-128})
    scores=[]
    for i in range(0,len(starts),24):
        batch=np.stack([features[j:j+128] for j in starts[i:i+24]])
        emb=net.run(["embeddings"],{"melspectrogram":batch})[0]
        scores.extend(head.run(["activations"],{"embeddings":emb})[0])
    scores=np.array(scores)
    result=[]
    for j,name in enumerate(labels):
        values=scores[:,j]
        loc=starts[int(values.argmax())]*.016
        result.append(dict(label=name,mean=round(float(values.mean()),5),p90=round(float(np.percentile(values,90)),5),
                           listen=[round(loc,3),round(min(loc+2.048,len(x)/16000),3)]))
    return dict(file=path.name,duration=len(x)/16000,method="Discogs-EffNet + MTG Jamendo Instrument",
                status="audio_candidates",ranking=sorted(result,key=lambda r:-r["mean"]))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("media",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--models",type=Path,default=DEFAULT_MODELS)
    a=p.parse_args()
    r=tags(a.media,a.models)
    with a.output.open("x",encoding="utf8") as f:json.dump(r,f,ensure_ascii=False,indent=2)
    print([(v["label"],v["mean"]) for v in r["ranking"][:10]])
