"""Principled materials from the 1.1B design tokens (docs/subphase_1_1b/tokens.json is the only authority).

Hex colours are display sRGB and are decoded to scene-linear here, exactly once. Use token_mat() for flat or
tinted surfaces and image_mat() for textured ones; never retype roughness/specular numbers in asset code.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKENS = json.load(open(os.path.join(ROOT, "docs", "subphase_1_1b", "tokens.json"), encoding="utf-8"))

_INPUTS = (("roughness", "Roughness"), ("metallic", "Metallic"), ("specular_ior_level", "Specular IOR Level"),
           ("transmission", "Transmission Weight"), ("anisotropic", "Anisotropic"),
           ("emission_strength", "Emission Strength"))


def lin(hex_color):
    """'#RRGGBB' display sRGB -> scene-linear (r, g, b)."""
    h = hex_color.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def palette(name="school"):
    return TOKENS["palettes"][name]


def shade(hex_color, factor):
    """Display-space darker (<1) or lighter (>1) version of a hex colour."""
    h = hex_color.lstrip("#")
    return "#" + "".join("%02X" % max(0, min(255, round(int(h[i:i + 2], 16) * factor))) for i in (0, 2, 4))


def _setup(name, family, over):
    import bpy
    recipe = dict(TOKENS["materials"][family])
    unknown = set(over) - set(recipe)
    if unknown:
        raise KeyError("unknown material factor(s) %s" % sorted(unknown))
    recipe.update(over)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat["oddtown_token"] = family
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, socket in _INPUTS:
        if socket in bsdf.inputs:
            bsdf.inputs[socket].default_value = recipe[key]
    return mat, bsdf, recipe


def token_mat(name, family, color=None, **over):
    """Flat material of a token family. `color` overrides the family's base hex."""
    mat, bsdf, recipe = _setup(name, family, over)
    rgba = (*lin(color or recipe["base"]), 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    mat.diffuse_color = rgba
    if recipe["emission_strength"] > 0:
        bsdf.inputs[BC_IN("Emission Color")].default_value = rgba
    return mat


def image_mat(name, family, image_path, **over):
    """Textured material of a token family: the image (sRGB colour map) drives Base Color."""
    import bpy
    mat, bsdf, _ = _setup(name, family, over)
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path, check_existing=True)
    tex.interpolation = "Linear"
    tex.extension = "EXTEND"
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat
