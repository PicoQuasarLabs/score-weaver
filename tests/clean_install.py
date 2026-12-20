"""Exercise installation in a temporary project without touching a real skill directory."""
from pathlib import Path
import json
import os
import platform
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(list(map(str,args)),cwd=repo,check=True)


with tempfile.TemporaryDirectory(prefix="sw-check-") as tmp:
    root = Path(tmp).resolve()
    project = root/"project"
    os.environ.update(SCORE_WEAVER_CACHE=str(root/"runtime"), UV_CACHE_DIR=str(root/"uv"),
                      PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    print(sys.platform, platform.machine(),flush=True)
    run(sys.executable,"-B","install.py","--project",project,"--allow-brew")
    sk = project/".claude/skills/score-weaver"
    assert (sk/"SKILL.md").is_file()
    cmd = [sys.executable,"-B",str(sk/"scripts/bootstrap.py"),"--check"]
    report = json.loads(subprocess.check_output(cmd).splitlines()[-1])
    python = report["python"]
    assert report["ready"] == dict(core=True,url=True,split=True)
    run(python,"-B","tests/setup_test.py")
    run(python,"-B","tests/performance_test.py")
    run(python,"-B","tests/review_test.py",sk)
    run(python,"-B","tests/regress.py",sk)
    run(python,"-B","install.py","--project",project,"--models")
    run(python,"-B","tests/smoke.py",sk)
