"""Phase 3B addendum: cinematic director mode (tools/director.py, production/cards/cinematic.md, R15) and the cross-agent
benchmark inputs. Behaviour only: no Blender, nothing rendered."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import director as D  # noqa: E402
import task_router  # noqa: E402
import oddtown  # noqa: E402

BENCH = ROOT / "production" / "benchmarks" / "cinematic_xagent"


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = D.CLIPS
        D.CLIPS = self.tmp
        self.L = D.init("bench", BENCH / "script.txt", BENCH / "director_prompt.md")

    def tearDown(self):
        D.CLIPS = self.old
        shutil.rmtree(self.tmp, ignore_errors=True)

    def save(self, L):
        (self.tmp / "bench" / "director" / "ledger.json").write_text(json.dumps(L), encoding="utf-8")

    def complete(self):
        """A ledger an agent finished: every requirement implemented, every shot planned, evidence and gates filled."""
        L = json.loads((self.tmp / "bench" / "director" / "ledger.json").read_text(encoding="utf-8"))
        still = self.tmp / "bench" / "still.png"
        still.write_bytes(b"png")
        for r in L["requirements"]:
            r.update(status="implemented", implementation="bounce/clips/bench/story.py")
        L["cast"]["major"] = ["s02:elio", "s02:iris"]
        L["shots"] = [dict({f: "x" for f in D.SHOT_FIELDS}, id=str(k)) for k in range(1, 6)]
        rep = self.tmp / "bench" / "catch.json"
        rep.write_text(json.dumps({"contacts": {"elio / catch Left Arm": {"touching": True, "max_dist": 0.2, "max_pen": 0.01}},
                                   "actors": {"elio": {"floating_frames": 0, "sinking_frames": 0}}}), encoding="utf-8")
        L["interactions"] = [dict(name="catch", kind="catch", shot="3", contact_report=str(rep), motion_sample=str(still),
                                  joints="his knees 50, hers 40", weight="he takes her upper back", timing="1.7-2.6 s")]
        for k in D.EVIDENCE_ITEMS:
            L["evidence"][k] = dict(paths=[str(still)], looked_at="inspected", note="both faces visible")
        for k in D.GATES:
            L["gates"][k] = dict(status="pass", evidence=[str(still)], note="seen at frame 49")
        return L

    def test_inputs_are_kept_word_for_word_and_every_line_is_drafted(self):
        d = self.tmp / "bench" / "director"
        self.assertEqual((d / "director_prompt.md").read_bytes(), (BENCH / "director_prompt.md").read_bytes())
        self.assertEqual((d / "script.txt").read_bytes(), (BENCH / "script.txt").read_bytes())
        prompt = " ".join((BENCH / "director_prompt.md").read_text(encoding="utf-8").split())
        reqs = self.L["requirements"]
        self.assertGreaterEqual(len(reqs), 25)
        self.assertTrue(all(" ".join(r["quote"].split()) in prompt for r in reqs))
        self.assertEqual({r["shot"] for r in reqs if r["shot"]}, {"1", "2", "3", "4", "5"})
        self.assertTrue([r for r in reqs if r["category"] == "continuity"])
        with self.assertRaises(SystemExit):                       # the ledger is the agent's work: never overwritten
            D.init("bench", BENCH / "script.txt", BENCH / "director_prompt.md")

    def test_a_fresh_draft_is_not_a_plan(self):
        probs = D.check("bench")
        self.assertTrue(any("still open" in p for p in probs))
        self.assertTrue(any("no shot plan" in p for p in probs))
        self.assertTrue(any("cast.major is empty" in p for p in probs))

    def test_a_finished_ledger_passes_every_stage(self):
        self.save(self.complete())
        for stage in ("plan", "evidence", "final"):
            self.assertEqual(D.check("bench", stage), [], stage)

    def test_silent_simplification_is_refused(self):
        L = self.complete()
        L["requirements"][3].update(status="deferred", reason="the template has no crane")
        L["requirements"][4]["quote"] = "a simpler version of the line"
        L["requirements"][5]["status"] = "approved"
        L["notes"] = []
        self.save(L)
        probs = " | ".join(D.check("bench"))
        self.assertIn("deferred without the user's words", probs)
        self.assertIn("not an exact piece", probs)
        self.assertIn("approval is the user's", probs)

    def test_a_changed_prompt_fails(self):
        self.save(self.complete())
        p = self.tmp / "bench" / "director" / "director_prompt.md"
        p.write_text(p.read_text(encoding="utf-8").replace("two quick steps", "a step"), encoding="utf-8")
        self.assertTrue(any("changed since init" in x for x in D.check("bench")))

    def test_evidence_and_gates_need_files_and_notes(self):
        L = self.complete()
        L["evidence"]["hardest_interaction"] = dict(paths=["missing.png"], looked_at="", note="")
        L["gates"]["interactions"] = dict(status="pass", evidence=[], note="")
        self.save(L)
        self.assertEqual(D.check("bench", "plan"), [])
        ev = " | ".join(D.check("bench", "evidence"))
        self.assertIn("hardest_interaction: no existing", ev)
        self.assertIn("owner_to_verify", ev)
        fin = " | ".join(D.check("bench", "final"))
        self.assertIn("a checkbox is not evidence", fin)

    def test_a_gesture_near_someone_is_not_contact(self):
        L = self.complete()
        rep = Path(L["interactions"][0]["contact_report"])
        rep.write_text(json.dumps({"contacts": {}, "actors": {}}), encoding="utf-8")
        self.save(L)
        self.assertTrue(any("not a hug or a catch" in p for p in D.check("bench")))
        rep.write_text(json.dumps({"contacts": {"hug": {"touching": False, "max_dist": 0.9, "max_pen": 0}},
                                   "actors": {"iris": {"floating_frames": 3}}}), encoding="utf-8")
        probs = " | ".join(D.check("bench"))
        self.assertIn("never touches", probs)
        self.assertIn("floating frames", probs)


    def test_joints_weight_timing_and_both_hands_are_required(self):
        L = self.complete()
        e = L["interactions"][0]
        e.update(kind="handover", joints="", motion_sample="")
        self.save(L)
        plan = " | ".join(D.check("bench"))
        self.assertIn("say what the joints are", plan)
        self.assertIn("a prop that vanishes is not a hand-over", plan)
        self.assertIn("no motion sample", " | ".join(D.check("bench", "evidence")))


class ArtDirection(unittest.TestCase):
    def test_the_leads_share_one_world(self):
        self.assertEqual(D.cast_problems(["s02:elio", "s02:iris"]), [])

    def test_a_simpler_cast_member_or_another_look_is_flagged(self):
        self.assertTrue(D.cast_problems(["s02:elio", "s02:kai"]))
        self.assertTrue(D.cast_problems(["s02:iris", "s05:rook"]))

    def test_body_scale_must_stay_in_one_proportion_system(self):
        old = D._scale
        D._scale = lambda a: {"s02:elio": 1.6, "s02:iris": 0.96}.get(a, 1.0)
        try:
            self.assertTrue(any("size of" in p for p in D.cast_problems(["s02:elio", "s02:iris"])))
        finally:
            D._scale = old

    def test_the_users_words_allow_a_mix(self):
        self.assertEqual(D.cast_problems(["s02:elio", "s02:kai"], {"s02:kai": {"user_said": "Kai can be blocky, he's a kid"}}), [])


class Routing(unittest.TestCase):
    def route(self, text):
        return oddtown.route(text)

    def test_a_director_prompt_adds_the_cinematic_card_and_r15(self):
        r = self.route("Make a video from my script and this director prompt, Style 02, Blender")
        self.assertEqual(r["mode"], "cinematic")
        self.assertIn("production/cards/cinematic.md", r["read"])
        self.assertEqual(r["read"].index("production/cards/cinematic.md"), r["read"].index("production/cards/production.md") + 1)
        self.assertIn("R15", r["gates"])

    def test_a_pasted_shot_list_is_recognised(self):
        text = "Make this short\nShot 1: a lantern falls\nShot 2: she waits\nShot 3: he catches her"
        self.assertEqual(self.route(text)["mode"], "cinematic")

    def test_routine_work_stays_standard_and_light(self):
        for text in ("Produce an original 50-second modern romance Short using Style 02 and Blender.",
                     "make the ending more cinematic", "write a romance script"):
            r = self.route(text)
            self.assertEqual(r["mode"], "standard", text)
            self.assertNotIn("production/cards/cinematic.md", r["read"], text)

    def test_the_task_table_is_unchanged_by_a_cinematic_route(self):
        before = json.dumps(task_router.TASKS)
        self.route("cinematic production of my director's prompt")
        self.assertEqual(before, json.dumps(task_router.TASKS))


class Instructions(unittest.TestCase):
    def read(self, p):
        return (ROOT / p).read_text(encoding="utf-8")

    def test_no_instruction_calls_automatic_staging_finished_or_invites_mixing_looks(self):
        for f in ("production/cards/animation.md", "production/cards/camera.md", "production/workflows/producer.md",
                  "production/workflows/story_bible.md", "skills/oddtown-studio/SKILL.md"):
            t = self.read(f).lower()
            for words in ("most of it is automatic", "shots are automatic", "mix on purpose", "mix looks when",
                          "can mix characters from any look", "do not retype those", "do that job yourself"):
                self.assertNotIn(words, t, f)
        self.assertNotIn("may also cast from other looks", oddtown.menu("style_02"))

    def test_looking_at_pictures_is_required_and_a_pass_is_not_success(self):
        rules = self.read("production/RULES.md")
        self.assertIn("A technical pass is not artistic success", rules)
        self.assertIn("R15 Director prompt", rules)
        self.assertIn("episode asset", rules)
        self.assertIn("never report the picture as checked", self.read("AGENTS.md"))
        self.assertIn("If you cannot open images", self.read("production/cards/preview.md"))


class Benchmark(unittest.TestCase):
    def test_the_inputs_and_the_checklist_are_complete(self):
        prompt = (BENCH / "director_prompt.md").read_text(encoding="utf-8")
        self.assertEqual(len([l for l in prompt.splitlines() if l.startswith("## Shot")]), 5)
        check = (BENCH / "checklist.md").read_text(encoding="utf-8")
        for k in ("P1", "P7", "P12", "P14", "Q1", "Q6"):
            self.assertIn("| %s |" % k, check)
        readme = (BENCH / "README.md").read_text(encoding="utf-8")
        for words in ("owner's yes", "git worktree", "1.5 GB", "never a reason to rank"):
            self.assertIn(words, readme)


if __name__ == "__main__":
    unittest.main()
