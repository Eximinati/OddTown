"""Phase 1A: lean skill architecture. Routing, progressive disclosure, one rules file, the short bible, the capability report,
the recurring-universe lookup and the context budget, checked by behaviour (no Blender, no renders, no network)."""
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(Path(__file__).resolve().parent)]
import bible_plan  # noqa: E402
import context_budget  # noqa: E402
import doc_sections  # noqa: E402
import oddtown  # noqa: E402
import story_bible  # noqa: E402
import task_router  # noqa: E402
import universe  # noqa: E402
from test_story_bible import GOOD, NARRATION  # noqa: E402

A, B, C, D, E, F = (context_budget.REQUESTS[k] for k in "ABCDEF")
CARD = "production/cards/"


class RoutesTheSixSampleRequests(unittest.TestCase):
    def test_a_modern_romance_short_in_style_02_with_blender(self):
        r = oddtown.route(A)
        self.assertEqual((r["task"], r["style"], r["renderer"], r["renderer_source"]), ("production", "style_02", "blender", "named"))
        self.assertEqual((r["duration_s"], r["format"], r["aspect"]), (50.0, "standard_short", "9:16"))
        self.assertEqual(r["genres"], ["romance"])
        self.assertIn("modern", r["setting"])
        self.assertEqual(r["read"][0], "production/RULES.md")
        self.assertIn(CARD + "production.md", r["read"])
        self.assertIn(CARD + "render_blender.md", r["read"])
        self.assertIn("production/genres/character_comedy_drama_romance.md", r["story"])
        self.assertIn("production/writing/short_form.md", r["story"])
        self.assertFalse(r["needs_style"])
        self.assertEqual(r["missing"], [])

    def test_b_a_suitable_existing_style_is_left_to_us_and_said(self):
        r = oddtown.route(B)
        self.assertTrue(r["auto_style"])
        self.assertIsNone(r["style"])
        self.assertEqual(r["genres"], ["romance", "fantasy"])
        self.assertEqual((r["duration_s"], r["format"]), (55.0, "standard_short"))
        self.assertIn("production/genres/speculative_worlds.md", r["story"])

    def test_c_three_js_is_a_renderer_separate_from_the_style(self):
        r = oddtown.route(C)
        self.assertEqual((r["task"], r["style"], r["renderer"]), ("production", "style_02", "threejs"))
        self.assertIn(CARD + "render_threejs.md", r["read"])
        self.assertNotIn(CARD + "render_blender.md", r["read"])
        r = oddtown.route("make a voxel romance short in three.js")
        self.assertEqual((r["style"], r["renderer"]), ("style_05", "threejs"))

    def test_d_reviewing_a_script_renders_and_voices_nothing(self):
        r = oddtown.route(D)
        self.assertEqual((r["workflow"], r["task"]), ("review_script", "script_review"))
        self.assertIn("no video", " ".join(r["constraints"]))
        self.assertEqual(r["read"], ["production/RULES.md", CARD + "script.md"])
        self.assertFalse(any("render" in f or "preview" in f or "audio" in f for f in r["read"] + r["then"]))
        self.assertFalse(r["needs_style"])

    def test_e_a_blender_problem_is_engine_maintenance_with_the_blender_card(self):
        r = oddtown.route(E)
        self.assertEqual((r["task"], r["renderer"]), ("engine", "blender"))
        self.assertEqual(r["read"], ["production/RULES.md", CARD + "engine.md", CARD + "render_blender.md"])

    def test_f_a_character_needs_the_users_look(self):
        r = oddtown.route(F)
        self.assertEqual(r["task"], "character")
        self.assertTrue(r["needs_style"])
        self.assertTrue(any("visual style" in m for m in r["missing"]))
        self.assertEqual(r["read"], ["production/RULES.md", CARD + "character.md"])

    def test_the_old_router_failed_c_d_and_e_and_these_now_route(self):
        for text in (C, D, E):
            self.assertNotEqual(oddtown.route(text)["workflow"], "ask", text)


