"""Offline bootstrap tests. Run with python -B tests/setup_test.py."""
from pathlib import Path
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"score-weaver"/"scripts"))
import bootstrap as b
import runtime_paths as paths


class Setup(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="ScoreWeaver 安装 ")
        self.addCleanup(t.cleanup)
        self.root = Path(t.name).resolve()
        self.dst = self.root/".claude/skills/score-weaver"
        self.cache = self.root/"cache"
        self.runtime = self.cache/"runtime-120"
        for key,value in (("HOME",self.cache),("RUNTIME",self.runtime),("PY",b.doctor.venv_python(self.runtime))):
            p = patch.object(b,key,value)
            p.start()
            self.addCleanup(p.stop)

    def run_setup(self,*flags):
        with patch.object(sys,"argv",["install.py","--project",str(self.root),*flags]), \
                contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            b.main(install=True)

    def test_platform_profiles(self):
        b.check_platform("darwin","arm64")
        b.check_platform("win32","AMD64")
        with self.assertRaises(ValueError):
            b.check_platform("darwin","x86_64")

    def test_install_twice(self):
        with patch.object(b,"provision",return_value={}):
            self.run_setup()
            before = self.dst.stat().st_mtime_ns
            self.run_setup()
            self.assertEqual(before,self.dst.stat().st_mtime_ns)
            self.assertEqual(b.installer.inventory(self.dst),b.installer.inventory(b.installer.SK))

    def test_copy_only_after_verified(self):
        with patch.object(b,"provision",side_effect=ValueError("dependency failed")),self.assertRaises(SystemExit):
            self.run_setup()
        self.assertFalse(self.dst.exists())
        self.assertFalse((self.cache/"setup-120.lock").exists())

    def test_model_failure_before_publication(self):
        with patch.object(b,"provision",return_value={}),patch.object(b,"call",side_effect=OSError()),self.assertRaises(SystemExit):
            self.run_setup("--models")
        self.assertFalse(self.dst.exists())

    def test_upgrade_backup(self):
        shutil.copytree(b.installer.SK,self.dst)
        (self.dst/"scripts/bootstrap.py").unlink()
        with self.assertRaises(ValueError):
            b.destination(self.root,False)
        with patch.object(b,"provision",return_value={}):
            self.run_setup("--upgrade")
        self.assertTrue((self.dst/"scripts/bootstrap.py").is_file())
        self.assertEqual(len(list((self.root/".claude/.score-weaver-backups").glob("*/score-weaver"))),1)

    def test_identical_copy(self):
        shutil.copytree(b.installer.SK,self.dst)
        self.assertEqual(b.destination(self.root,False),(self.dst,False))

    def test_user_scope(self):
        home,config = self.root/"home",self.root/"config"
        with patch.dict(os.environ,HOME=str(home),USERPROFILE=str(home),CLAUDE_CONFIG_DIR=str(config)):
            self.assertEqual(b.destination(None,False),(config/"skills/score-weaver",True))
            del os.environ["CLAUDE_CONFIG_DIR"]
            self.assertEqual(b.destination(None,False),(home/".claude/skills/score-weaver",True))
        self.assertFalse(home.exists() or config.exists())

    def test_unrelated_directory(self):
        self.dst.mkdir(parents=True)
        with self.assertRaises(ValueError):
            b.destination(self.root,True)

    def test_lock(self):
        with b.exclusive():
            with self.assertRaises(ValueError),b.exclusive():
                self.fail()

    def test_unmanaged_runtime(self):
        self.runtime.mkdir(parents=True)
        with self.assertRaises(ValueError):
            b.provision()

    def test_cached_runtime_needs_no_network(self):
        b.PY.parent.mkdir(parents=True)
        for f in [b.PY,self.runtime/"pyvenv.cfg",self.runtime/".score-weaver-managed"]:
            f.touch()
        with patch.object(b,"verify",return_value={"core":True}),patch.object(b,"get_uv",side_effect=AssertionError):
            self.assertTrue(b.provision()["core"])

    def test_path_is_process_local(self):
        folder = self.runtime/("Lib/site-packages" if os.name=="nt" else "lib/python3.11/site-packages")/"ffmpeg_binaries/binaries/bin"
        folder.mkdir(parents=True)
        with patch.object(paths,"RUNTIME",self.runtime),patch.object(sys,"platform","win32"),patch.dict(os.environ,PATH="old"):
            (folder/("ffmpeg"+paths.EXE)).touch()
            paths.enable_media()
            self.assertEqual(os.environ["PATH"],"old")
            (folder/("ffprobe"+paths.EXE)).touch()
            paths.enable_media()
            paths.enable_media()
            self.assertEqual(os.environ["PATH"],str(folder)+os.pathsep+"old")


if __name__=="__main__":
    unittest.main()
