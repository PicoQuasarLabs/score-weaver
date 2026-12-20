"""ScoreWeaver offline regression checks. Run with: python -B regress.py PATH/score-weaver"""
import sys, os, json, tempfile, shutil, subprocess as sp, argparse, unittest, zipfile, re, hashlib
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

sys.dont_write_bytecode=True
S=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(S/'scripts'))
import install_skill as ins, doctor
from verify import verify

def run(*args, fail=False, env=None):
    r=sp.run([sys.executable,'-B',*map(str,args)],capture_output=True,text=True,encoding='utf8',timeout=60,env=env)
    if (r.returncode!=0)!=fail:raise AssertionError((r.returncode,r.stdout,r.stderr))
    return r.stdout+r.stderr

class Paths(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='SW 测试 ')
        self.addCleanup(t.cleanup)
        self.tmp=Path(t.name).resolve()
        self.src=self.tmp/'release'/ins.NAME
        shutil.copytree(S,self.src)
        self.project=self.tmp/'新 Project'
        self.a=self.project/'.agents/skills'/ins.NAME
        self.c=self.project/'.claude/skills'/ins.NAME
        self.old=self.project/'.codex/skills'/ins.NAME
        self.argv=['--project',self.project]
    def cli(self,*args,fail=False):
        return run(self.src/'scripts/install_skill.py',*self.argv,*args,fail=fail)
    def codex(self,*args,**opts):return self.cli('--target','codex',*args,**opts)
    def newer(self):
        f=self.src/'references/hosts.md'
        f.write_text(f.read_text('utf8')+'\nnew','utf8')
    def test_no_target(self):
        self.cli(fail=True)
    def test_dry(self):
        self.cli('--target','all','--dry-run')
        self.assertFalse(self.project.exists())
    def test_all_is_codex_only(self):
        self.cli('--target','all','--target','agents')
        self.assertEqual([p.name for p in self.project.iterdir()],['.agents'])
        self.assertEqual(ins.inventory(self.a),ins.inventory(self.src))
    def test_claude_target_rejected(self):
        self.assertIn('usage',self.cli('--target','claude',fail=True))
        self.assertFalse(self.project.exists())
    def test_claude_dest_rejected(self):
        cfg=self.tmp/'custom config'
        env=dict(os.environ,CLAUDE_CONFIG_DIR=str(cfg))
        for root in (self.c.parent,self.project/'.CLAUDE/Skills',cfg/'skills'):
            error=run(self.src/'scripts/install_skill.py','--dest',root,'--force',fail=True,env=env)
            self.assertIn('Claude Code skills directory',error)
            self.assertFalse(root.exists())
    def test_claude_copy_untouched(self):
        shutil.copytree(S,self.c)
        self.newer()
        self.cli('--target','all','--force')
        self.assertEqual(ins.inventory(self.c),ins.inventory(S))
        self.assertEqual(ins.inventory(self.a),ins.inventory(self.src))
    def test_dest_renamed_source(self):
        alt=self.tmp/'download-111'
        shutil.copytree(S,alt)
        run(alt/'scripts/install_skill.py','--dest',self.project)
        self.assertTrue((self.project/'score-weaver/SKILL.md').is_file())
    def test_no_force(self):
        self.codex()
        old=ins.inventory(self.a)
        self.newer()
        self.codex(fail=True)
        self.assertEqual(old,ins.inventory(self.a))
    def test_reject_unrelated(self):
        self.a.mkdir(parents=True)
        keep=self.a/'SKILL.md'
        keep.write_text('---\nname: other\n---\n','utf8')
        self.codex('--force',fail=True)
        self.assertIn('other',keep.read_text('utf8'))
    def test_reject_nested(self):
        self.cli('--dest',self.src/'projects','--dry-run',fail=True)
        self.assertFalse((self.src/'projects').exists())
    def test_reject_impostor(self):
        self.a.mkdir(parents=True)
        (self.a/'SKILL.md').write_text('---\nname: score-weaver\n---\n','utf8')
        (self.a/'keep.txt').write_text('keep')
        self.codex('--force','--dry-run',fail=True)
        self.assertEqual((self.a/'keep.txt').read_text(),'keep')
    def test_reject_ancestor(self):
        inner=self.src/'nested'/ins.NAME
        shutil.copytree(S,inner)
        run(inner/'scripts/install_skill.py','--dest',self.src.parent,'--force','--dry-run',fail=True)
    def test_noop_source(self):
        self.assertIn('skip',self.cli('--dest',self.src.parent,'--force'))
    def test_migration(self):
        shutil.copytree(S,self.old)
        old=ins.inventory(self.old)
        self.newer()
        self.cli('--target','codex','--force',fail=True)
        self.cli('--target','codex','--force','--migrate-legacy')
        self.assertFalse(self.old.exists())
        self.assertEqual(ins.inventory(self.a),ins.inventory(self.src))
        copies=list((self.project/'.codex/.score-weaver-backups').glob('*/score-weaver'))
        self.assertEqual(1,len(copies))
        self.assertEqual(old,ins.inventory(copies[0]))
    def test_no_unrequested_migration(self):
        shutil.copytree(S,self.old)
        self.codex(fail=True)
        self.assertTrue(self.old.is_dir() and not self.a.exists())
    def test_link_to_copy(self):
        self.codex('--link')
        self.assertTrue(ins.pointer(self.a))
        self.assertEqual(self.a.resolve(),self.src)
        before=ins.inventory(self.src)
        self.codex('--force')
        self.assertFalse(ins.pointer(self.a))
        self.assertEqual(ins.inventory(self.src),before)
        self.assertEqual(ins.inventory(self.a),before)
    def test_link_ancestor(self):
        local=self.tmp/'linked'
        ins.make_link(self.src,local)
        self.cli('--dest',local/'nested',fail=True)
        self.assertFalse((self.src/'nested').exists())
    def test_missing_file(self):
        self.codex()
        (self.src/'scripts/doctor.py').unlink()
        self.codex('--force',fail=True)
        self.assertEqual(ins.inventory(self.a),ins.inventory(S))
    def test_corrupt_source(self):
        self.codex()
        (self.src/'scripts/doctor.py').write_text('def broken(')
        self.codex('--force',fail=True)
        self.assertEqual(ins.inventory(self.a),ins.inventory(S))
    def test_mid_install_rollback(self):
        extra=self.tmp/'extra'
        self.cli('--target','all','--dest',extra)
        self.newer()
        orig=ins.rename
        def fail_second(src,dst):
            if dst==extra/ins.NAME and src.parent.name.startswith('.sw-stage-'):
                raise OSError("simulated rename failure")
            orig(src,dst)
        args=argparse.Namespace(project=self.project,dest=[extra],target=['all'],force=True,migrate_legacy=False,dry_run=False,link=False)
        with patch.object(ins,'SK',self.src),patch.object(ins,'rename',fail_second):
            with self.assertRaisesRegex(OSError,'simulated'):
                ins.install(args)
        for f in [self.a,extra/ins.NAME]:
            self.assertEqual(ins.inventory(f),ins.inventory(S))
        self.assertFalse(list(self.tmp.rglob('.sw-stage-*')))
    def test_corrupt_postflight_rollback(self):
        self.codex()
        self.newer()
        real=ins.inventory
        def broken(path):
            if path==self.a:return {}
            return real(path)
        a=argparse.Namespace(project=self.project,dest=[],target=['codex'],force=True,migrate_legacy=False,dry_run=False,link=False)
        with patch.object(ins,'SK',self.src),patch.object(ins,'inventory',broken):
            with self.assertRaises(ValueError):ins.install(a)
        self.assertEqual(ins.inventory(self.a),real(S))