class StatedFactsAreRecognisedAndNothingIsGuessed(unittest.TestCase):
    def test_durations_and_formats(self):
        self.assertEqual(task_router.duration("a 50-second short"), 50.0)
        self.assertEqual(task_router.duration("a 2 minute video"), 120.0)
        self.assertEqual(task_router.duration("55 s please"), 55.0)
        self.assertIsNone(task_router.duration("a 40-60 s short"))         # a range is not one target
        self.assertIsNone(task_router.duration("a romance short"))
        self.assertEqual(task_router.format_for(20)[0], "micro_short")
        self.assertEqual(task_router.format_for(60)[0], "standard_short")   # the owner's default wins on a shared edge
        self.assertEqual(task_router.format_for(75)[0], "extended_short")
        self.assertEqual(task_router.format_for(120)[0], "custom")          # never the legacy town format by accident
        self.assertEqual(task_router.format_for(None), ("standard_short", "owner default (production/formats/lengths.json)"))

    def test_aspect_is_named_or_comes_from_the_format(self):
        r = oddtown.route("make a 50 second romance short in 16:9")
        self.assertEqual((r["aspect"], r["aspect_source"]), ("16:9", "named"))
        r = oddtown.route("make a 2 minute landscape horror video")
        self.assertEqual((r["format"], r["aspect"]), ("custom", "16:9"))
        r = oddtown.route("make a romance short")
        self.assertEqual((r["aspect"], r["aspect_source"]), ("9:16", "from the format"))

    def test_no_look_is_picked_for_the_user(self):
        r = oddtown.route("make a romance short about a lantern keeper")
        self.assertTrue(r["needs_style"])
        self.assertIsNone(r["style"])
        self.assertTrue(r["missing"])

    def test_an_unnamed_renderer_is_reported_as_the_default_not_hidden(self):
        r = oddtown.route("make a romance short in style 02")
        self.assertEqual(r["renderer"], "blender")
        self.assertIn("default", r["renderer_source"])

    def test_a_genre_word_does_not_turn_a_script_job_into_a_video(self):
        self.assertEqual(oddtown.route("write a romance script")["workflow"], "script")
        self.assertEqual(oddtown.route("a romance about two bakers")["workflow"], "video")


class ProgressiveDisclosure(unittest.TestCase):
    def test_an_audio_task_does_not_load_cinematography_rendering_or_modelling(self):
        r = oddtown.route("change the narration voice to my own recording")
        files = r["read"] + r["then"] + r["story"]
        self.assertIn(CARD + "audio.md", files)
        for heavy in ("camera.md", "animation.md", "render_blender.md", "character.md", "environment.md",
                      "STORY_PIPELINE.md", "BOUNCE_ANIMATION_GUIDE.md", "performance.md", "staging_playbook.md"):
            self.assertFalse(any(f.endswith(heavy) for f in files), heavy)

    def test_every_task_card_exists_and_stays_small(self):
        for task, (cards, gates) in task_router.TASKS.items():
            for c in cards:
                p = ROOT / CARD / c
                self.assertTrue(p.is_file(), c)
        for p in (ROOT / CARD).glob("*.md"):
            self.assertLess(context_budget._size(p), 4000, "%s grew past a card's size: move detail into a manual" % p.name)
        for c in task_router.RENDER_CARD.values():
            self.assertTrue((ROOT / CARD / c).is_file())

    def test_routine_short_production_stays_under_the_40_kb_target(self):
        entries, _ = context_budget.after_entries(A)
        total = sum(n or 0 for _, n, _ in context_budget.measure(ROOT, entries, A))
        self.assertLess(total, 40000, "the Phase 1A budget for request A is 40 KB (docs/CONTEXT_BENCHMARK.md)")

    def test_section_references_in_cards_and_skills_resolve(self):
        rx = re.compile(r"docs ([\w./-]+) --section \"([^\"]+)\"")
        files = list((ROOT / CARD).glob("*.md")) + list((ROOT / ".claude/skills").glob("*/SKILL.md")) + [ROOT / "CLAUDE.md"]
        found = 0
        for f in files:
            for path, words in rx.findall(f.read_text(encoding="utf8")):
                found += 1
                self.assertTrue(doc_sections.section(path, words).strip(), "%s -> %s %s" % (f.name, path, words))
        self.assertGreater(found, 8)

    def test_the_section_reader(self):
        text = doc_sections.section("bounce/STORY_PIPELINE.md", "5. Check")
        self.assertTrue(text.startswith("## 5. Check before delivering"))
        self.assertNotIn("## 6.", text)
        with self.assertRaisesRegex(ValueError, "Headings"):
            doc_sections.section("bounce/STORY_PIPELINE.md", "no such heading here")
        with self.assertRaises(ValueError):
            doc_sections.section("../../etc/passwd", "x")
        self.assertIn("Automatic staging", doc_sections.section("bounce/tools/plan_story.py", "docstring"))

    def test_the_docs_index_matches_the_files(self):
        data = context_budget.index(write=False)
        committed = json.loads((ROOT / "production/index/docs.json").read_text(encoding="utf8"))
        self.assertEqual(committed["docs"], data["docs"], "run: python tools/context_budget.py index --write")
        listed = {d["path"] for d in data["docs"]}
        for p in (ROOT / CARD).glob("*.md"):
            self.assertIn(p.relative_to(ROOT).as_posix(), listed)
        self.assertIn("production/RULES.md", listed)


