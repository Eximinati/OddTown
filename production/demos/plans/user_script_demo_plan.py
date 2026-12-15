# Generator of bounce/clips/<clip>/plan.json (the plan is the source of truth once edited by hand; rerunning this overwrites it). Run from the repo root.
import json
T=["In this town, the coffee never gets cold.","Mr. Vance sets his mug on the desk and walks to the board.","Kai touches the mug. Still warm.","Vance writes one word on the board: Late."]
DESK=[7.8,-4.2,2.55]
BOARD=[{"region":{"pos":[0,-9.7,5.0],"size":[4.4,0.1,1.6]}}]
def sh(at,type,on,az,**k): return dict(at=at,type=type,on=on,az=az,world_az=True,**k)
MUG=lambda: dict(prop="mug",name="mug",pos=[DESK[0],DESK[1],DESK[2]],yaw=0)
beats=[
 dict(text=T[0],set="classroom",lighting="warm_afternoon",place={"vance":[1.0,-6.6,-60],"kai":[-3.3,6.0,180]},
  do=[dict(who="vance",do="run",to=[5.2,-4.8],at=0),dict(who="vance",do="hold",item="mug",at=0),dict(who="vance",do="face",face="neutral",at=0),dict(who="kai",do="face",face="curious",at=0)],
  shots=[sh(0,"tracking","vance",-60,follow=True),sh("w4","medium_close","vance",-60)]),
 dict(text=T[1],set="classroom",lighting="warm_afternoon",place={"vance":[6.2,-5.0,-60],"kai":[-3.3,6.0,180]},
  props=[MUG()],
  do=[dict(who="vance",do="face",face="neutral",at=0),dict(who="vance",do="walk",to=[1.5,-6.4],at="w7"),dict(who="vance",do="face",face="neutral",at="w7"),dict(who="kai",do="face",face="curious",at=0)],
  shots=[sh(0,"medium","vance",-60),sh("w7","tracking","vance",105,follow=True)]),
 dict(text=T[2],set="classroom",lighting="warm_afternoon",place={"vance":[1.5,-6.4,-2],"kai":[5.4,-2.4,150]},
  props=[MUG()],
  do=[dict(who="kai",do="face",face="surprised",at="w4"),dict(who="kai",do="point",at="w1"),dict(who="vance",do="face",face="neutral",at=0)],
  shots=[sh(0,"medium_close","kai",150),sh("w1","insert","prop:mug",20,el=22,fov=26),sh("w4","close","kai",150)]),
 dict(text=T[3],set="classroom",lighting="warm_afternoon",place={"vance":[1.5,-6.4,-2],"kai":[5.4,-2.4,150]},
  props=[MUG()],
  do=[dict(who="vance",do="draw",at="w1",until="w6",item="chalk"),dict(who="vance",do="face",face="neutral",at=0),dict(who="kai",do="face",face="worried",at=0)],
  signs=[dict(color="#fde68a",pos=[0.0,-9.71,5.2],size=1.0,style="chalk",text="LATE",show="w6",write=0.7,sfx="ui_confirm")],
  shots=[sh(0,"medium","vance",0),sh("w6","insert",BOARD,0,fov=48),sh("w8","medium_close","kai",150)]),
]
json.dump(dict(cast={"kai":"s02:kai","vance":"s02:vance"},aspect="9:16",beats=beats),open('bounce/clips/user_script_demo/plan.json','w',encoding='utf8'),indent=1)
