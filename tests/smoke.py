"""End-to-end CPU test. Pass an installed skill directory. Requires --models."""
import functools
import http.server
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import wave

scripts = Path(sys.argv[1]).resolve()/"scripts"


def run(name,*args):
    subprocess.run([sys.executable,"-B",scripts/(name+".py"),*args],check=True,timeout=300)


class LocalFile(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def copyfile(self,*args):
        try:
            super().copyfile(*args)
        except (ConnectionResetError,BrokenPipeError):
            pass  # Metadata probes can close the connection before EOF.


with tempfile.TemporaryDirectory(prefix="ScoreWeaver 测试 ") as folder:
    root = Path(folder)
    media = root/"clip"
    media.mkdir()
    recording = media/"notes.wav"
    rate = 22050
    with wave.open(str(recording),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","NONE"))
        for freq in [220,261.63,329.63,440,329.63,261.63]:
            f.writeframes(b"".join(struct.pack("<h",int(16000*math.sin(2*math.pi*freq*i/rate)
                        *min(1,i/150,max(0,(rate*.88-i)/500))))
                        for i in range(rate)))
    run("media_input",recording,root/"local.json")
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(LocalFile,directory=str(media))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run("media_input",f"http://127.0.0.1:{server.server_port}/notes.wav",root/"web.json","--fetch")
        finally:
            server.shutdown()
    assert (root/"web.wav").read_bytes()==recording.read_bytes()
    run("detect_parts",recording,root/"ranking.json")
    assert json.loads((root/"ranking.json").read_text("utf8"))["ranking"]
    run("split_parts",recording,root/"split","--device","cpu","--only","bass")
    assert (root/"split/bass.wav").stat().st_size>10000
    print("PASS: CPU separation")
    bundle = root/"score"
    run("arrange",recording,bundle,"--part","melody=piano","--solo")
    run("verify",bundle,"--review")
    run("render_midi",bundle,root/"ensemble.mid")
    assert (root/"ensemble.mid").read_bytes().startswith(b"MThd")
    run("player",bundle,"--media",recording)
    assert (bundle/"melody/preview.mid").read_bytes().startswith(b"MThd")
    assert (bundle/"index.html").is_file()
    run("review",bundle,"--part","melody","--stem",recording,"--reference","reference.wav","--tone-bank")
    assert (bundle/"melody-review-tones.wav").stat().st_size>1000
    assert (bundle/"melody-review.html").is_file()
    review=json.loads((bundle/"melody-review.json").read_text("utf8"))
    assert review["counts"].get("match",0)>=4
    assert json.loads((bundle/"ensemble.json").read_text("utf8"))["parts"][0]["events"]>0
    print("PASS: local and URL input, detection, MIDI, verification and player.")


    # Real polyphonic model output, with no supplied score or pitch list at inference time.
    import numpy as np
    chords=[(.2,.42,[52,59,64]),(.97,.42,[54,61,66]),(1.7,.94,[55,62,67]),
            (3,.85,[57,64,69]),(4.26,.45,[52,59,64]),(5,.46,[55,62,67])]
    samples=np.zeros(6*rate)
    for t,d,pitches in chords:
        clock=np.arange(round(d*rate))/rate
        for j,key in enumerate(pitches):
            start=round((t+.005*j)*rate)
            phase=2*np.pi*clock*440*2**((key-69)/12)+.45
            y=sum(a*np.sin(h*phase) for h,a in enumerate((1,.33,.22,.08,.06),1))
            y*=np.exp(-clock*.82)*np.clip(clock*260,0,1)*np.clip((d-clock)*12,0,1)*.125
            samples[start:start+len(y)]+=y
    poly=root/"chords.wav"
    with wave.open(str(poly),"wb") as w:
        w.setparams((1,2,rate,0,"NONE","NONE"))
        w.writeframes(np.rint(samples*32767).astype("<i2").tobytes())
    regions=root/"positions.json"
    regions.write_text(json.dumps(dict(windows=[dict(start=0,end=6,minFret=4,maxFret=12,source="user")])),"utf8")
    line=root/"chords"
    run("arrange",poly,line,"--part","take=guitar","--solo","--strings","take=64,59,55,50,45,40",
        "--positions","take="+str(regions))
    run("verify",line,"--review")
    run("review",line,"--part","take","--stem",poly)
    events=json.loads((line/"take/score.json").read_text("utf8"))["events"]
    polyphony=json.loads((line/"take-review.json").read_text("utf8"))["polyphony"]
    assert polyphony["writtenChords"]>=4,polyphony
    held={}
    placed=0
    for e in events:
        pos=e.get("suggestedPosition")
        if pos:
            assert 4<=pos["fret"]<=12
            assert held.get(pos["string"],0)<=e["t"]+.0003
            held[pos["string"]]=e["t"]+e["d"]
            placed+=1
    assert placed>=12,placed
    run("render_midi",line,root/"chords.mid")
    print("PASS: polyphonic candidates, string positions, review and MIDI.",flush=True)