class OneSourceForEachRule(unittest.TestCase):
    RULES = (ROOT / "production/RULES.md").read_text(encoding="utf8")
    IDS = set(re.findall(r"\*\*(R\d+) ", RULES))
    INSTRUCTIONS = (list((ROOT / "production").rglob("*.md")) + list((ROOT / ".claude/skills").glob("*/SKILL.md")) +
                    [ROOT / "CLAUDE.md", ROOT / "AGENTS.md", ROOT / ".claude/agents/oddtown-novelist.md"])

    def test_rule_ids_are_complete_and_every_cited_id_exists(self):
        self.assertEqual(self.IDS, {"R%d" % i for i in range(1, 15)})
        for f in self.INSTRUCTIONS:
            for rid in re.findall(r"\bR(\d{1,2})\b", f.read_text(encoding="utf8")):
                self.assertIn("R" + rid, self.IDS, f.name)
        for cards, gates in task_router.TASKS.values():
            self.assertTrue(set(gates) <= self.IDS)

    def test_the_old_build_without_asking_rule_is_gone_everywhere(self):
        for f in self.INSTRUCTIONS:
            text = f.read_text(encoding="utf8").lower()
            self.assertNotIn("build without asking", text, f)
            self.assertNotIn("building is automatic", text, f)

    def test_the_look_rule_lives_in_rules_and_the_blind_novelists_mirror_only(self):
        holders = [f.relative_to(ROOT).as_posix() for f in self.INSTRUCTIONS
                   if "glowing outlines" in f.read_text(encoding="utf8")]
        self.assertEqual(sorted(holders), [".claude/agents/oddtown-novelist.md", "production/RULES.md"])

    def test_the_novelists_content_rule_matches_r11(self):
        nov = (ROOT / ".claude/agents/oddtown-novelist.md").read_text(encoding="utf8")
        self.assertIn("Romance is only between adults", nov)
        self.assertIn("Romance only between adults", self.RULES)
        self.assertNotIn("Kid-safe", nov)

    def test_preserved_gates_are_still_stated(self):
        for words in ("project approve", "script lock", "bible check", "--mode commercial", "Edge TTS is preview-only",
                      "--authorize-1080p", "Original characters", "Never push, publish or upload", "build only on the user's yes"):
            self.assertIn(words, self.RULES)


class EntryPointsStayCompatible(unittest.TestCase):
    def test_claude_and_agents_point_to_the_router_and_the_rules(self):
        claude = (ROOT / "CLAUDE.md").read_text(encoding="utf8")
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf8")
        self.assertIn("tools/oddtown.py route", claude)
        self.assertIn("production/RULES.md", claude)
        self.assertIn("CLAUDE.md", agents)
        self.assertIn("ARCHEUS:MEMORY:START", claude)            # the auto-maintained memory block is left alone
        for f in ("CLAUDE.md", "AGENTS.md"):
            self.assertLess(context_budget._size(ROOT / f), 6000, f)

    def test_every_pointer_skill_resolves(self):
        for f in list((ROOT / ".agents/skills").glob("*/SKILL.md")) + list((ROOT / ".agent/skills").glob("*/SKILL.md")):
            text = f.read_text(encoding="utf8")
            for target in re.findall(r"\.claude/skills/[\w-]+/SKILL\.md", text):
                self.assertTrue((ROOT / target).is_file(), "%s -> %s" % (f, target))
            for target in re.findall(r"\]\(([^)]+\.md)", text):
                self.assertTrue((f.parent / target.split("#")[0]).resolve().is_file(), "%s -> %s" % (f, target))

    def test_legacy_skills_are_marked_and_not_deleted(self):
        for name in ("oddtown-art-direction", "oddtown-scene-builder", "oddtown-visual-qa"):
            text = (ROOT / ".agents/skills" / name / "SKILL.md").read_text(encoding="utf8")
            self.assertIn("LEGACY", text)
            self.assertIn("tools/oddtown.py route", text)

    def test_moved_guidance_is_still_reachable(self):
        formula = (ROOT / "production/writing/town_formula.md").read_text(encoding="utf8")
        for words in ("Scorecard", "Beat map", "Titles", "loophole"):
            self.assertIn(words, formula)
        staging = (ROOT / "production/direction/cinematic_staging.md").read_text(encoding="utf8")
        for words in ("two_shot", "lighting", "not_shown", "fx"):
            self.assertIn(words, staging)
        audio = (ROOT / CARD / "audio.md").read_text(encoding="utf8")
        self.assertIn("aistudio.google.com", audio)
        self.assertIn("Leda", audio)
        self.assertIn("| production.json | plan.json |", (ROOT / "production/workflows/bible_to_plan.md").read_text(encoding="utf8"))

    def test_the_menu_still_brings_the_producer_instructions(self):
        text = oddtown.menu("style_02")
        self.assertIn("Producer instructions", text)
        self.assertIn("route", text)
        self.assertLess(len(text.encode("utf8")), 3000)


