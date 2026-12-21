"""Metal and glass in OddTown's own materials (sets.mat, proplib._m, set_kit.Set.mat): no Blender needed.

bpy and mathutils are replaced by small stand-ins, so this checks what sets.mat writes into a Principled BSDF:
existing calls are unchanged, metallic sets Metallic, glass sets transmission under the input name of each Blender
version, and legacy EEVEE (3.6, the owner's PC) gets screen-space refraction only when a material asks for glass.
"""
import builtins
import importlib
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class _Socket:
    def __init__(self):
        self.default_value = None


class _Inputs(dict):
    def __init__(self, names):
        super().__init__((n, _Socket()) for n in names)


class _Material:
    def __init__(self, name, input_names):
        self.name = name
        self.use_nodes = False
        self.use_screen_refraction = False
        self.node_tree = types.SimpleNamespace(nodes={"Principled BSDF": types.SimpleNamespace(inputs=_Inputs(input_names))})


def _fake_bpy(version):
    old = version < (4, 0, 0)
    names = ["Base Color", "Roughness", "Metallic", "IOR", "Emission Strength",
             "Specular" if old else "Specular IOR Level", "Emission" if old else "Emission Color",
             "Transmission" if old else "Transmission Weight"]
    eevee = types.SimpleNamespace(use_ssr=False, use_ssr_refraction=False)
    bpy = types.ModuleType("bpy")
    bpy.app = types.SimpleNamespace(version=version)
    bpy.context = types.SimpleNamespace(scene=types.SimpleNamespace(eevee=eevee))
    made = []

    def new(name):
        m = _Material(name, names)
        made.append(m)
        return m
    bpy.data = types.SimpleNamespace(materials=types.SimpleNamespace(new=new))
    return bpy, made


class MetalGlass(unittest.TestCase):
    def load(self, version):
        bpy, made = _fake_bpy(version)
        mathutils = types.ModuleType("mathutils")
        mathutils.Vector = tuple
        old = {k: sys.modules.get(k) for k in ("bpy", "mathutils", "sets")}
        sys.modules.update(bpy=bpy, mathutils=mathutils)
        sys.modules.pop("sets", None)
        sys.path.insert(0, str(ROOT / "bounce" / "render"))
        had = hasattr(builtins, "BC_IN")
        prev = getattr(builtins, "BC_IN", None)
        names = {"Emission Color": "Emission", "Specular IOR Level": "Specular"}
        builtins.BC_IN = lambda n: names.get(n, n) if version < (4, 0, 0) else n

        def restore():
            sys.path.remove(str(ROOT / "bounce" / "render"))
            for k, v in old.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v
            if had:
                builtins.BC_IN = prev
            else:
                del builtins.BC_IN
        self.addCleanup(restore)
        return importlib.import_module("sets"), bpy, made

    def inputs(self, m):
        return m.node_tree.nodes["Principled BSDF"].inputs

    def test_existing_calls_are_unchanged(self):
        for version in ((3, 6, 23), (4, 2, 0)):
            sets, bpy, made = self.load(version)
            m = sets.mat("plain", "#C9A24A", 0.3, 0.0, 0.35)
            i = self.inputs(m)
            self.assertIsNone(i["Metallic"].default_value)
            self.assertIsNone(i["IOR"].default_value)
            self.assertFalse(m.use_screen_refraction)
            self.assertFalse(bpy.context.scene.eevee.use_ssr)

    def test_metal(self):
        sets, bpy, made = self.load((3, 6, 23))
        i = self.inputs(sets.mat("brass", "#C9A24A", 0.28, metallic=1.0))
        self.assertEqual(i["Metallic"].default_value, 1.0)
        self.assertIsNone(i["Transmission"].default_value)
        self.assertFalse(bpy.context.scene.eevee.use_ssr)       # metal alone changes no scene setting

    def test_glass_on_blender_36_turns_on_refraction(self):
        sets, bpy, made = self.load((3, 6, 23))
        m = sets.mat("bulb", "#E8F4FF", 0.05, glass=1.0)
        self.assertEqual(self.inputs(m)["Transmission"].default_value, 1.0)
        self.assertEqual(self.inputs(m)["IOR"].default_value, 1.45)
        self.assertTrue(m.use_screen_refraction)
        ee = bpy.context.scene.eevee
        self.assertTrue(ee.use_ssr and ee.use_ssr_refraction)

    def test_glass_on_blender_42_uses_the_new_input_name(self):
        sets, bpy, made = self.load((4, 2, 0))
        m = sets.mat("bulb", "#E8F4FF", 0.05, glass=1.0, ior=1.5)
        self.assertEqual(self.inputs(m)["Transmission Weight"].default_value, 1.0)
        self.assertEqual(self.inputs(m)["IOR"].default_value, 1.5)
        self.assertFalse(bpy.context.scene.eevee.use_ssr)        # EEVEE Next and Cycles need no switch

    def test_kits_pass_metal_and_glass_through(self):
        src = (ROOT / "bounce" / "render" / "proplib.py").read_text(encoding="utf-8")
        for method in ("def box(", "def cyl(", "def torus(", "def sphere("):
            line = next(x for x in src.splitlines() if x.strip().startswith(method))
            self.assertIn("metallic=0.0, glass=0.0", line, method)
        self.assertIn("metallic=metallic, glass=glass", (ROOT / "blender" / "set_kit.py").read_text(encoding="utf-8"))

    def test_legacy_render_keeps_refraction_for_glass_only(self):
        src = (ROOT / "bounce" / "render" / "blender_render.py").read_text(encoding="utf-8")
        self.assertIn('("use_ssr", glass)', src)
        self.assertIn('("use_ssr_refraction", glass)', src)


if __name__ == "__main__":
    unittest.main()
