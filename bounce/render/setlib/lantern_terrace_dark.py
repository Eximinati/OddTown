"""The same courtyard after the moon is gone: stars only, and the ring of dust it left."""
import importlib.util
import os

_spec = importlib.util.spec_from_file_location("lantern_base", os.path.join(os.path.dirname(os.path.abspath(__file__)), "lantern_terrace.py"))
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)


def build(rng, lk):
    _base.build(rng, lk, sky="starless", sky_floor="#5a68a8")
