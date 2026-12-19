"""Find a working ScoreWeaver interpreter. Does not install packages. Python 3.8+."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from runtime_paths import enable_media, RUNTIME

enable_media()

SK = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("SCORE_WEAVER_CACHE") or (Path.home()/".cache"/"score-weaver")).expanduser()
CORE = ("numpy", "scipy", "onnxruntime", "mido")
SPLIT = ("torch", "torchaudio", "demucs", "soundfile")
TOOLS = ("ffmpeg", "ffprobe", "curl", "yt-dlp", "uv")
PROBE = """
import importlib.util as u,json,sys
print(json.dumps(dict(version=".".join(map(str,sys.version_info[:3])),
    modules={m:u.find_spec(m) is not None for m in sys.argv[1:]})))
"""
IMPORTS = {
    "core": "import numpy,scipy.signal,onnxruntime,mido",
    "split": "import torch,torchaudio,soundfile; from demucs.apply import apply_model; from demucs.pretrained import get_model",
    "url": "import yt_dlp",
}

def venv_python(folder):
    return folder.expanduser().absolute()/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def inspect(python):
    try:
        result=subprocess.run([str(python),"-I","-B","-c",PROBE,*CORE,*SPLIT,"yt_dlp"],
                              capture_output=True,text=True,timeout=20)
        if result.returncode==0:
            return json.loads(result.stdout)
    except (ValueError,OSError,subprocess.TimeoutExpired):
        pass
    return {"version":None,"modules":{}}

def usable(version):
    return bool(version and tuple(map(int,version.split(".")[:2])) >= (3,10))

def capabilities(e,tools):
    mod=e["modules"]
    core=bool(usable(e["version"]) and tools["ffmpeg"] and tools["ffprobe"] and all(mod.get(m) for m in CORE))
    return {"core":core,"split":bool(core and all(mod.get(m) for m in SPLIT)),
            "url":bool(e["version"] and tools["ffprobe"] and (tools["yt-dlp"] or mod.get("yt_dlp")))}

def deep_check(e,tools,features):
    errors={}
    for key in features:
        if not e["ready"][key]:continue
        cmd=[e['path'],"-I","-B","-c",IMPORTS[key]]
        if key=="url" and not e["modules"].get("yt_dlp") and tools["yt-dlp"]:cmd=[tools["yt-dlp"],"--ignore-config","--version"]
        try:
            r=subprocess.run(cmd,capture_output=True,timeout=70)
            if r.returncode:
                errors[key]="exit %s %s"%(r.returncode,r.stderr.decode("utf8","replace")[-200:].strip())
        except (OSError,subprocess.TimeoutExpired) as ex:
            errors[key]=str(ex)
    for k in errors:e["ready"][k]=False
    if not e["ready"]["core"]:e["ready"]["split"]=False
    e["import_errors"]=errors

def choose(envs,required):
    def rank(e):
        matches=sum(e["ready"][k] for k in required)
        return (matches==len(required),matches,e["ready"]["core"],sum(e["ready"].values()),
                (e.get("version") or "").startswith("3.11."))
    return max(envs,key=lambda k:rank(envs[k])) if envs else None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--venv",type=Path,action="append",help="Additional trusted virtual environment, repeatable")
    p.add_argument("--require",action="append",help="Require core, split, url or a comma-separated list")
    p.add_argument("--deep",action="store_true",help="Import requested modules in child processes")
    p.add_argument("--json",action="store_true")
    a=p.parse_args()
    wanted={k.strip() for items in (a.require or ["core"]) for k in items.split(",")}
    if not wanted or not wanted.issubset(IMPORTS):p.error("--require accepts core,split,url")
    if "split" in wanted:wanted.add("core")
    required=sorted(wanted)
    tools={t:shutil.which(t) for t in TOOLS}
    candidates=[("extra"+str(n+1),venv_python(f)) for n,f in enumerate(a.venv or [])]
    candidates += [("managed",venv_python(RUNTIME)),("venv",venv_python(HOME/"venv")),("cpu",venv_python(HOME/"cpu-111")),("current",Path(sys.executable))]
    envs={}
    seen=set()
    for name,exe in candidates:
        # Do not resolve python symlinks: two environments can share a base executable.
        if exe in seen or not exe.is_file():continue
        seen.add(exe)
        e=dict(path=str(exe),**inspect(exe))
        e["ready"]=capabilities(e,tools)
        envs[name]=e
    checked=set()
    while True:
        chosen=choose(envs,required)
        if not a.deep or not chosen or chosen in checked:break
        deep_check(envs[chosen],tools,required)
        checked.add(chosen)
    e=envs.get(chosen,{})
    ready=e.get("ready",dict.fromkeys(IMPORTS,False))
    missing=[k for k in required if not ready[k]]
    steps=[]
    if not tools["ffprobe"] or ("core" in wanted and not tools["ffmpeg"]):
        steps.append("Install FFmpeg (ffmpeg and ffprobe) on PATH.")
    py=e.get("path")
    if "core" in missing:
        if not usable(e.get("version")) or not all(e.get("modules",{}).get(m) for m in CORE) or "core" in e.get("import_errors",{}):
            target=HOME/"venv"
            if target.exists() and not (envs.get("venv",{}).get("version") or "").startswith("3.11."):
                target=HOME/"venv311"
            if not target.exists():
                maker="uv venv --python 3.11" if tools["uv"] else ("py -3.11 -m venv" if os.name=="nt" else "python3.11 -m venv")
                steps.append(f'{maker} "{target}"')
            py=str(venv_python(target))
            steps.append(('uv pip install --python "'+py+'"' if tools["uv"] else '"'+py+'" -m pip install')+
                         ' -r "'+str(SK/"scripts"/"requirements-parts.txt")+'"')
            if target!=HOME/"venv":steps.append(f'Recheck using --venv "{target}".')
    if "split" in missing:
        steps.append("Use a matching torch/torchaudio pair, demucs==4.0.1 and soundfile==0.14.0 in one isolated environment. See references/commands.md.")
    if "url" in missing and not tools["yt-dlp"]:
        steps.append("Install yt-dlp on PATH or in the selected virtual environment.")
    report=dict(skill_dir=str(SK),tools=tools,interpreters=envs,selected=chosen,
                python=e.get("path") if not missing else None,models=str(HOME/"models"),
                required=required,missing=missing,ready=ready,setup=steps,
                checked_imports=sorted(checked))
    if a.json:
        print(json.dumps(report,ensure_ascii=True,indent=2))
    else:
        print("skill dir :",SK)
        print("python    :",report["python"] or "No single interpreter satisfies this task.")
        print("models    :",report["models"])
        for key,v in envs.items():
            print(key,v["version"],v["path"],", ".join(k+"="+("yes" if ok else "no") for k,ok in v["ready"].items()))
            for k,why in v.get("import_errors",{}).items():print("  failed",k,why)
        if missing:print("Missing:",", ".join(missing))
        for step in steps:print("  "+step)
    if missing and a.require:sys.exit(1)

if __name__=="__main__":main()

