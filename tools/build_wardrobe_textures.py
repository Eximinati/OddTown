"""Generate original 1024 px garment atlases with the host Python and Pillow."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageColor, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "blender"))
from style02_wardrobe import ASSET_DIR, uv_rects

# Nominal mapped dimensions match the block mesh proportions.
PANELS = {
    "kai-torso": ("#DCA128", (2,1,2), "fleece"),
    "kai-sleeve": ("#DCA128", (.98,.98,1.57), "fleece"),
    "kai-denim": ("#243C58", (.98,.98,1.599), "denim"),
    "nora-torso": ("#7A5C9E", (2,1,2), "knit"),
    "nora-sleeve": ("#7A5C9E", (.98,.98,1.57), "knit"),
    "nora-trouser": ("#293C41", (.98,.98,1.46), "twill"),
    "vance-torso": ("#383C46", (2,1,2), "suiting"),
    "vance-sleeve": ("#F0EDE1", (.98,.98,1.57), "poplin"),
    "vance-trouser": ("#353A44", (.98,.98,1.73), "suiting"),
}


def gaussian(v):
    return np.exp(-v*v)


def pinch(u,v,x,y,span,slope,bend,width):
    """Asymmetric ridge and valley that taper away from the tension point."""
    t = (u-x)/span
    arc = (v-y-slope*(u-x)-bend*(u-x)**2)/width
    return gaussian(t)*(gaussian(arc+.72)*.62-gaussian(arc-.38))


def panel(key,index,w,h,rgb,cloth):
    y,x = np.mgrid[0:h,0:w]
    u,v = x/max(w-1,1), y/max(h-1,1)
    front, back, side = index==0, index==1, index in (2,3)
    denim, knit = cloth=="denim", cloth=="knit"
    phase = index * 1.41
    field = (3.3*np.sin(4*u+5*v+phase)+2.4*np.cos(11*u-7*v+phase)+
             1.5*np.sin(21*u+13*v+phase))
    # Twill has a directional diagonal yarn instead of uncorrelated pixel speckle.
    if denim:
        field += 2.1*np.sin((x+y*.59)*2.03) + 1.0*np.cos(y*2.1)
    elif knit:
        field += 2.4*np.cos(x*1.19)*(.65+.35*np.cos(y*1.38))+.7*np.cos(y*1.38)
    else:
        field += .9*np.cos(x*1.87)+.7*np.sin(y*2.11)
    if index < 4:
        if "torso" in key:
            if front:
                field += 13*pinch(u,v,.14,.38,.24,.26,-.37,.032)
                field += 10*pinch(u,v,.91,.50,.29,-.31,.34,.036)
                field += 8*pinch(u,v,.39,.85,.21,-.34,.30,.035)
                field += 6*pinch(u,v,.69,.77,.19,.2,.53,.044)
            elif back:
                field += 8*pinch(u,v,.26,.22,.25,.24,-.25,.04)
                field += 8*pinch(u,v,.66,.82,.32,.17,.71,.05)
            else:
                field += 10*pinch(u,v,.49,.69,.44,-.26,.57,.041)
        elif "sleeve" in key:
            field += (14 if cloth=="fleece" else 9)*pinch(u,v,.48,.62,.51,-.20,.38,.038)
            field += 9*pinch(u,v,.31,.74,.38,.19,-.63,.034)
            field += 9*pinch(u,v,.72,.90,.29,-.29,.57,.03)
        elif denim:
            field += (20 if front else 10)*gaussian((u-.49)/.31)*gaussian((v-.51)/.33)
            if front:
                field += 11*gaussian((u-.43)/.24)*gaussian((v-.61)/.125)
                for k in range(3):
                    field += (13-2*k)*pinch(u,v,.34+k*.08,.11+k*.062,.42,-.27+k*.15,.43,.021+k*.002)
                field += 7*pinch(u,v,.58,.68,.39,.14,-.49,.025)
                field += 4*gaussian((u-.63)/.24)*gaussian((v-.63)/.14)
            elif back:
                field += 8*pinch(u,v,.36,.58,.46,-.24,.73,.034)
        else:
            field += 7*pinch(u,v,.38,.67,.37,-.19,.43,.024)
            if front and cloth == "suiting":
                crease = u-.49-.018*(v-.45)
                field += 5*gaussian((crease+.009)/.016)-4*gaussian((crease-.007)/.023)
    shift = np.array((.71,1.01,1.24) if denim else (1,1,1))
    image = Image.fromarray(np.clip(np.array(rgb)+field[...,None]*shift,0,255).astype("uint8"))
    draw = ImageDraw.Draw(image,"RGBA")

    def seam(points, thread, stitch=True):
        pts = [(round(a*(w-1)),round(b*(h-1))) for a,b in points]
        draw.line(pts, fill=(39,32,35,38), width=4, joint="curve")
        draw.line([(a+2,b+1) for a,b in pts], fill=(*rgb,110), width=2, joint="curve")
        if stitch:
            for (a,b),(c,d) in zip(pts,pts[1:]):
                length = max(1,round(np.hypot(c-a,d-b)))
                for i in range(2,length,7):
                    t, q = i/length, min((i+3)/length,1)
                    draw.line([(a+(c-a)*t,b+(d-b)*t),(a+(c-a)*q,b+(d-b)*q)],
                              fill=thread, width=1)

    if denim:
        thread = (169,135,100,200)
        if front:
            seam([(.0,.075),(.40,.077),(.69,.069),(1,.075)],thread)
            seam([(.76,.078),(.768,.149),(.825,.206),(.91,.233),(.994,.238)],thread)
        if back:
            seam([(0,.079),(.41,.121),(.67,.097),(1,.07)],thread)
            seam([(.27,.148),(.76,.156),(.74,.328),(.49,.374),(.30,.336),(.27,.148)],thread)
        if side:
            seam([(.38,0),(.388,.28),(.413,.57),(.41,1)],thread)
            seam([(.42,0),(.427,.28),(.451,.57),(.453,1)],(161,125,103,137))
    elif "sleeve" in key and index < 4:
        seam([(0,.134),(.29,.115),(.67,.109),(1,.134)],(231,211,196,114))
        if side:
            seam([(.72,0),(.77,.39),(.73,1)],(239,221,205,91))
    elif "torso" in key and index < 4:
        if side:
            seam([(.44,.02),(.43,.56),(.46,.97)],(232,205,192,104))
        if back:
            if cloth == "suiting":
                seam([(.33,.099),(.39,.42),(.357,.97)],(177,177,181,78),False)
                seam([(.67,.099),(.61,.42),(.643,.97)],(177,177,181,78),False)
            else:
                seam([(0,.173),(.26,.178),(.54,.196),(.75,.178),(1,.173)],(235,209,180,113))
    elif side:
        seam([(.55,0),(.57,.47),(.57,1)],(157,170,173,115))
    return image


def main():
    ASSET_DIR.mkdir(parents=True,exist_ok=True)
    for key,(color,dims,cloth) in PANELS.items():
        rgb = ImageColor.getrgb(color)
        atlas = Image.new("RGB",(1024,1024),rgb)
        for i,(x,y,w,h) in enumerate(uv_rects(*dims)):
            tile = panel(key,i,w,h,rgb,cloth)
            padded = np.pad(np.asarray(tile),((9,9),(9,9),(0,0)),mode="edge")
            atlas.paste(Image.fromarray(padded),(x-9,y-9))
        atlas.save(ASSET_DIR / f"{key}--basecolor--1024.png")
        print(key)


if __name__ == "__main__":
    main()
