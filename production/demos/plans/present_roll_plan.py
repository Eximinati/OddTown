# Generator of bounce/clips/<clip>/plan.json (the plan is the source of truth once edited by hand; rerunning this overwrites it). Run from the repo root.
import json
texts=["Every morning, Professor Vance calls a name nobody answers.","Nora. Her desk has been empty for three years.","But I can see her, raising her hand in the back row. And every morning, her glow fades a little more.","Every day, Vance marks her absent in his roll book. Every day, she keeps raising her hand.","So I asked him why he never stops calling. He stared at her empty desk.","If I stop, he whispered, she is really gone. I had never seen a teacher cry without making a sound.","Her hand was shaking. She was almost gone. So I stepped forward. Present, I shouted.","Light poured out of her desk. For one second, he could see her. She waved. The roll book fell from his hands.","Then he took his chalk and wrote present, for the first time in three years.","Now every morning he calls her name. And this time, she answers."]
# layout: students face the board (yaw 180) and are filmed from the board side (az 180); Vance faces the class (yaw ~0) and is filmed from the back (az 0)
V=[1.5,-5.2,-2]; N=[3.9,7.6,180]; KB=[-3.3,7.6,180]; KF=[-1.0,-2.6,5]
DESK_REGION=[{"region":{"pos":[6.6,7.6,2.4],"size":[2.6,1.8,1.2]}}]
BOARD=[{"region":{"pos":[0,-9.7,5.0],"size":[4.4,0.1,1.6]}}]
def hold_book(until=None):
    d=dict(who="vance",do="hold",item="roll_book",at=0)
    if until: d["until"]=until
    return d
HAND=lambda **k: dict(do="pose",pose={"rarm.swing":165,"rarm.raise":-6,"head.tilt":6},keep=True,who="nora",**k)
def sh(at,type,on,az,**k): return dict(at=at,type=type,on=on,az=az,world_az=True,**k)
def sign(text,show,size=1.1,color="#fde68a",sfx="ui_confirm",write=0.6): return dict(color=color,pos=[0.0,-9.71,5.2],size=size,style="chalk",text=text,show=show,write=write,sfx=sfx)
GL=lambda at,i,dur,**k: dict(kind="glow",at=at,on="nora",color="#6fb2ff",dur=dur,intensity=i*1.5,z=3.4,scale=1.9,**k)
beats=[]
beats.append(dict(text=texts[0],set="classroom",lighting="bright_everyday",
 place={"kai":[-3.3,-8.2,0],"vance":V},
 do=[dict(who="kai",do="run",to=[-3.3,7.0],at=0),dict(who="kai",do="face",face="nervous",at=0),hold_book(),dict(who="vance",do="face",face="neutral",at=0)],
 signs=[sign("ROLL\nCALL",0.0)],
 shots=[sh(0,"tracking","kai",0,follow=True),sh("w3","medium_close","vance",0),sh("w6","medium","vance",15)]))
beats.append(dict(text=texts[1],set="classroom",lighting="dramatic_mystery_classroom",
 place={"kai":KB,"vance":V},
 do=[hold_book(),dict(who="vance",do="face",face="sad",at="w6"),dict(who="kai",do="face",face="curious",at=0),dict(who="kai",do="gaze",dir="right",at=0)],
 signs=[sign("NORA",0.0,size=1.4,write=0.5)],
 shots=[sh(0,"medium_close","vance",0),sh("w1","wide",DESK_REGION,180,fov=42),sh("w5","close","kai",180)]))
beats.append(dict(text=texts[2],set="classroom",lighting="night_interior",
 place={"kai":KB,"nora":N,"vance":V},
 do=[hold_book(),dict(who="nora",do="hide",at=0),dict(who="nora",do="show",at="w3"),HAND(at="w5"),dict(who="nora",do="face",face="sad",at="w5"),
     dict(who="kai",do="face",face="surprised",at=0),dict(who="kai",do="gaze",dir="right",at=0),dict(who="kai",do="face",face="worried",at="w12")],
 fx=[dict(kind="appear_burst",at="w3",on="nora",color="#bcd8ff"),GL("w3",0.8,5.5)],
 shots=[sh(0,"medium_close","kai",180),sh("w5","reveal","nora",180),sh("w8","two_shot",["kai","nora"],180),sh("w12","close","nora",175),sh("w16","push_in","nora",185)]))
