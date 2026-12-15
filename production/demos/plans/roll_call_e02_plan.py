# Generator of bounce/clips/<clip>/plan.json (the plan is the source of truth once edited by hand; rerunning this overwrites it). Run from the repo root.
import json
T=["Episode two. Mr. Vance leaves the roll book open on his desk.","Kai reads the page and goes pale: his own name is marked absent.","Nora points at his desk. A glow is rising from it."]
D=[7.8,-4.2,2.55]
KD=[-6.6,7.6,2.39]
def sh(at,type,on,az,**k): return dict(at=at,type=type,on=on,az=az,world_az=True,**k)
BOOK=lambda: dict(prop="roll_book",name="roll_book",pos=[D[0],D[1],D[2]],yaw=0)
beats=[
 dict(text=T[0],set="classroom",lighting="supernatural_mystery",place={"vance":[1.0,-6.6,-60],"kai":[-0.5,-1.0,150]},
  do=[dict(who="vance",do="run",to=[5.2,-4.8],at=0),dict(who="vance",do="hold",item="roll_book",at=0),dict(who="vance",do="face",face="neutral",at=0),dict(who="kai",do="face",face="curious",at=0)],
  shots=[sh(0,"tracking","vance",-60,follow=True),sh("w4","medium_close","vance",-60)]),
 dict(text=T[1],set="classroom",lighting="supernatural_mystery",place={"vance":[1.5,-6.4,-2],"kai":[5.4,-2.4,150]},
  props=[BOOK()],
  do=[dict(who="vance",do="face",face="neutral",at=0),dict(who="kai",do="face",face="curious",at=0),dict(who="kai",do="face",face="scared",at="w7",intensity=1.0)],
  shots=[sh(0,"medium_close","kai",150),sh("w3","insert","prop:roll_book",20,el=24,fov=26),sh("w7","close","kai",150)]),
 dict(text=T[2],set="classroom",lighting="night_interior",place={"vance":[1.5,-6.4,-2],"kai":[-0.5,-2.4,150],"nora":[3.9,7.6,180]},
  props=[BOOK()],
  do=[dict(who="nora",do="point",at="w1"),dict(who="nora",do="face",face="worried",at=0),dict(who="vance",do="face",face="neutral",at=0),dict(who="kai",do="face",face="scared",at=0)],
  fx=[dict(kind="glow",at="w5",pos=[KD[0],KD[1],3.4],color="#6fb2ff",dur=3.0,intensity=2.0,scale=1.9),dict(kind="motes",at="w5",pos=[KD[0],KD[1],2.6],color="#bcd8ff",mode="rise",n=18,dur=2.5)],
  shots=[sh(0,"medium_close","nora",180),sh("w5","wide",[{"region":{"pos":[KD[0],KD[1],2.4],"size":[2.6,1.8,1.2]}}],180,fov=42)]),
]
json.dump(dict(cast={"kai":"s02:kai","nora":"s02:nora","vance":"s02:vance"},aspect="9:16",beats=beats),open('bounce/clips/roll_call_e02/plan.json','w',encoding='utf8'),indent=1)