def _bible(tmp, brief, data, novel_words):
    clip = Path(tmp)
    (clip / "bible").mkdir()
    files = {"brief.md": brief, "world.md": "Bell Square is old.", "characters.md": "Ren is quiet.",
             "novel.md": "word " * novel_words, "narration.txt": NARRATION, "production.json": json.dumps(data)}
    for name, text in files.items():
        (clip / "bible" / name).write_text(text, encoding="utf8")
    return clip


class ShortBible(unittest.TestCase):
    BRIEF = "script_mode: draft\nbible_mode: short\ntarget_words: 14\nwords_per_second: 2.6\n"
    STORY = {"want": {"ren": "keep his name"}, "stakes": "the bell takes it", "hook": "a bell eats a name",
             "turns": ["the bell turns to Ren, therefore he hides", "but it hears his whisper"],
             "feelings": ["scared", "defiant"], "choice": "Ren speaks anyway", "ending": "the bell is silent", "continuity": []}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def data(self, story=True, intents=True):
        d = copy.deepcopy(GOOD)
        if story:
            d["story"] = copy.deepcopy(self.STORY)
        if intents:
            for s in d["shots"]:
                s["intent"] = "show what the bell does"
        return d

    def test_a_compact_plan_passes_with_the_story_block(self):
        clip = _bible(self.tmp.name, self.BRIEF, self.data(), 130)
        self.assertEqual(story_bible.check(clip), [])

    def test_the_full_novel_minimum_still_holds_in_full_mode(self):
        clip = _bible(self.tmp.name, self.BRIEF.replace("bible_mode: short", "bible_mode: full"), self.data(), 130)
        self.assertTrue(any("fuller story" in p for p in story_bible.check(clip)))

    def test_short_mode_keeps_the_storys_working_parts(self):
        d = self.data()
        d["story"]["turns"] = ["only one"]
        d["story"]["choice"] = ""
        del d["shots"][1]["intent"]
        clip = _bible(self.tmp.name, self.BRIEF, d, 130)
        probs = " | ".join(story_bible.check(clip))
        for words in ("story.turns needs two or more", "story.choice is missing", "needs an 'intent'"):
            self.assertIn(words, probs)
        self.assertIn('"story" block', " ".join(story_bible.check(_bible(tempfile.mkdtemp(), self.BRIEF,
                                                                            self.data(story=False), 130))))

    def test_short_mode_is_only_for_shorts(self):
        clip = _bible(self.tmp.name, "script_mode: draft\nbible_mode: short\ntarget_words: 400\nwords_per_second: 3\n",
                      self.data(), 500)
        self.assertTrue(any("up to 90 s" in p for p in story_bible.check(clip)))


class CapabilitiesAreReportedBeforeProduction(unittest.TestCase):
    def test_todo_splits_assets_engine_capability_and_what_to_ask_for(self):
        from test_bible_plan import BIBLE
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp, True)
        (tmp / "bible").mkdir()
        data = copy.deepcopy(BIBLE)
        data["shots"][0]["vfx"].append("a ribbon of singing stars")      # no such effect exists
        (tmp / "bible" / "production.json").write_text(json.dumps(data))
        from unittest import mock
        with mock.patch.object(story_bible, "check", return_value=[]):
            text = bible_plan.todo(tmp)
        block = text[text.index("Before production"):]
        self.assertIn("Engine capability", block)
        self.assertIn("a ribbon of singing stars", block)
        self.assertIn("Reusable assets", block)
        self.assertIn("ask before building", block)