class Doctor(unittest.TestCase):
    def e(self,extra=(),version='3.11.15',tools=None):
        d=dict(version=version,modules=dict.fromkeys(doctor.CORE+tuple(extra),True))
        d["ready"]=doctor.capabilities(d,tools or dict(ffmpeg='yes',ffprobe='yes',**{'yt-dlp':None}))
        return d
    def test_priority(self):
        envs={'venv':self.e(),'current':self.e(doctor.SPLIT+('yt_dlp',))}
        self.assertEqual(doctor.choose(envs,['core','split','url']),'current')
    def test_no_cross_env_union(self):
        envs={'venv':self.e(('yt_dlp',)),'current':self.e(doctor.SPLIT)}
        chosen=doctor.choose(envs,['core','split','url'])
        self.assertFalse(all(envs[chosen]['ready'].values()))
        self.assertEqual(doctor.choose(envs,['url']),'venv')
        self.assertEqual(doctor.choose(envs,['split']),'current')
    def test_missing_ffmpeg(self):
        data=self.e(doctor.SPLIT,tools={'ffmpeg':None,'ffprobe':'yes','yt-dlp':'yes'})
        self.assertEqual(data['ready'],dict(core=False,split=False,url=True))
    def test_unknown(self):
        run(S/'scripts/doctor.py','--require','other',fail=True)
    def test_missing_tools(self):
        with tempfile.TemporaryDirectory() as td:
            env=dict(os.environ,PATH=td,SCORE_WEAVER_CACHE=td)
            # PATH alone cannot hide an installed Homebrew fallback on Apple Silicon.
            probe = ("import sys;sys.path.insert(0,sys.argv.pop(1));import doctor;"
                     "doctor.shutil.which=lambda name:None;doctor.main()")
            r=json.loads(run('-c',probe,S/'scripts','--require','core,url','--json',env=env,fail=True))
            self.assertEqual(r['missing'],['core','url'])
            self.assertIsNone(r['python'])
            self.assertTrue(r['setup'])
    def test_failed_import(self):
        e=self.e(doctor.SPLIT)
        e['path']='simulated'
        with patch.object(doctor.subprocess,'run',return_value=sp.CompletedProcess([],1,b'',b'import failed')):
            doctor.deep_check(e,{},['core'])
        self.assertFalse(e['ready']['split'])
        self.assertIn('core',e['import_errors'])

