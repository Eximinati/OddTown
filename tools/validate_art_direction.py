"""Validate and resolve Oddtown art-direction review inputs (stdlib only)."""

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "docs/subphase_1_1b/tokens.json"
ROLE_NAMES = set("""primary secondary accent neutral background foreground
character_signature story_object magic warning danger environmental_highlight""".split())
MATERIAL_FACTORS = set("""roughness metallic specular_ior_level transmission
anisotropic emission_strength""".split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rgb(value):
    return isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value)


def between(value, low, high):
    return type(value) in (int, float) and math.isfinite(value) and low <= value <= high


def override(config, layer, palette):
    require(isinstance(layer, dict), "Override must be an object")
    require(set(layer) <= {"palette", "colors", "lighting"}, "Unknown override field")
    selected = layer.get("palette", palette)
    require(isinstance(selected, str) and selected in config["palettes"],
            f"Unknown palette {selected!r}")
    colors = layer.get("colors", {})
    require(isinstance(colors, dict) and colors.keys() <= ROLE_NAMES
            and all(rgb(value) for value in colors.values()), "Invalid color role or hex")
    if "lighting" in layer:
        light = layer["lighting"]
        require(isinstance(light, str) and light in config["lighting"],
                f"Unknown lighting preset {light!r}")
    return selected, colors


def validate(config):
    require(type(config["schema_version"]) is int and config["schema_version"] == 1,
            "Unsupported schema version")
    for name, palette in config["palettes"].items():
        require(palette.keys() == ROLE_NAMES and all(rgb(value) for value in palette.values()),
                f"Invalid palette {name}")
    for name, material in config["materials"].items():
        require(material.keys() == MATERIAL_FACTORS | {"base"} and rgb(material["base"]),
                f"Invalid material fields in {name}")
        for field in MATERIAL_FACTORS:
            maximum = 100 if field == "emission_strength" else 1
            require(between(material[field], 0, maximum), f"{name}.{field} is out of range")
    for name, light in config["lighting"].items():
        require(bool(light["key"]) and light["contrast"] in {"soft", "medium", "deep"}
                and between(light["exposure"], -8, 8), f"Invalid lighting preset {name}")
    studio_palette, _ = override(config, {"palette": config["studio"]["palette"]}, None)
    caption = config["studio"]["caption"]
    for mode in ("portrait", "landscape"):
        left, top, right, bottom = caption[f"{mode}_insets"]
        require(all(between(v, 0, .49) for v in (left, top, right, bottom)),
                f"Invalid {mode} caption insets")
    for name, style in config["styles"].items():
        require(isinstance(style["capabilities"], list)
                and all(isinstance(item, str) for item in style["capabilities"]),
                f"Invalid capabilities for {name}")
        override(config, style["defaults"], studio_palette)
        for candidate in style.get("candidates", {}).values():
            require(len(candidate["bounds"]) == 3 and all(between(v, .01, 100)
                    for v in candidate["bounds"]), f"Invalid dimensions for {name}")


def resolve(config, style_id, series, scene):
    require(style_id in config["styles"], f"Unknown style {style_id!r}")
    style = config["styles"][style_id]
    require(isinstance(series, dict), "Series must be an object")
    requested = series.get("requires", [])
    require(isinstance(requested, list) and all(isinstance(v, str) for v in requested)
            and set(requested) <= set(style["capabilities"]),
            f"Unsupported capabilities for {style_id}: {requested!r}")
    palette = config["studio"]["palette"]
    colors = config["palettes"][palette].copy()
    lighting = None
    for layer in (style["defaults"], {k: v for k, v in series.items() if k != "requires"}, scene):
        selected, changes = override(config, layer, palette)
        if "palette" in layer:
            colors = config["palettes"][selected].copy()
        colors.update(changes)
        palette = selected
        lighting = layer.get("lighting", lighting)
    return {"palette": palette, "colors": colors, "lighting": lighting}


def read_json(path):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate key {key!r} in {path}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokens", type=Path, default=TOKENS)
    parser.add_argument("--style")
    parser.add_argument("--series", type=Path)
    parser.add_argument("--scene", type=Path)
    args = parser.parse_args()
    try:
        config = read_json(args.tokens)
        validate(config)
        require(args.style or not (args.series or args.scene), "--style is required for overrides")
        if args.style:
            series = read_json(args.series) if args.series else {}
            scene = read_json(args.scene) if args.scene else {}
            print(json.dumps(resolve(config, args.style, series, scene), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"Art-direction validation failed: {error}\n")
    print(f"0 problem(s) in art-direction tokens {config['revision']}")


if __name__ == "__main__":
    main()