def _universe(tmp):
    root = Path(tmp)
    (root / "characters").mkdir()
    (root / "places").mkdir()
    (root / "episodes").mkdir()
    (root / "universe.json").write_text(json.dumps({"id": "test", "romance_min_age": 18, "now": "2027-06-01"}))
    people = {"ana": "2004-02-01", "ben": "2003-09-09", "kit": "2015-05-05", "mom": "1975-01-01", "zed": "2001-01-01"}
    for cid, born in people.items():
        (root / "characters" / ("%s.json" % cid)).write_text(json.dumps(
            {"id": cid, "name": cid.title(), "born": born, "summary": "%s lives here. More detail." % cid.title(),
             "variants": {"current": "s02:%s" % cid}}))
    (root / "places" / "harbor.json").write_text(json.dumps({"id": "harbor", "name": "Harbor", "summary": "boats", "set": "dock"}))
    (root / "relationships.json").write_text(json.dumps([
        {"a": "ana", "b": "ben", "type": "dating", "state": "new", "valid_from": "2027-01-01"},
        {"a": "mom", "b": "ana", "type": "parent_of"}, {"a": "ana", "b": "kit", "type": "sibling_of"},
        {"a": "zed", "b": "ana", "type": "rival", "reality": "mirror"}]))
    (root / "timeline.json").write_text(json.dumps([
        {"id": "e1", "date": "2026-12-01", "summary": "Ana met Ben at the harbor", "who": ["ana", "ben"], "major": True},
        {"id": "e2", "date": "2027-09-01", "summary": "after the story date", "who": ["ana"]},
        {"id": "e3", "date": "2020-01-01", "summary": "Mom's old shop", "who": ["mom"]}]))
    for i in range(5):
        (root / "episodes" / ("ep%d.json" % i)).write_text(json.dumps(
            {"id": "ep%d" % i, "story_date": "2027-0%d-01" % (i + 1), "cast": ["ana"], "summary": "episode %d" % i}))
    return root


class RecurringUniverse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = _universe(self.tmp.name)
        self.u = universe.load(self.root)

    def test_the_pack_holds_only_what_the_story_needs(self):
        pack = universe.context(self.u, ["ana"], ["harbor"])
        self.assertEqual([c["id"] for c in pack["characters"]], ["ana"])
        self.assertEqual(pack["characters"][0]["age"], 23)
        types = {(r["a"], r["b"], r["type"]) for r in pack["relationships"]}
        self.assertIn(("ana", "ben", "dating"), types)
        self.assertIn(("mom", "ana", "parent_of"), types)                # family comes along, one line each
        self.assertNotIn(("zed", "ana", "rival"), types)                  # another reality stays out
        self.assertEqual(sorted(x.split(":")[0] for x in pack["related"]), ["ben", "kit", "mom"])
        self.assertEqual([e["id"] for e in pack["events"]], ["e1"])     # nothing after the story date, nothing about others
        self.assertEqual([e["id"] for e in pack["episodes"]], ["ep2", "ep3", "ep4"])
        self.assertEqual(pack["places"][0]["set"], "dock")
        self.assertIn("episode:ep0", pack["cut"])

    def test_the_budget_cuts_and_lists_what_it_cut(self):
        pack = universe.context(self.u, ["ana"], budget=600)
        self.assertLessEqual(len(json.dumps(pack).encode()), 900)
        self.assertTrue(any(c.startswith("related:") for c in pack["cut"]))

    def test_romance_is_only_between_adults(self):
        self.assertEqual(universe.problems(self.u), [])
        rel = json.loads((self.root / "relationships.json").read_text())
        rel.append({"a": "ben", "b": "kit", "type": "crush"})
        (self.root / "relationships.json").write_text(json.dumps(rel))
        probs = universe.problems(universe.load(self.root))
        self.assertTrue(any("kit is 12" in p and "only between adults" in p for p in probs), probs)

    def test_unknown_ids_are_errors_not_guesses(self):
        with self.assertRaisesRegex(ValueError, "unknown character"):
            universe.context(self.u, ["nobody"])
        with self.assertRaisesRegex(ValueError, "unknown place"):
            universe.context(self.u, ["ana"], ["moon"])


class ContextBudgetTool(unittest.TestCase):
    def test_the_inventory_counts_rules_and_cards_and_finds_few_duplicates(self):
        inv = context_budget.inventory()
        self.assertGreaterEqual(inv["categories"]["rules and cards"]["files"], 14)
        self.assertLess(inv["categories"]["entry points"]["bytes"], 12000)
        self.assertLess(inv["duplicate_bytes"], 6000)

    def test_every_before_entry_names_its_reason(self):
        for key, entries in context_budget.BEFORE.items():
            self.assertTrue(entries, key)
            for item, why in entries:
                self.assertTrue(why.strip(), item)


if __name__ == "__main__":
    unittest.main()
