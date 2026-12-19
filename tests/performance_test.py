"""Offline signal and score checks. Run with the managed interpreter."""
import json
import io
import mido
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"score-weaver"/"scripts"))
from align_audio import RATE,compare
import arrange
import media_input
import review
from verify import verify,review_summary
from render_midi import render,open_pitch

class Performance(unittest.TestCase):
    def setUp(self):
        self.base=tempfile.TemporaryDirectory()
        self.addCleanup(self.base.cleanup)
        self.root=Path(self.base.name)
        self.noise=np.random.default_rng(42).normal(size=RATE*10).astype('f')
    def test_gain_polarity_and_offset(self):
        y=np.r_[np.zeros(1500),-self.noise*.06]
        z=compare(self.noise,y,9,1.,radius=.4)
        self.assertEqual(z["matched"],9)
        self.assertEqual(z["status"],"consistent_samples")
        self.assertAlmostEqual(z["offset"],.1875,places=4)
        back=compare(y,self.noise,9,1.,radius=.4)
        self.assertEqual(back["status"],"partial_match")
        self.assertAlmostEqual(back["offset"],-.1875,places=4)
    def test_edit(self):
        x=self.noise
        y=np.r_[x[:RATE*5],x[RATE*5+1000:]]
        z=compare(x,y,15,.6,radius=1.)
        self.assertEqual(z["status"],"check_edits_or_drift")
        self.assertGreater(z["maxDeviationMs"],100)
    def test_ambiguous(self):
        x=np.tile(self.noise[:RATE//2],20)
        z=compare(x,x,7,.6,radius=1.45)
        self.assertEqual(z["matched"],0)
        self.assertEqual(z["status"],"insufficient")
    def test_silence(self):
        for a,b in ((self.noise,self.noise*0),(self.noise*0,self.noise)):
            z=compare(a,b,5,.5,radius=.15)
            self.assertEqual(z["status"],"insufficient")
            self.assertNotIn("offset",z)
    def test_gate(self):
        x=np.zeros(22050*24,dtype=np.float32)
        x[:4410]=1e-5
        x[22050:23050]=.1
        events=[dict(t=0.,d=1.5),dict(t=1.,d=.2)]
        for gain in (1.,.01,2.):
            self.assertEqual(arrange.filter_quiet(events,x*gain,45),events[1:])
        self.assertEqual(arrange.filter_quiet(events,x*0,45),[])
        self.assertEqual(arrange.filter_quiet(events,x,0),events)
    def test_confirmed_windows(self):
        events=[dict(t=t,d=.18,midi=52,strength=.7,review=True) for t in [0.,.9,1.1,1.2,1.6]]
        args=['arrange','sample.wav',str(self.root/'b'),'--solo','--part','line=flute',
              '--active','line=.9:1.2','--active','line=1.55:1.7']
        with patch.object(sys,'argv',args),patch.object(arrange,'audio',return_value=np.ones(32000)),\
             patch.object(arrange,'cached',return_value=None),patch.object(arrange,'pitched',return_value=events):
            arrange.main()
        self.assertTrue(verify(self.root/'b')['has_events'])
        score=json.loads((self.root/'b/line/score.json').read_text('utf8'))
        self.assertEqual(score['part']['outsideRemoved'],2)
        self.assertEqual([e['t'] for e in score['events']],[.9,1.1,1.6])
        self.assertEqual([e['d'] for e in score['events']],[.18,.1,.1])
    def test_review_summary(self):
        notes=[dict(t=i+.1,d=.1,review=i%3!=0,reviewReason="gesture") for i in range(77)]
        r=review_summary(notes,{"quietFilter":{"removed":17},"outsideRemoved":8},77)
        self.assertEqual([r["first"],r["lastEnd"],r["quietRemoved"],r["outsideRemoved"]],[.1,76.2,17,8])
        self.assertEqual(r["reasons"],{"gesture":51})
        self.assertEqual(len(r["flaggedWindows"]),3)
        self.assertTrue(all(a<b<=77 and c<=8 for a,b,c in r["flaggedWindows"]))
        drafts=[dict(t=i,d=.2,review=True) for i in range(40)]
        self.assertNotIn("flaggedWindows",review_summary(drafts,{},40))
        self.assertNotIn("first",review_summary([],{},2))
    def test_synthetic_tones(self):
        import wave
        data=[dict(p=[69],observed=57.),dict(p=[69]),dict(p=[])]
        path=self.root/"tones.wav"
        self.assertEqual(review.synth_bank(data,path),path.name)
        self.assertEqual(data[0]["writtenSlot"],data[1]["writtenSlot"])
        with wave.open(str(path),"rb") as source:
            self.assertEqual(source.getnframes(),2*source.getframerate())
            for expected in [440,220]:
                x=np.frombuffer(source.readframes(source.getframerate()),"<i2")
                self.assertEqual(int(np.argmax(np.abs(np.fft.rfft(x)))),expected)
                self.assertFalse(x[-100:].any())
        with self.assertRaises(FileExistsError):review.synth_bank(data,path)
    def test_observations(self):
        # One pitch per short frame. Events with unknown fundamentals stay out.
        rows=[dict(t=.15,d=.15,p=[p],status="unknown") for p in [57,69,54]]
        rows.append(dict(t=3,d=.2,p=[57],status="unknown"))
        raw=np.sin(np.arange(review.RATE)*2*np.pi*220/review.RATE).astype("f")*.16
        with patch.object(review,"audio",return_value=raw):
            env=review.observe(rows,Path("isolated.wav"),.1)
        self.assertEqual([e["status"] for e in rows],["match","partial","conflict","outside"])
        self.assertEqual(len(env),review.STEP)
        with patch.object(review,"audio",return_value=raw*0):
            rows=[dict(t=.3,d=.1,p=[57],status="unknown")]
            review.observe(rows,Path("isolated.wav"),0)
            self.assertEqual(rows[0]["status"],"weak")
    def test_review_queue(self):
        d=self.root
        part=dict(id="line",instrument="bass",kind="pitched",status="imported",duration=3,score="line/score.json",events=5)
        (d/"line").mkdir()
        arrange.save(d/"ensemble.json",dict(timeUnit="seconds",parts=[part],duration=3))
        arrange.save(d/"line/part.json",part)
        arrange.save(d/part["score"],dict(tuningHighToLow=["G2","D2","A1","E1"],events=[
            dict(t=0,d=.28,n=[[4,0,0]],q="?"),dict(t=.6,d=.1,n=[[4,-1,0]]),
            dict(t=1,d=.2,n=[[4,5,1],[3,5,1]]),dict(t=1.5,d=.4,n=[[4,7,3]],k="slide↓",z=[0,-2,-6]),
            dict(t=2.1,d=.2,n=[],k="fx")]))
        with self.assertRaises(ValueError):review.build(d,"line",offset=1)
        with self.assertRaises(ValueError):review.build(d,"line",reference="../other.wav")
        s=review.build(d,"line",title="</script><img src=x>")
        self.assertEqual(s["counts"],dict(unknown=1,gesture=1,chord=1,unpitched=2))
        self.assertNotIn("<img src=x>",(d/s["html"]).read_text("utf8"))
        self.assertNotIn(str(self.root),(d/s["data"]).read_text("utf8"))
        with self.assertRaises(ValueError):review.build(d,"line")
    def test_midi(self):
        d=self.root
        p=dict(id='g',status='imported',instrument='electricguitar',kind='pitched',duration=2,score='g/score.json',events=4)
        g=d/'g';g.mkdir()
        arrange.save(d/'ensemble.json',dict(parts=[p],duration=2,timeUnit='seconds',timeline='timeline.json'))
        arrange.save(d/'timeline.json',dict(duration=2,measures=[dict(a=0,b=2,n=4,t=[0,.45,.9,1.41,2])],
                     sections=[dict(t=.9,name="副歌")]))
        arrange.save(g/'part.json',p)
        tab=dict(tuningHighToLow=["E♭4","Bb3"],events=[dict(t=.04,d=.21,n=[[1,0,0],[2,3,1]]),
                 dict(t=.45,d=.15,n=[[2,2,1]],z=[0,.5,1.]),dict(t=1.05,d=.1,n=[[2,-1,0]]),
                 dict(t=1.41,d=.17,n=[],k="dip")])
        arrange.save(g/'score.json',tab)
        for seconds in (True,False):
            blob,summary=render(d,part_id='g',seconds=seconds)
            self.assertEqual(summary["clock"],"seconds_only" if seconds else "measured_anchors")
            self.assertEqual(summary["parts"]["g"]["unpitchedGestures"],1)
            mid=mido.MidiFile(file=io.BytesIO(blob),charset='utf8')
            self.assertAlmostEqual(mid.length,2.,places=4)
            now=0;notes=[];bends=[];markers=[]
            for message in mid:
                now+=message.time
                if message.type=="note_on":notes.append((round(now,4),message.note))
                if message.type=="pitchwheel":bends.append(message.pitch)
                if message.type=="marker":markers.append((round(now,4),message.text))
            self.assertEqual(notes,[(.04,63),(.04,61),(.45,60)])
            self.assertEqual(bends[-1],0)
            self.assertGreater(max(bends),600)
            self.assertEqual(markers,[(.9,"副歌")])
        self.assertEqual(render(d,mute_cues=True)[1]["parts"]["g"]["muteCues"],1)
        with self.assertRaises(ValueError):render(d,part_id="unknown")
        tab['events'][0]['d']=.8
        arrange.save(g/'score.json',tab)
        with self.assertRaisesRegex(ValueError,"Overlapping"):render(d)
    def test_pitches(self):
        self.assertEqual([open_pitch(v) for v in ["Ab2","C#4","F♯3",0,"C-1"]],[44,61,54,0,0])
        for v in ["A#","?",-1,128]:
            with self.assertRaises(ValueError):open_pitch(v)
    def test_error_privacy(self):
        for msg in [b"Sign in to confirm",b"HTTP Error 429",b"Unsupported URL",b"HTTP Error 403",b"unknown"]:
            raw=msg+b" https://host.invalid/secret?session=dont-echo"
            result=subprocess.CompletedProcess([],1,b"",raw)
            with patch.object(media_input.subprocess,"run",return_value=result),self.assertRaises(SystemExit) as ctx:
                media_input.run(["fake"],3)
            self.assertNotIn("dont-echo",str(ctx.exception))
            self.assertNotIn("secret",str(ctx.exception))
    def test_decode_required(self):
        result=subprocess.CompletedProcess([],0,b"",b"")
        with patch.object(media_input,"run",return_value={"streams":[{"codec_type":"audio"}]}),\
             patch.object(media_input.shutil,"which",return_value="fake"),\
             patch.object(media_input.subprocess,"run",return_value=result),self.assertRaises(SystemExit):
            media_input.probe(Path("demo.wav"))
    def test_tab(self):
        p=dict(id='g',status='imported',instrument='guitar',kind='pitched',duration=2,score='g/score.json',events=2)
        (self.root/'g').mkdir()
        arrange.save(self.root/'ensemble.json',dict(parts=[p],duration=2,timeUnit="seconds"))
        arrange.save(self.root/'g/part.json',p)
        tab=dict(tuningHighToLow=["E4","B3"],events=[dict(t=0,d=.1,n=[[1,5,2]]),dict(t=.1,d=.2,n=[[1,3,1]],k="h")])
        dest=self.root/p['score']
        arrange.save(dest,tab)
        self.assertEqual(verify(self.root,True)["review"]["g"]["warnings"],1)
        tab["events"][1]["k"]="p"
        arrange.save(dest,tab)
        self.assertEqual(verify(self.root,True)["review"]["g"]["warnings"],0)
        tab["events"][1]["n"].append([1,6,3])
        arrange.save(dest,tab)
        with self.assertRaisesRegex(ValueError,"duplicate string"):verify(self.root)
        tab["events"][1]["n"].pop()
        tab["measures"]=[dict(a=0,b=1,t=[0,.9,.6])]
        arrange.save(dest,tab)
        with self.assertRaisesRegex(ValueError,"beat times"):verify(self.root)

if __name__=="__main__":unittest.main(verbosity=2)
