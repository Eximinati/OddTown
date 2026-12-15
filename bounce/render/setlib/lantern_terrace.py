"""Lantern Terrace: the Nine Lantern Sect's courtyard above the Cloud Sea at night: green-tiled halls, the bell tower,
the seven-roofed pagoda, the life-lantern tree at the west edge (picture left), the Choosing Stand. Original geometry.
The moon is not part of the set: the story moves it.
"""
import backdrop
import murim_kit as M
import set_kit

GREEN, GREEN_EDGE = "#2F6E62", "#214E47"


def build(rng, lk, sky="moonlit", sky_floor="#8695c4"):
    s = set_kit.Set("lterrace", rng)
    backdrop.add(sky, floor=sky_floor)
    M.terrace(s, colors=("#BDB6C4", "#AFA8B8", "#C8C2CF"), gap="#6F687C", x=(-19, 19), y=(-17, 16), size=2.6)
    # the Kitchen Hall is a prop (it gets swept away): here is only the bare floor it stands on
    s.box((-11.0, -12.0, 0.0), (8.2, 5.2, 0.06), "#6F5A50", rough=0.9)
    M.pagoda(s, -19.0, -15.0, tiers=7, width=5.6, tiles=GREEN, tile_edge=GREEN_EDGE)
    M.bell_tower(s, 6.8, -13.5, GREEN, GREEN_EDGE)
    M.lantern_tree(s, 14.5, -7.5, live=0, size=2.4)      # the live lanterns are props (one goes out)
    M.choosing_stand(s, 0.0, -5.2)
    M.floor_seal(s, 0.0, 2.6, 5.2)
    M.lion(s, -5.4, -9.5, face=1)
    M.lion(s, 3.0, -11.5, face=-1)
    for x, y in ((-8.2, -5.0), (7.6, -5.5), (-13.0, 4.0), (13.0, 3.0)):
        M.lantern_post(s, x, y)
        s.point((x, y + 0.9, 3.5), "#FFB060", 90.0, 0.6)
    M.plum(s, -15.0, -4.0, size=1.2, lean=1.0, blossom=("#D9749F", "#E98FB8"))
    for x in (-6.0, 6.0):                                    # warm spill from unseen lanterns, for faces
        s.point((x, 8.0, 4.5), "#FFC48A", 220.0, 2.0)
    M.fallen_petals(s, 240, x=(-12, 13), y=(-10, 10), colors=("#E98FB8", "#F3B6D0"))
    M.merge(s)
    s.build()