beats.append(dict(text=texts[3],set="classroom",lighting="night_interior",
 place={"kai":KB,"nora":N,"vance":V},
 do=[hold_book(),dict(who="vance",do="face",face="tired",at=0),dict(who="vance",do="look",nod=18,at="w3"),HAND(at=0),dict(who="nora",do="face",face="sad",at=0),dict(who="kai",do="face",face="worried",at=0)],
 fx=[GL(0,0.6,5.5)],
 signs=[sign("ABSENT",  "w5",size=0.8,color="#fda4af",sfx="ui_error",write=0.7)],
 shots=[sh(0,"medium","vance",0),sh("w3","close","vance",5),sh("w5","insert",BOARD,0,fov=48),sh("w10","close","nora",180),sh("w13","medium_close","nora",170)]))
beats.append(dict(text=texts[4],set="classroom",lighting="night_interior",
 place={"kai":KB,"nora":N,"vance":V},
 do=[hold_book(),dict(who="kai",do="run",to=[KF[0],KF[1]],at=0),dict(who="kai",do="face",face="determined",at=0),dict(who="kai",do="turn",yaw=KF[2],at="w8"),
     HAND(at=0),dict(who="nora",do="face",face="sad",at=0),
     dict(who="vance",do="face",face="sad",at="w9"),dict(who="vance",do="gaze",dir="down",at="w9")],
 fx=[GL(0,0.5,5.2)],
 shots=[sh(0,"tracking","kai",150,follow=True),sh("w5","medium","kai",165),sh("w8","two_shot",["kai","vance"],0),sh("w10","close","vance",0),sh("w13","medium_close","nora",175)]))
beats.append(dict(text=texts[5],set="classroom",lighting="emotional_closeup",
 place={"kai":KF,"nora":N,"vance":V},
 do=[hold_book(),dict(who="vance",do="face",face="sad",at=0),dict(who="vance",do="face",face="teary",at="w9"),dict(who="kai",do="face",face="worried",at="w9"),
     dict(who="kai",do="gaze",dir="right",at=0),HAND(at=0),dict(who="nora",do="face",face="sad",at=0)],
 fx=[GL(0,0.4,6.4)],
 shots=[sh(0,"medium_close","vance",0),sh("w3","close","vance",8),sh("w8","two_shot",["kai","vance"],0),sh("w9","extreme_close","vance",0),sh("w16","close","kai",0),sh("w18","pull_back",["kai","vance"],0)]))
beats.append(dict(text=texts[6],set="classroom",lighting="night_interior",
 place={"kai":KF,"nora":N,"vance":V},
 do=[hold_book(),dict(who="vance",do="face",face="sad",at=0),
     dict(who="nora",do="pose",pose={"rarm.swing":165,"rarm.raise":-6,"head.tilt":6},keep=True,at=0),
     dict(who="nora",do="pose",pose={"rarm.swing":150,"rarm.raise":-2,"head.tilt":8},keep=True,at="w2"),
     dict(who="nora",do="pose",pose={"rarm.swing":168,"rarm.raise":-8,"head.tilt":5},keep=True,at="w3"),
     dict(who="nora",do="face",face="scared",at="w1"),
     dict(who="kai",do="face",face="determined",at="w8"),dict(who="kai",do="walk",to=[-1.2,-1.6],at="w9"),
     dict(who="kai",do="face",face="shocked",at="w12",intensity=1.0),dict(who="kai",do="say",at="w12",until="w14+0.5")],
 fx=[GL(0,0.3,5.4,pulse=1.0)],
 shots=[sh(0,"close","nora",180),sh("w3","extreme_close","nora",175),sh("w4","medium","nora",185),sh("w8","medium_close","kai",5),sh("w12","low_angle","kai",0)]))
