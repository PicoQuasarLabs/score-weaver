"""Provision ScoreWeaver's CPU runtime. No global installs or shell changes."""
import argparse
import contextlib
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

sys.dont_write_bytecode = True
import doctor
import install_skill as installer
from runtime_paths import HOME, RUNTIME, EXE, enable_media

HERE = Path(__file__).resolve().parent
PY = doctor.venv_python(RUNTIME)

def check_platform(system, machine):
    if system == "darwin" and machine != "arm64":
        raise ValueError("Use native arm64 Python on an Apple Silicon Mac. Intel and Rosetta are unsupported.")


FEATURES = "core,split,url"


def call(*args, capture=False):
    return sp.run([str(a) for a in args], check=True, stdout=sp.PIPE if capture else None,
                  encoding="utf8", errors="replace").stdout


def get_uv():
    found = shutil.which("uv")
    if found:
        return found
    tools = HOME/"bootstrap-uv"
    binary = tools/"bin"/("uv"+EXE)
    if not binary.is_file():
        if tools.exists():
            raise ValueError("Incomplete local uv. Inspect " + str(tools))
        with tempfile.TemporaryDirectory(dir=HOME) as tmp:
            target = Path(tmp)/"tools"
            call(sys.executable, "-I", "-m", "pip", "install", "--disable-pip-version-check", "--index-url", "https://pypi.org/simple",
                 "--only-binary=:all:", "--target", target, "uv==0.12.3")
            candidates = list(target.rglob("uv"+EXE))
            executable = next(f for f in candidates if f.is_file())
            (target/"bin").mkdir(exist_ok=True)
            if executable.parent != target/"bin":
                shutil.copy2(executable, target/"bin"/executable.name)
            target.rename(tools)
    return binary


@contextlib.contextmanager
def exclusive():
    HOME.mkdir(parents=True, exist_ok=True)
    lock = HOME/"setup-120.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Another setup may be running. If interrupted, remove only the empty lock: "+str(lock))
    try:
        yield
    finally:
        lock.rmdir()


def provision(allow_brew=False):
    if os.path.lexists(RUNTIME) and (installer.pointer(RUNTIME) or
            not (RUNTIME/".score-weaver-managed").is_file()):
        raise ValueError("Refusing to modify an unknown runtime: "+str(RUNTIME))
    if PY.is_file() and (RUNTIME/"pyvenv.cfg").is_file():
        try:
            return verify()
        except (OSError, ValueError, sp.CalledProcessError):
            print("Repairing the managed runtime.", flush=True)
    uv = get_uv()
    os.environ.setdefault("UV_HTTP_TIMEOUT","300")
    os.environ.setdefault("UV_SYSTEM_CERTS","true")
    if not RUNTIME.exists():
        call(uv,"venv","--python","3.11",RUNTIME)
        (RUNTIME/".score-weaver-managed").touch()
    if not PY.is_file() or not (RUNTIME/"pyvenv.cfg").is_file():
        raise ValueError("Incomplete runtime. Move it aside before retrying: "+str(RUNTIME))
    pip = [uv,"pip","install","--python",PY]
    call(*pip,"-r",HERE/"requirements-parts.txt","yt-dlp>=2025.1.15")
    enable_media()
    if not all(shutil.which(t) for t in ("ffmpeg","ffprobe")):
        if sys.platform == "darwin":
            brew = Path("/opt/homebrew/bin/brew")
            if not allow_brew or not brew.is_file():
                raise ValueError("Apple Silicon requires native FFmpeg. With Homebrew, retry with --allow-brew.")
            call(brew,"install","ffmpeg")
        else:
            call(*pip,"--only-binary","ffmpeg-binaries-compat","ffmpeg-binaries-compat==1.1.0")
        enable_media()
    for tool in ("ffmpeg","ffprobe"):
        if not shutil.which(tool):
            raise ValueError("No bundled media binaries here. Install FFmpeg and ffprobe on PATH and retry.")
        call(shutil.which(tool),"-version",capture=True)
    cpu = [] if sys.platform == "darwin" else ["--torch-backend","cpu"]
    call(*pip,*cpu,"torch==2.8.0","torchaudio==2.8.0")
    call(*pip,"-r",HERE/"requirements-parts.txt","demucs==4.0.1","soundfile==0.14.0")
    call(uv,"pip","check","--python",PY)
    return verify()


def verify():
    if not PY.is_file():
        raise ValueError("Managed runtime missing. Run bootstrap.py without --check first.")
    for name in ("ffmpeg","ffprobe"):
        call(shutil.which(name) or name, "-version", capture=True)
    result = json.loads(call(PY,"-B",HERE/"doctor.py","--venv",RUNTIME,
                             "--require",FEATURES,"--deep","--json",capture=True))
    if Path(result["python"]) != PY or not all(result["ready"][key] for key in FEATURES.split(",")):
        raise ValueError("The managed interpreter failed verification")
    call(PY,"-I","-B","-m","yt_dlp","--version",capture=True)
    return result["ready"]


def destination(project, upgrade):
    base = (project or Path.home()).expanduser().resolve()
    dst = base/".agents"/"skills"/installer.NAME
    legacy = (base/".codex" if project else Path(os.environ.get("CODEX_HOME") or base/".codex").expanduser().resolve())/"skills"/installer.NAME
    expected = installer.inventory(installer.SK)
    if installer.present(legacy) and legacy != dst and not installer.present(dst):
        dst = legacy
    elif legacy != dst and installer.present(legacy):
        raise ValueError("Two skill copies found. Resolve the duplicate before installing.")
    if dst == installer.SK:
        return dst, False
    if dst.parent.resolve() != dst.parent:
        raise ValueError("Redirected skill directory. Inspect it before proceeding.")
    if installer.present(dst) and not installer.pointer(dst) and installer.belongs(dst):
        try:
            if installer.inventory(dst) == expected:
                return dst, False
        except (SyntaxError,ValueError):
            if not upgrade:
                raise ValueError("Different or incomplete skill. Inspect it before using --upgrade.")
    installer.check_path(dst,installer.SK,upgrade)
    return dst, True


def main(install=False):
    parser = argparse.ArgumentParser(description=__doc__)
    if install:
        parser.add_argument("--project",type=Path,help="Use a project skill directory instead of the user directory")
        parser.add_argument("--upgrade",action="store_true",help="Back up and replace a different recognized installation")
    parser.add_argument("--check",action="store_true",help="Check the managed environment without installing")
    parser.add_argument("--models",action="store_true",help="Preload models after runtime setup")
    parser.add_argument("--allow-brew",action="store_true",help="On Apple Silicon allow Homebrew to install missing FFmpeg")
    args = parser.parse_args()
    try:
        check_platform(sys.platform,platform.machine())
        if args.check and args.models:
            parser.error("--check does not download models")
        dst, change = (destination(args.project,args.upgrade) if install and not args.check
                       else (installer.SK,False))
        if args.check:
            ready = verify()
        else:
            with exclusive():
                ready = provision(args.allow_brew)
                if args.models:
                    call(PY,"-B",HERE/"prefetch.py")
                if change:
                    installer.install(argparse.Namespace(project=None,dest=[dst.parent],target=[],
                        force=args.upgrade,migrate_legacy=False,link=False,dry_run=False))
        print(json.dumps(dict(python=str(PY),ready=ready,skill=str(dst),installed=change,
                              models_checked=args.models)))
    except (OSError,ValueError,RuntimeError,sp.CalledProcessError,StopIteration) as exc:
        parser.exit(1,"ScoreWeaver setup failed. Check the error above and retry the same command. "+str(exc)+"\n")


if __name__ == "__main__":
    main()
