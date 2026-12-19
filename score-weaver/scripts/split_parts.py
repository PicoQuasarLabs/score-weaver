"""Demucs separation with bounded memory and publish-on-success stems."""
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import random
import subprocess
import tempfile
from runtime_paths import enable_media

enable_media()


def split(media, folder, names=None, device="auto", threads=None):
    media = media.expanduser().resolve(strict=True)
    folder = folder.expanduser().absolute()
    if os.path.lexists(str(folder)):
        raise FileExistsError(folder)
    if device == "cpu":
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    default_cache = Path(os.environ.get("SCORE_WEAVER_CACHE") or Path.home()/".cache"/"score-weaver").expanduser()
    # Prefer verified preloads. Keep explicit TORCH_HOME and reuse standard weights.
    native = Path(os.environ.get("XDG_CACHE_HOME") or Path.home()/".cache")/"torch"
    checkpoint = Path("hub/checkpoints/5c90dfd2-34c22ccb.th")
    if (default_cache/"torch"/checkpoint).is_file() or not (native/checkpoint).is_file():
        os.environ.setdefault("TORCH_HOME", str(default_cache/"torch"))
    import numpy as np
    import torch
    import soundfile as sf
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    random.seed(50)
    torch.manual_seed(50)
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if threads is None:
        threads = 1 if device == "cpu" and os.name == "nt" else 4
    torch.set_num_threads(threads)
    model = get_model("htdemucs_6s").eval()
    names = list(dict.fromkeys(names or model.sources))
    if set(names)-set(model.sources):
        raise ValueError("Available stems: "+str(model.sources))
    sr = model.samplerate
    folder.parent.mkdir(parents=True, exist_ok=True)
    # Use a temporary disk buffer so a long recording need not reside in RAM.
    # A native process crash may leave scratch files, never a finished audio/ directory.
    with tempfile.TemporaryDirectory(dir=folder.parent,prefix=".sw-split-") as tmp:
        tmp = Path(tmp)
        pcm = tmp/"source.f32"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(media),"-map","0:a:0",
                        "-ar",str(sr),"-ac","2","-f","f32le",str(pcm)],check=True)
        frames = pcm.stat().st_size//8
        if frames < 2:
            raise ValueError("Empty audio")
        ready = tmp/"ready"
        ready.mkdir()
        with torch.no_grad(), ExitStack() as stack:
            outputs={k:stack.enter_context(sf.SoundFile(ready/(k+".wav"),"x",sr,2,subtype="PCM_24")) for k in names}
            src = stack.enter_context(pcm.open("rb"))
            print("device",device,"threads",threads,"sources",",".join(names),flush=True)
            for start in range(0,frames,24*sr):
                left=max(0,start-3*sr)
                end=min(start+24*sr,frames)
                src.seek(left*8)
                data=src.read((min(frames,end+3*sr)-left)*8)
                x=torch.from_numpy(np.frombuffer(data,dtype="<f4").reshape(-1,2).T.copy())
                ref=x.mean(0)
                std=ref.std().clamp_min(1e-7)
                result=apply_model(model,((x-ref.mean())/std)[None],device=device,
                                   shifts=1,split=True,overlap=.25,progress=False)[0]
                for name,out in outputs.items():
                    part=(result[model.sources.index(name),:,start-left:end-left]*std).cpu().numpy().T
                    if not np.isfinite(part).all():
                        raise ValueError("Non-finite separation result")
                    out.write(part)
                del result, x, ref, part, data
                print(round(end/sr,2),flush=True)
        for k in names:
            if sf.info(ready/(k+".wav")).frames != frames:
                raise ValueError("Incomplete stem: "+k)
        if os.path.lexists(str(folder)) or folder.parent.resolve()!=tmp.parent.resolve():
            raise FileExistsError(folder)
        ready.rename(folder)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("media",type=Path)
    p.add_argument("folder",type=Path)
    p.add_argument("--only",nargs="+")
    p.add_argument("--device",choices=["auto","cpu","cuda"],default="auto")
    p.add_argument("--threads",type=int,choices=range(1,33),metavar="1..32")
    a=p.parse_args()
    split(a.media,a.folder,a.only,a.device,a.threads)