class Cache(unittest.TestCase):
    def test_download(self):
        import detect_parts as dp
        with tempfile.TemporaryDirectory() as td:
            raw=b'verified model'
            url='https://example.invalid/a.onnx'
            digest=hashlib.sha256(raw).hexdigest()
            gate=Barrier(4)
            def writer(url):
                gate.wait(8)
                return raw
            with patch.object(dp,'download',side_effect=writer):
                with ThreadPoolExecutor(4) as pool:
                    files=list(pool.map(lambda n:dp.cached(td,url,digest),range(4)))
            self.assertEqual(len(set(files)),1)
            self.assertEqual(files[0].read_bytes(),raw)
            self.assertEqual(len(list(Path(td).iterdir())),1)
            with patch.object(dp,'download',side_effect=AssertionError):
                self.assertEqual(dp.cached(td,url,digest),files[0])
    def test_peer_publishes_while_windows_locks_cache(self):
        import detect_parts as dp
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/'shared.onnx'
            raw=b'verified model'
            url='https://example.invalid/shared.onnx'
            digest=hashlib.sha256(raw).hexdigest()
            blocked=[]
            read=Path.read_bytes

            def competing_writer(staged,dest):
                self.assertEqual(dest,target)
                self.assertFalse(target.exists(), 'must reuse a verified peer file')
                target.write_bytes(raw)
                raise PermissionError('concurrent replace')

            def transient_read(path):
                if path==target and path.exists() and not blocked:
                    blocked.append(path)
                    raise PermissionError('sharing violation on verification')
                return read(path)

            with patch.object(dp,'download',return_value=raw) as fetch, \
                    patch.object(Path,'replace',competing_writer), \
                    patch.object(Path,'read_bytes',transient_read):
                self.assertEqual(dp.cached(td,url,digest),target)
            fetch.assert_called_once_with(url)
            self.assertEqual(blocked,[target])
            self.assertEqual(target.read_bytes(),raw)
            self.assertEqual(list(Path(td).iterdir()),[target])

    def test_locked_cache_hit_stays_offline(self):
        import detect_parts as dp
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/'existing.onnx'
            raw=b'existing model'
            target.write_bytes(raw)
            with patch.object(dp,'download',side_effect=AssertionError('unnecessary fetch')), \
                    patch.object(Path,'read_bytes',side_effect=[PermissionError('busy'),raw]):
                result=dp.cached(td,'https://example.invalid/existing.onnx',hashlib.sha256(raw).hexdigest())
            self.assertEqual(result,target)

    def test_permanent_replace_error_preserves_old_file(self):
        import detect_parts as dp
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/'locked.onnx'
            target.write_bytes(b'old')
            raw=b'replacement'
            with patch.object(dp,'download',return_value=raw) as fetch, \
                    patch.object(Path,'replace',side_effect=PermissionError('read-only')) as replace, \
                    patch('time.sleep'):
                with self.assertRaisesRegex(PermissionError,'read-only'):
                    dp.cached(td,'https://example.invalid/locked.onnx',hashlib.sha256(raw).hexdigest())
            self.assertLessEqual(replace.call_count,6)
            fetch.assert_called_once()
            self.assertEqual(target.read_bytes(),b'old')
            self.assertEqual(list(Path(td).iterdir()),[target])

    def test_corrupt(self):
        import detect_parts as dp
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/'b.onnx'
            target.write_bytes(b'old')
            url='https://example.invalid/b.onnx'
            digest=hashlib.sha256(b'good').hexdigest()
            with patch.object(dp,'download',return_value=b'bad'):
                with self.assertRaises(ValueError):dp.cached(td,url,digest)
                self.assertEqual(target.read_bytes(),b'old')
            with patch.object(dp,'download',return_value=b'good'):
                self.assertEqual(dp.cached(td,url,digest).read_bytes(),b'good')
    def test_curl_fallback(self):
        import detect_parts as dp
        with patch.object(dp.urllib.request,'urlopen',side_effect=OSError('network')),patch.object(dp.shutil,'which',return_value="curl"),patch.object(dp.subprocess,'run',return_value=sp.CompletedProcess([],0,b'content',b'')):
            self.assertEqual(dp.download('https://example.invalid/model'),b'content')

if __name__=='__main__':unittest.main(verbosity=2)