beats.append(dict(text=texts[7],set="classroom",lighting="magical_discovery",not_shown={"fell":"the roll book falls as a moving prop (path keys), not as a person","hands":"the book leaves Vance's hand (held item released); no handover"},
 place={"kai":[-1.2,-1.6,5],"nora":N,"vance":V},
 props=[dict(prop="roll_book",name="roll_book",path=[[0.0,V[0]+0.3,V[1]+1.4,0,-50.0],["w15-0.02",V[0]+0.3,V[1]+1.4,0,-50.0],["w15",V[0]+0.3,V[1]+1.4,0,3.0],["w16",V[0]+0.5,V[1]+1.6,35,0.12]],pos=[V[0]+0.5,V[1]+1.6,0.12],yaw=35)],
 do=[hold_book("w15"),dict(who="vance",do="face",face="shocked",at="w9",intensity=1.0),
     dict(who="kai",do="face",face="happy",at="w6"),dict(who="nora",do="face",face="happy",at="w6"),dict(who="nora",do="wave",at="w13")],
 fx=[dict(kind="light_pulse",at=0,pos=[N[0]-2.4,N[1]-0.5,3.0],color="#cfe3ff",dur=1.6,peak=900,z=3),
     dict(kind="shockwave",at=0,pos=[N[0],N[1],0.08],color="#bcd8ff",radius=5.5),
     dict(kind="motes",at="w1",on="nora",color="#bcd8ff",mode="rise",n=24,dur=3.0,z=1.2),
     dict(kind="glow",at=0,on="nora",color="#e6f0ff",dur=6.5,intensity=1.4,z=3.4,scale=2.0)],
 shots=[sh(0,"wide","nora",180,fov=42),sh("w6","close","nora",175),sh("w9","medium_close","vance",0),sh("w13","medium_close","nora",185),sh("w16","insert","prop:roll_book",-50,el=30,fov=26),sh("w18","low_angle","vance",5)]))
beats.append(dict(text=texts[8],set="classroom",lighting="warm_afternoon",
 place={"kai":[-1.2,-1.6,5],"nora":N,"vance":[1.5,-6.4,2]},
 do=[dict(who="vance",do="draw",at="w5",until="w8",item="chalk"),dict(who="vance",do="face",face="relieved",at=0),
     dict(who="nora",do="face",face="happy",at=0),dict(who="nora",do="pose",pose="wave",keep=True,at=0),dict(who="kai",do="face",face="happy",at=0)],
 fx=[dict(kind="glyph_burst",at="w7",color="#ffd36e",region=[0,-9.7,5.2,3.2,1.2]),GL(0,0.9,4.5)],
 signs=[sign("PRESENT","w6",size=0.7,write=0.8)],
 shots=[sh(0,"medium","vance",0),sh("w5","insert",BOARD,0,fov=48),sh("w8","medium_close","nora",180),sh("w10","close","vance",5)]))
beats.append(dict(text=texts[9],set="classroom",lighting="warm_afternoon",
 place={"kai":KB,"nora":N,"vance":V},
 do=[hold_book(),dict(who="vance",do="face",face="neutral",at=0),dict(who="vance",do="face",face="happy",at="w6"),
     HAND(at=0),dict(who="nora",do="face",face="happy",at=0),dict(who="nora",do="nod",at="w10"),dict(who="kai",do="face",face="happy",at=0),dict(who="kai",do="gaze",dir="right",at=0)],
 fx=[GL(0,1.0,4.3),dict(kind="motes",at="w10",on="nora",color="#ffe6a8",mode="rise",n=18,dur=2.0,z=1.2)],
 shots=[sh(0,"medium_close","vance",0),sh("w4","two_shot",["kai","nora"],180),sh("w7","push_in","nora",180),sh("w11","wide",["kai","nora"],180)]))
plan=dict(cast={"kai":"s02:kai","nora":"s02:nora","vance":"s02:vance"},aspect="9:16",beats=beats)
json.dump(plan,open('bounce/clips/present_roll/plan.json','w',encoding='utf8'),indent=1)
