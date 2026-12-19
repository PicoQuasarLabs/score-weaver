"""Offline tests for physical and acoustic evidence. Uses synthetic notes only."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

SK = Path(sys.argv.pop(1)).resolve() if __name__ == "__main__" and len(sys.argv) > 1 and not sys.argv[1].startswith("-") else Path(__file__).resolve().parents[1]/"score-weaver"
sys.path.insert(0, str(SK/"scripts"))
import arrange
from fretted import annotate, positions, profile, scan, tab_positions
import hand_frames
import harmony
from review import build, inventory
from revisions import compare
from verify import verify


def note(t, pitch, d=.15):
    return dict(t=t, d=d, midi=pitch, review=True, strength=.8)


def tab(t, pairs, key="", d=.3, **extra):
    return dict(t=t, d=d, n=[list(p) for p in pairs], k=key, **extra)


def window(**changes):
    return dict(dict(start=.1, end=.9, minFret=5, maxFret=9, source="video", frames=[.2,.4]), **changes)


class Placement(unittest.TestCase):
    def test_nonstandard_and_capo(self):
        opens, limit = profile(dict(openMidiFromString1=[69,66,62,69], maxFret=15),
                               dict(tuningHighToLow=["A4","F#4","D4","A4"]))
        self.assertEqual(opens, [69,66,62,69])
        events = [note(0,69), note(0,69)]
        tab_positions(events, opens, limit, [window(start=0,minFret=0,maxFret=0)])
        self.assertEqual({e["suggestedPosition"]["string"] for e in events}, {1,4})
        self.assertTrue(all(e["suggestedPosition"]["fret"] == 0 for e in events))

    def test_inconsistent_profile(self):
        for part in [dict(openMidiFromString1=[40]), dict(maxFret=True), dict(openMidiFromString1=["F2"])]:
            with self.assertRaises(ValueError):
                profile(part, dict(tuningHighToLow=["F2"]))

    def test_time_and_string_constraints(self):
        events = [note(.1,52), note(.4,54), note(.9,49)]
        tab_positions(events, [50,45,40], 12, [window(strings=[2])])
        self.assertEqual([e["suggestedPosition"]["fret"] for e in events[:2]], [7,9])
        self.assertIn("suggestedPosition", events[-1])
        self.assertEqual([e["midi"] for e in events], [52,54,49])

    def test_held_strings_and_strums(self):
        opens = [64,59,55,50,45]
        events = [note(0,63,.62), note(.2,65,.3), note(.208,61,.3), note(.208,56,.3)]
        before = deepcopy(events)
        tab_positions(events,opens,17)
        self.assertEqual(len({e["suggestedPosition"]["string"] for e in events}), 4)
        for a,b in zip(before, events):
            p = b.pop("suggestedPosition")
            self.assertEqual(opens[p["string"]-1]+p["fret"], a["midi"])
            self.assertEqual(a,b)

    def test_open_pedal(self):
        events = [note(.1,28,.65), note(.2,47), note(.5,49)]
        tab_positions(events,[43,38,33,28],17,[window(strings=[3], minFret=12,maxFret=16,allowOpen=True)])
        self.assertEqual([e["suggestedPosition"]["fret"] for e in events],[0,14,16])

    def test_unavailable_keeps_notes(self):
        events = [note(.12,47), note(.13,48), note(.45,43), note(.9,99)]
        tab_positions(events, [40], 12, [window()])
        self.assertEqual(sum(e.get("positionIssue")=="occupied" for e in events), 1)
        self.assertEqual(events[2]["positionIssue"],"outside_window")
        self.assertTrue(events[3]["rangeWarning"])
        self.assertEqual(len(events),4)

    def test_windows_reject_invalid_or_private_fields(self):
        for change in [dict(start=-1),dict(start=.8,end=.7),dict(end=3),dict(minFret=15),
                       dict(source="unknown"),dict(strings=[2,2]),dict(strings=[3]),dict(strings=[]),
                       dict(allowOpen="yes"),dict(frames=[]),dict(frames=[.9]),dict(end=float("nan")),
                       dict(path="unexpected"),dict(maxFret=True)]:
            with self.subTest(change=change),self.assertRaises(ValueError):
                positions({"windows":[window(**change)]},[57,50],12,2)
        with self.assertRaises(ValueError):
            positions({"windows":[window(),window()]},[57,50],12,2)

    def test_review_preserves_import_and_empty_alternatives(self):
        events=[tab(.2,[(1,2,2)]), tab(.6,[(1,1,1)])]
        rows=inventory({"kind":"pitched"},dict(events=events,tuningHighToLow=[50,45]))
        original=deepcopy(events)
        annotate(rows,events,[50,45],15,[window()])
        self.assertEqual(rows[0]["alternativeTab"],[[2,7]])
        self.assertEqual(rows[1]["alternativeTab"],[[2,6]])
        self.assertEqual(events,original)
        rows=inventory({"kind":"pitched"},dict(events=events,tuningHighToLow=[50,45]))
        annotate(rows,events,[50,45],15,[window(strings=[1])])
        self.assertNotIn("alternativeTab",rows[0])
        self.assertEqual(rows[0]["alternativeIssue"],"outside_window")

    def test_no_collision_with_existing_valid_note(self):
        events=[tab(.2,[(1,2),(2,5)])]
        rows=inventory({"kind":"pitched"},dict(events=events,tuningHighToLow=[50,45]))
        annotate(rows,events,[50,45],15,[window()])
        self.assertNotIn("alternativeTab",rows[0])
        self.assertEqual(rows[0]["alternativeIssue"],"occupied")

    def test_technique_cues_are_not_prohibitions(self):
        events=[tab(0,[(2,2,3)],d=.1),tab(.1,[(2,3,1)],"h",d=.1),
                tab(.21,[(1,13)],d=.1), tab(.33,[(1,2)],"slide",d=.1),
                tab(.52,[(1,0)],"pinch",d=.04), tab(.58,[(1,0)],d=.1),
                tab(1.,[(1,1),(2,9)])]
        warnings=scan(events)
        for i,k in [(1,"finger_order"),(2,"fast_shift"),(4,"open_gesture"),(5,"rapid_repeat"),(6,"wide_grip")]:
            self.assertIn(k,warnings[i])
        self.assertNotIn(3,warnings)
        self.assertNotIn("open_gesture",scan([tab(0,[(1,0)],"natural")]).get(0,[]))

    def test_sample_even_playable_options(self):
        events=[tab(t,[(1,1)]) for t in (.2,1.,7.,8.,15.)]
        rows=inventory({"kind":"pitched"},dict(events=events,tuningHighToLow=[60,55]))
        annotate(rows,events,[60,55],15)
        self.assertEqual([r["t"] for r in rows if r.get("samplePosition")],[.2,7.,15.])
        self.assertFalse(any("checks" in r for r in rows))


def synth(sounds, seconds=2.):
    y=np.zeros(round(harmony.RATE*seconds),dtype="f")
    for t,d,notes in sounds:
        start=round(t*harmony.RATE)
        clock=np.arange(round(d*harmony.RATE))/harmony.RATE
        for p in notes:
            hz=440*2**((p-69)/12)
            y[start:start+len(clock)]+=.12*np.sin(2*np.pi*hz*clock)
    return y


class Acoustic(unittest.TestCase):
    def prepare(self,delta=2,ending=None,extra=(),start=.95,offset=0.,base=(71,65,61)):
        events=[tab(.12,[(1,4),(2,5),(3,6)]),*extra,
                ending if ending is not None else tab(.95,[(4,1)],"pinch")]
        for i,e in enumerate(events):
            e["id"]=f"a-{4*i+3}"
        rows=inventory({"kind":"pitched"},dict(events=events,tuningHighToLow=[67,60,55,48]))
        sound=synth([(.12+offset,.3,base),(start+offset,.3,[p+delta for p in base])])
        return rows,sound

    def test_restore_moving_shape(self):
        for delta in (-3,1,2,4):
            rows,x=self.prepare(delta,extra=[tab(.52,[(4,0)]),tab(.84,[(1,-1)],d=.055)])
            stats=harmony.compare(list(harmony.attacks(rows)),x,limit=12)
            cue=rows[-1]["voicing"]
            self.assertEqual((cue["fromId"],cue["shift"]),("a-3",delta))
            self.assertEqual(cue["tab"],[[1,4+delta],[2,5+delta],[3,6+delta]])
            self.assertEqual(rows[-1]["status"],"gesture")
            self.assertEqual(stats["candidates"],1)
            self.assertNotIn("mixPitches",cue)

    def test_incomplete_same_chord(self):
        rows,x=self.prepare(0,ending=tab(.95,[(1,4),(3,6)]))
        harmony.compare(list(harmony.attacks(rows)),x)
        self.assertEqual(rows[-1]["checks"],["missing_voice"])
        self.assertEqual(rows[-1]["voicing"]["shift"],0)

    def test_already_complete(self):
        rows,x=self.prepare(2,ending=tab(.95,[(1,6),(2,7),(3,8)]))
        self.assertFalse(harmony.compare(list(harmony.attacks(rows)),x)["candidates"])
        self.assertEqual(rows[-1]["supportedPitches"],[63,67,73])

    def test_short_and_outside(self):
        for d,offset in [(.04,0),(.2,3),(.12,-1.5)]:
            rows,x=self.prepare(ending=tab(.95,[(2,1)],d=d))
            stats=harmony.compare(list(harmony.attacks(rows)),x,offset)
            self.assertGreater(stats["limited"],0)
            self.assertNotIn("voicing",rows[-1])

    def test_piano_and_rolled_attack(self):
        events=[note(.1+i*.009,p) for i,p in enumerate([60,64,69])]+[note(.9,43)]
        rows=inventory({"kind":"pitched"},dict(events=events))
        x=synth([(.1,.2,[60,64,69]),(.9,.2,[61,65,70])])
        harmony.compare(list(harmony.attacks(rows)),x)
        self.assertEqual([r["status"] for r in rows[:3]],["chord"]*3)
        self.assertNotIn("tab",rows[-1]["voicing"])
        self.assertEqual(rows[-1]["voicing"]["pitches"],[61,65,70])

    def test_no_prior_template(self):
        rows,x=self.prepare()
        stats=harmony.compare(list(harmony.attacks(rows[-1:])),x)
        self.assertEqual(stats["candidates"],1)
        self.assertIn("multiple_peaks",rows[-1]["checks"])
        self.assertNotIn("tab",rows[-1]["voicing"])

    def test_harmonics_are_not_a_shifted_chord(self):
        # A single 110 Hz tone, including a missing fundamental case.
        for tones in [[45,57,64,69],[57,64,69]]:
            events=[note(.1,p) for p in [55,62,67]]+[note(.95,45,.3)]
            rows=inventory({"kind":"pitched"},dict(events=events))
            sound=synth([(.95,.3,tones)])
            self.assertEqual(harmony.compare(list(harmony.attacks(rows)),sound)["candidates"],0)

    def test_power_chord_is_ambiguous_without_root(self):
        events=[note(.1,p) for p in [55,62,67]]+[note(.95,48,.3)]
        rows=inventory({"kind":"pitched"},dict(events=events))
        sound=synth([(.95,.3,[57,64,69])])
        stats=harmony.compare(list(harmony.attacks(rows)),sound)
        self.assertEqual(stats["candidates"],0)
        self.assertEqual(stats["harmonicQuestions"],1)
        self.assertEqual(rows[-1]["harmonicQuestion"]["shift"],2)
        self.assertNotIn("voicing",rows[-1])
        # A score label alone is not acoustic evidence for that lower fundamental.
        events[-1]["midi"]=45
        rows=inventory({"kind":"pitched"},dict(events=events))
        self.assertEqual(harmony.compare(list(harmony.attacks(rows)),sound)["harmonicQuestions"],1)
        # With an audible lower fundamental, the single series explains all peaks.
        rows=inventory({"kind":"pitched"},dict(events=events))
        sound=synth([(.95,.3,[45,57,64,69])])
        stats=harmony.compare(list(harmony.attacks(rows)),sound)
        self.assertEqual(stats["harmonicQuestions"],0)

    def test_previous_attack_needs_tail_check(self):
        rows,x=self.prepare()
        rows.append(dict(t=1.24,d=.21,p=[45],status="unknown",id="after",i=len(rows)))
        measured=harmony.sample(x,.95,.225)
        with patch.object(harmony,"sample",side_effect=[None,measured,measured]):
            stats=harmony.compare(list(harmony.attacks(rows)),x)
        self.assertEqual(stats["candidates"],1)
        self.assertEqual(stats["possibleTails"],1)
        self.assertIn("tail_or_attack",rows[-1]["checks"])
        self.assertNotIn("voicing",rows[-1])

    def test_sustained_chord_not_reattacked(self):
        rows,_=self.prepare()
        x=synth([(.55,.9,[73,67,63])])
        self.assertEqual(harmony.compare(list(harmony.attacks(rows)),x)["candidates"],0)

    def test_noncoincident_peaks_silence_and_noise(self):
        for x in [np.zeros(32000),np.random.default_rng(85).normal(size=32000)*.01,
                  synth([(.95,.067,[73]),(1.02,.065,[67]),(1.09,.07,[63])])]:
            rows,_=self.prepare()
            self.assertEqual(harmony.compare(list(harmony.attacks(rows)),x)["candidates"],0)

    def test_mix_and_signed_offsets(self):
        rows,x=self.prepare(offset=.18)
        _,y=self.prepare(offset=-.07)
        stats=harmony.compare(list(harmony.attacks(rows)),x,.18,y,-.07)
        self.assertEqual(stats["mixSupported"],1)
        self.assertEqual(rows[-1]["voicing"]["mixPitches"],[63,67,73])
        rows,_=self.prepare()
        stats=harmony.compare(list(harmony.attacks(rows)),x,.18,np.zeros_like(y))
        self.assertEqual(stats["mixSupported"],0)
        self.assertEqual(rows[-1]["voicing"]["mixPitches"],[])

    def test_weak_repeat_never_copies_an_answer(self):
        rows=[];sounds=[]
        for j in range(3):
            pair,_=self.prepare()
            for r in pair:
                r.update(t=r["t"]+2*j,i=len(rows),id=str(len(rows)))
                rows.append(r)
            if j<2:sounds.append((.95+2*j,.3,[73,67,63]))
        groups=list(harmony.attacks(rows))
        harmony.compare(groups,synth(sounds,6))
        harmony.link_endings(groups)
        self.assertEqual(rows[-1]["checks"],["similar_ending"])
        self.assertNotIn("voicing",rows[-1])


class Bundle(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.chord=dict(tuningHighToLow=[67,60,55,48],
                        events=[tab(.12,[(1,4),(2,5),(3,6)],id="old-a"),
                                tab(.95,[(4,1)],"pinch",id="old-c")])
        self.part=dict(id="take",instrument="fretted",kind="pitched",timeUnit="seconds",duration=2,
                       status="imported",score="take/score.json",events=2,maxFret=17)

    def bundle(self, name="original", score=None, part=None):
        root=self.base/name
        (root/"take").mkdir(parents=True)
        info=part or self.part
        arrange.save(root/"take/score.json",score or self.chord)
        arrange.save(root/"take/part.json",info)
        arrange.save(root/"ensemble.json",dict(parts=[info],timeUnit="seconds",duration=2))
        return root

    def test_revision_controls(self):
        base=self.bundle()
        edited=deepcopy(self.chord)
        edited["events"][-1].update(n=[[4,1,2]])
        edited["events"][0].update(n=[[2,11],[3,10],[4,13]])
        new=self.bundle("new",edited)
        diff=verify(new,True,base,"take",True)["revisions"]["take"]
        self.assertEqual(diff["counts"],{"samePitchNewPosition":1,"fingerChanged":1})
        self.assertEqual(diff["examples"]["samePitchNewPosition"],["old-a"])
        edited["events"].pop(0)
        edited["events"][0].update(t=1.,k="",n=[[1,6],[2,7],[3,8]])
        other=self.bundle("other",edited,dict(self.part,events=1))
        changes=verify(other,against=base)["revisions"]["take"]
        self.assertEqual(changes["counts"],dict(removed=1,timingChanged=1,gestureChanged=1,pitchChanged=1))
        with self.assertRaisesRegex(ValueError,"exceeds"):verify(other,against=base,positions_only=True)
        with self.assertRaises(ValueError):verify(other,positions_only=True)

    def test_id_and_unison(self):
        altered=deepcopy(self.chord)
        altered["events"][1].pop("id")
        with self.assertRaisesRegex(ValueError,"stable ID"):
            compare(self.part,self.chord,self.part,altered)
        altered["events"][1].update(id="new")
        self.assertEqual(compare(self.part,self.chord,self.part,altered)["counts"],dict(removed=1,added=1))
        altered=deepcopy(self.chord)
        altered["events"][0]["n"].append([4,13])
        self.assertIn("pitchChanged",compare(self.part,self.chord,self.part,altered)["counts"])

    def test_tuning_guard_and_physical_limits(self):
        root=self.bundle(part=dict(self.part,maxFret=3))
        with self.assertRaises(ValueError):verify(root)
        root=self.bundle("other",part=dict(self.part,openMidiFromString1=[65,56]))
        with self.assertRaises(ValueError):verify(root)
        for e in self.chord["events"]:
            e["n"]=[[1,-1]]
        self.assertTrue(verify(self.bundle("muted"))["has_events"])

    def test_run_arranger_without_downloads(self):
        events=[note(.2,53),note(.2,48),note(.62,49)]
        path=self.base/"where.json"
        arrange.save(path,{"windows":[window(minFret=5,maxFret=12)]})
        args=["arrange","unused.wav",str(self.base/"out"),"--solo","--part","line=bass",
              "--strings","line=43,38,33,28","--polyphonic","line","--positions","line="+str(path)]
        with patch.object(sys,"argv",args),patch.object(arrange,"audio",return_value=np.ones(32000)),\
             patch.object(arrange,"cached",return_value=None),patch.object(arrange,"pitched",return_value=events) as model:
            arrange.main()
        self.assertTrue(model.call_args.kwargs["polyphonic"])
        result=verify(self.base/"out",True)
        meta=json.loads((self.base/"out/line/part.json").read_text("utf8"))
        self.assertEqual(meta["positionWindows"][0]["source"],"video")
        self.assertNotIn(str(self.base),json.dumps(meta))
        self.assertTrue(result["has_events"])
        self.assertEqual(result["review"]["line"]["warnings"],0)
        self.assertTrue(all("suggestedPosition" in e for e in events))

    def test_round_trip_preserves_effective_tuning(self):
        original=dict(openMidiFromString1=[65,58,53],maxFret=19,id="other",
                      audio="old.wav",positionWindows=[window()])
        e=dict(note(.2,65),suggestedPosition={"string":2,"fret":7})
        arrange.save(self.base/"notes.json",{"part":original,"schema":"performance-part/1","duration":2,"events":[e]})
        folder=self.base/"out"
        args=["arrange","other.wav",str(folder),"--part","line=fretted","--score","line="+str(self.base/"notes.json")]
        with patch.object(sys,"argv",args),patch.object(arrange,"audio",return_value=np.ones(32000)):
            arrange.main()
        self.assertTrue(verify(folder,True)["has_events"])
        p=json.loads((folder/"line/part.json").read_text("utf8"))
        self.assertEqual(p["openMidiFromString1"],original["openMidiFromString1"])
        self.assertEqual(p["positionWindows"],original["positionWindows"])
        self.assertNotIn("audio",p)

    def test_no_double_assignment(self):
        score=dict(events=[dict(note(t,65),suggestedPosition=dict(string=2,fret=7)) for t in (.2,.26)])
        part=dict(self.part,openMidiFromString1=[65,58,53])
        with self.assertRaisesRegex(ValueError,"overlapping suggested string"):
            verify(self.bundle(score=score,part=part))
        score["events"][1]["t"]=.3499
        self.assertTrue(verify(self.bundle("rounded",score,part))["has_events"])

    def test_reject_invalid_targets(self):
        for options in [["--strings","lead=60","--score","lead=previous.json"],
                        ["--positions","lead=file"],["--polyphonic","bad"]]:
            args=["arrange","unused.wav",str(self.base/"out"),"--part","lead=flute",*options]
            with patch.object(sys,"argv",args),patch.object(arrange,"audio",return_value=np.ones(32000)),\
                 patch.object(sys,"stderr"),self.assertRaises(SystemExit):
                arrange.main()
        self.assertFalse((self.base/"out").exists())

    def test_review_is_sidecar_only(self):
        folder=self.bundle()
        data=folder/self.part["score"]
        before=data.read_bytes()
        x=synth([(.12,.3,[71,65,61]),(.95,.3,[73,67,63])])
        with patch("review.audio",return_value=x):
            stat=build(folder,"take","lead.wav",lang="zh",title="</script><img>",tone_bank=True,
                       mix="full.wav",regions={"windows":[window()]},label="B")
        self.assertEqual(stat["checks"]["moved_shape"],1)
        self.assertEqual(stat["checks"]["position_conflict"],1)
        self.assertEqual(stat["polyphony"]["mixSupported"],1)
        result=json.loads((folder/stat["data"]).read_text("utf8"))
        self.assertIn("candidateSlot",result["events"][-1])
        self.assertEqual(result["events"][-1]["status"],"gesture")
        page=(folder/stat["html"]).read_text("utf8")
        self.assertNotIn("</script><img>",page)
        for forbidden in (str(self.base),"lead.wav","full.wav","__REVIEW__"):
            self.assertNotIn(forbidden,page)
        self.assertEqual(before,data.read_bytes())
        self.assertTrue((folder/"take-review-B-tones.wav").is_file())
        self.assertTrue(build(folder,"take")["html"])
        with self.assertRaises(ValueError):build(folder,"take",label="B")

    def test_no_leaks_or_duplicate_signals(self):
        folder=self.bundle()
        for opts in [dict(label="../path"),dict(regions={"windows":[window(source="unknown")]}),
                     dict(stem="a.wav",mix="a.wav"),dict(mix="b.wav"),dict(mix_offset=1.),
                     dict(stem="a.wav",offset=float("inf"))]:
            with self.assertRaises(ValueError):
                build(folder,"take",**opts)
        self.assertEqual(list(folder.glob("*.html")),[])

    def test_output_folder_and_evidence_disagreement(self):
        folder=self.bundle()
        out=self.base/"separate"
        raw={p:p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        x=synth([(.12,.3,[71,65,61]),(.95,.3,[73,67,63])])
        with patch("review.audio",return_value=x):
            stat=build(folder,"take","stem.wav",lang="zh",output=out,tone_bank=True,
                       regions={"windows":[window(start=.9,end=1.32,frames=[1.1],minFret=1,maxFret=3)]})
        self.assertEqual(raw,{p:p.read_bytes() for p in folder.rglob("*") if p.is_file()})
        self.assertTrue((out/"take-review-tones.wav").exists())
        body=json.loads((out/stat["data"]).read_text("utf8"))
        self.assertEqual(body["priority"],1)
        self.assertIn("shape_outside_window",body["events"][-1]["checks"])
        self.assertNotIn("tab",body["events"][-1]["voicing"])
        self.assertIn("pitches",body["events"][-1]["voicing"])
        with self.assertRaises(ValueError):build(folder,"take",output=out,reference="../original/take/score.json")

    def test_skip_percussion_and_keep_overlays(self):
        percussion=dict(events=[dict(id="a",t=.1,d=.04,midiHint=36),dict(id="b",t=.1,d=.04,midiHint=42)])
        folder=self.bundle(score=percussion,part=dict(self.part,kind="percussion"))
        with patch("review.audio",return_value=np.zeros(32000,dtype="f")):
            result=build(folder,"take","isolated.wav")
        self.assertFalse(result["polyphony"])
        self.assertEqual(result["counts"],{"unpitched":2})
        self.assertEqual(result["handSamples"],0)

    def test_frame_sampling(self):
        rows=[dict(t=x, p=[60], samplePosition=True) for x in range(18)]
        rows[9]["checks"]=["wide_grip"]
        sample=hand_frames.select(dict(events=rows),5)
        self.assertIn(9,sample)
        self.assertEqual((sample[0],sample[-1]),(0,17))
        self.assertEqual(len(sample),5)

    def test_local_video(self):
        video=self.base/"source.mkv"
        subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-f","lavfi","-i",
                        "color=c=green:s=320x240:r=25:d=1","-c:v","ffv1",str(video)],check=True)
        dest=self.base/"frames"
        report=hand_frames.extract(video,dest,[.32],offset=.1)
        self.assertEqual(report["frames"],3)
        raw=(dest/report["index"]).read_text("utf8")
        self.assertNotIn(video.name,raw)
        frames=json.loads(raw)["frames"]
        self.assertEqual((frames[1]["source"],frames[1]["video"]),(.32,.42))
        for f in frames:self.assertTrue((dest/f["file"]).read_bytes().startswith(b"\xff\xd8"))
        with self.assertRaises(FileExistsError):hand_frames.extract(video,dest,[.1])
        with self.assertRaises(ValueError):hand_frames.extract(video,self.base/"more",[.1,.2],limit=1)


if __name__=="__main__":
    unittest.main()
