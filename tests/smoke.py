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
