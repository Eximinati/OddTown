"""Phase 3B, design iteration 2 of Elio and Iris: outfits, phone faces, eye contact, contacts, environments and
the showcase scenes (no rendering: bakes, data and pictures drawn with Pillow only)."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for d in ("bounce/core", "bounce/moves", "bounce/camera", ""):
    sys.path.insert(0, str(ROOT / d))
import anim  # noqa: E402
import face_lead  # noqa: E402
import face_state  # noqa: E402
import gaze  # noqa: E402

CFG = ROOT / "assets" / "style02" / "outfit_configs"


class Outfits(unittest.TestCase):
    def test_each_lead_has_three_outfits_that_are_not_recolours(self):
        for cid in ("elio", "iris"):
            rec = json.loads((ROOT / ("assets/style02/cast/%s.json" % cid)).read_text())
            self.assertTrue(rec["adult"])
            shapes = []
            for kind in ("casual", "date", "fantasy"):
                cfg = json.loads((CFG / ("outfit-s02-%s-%s.json" % (cid, kind))).read_text())
                self.assertEqual(cfg["owner"], cid)
                self.assertEqual(cfg["id"], "outfit-s02-%s-%s" % (cid, kind))
                # the geometry-bearing keys (not colours) must differ between outfits
                shape = (cfg["torso"]["style"], cfg["torso"].get("neck"), cfg["torso"].get("length"),
                         tuple(sorted(k for k in cfg if k not in ("id", "owner", "kind", "label", "torso",
                                                                    "sleeves", "legs", "shoes"))),
                         cfg["sleeves"].get("rolled", False), cfg["sleeves"].get("short", False),
                         cfg["legs"].get("kind", "trousers"), cfg["shoes"]["kind"])
                shapes.append(shape)
            self.assertEqual(len(set(shapes)), 3, cid)

    def test_signatures_carry_across_outfits(self):
        for kind in ("casual", "date", "fantasy"):
            e = json.loads((CFG / ("outfit-s02-elio-%s.json" % kind)).read_text())
            self.assertEqual(e["scarf"]["color"], "#B5532F")              # the rust-orange scarf
            self.assertEqual(e["pendant"]["kind"], "key")
            i = json.loads((CFG / ("outfit-s02-iris-%s.json" % kind)).read_text())
            self.assertEqual(i["pendant"]["kind"], "leaf")

    def test_thigh_layers_stay_above_the_knee_cut(self):
        for f in CFG.glob("outfit-s02-*.json"):
            cfg = json.loads(f.read_text())
            for key in ("tails", "skirt"):
                if key in cfg:
                    self.assertGreaterEqual(cfg[key].get("length", .1), 0.02, f.name)

    def test_the_registry_is_untouched_until_the_owner_approves(self):
        man = json.loads((ROOT / "assets" / "manifest.json").read_text())
        text = json.dumps(man)
        for word in ("outfit-s02-elio", "outfit-s02-iris", "hair-s02-elio", "hair-s02-iris", "rig-s02-r6-10joint"):
            self.assertNotIn(word, text)
        for cid in ("elio", "iris"):
            rec = json.loads((ROOT / ("assets/style02/cast/%s.json" % cid)).read_text())
            self.assertNotEqual(rec["status"], "production-approved")


class Faces(unittest.TestCase):
    def test_the_eight_feelings_the_owner_named_read_differently(self):
        traits = json.loads((ROOT / "assets/style02/cast/iris.json").read_text())["face"]["traits"]
        names = ("happy", "sad", "affectionate", "embarrassed", "jealous", "scared", "surprised", "heartbroken")
        pics = [face_lead.draw(traits, n, 0.8).convert("L").resize((96, 96)).tobytes() for n in names]
        for i in range(len(pics)):
            for j in range(i + 1, len(pics)):
                diff = sum(abs(a - b) for a, b in zip(pics[i], pics[j])) / len(pics[i])
                self.assertGreater(diff, 0.4, (names[i], names[j]))

    def test_lead_faces_are_drawn_larger_than_the_canvas_default(self):
        self.assertGreater(face_lead.ZOOM, 1.0)
        img = face_lead.draw({"style": "lead"}, "neutral", 0.5)
        self.assertEqual(img.size, (face_lead.S, face_lead.S))

    def test_every_lead_emotion_has_a_drawing(self):
        for name in face_state.EXPRESSIONS:
            if not name.endswith("+"):
                face_lead.draw({"style": "lead"}, name, 0.5)


class EyeContact(unittest.TestCase):
    def test_pupils_follow_the_partner_on_the_picture(self):
        S = anim.Scene("t", 4)
        a = S.actor("elio", avatar="s02:elio", x=-1.5, y=0, yaw=90)
        b = S.actor("iris", avatar="s02:iris", x=1.5, y=0, yaw=-90)
        S.cam = anim.Camera(tx=0, ty=0, tz=4, dist=12, az=0)
        self.assertEqual(gaze.direction(S, a, b, 1.0), "left")    # camera on +y: +x is picture left
        self.assertEqual(gaze.direction(S, b, a, 1.0), "right")
        S.cut(2.0, tx=0, ty=0, tz=4, dist=12, az=180)              # reverse angle flips it
        self.assertEqual(gaze.direction(S, a, b, 3.0), "right")
        gaze.eye_contact(S, a, b, 0.0, 4.0)
        self.assertEqual([d for _, d in a.gaze_keys][:2], ["left", "right"])


class Showcase(unittest.TestCase):
    def bake(self, **env):
        old = dict(os.environ)
        os.environ.update(env)
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("p3b_showcase_t", ROOT / "bounce/scenes/p3b_showcase.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            S = mod.build()
            data = S.bake(fps=12)
        finally:
            os.environ.clear()
            os.environ.update(old)
        return S, data

    def test_showcase_scenes_bake_with_outfits(self):
        for env in ({"SCENE": "portrait", "CHAR": "iris", "OUTFIT": "fantasy"}, {"SCENE": "duo"},
                    {"SCENE": "dialogue"}, {"SCENE": "env", "SET": "lanternfall", "LOOK": "moonlit"}):
            S, data = self.bake(**env)
            self.assertTrue(data["frames"])
            self.assertIn("wardrobe", data)

    def test_held_hands_touch_in_the_duo(self):
        S, _ = self.bake(SCENE="duo")
        for a in S.actors:
            dists = [v[0] for (t, name), v in getattr(a, "contact_log", {}).items() if "hands" in name and v[0] is not None]
            self.assertTrue(dists)
            self.assertLess(max(dists), 0.3)


class Framing(unittest.TestCase):
    def test_every_required_face_reads_in_its_shot(self):
        import subprocess
        for scene, name, extra in (("p3b_showcase.py", "dialogue", {}), ("p3b_showcase.py", "duo", {}),
                                   ("p3b_showcase.py", "portrait", {"CHAR": "iris", "OUTFIT": "fantasy"}),
                                   ("p3b_interactions.py", "hug", {}), ("p3b_interactions.py", "catch", {}),
                                   ("p3b_interactions.py", "hands", {})):
            r = subprocess.run([sys.executable, str(ROOT / "tools/p3b_framing.py"), str(ROOT / "bounce/scenes" / scene),
                                "--scene", name, "--step", "0.5"], env=dict(os.environ, **extra), capture_output=True,
                               text=True)
            self.assertEqual(r.returncode, 0, name + "\n" + r.stdout + r.stderr)

    def test_interactions_use_the_new_sets(self):
        import importlib.util
        for name, set_name in (("hug", "petal_square"), ("hands", "rowan_lane"), ("catch", "lanternfall")):
            os.environ["SCENE"] = name
            try:
                spec = importlib.util.spec_from_file_location("p3b_int_s", ROOT / "bounce/scenes/p3b_interactions.py")
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                S = mod.build()
            finally:
                os.environ.pop("SCENE", None)
            self.assertEqual(S.set, set_name)
            self.assertTrue(all(a.outfit for a in S.actors))


class Environments(unittest.TestCase):
    def test_new_sets_are_registered(self):
        import setinfo
        for name in ("rowan_lane", "rowan_home", "petal_square", "lanternfall"):
            setinfo.validate(name)
            self.assertTrue((ROOT / "bounce/render/setlib" / (name + ".py")).is_file())


class ThreeJs(unittest.TestCase):
    def test_jointed_leads_export_per_outfit_with_elbow_and_knee_nodes(self):
        import glb_assets as G
        for cid in ("elio", "iris"):
            for v in ("casual", "date", "fantasy"):
                spec = G.ASSETS["character:s02:%s@%s" % (cid, v)]
                self.assertEqual(spec["outfit"], v)
                self.assertTrue(any(s.endswith("outfit-s02-%s-%s.json" % (cid, v)) for s in spec["sources"]))
        nodes = G.required_nodes("character", "R6-10joint")
        for n in ("joint_Left_Elbow", "joint_Right_Elbow", "joint_Left_Knee", "joint_Right_Knee"):
            self.assertIn(n, nodes)
        self.assertNotIn("joint_Left_Elbow", G.required_nodes("character"))     # Kai and Nora unchanged

    def test_kai_and_nora_keys_do_not_move(self):
        import glb_assets as G
        self.assertNotIn("blender/style02_outfit_kit.py", G.ASSETS["character:s02:kai"]["sources"])

    def test_the_duo_bake_needs_nothing_three_js_lacks(self):
        import bake_v2
        import threejs_scene
        _, data = Showcase().bake(SCENE="duo")
        v2 = bake_v2.from_v1(data)
        self.assertEqual(sorted(c["asset_ref"] for c in v2["characters"].values()),
                         ["character:s02:elio@date", "character:s02:iris@date"])
        self.assertEqual(threejs_scene.missing_features(v2), [])
        fr = bake_v2.threejs_frame(v2, 60)
        self.assertIn("joint_Left_Elbow", fr["actors"]["elio"]["joints"])


class Colab(unittest.TestCase):
    def test_notebook_parses_and_never_approves(self):
        import ast
        nb = json.loads((ROOT / "tools/colab/oddtown_phase3b_colab.ipynb").read_text())
        code = [("".join(c["source"])) for c in nb["cells"] if c["cell_type"] == "code"]
        for c in code:
            ast.parse(c)
        joined = "\n".join(code)
        self.assertNotIn("production-approved", joined)
        self.assertNotIn("manifest.json", joined)


if __name__ == "__main__":
    unittest.main()
