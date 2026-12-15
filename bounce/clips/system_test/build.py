import json, os
here = os.path.dirname(os.path.abspath(__file__))


def w(text, follow=None, show="w0", hud=False, style="holo", **kw):
    d = dict(text=text, show=show, style=style, focus=True, **kw)
    if follow:
        d["follow"] = follow
    else:
        d["hud"] = True
    return d


def cam(eye, to, fov, at="w0", **kw):
    return dict(at=at, cam=eye, to=to, fov=fov, **kw)


beats = [
    dict(text="In this world, everyone has a level over their head.", set="school_courtyard", life=[0, 0],
         place={"tao": [2.3, 1.0, 14], "bram": [-2.5, 0.6, -16]},
         do=[dict(who="tao", do="drop", at="w0"), dict(who="tao", do="pose", at="w4", pose="shrug"), dict(who="bram", do="pose", at="w5", pose="wave")],
         signs=[w("TAO\nLv. 1", "tao"), w("BRAM\nLv. 80", "bram", show="w5")],
         shots=[cam([0.0, 16.0, 5.4], [-0.1, 0.8, 4.6], 42, move="push", amount=0.2)]),
    dict(text="Mine walks wherever I walk.", set="school_courtyard", life=[0, 0],
         place={"tao": [2.4, -3.0, 40]},
         do=[dict(who="tao", do="walk", to=[-0.6, 2.6], at="w0")],
         signs=[w("Lv. 1", "tao")],
         shots=[cam([-0.5, 15.0, 6.0], [0.6, 0.0, 4.0], 42, on=["tao"], move="hold")]),
    dict(text="Then a quest appeared.", set="school_courtyard", life=[0, 0],
         place={"tao": [0.0, 1.0, 0], "vesper": [-2.3, -0.2, -20]},
         do=[dict(who="vesper", do="hold", at="w0", item="duster", arm="down"),
             dict(who="vesper", do="pose", at="w0", pose={"rarm.swing": 48, "rarm.raise": 34}),
             dict(who="tao", do="face", at="w2", face="shocked")],
         signs=[w("NEW QUEST\nSweep the yard", hud=True, show="w2")],
         shots=[cam([0.2, 14.5, 4.8], [-1.0, 0.6, 4.0], 40, move="push", amount=0.1),
                cam([-2.0, 8.5, 5.0], [-0.4, 1.0, 4.6], 38, at="w3", move="push", amount=0.14)]),
    dict(text="Fail it and you lose one life!", set="lantern_terrace", life=[0, 0],
         place={"tao": [0.0, 1.0, 0]},
         do=[dict(who="tao", do="face", at="w0", face="scared"), dict(who="tao", do="shock", at="w4")],
         signs=[w("WARNING\nFail = -1 life", "tao", show="w3", style="holo_red")]),
    dict(text="Old systems use green jade.", set="lantern_terrace", life=[0, 0],
         place={"tao": [1.4, 1.0, 8]},
         signs=[w("TAO\nLv. 2", "tao", style="jade"), w("LAST CHANCE", hud=True, style="jade_red", show="w3")],
         shots=[cam([0.0, 17.0, 5.4], [0.4, 0.8, 4.8], 42, move="push", amount=0.1)]),
]
json.dump(dict(cast={"tao": "s08:tao", "bram": "s01:bram", "vesper": "s06:vesper"}, belly=False, beats=beats),
          open(os.path.join(here, "plan.json"), "w", encoding="utf-8"), indent=1)
open(os.path.join(here, "script.txt"), "w", encoding="utf-8").write(" ".join(b["text"] for b in beats))
