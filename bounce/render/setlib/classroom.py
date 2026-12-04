"""Style 02 classroom, with the teaching wall at -Y and entry on +X."""
import math
from pathlib import Path

import bpy

import lighting_presets
import school_props as p
import sets
from style02_materials import image_mat, palette, shade

POSTERS = Path(__file__).resolve().parents[3] / "assets/style02/posters"
ROWS = (.8, 4.2, 7.6)
COLUMNS = (-6.6, 0, 6.6)
WINDOWS = (-6.3, 0, 6.3)


def materials(mystery):
    school = palette("school")
    finish = p.surface
    upper = school["background"]
    lower = shade(school["primary"], 1.24)
    return {
        "wall": p.grain(finish("painted_wall", upper), upper, (1.9,1.9,1.9), .027, .003),
        "lower": p.grain(finish("painted_wall", lower), lower, (2.7,2.7,2.7), .037, .003),
        "trim": finish("painted_wood", school["foreground"]),
        "ivory": finish("painted_wood", "#F1E7D5"),
        "steel": finish("painted_metal", "#52615F", roughness=.66),
        "rubber": finish("plastic", "#323940", roughness=.86),
        "edge": finish("painted_wood", "#754D36"),
        "oak": p.grain(finish("natural_wood", "#C49868"), "#C49868", (.65,18,18), .13,.014),
        "laminate": p.grain(finish("natural_wood", "#D6B487"), "#D6B487", (.44,16,18), .14,.015),
        "seat": p.grain(finish("plastic","#467B7B",roughness=.78), "#467B7B", (26,26,26), .034,.006),
        "board": p.grain(finish("chalkboard","#254842"), "#254842", (.95,6.3,9.2), .095,.005),
        "door": finish("painted_wood", "#64807D"),
        "metal": finish("brushed_metal", "#BCAB90"),
        "light": finish("painted_wood","#FFF0D7",emission_strength=1.0),
        "glass": finish("painted_metal","#779898"),
        "turf": p.grain(finish("vegetation","#7A8D60"),"#7A8D60",(3,3,13),.17,.035),
        "path": finish("concrete","#C7B6A2"),
        "brick": finish("painted_wall","#B68D75"),
        "roof": finish("painted_metal","#605F5E"),
        "sky": finish("painted_wall","#718AA9" if mystery else "#C4D9DC",emission_strength=.65),
    }


def floor(m, rng):
    mortar = p.surface("flooring","#A5937A")
    sets.plane("Classroom subfloor", -11.25,-10.22,11.25,10.22,-.018,mortar)
    tiles = []
    for color in ("#C2AD90","#C7B398","#CBB89C","#C5B199","#BFA993","#D0BCA0"):
        tiles.append(p.grain(p.surface("flooring",color),color,(15,.5,16), .09,.009))
    # wide shots put the camera outside a cut-away wall: carry the floor on so no void shows past the room's edge
    sets.plane("Floor apron", -11.25,10.22,11.25,40.0,-.019,tiles[3])
    for name, x0, x1, wall, out in (("Window side apron",-40.0,-11.25,-11.25,-1), ("Door side apron",11.25,40.0,11.25,1)):
        # shown only while the camera is outside that wall, so it never covers the courtyard or hallway from inside
        sets.cutaway([sets.plane(name, x0,-10.22,x1,40.0,-.019,tiles[3])], (wall,0,0), (out,0,0))
    board = sets.plane("Board side apron", -40.0,-40.0,40.0,-10.22,-.019,tiles[3])
    sets.cutaway([board], (0,-10.22,0), (0,-1,0))      # same, for cameras beyond the teaching wall
    batch = sets.Batch("Staggered linoleum strips")
    for ix in range(18):
        x = (ix-8.5)*1.2
        bounds = [-9.82]+[-9.82+1.45*(ix%2)+2.9*j for j in range(1 if ix%2==0 else 0,7)]+[9.82]
        for a,b in zip(bounds,bounds[1:]):
            batch.box((x,(a+b)/2,-.014),(1.188,b-a-.014,.028),rng.choice(tiles))
    batch.build()


def horizontal_wall(name, y, m):
    normal = -math.copysign(1,y)
    inside = y+.20*normal
    parts = []
    for z,h,role in ((1.4,2.8,"lower"),(6.8,8,"wall")):
        parts.append(p.box(name,(0,y,z),(22.4,.4,h),m[role],.011))
    for z,h,d,role in ((.18,.36,.12,"trim"),(.38,.055,.082,"ivory"),
                         (2.79,.19,.14,"oak"),(2.90,.046,.10,"ivory"),
                         (10.56,.39,.18,"ivory"),(10.32,.075,.085,"ivory")):
        parts.append(p.box(name+" trim",(0,inside,z),(21.63,d,h),m[role],.012))
    return parts


def side_wall(name, x, m, span, zspan):
    y0,y1 = span
    z0,z1 = zspan
    parts = []
    for za,zb,role in ((max(z0,0),min(z1,2.8),"lower"),(max(z0,2.8),z1,"wall")):
        if zb > za:
            parts.append(p.box(name,(x,(y0+y1)/2,(za+zb)/2),(.4,y1-y0,zb-za),m[role],.01))
    inside = x-math.copysign(.2,x)
    for z,h,d,role in ((.18,.36,.12,"trim"),(.38,.055,.082,"ivory"),
                        (2.79,.19,.14,"oak"),(2.90,.046,.10,"ivory"),
                        (10.56,.39,.18,"ivory"),(10.32,.075,.085,"ivory")):
        if z0 <= z <= z1 and (z < 3 or z0 > 8 or z1 == 10.8):
            parts.append(p.box(name+" trim",(inside,(y0+y1)/2,z),(d,y1-y0,h),m[role],.012))
    return parts


def window_wall(m):
    parts = side_wall("Window aprons",-11,m,(-9.8,9.8),(0,3.45))
    parts += side_wall("Window lintel",-11,m,(-9.8,9.8),(8.17,10.8))
    half = 2.39
    jambs = [-9.8]+[y+d for y in WINDOWS for d in (-half,half)]+[9.8]
    for y0,y1 in zip(jambs[::2],jambs[1::2]):
        parts += side_wall("Window pier",-11,m,(y0,y1),(3.45,8.17))
    for i,y in enumerate(WINDOWS):
        for xx, inlay, role in ((-10.75,0,"ivory"),(-11.07,.16,"oak"),(-11.20,.20,"trim")):
            for side in (-1,1):
                parts.append(p.box("Stepped window jamb",(xx,y+side*(half-inlay),5.8),
                                   (.15,.18,4.74-2*inlay),m[role],.017))
                parts.append(p.box("Stepped window head",(xx,y,5.81+side*(2.35-inlay)),
                                   (.15,4.82-2*inlay,.16),m[role],.019))
        parts.extend([
            p.box("Deep projecting sill",(-10.78,y,3.48),(.96,5.07,.17),m["oak"],.043),
            p.box("Sill apron",(-10.68,y,3.31),(.15,4.77,.16),m["ivory"],.023),
            p.box("Double sash meeting rail",(-11.12,y,5.61),(.21,4.53,.153),m["ivory"],.02),
            p.box("Sash muntin",(-11.11,y,5.79),(.17,.111,4.44),m["ivory"],.019),
            p.box("Venetian blind channel",(-10.59,y,8.02),(.37,4.72,.18),m["ivory"],.028),
        ])
        for j in range((6,9,4)[i]):
            slat = p.box("Tilted blind blade",(-10.61,y,7.87-j*.166),(.262,4.54,.054),m["ivory"],.013)
            slat.rotation_euler.y = math.radians(-24)
            parts.append(slat)
        lower = 7.83-((6,9,4)[i]-1)*.166
        for dy in (-1.74,1.74):
            parts.append(p.tube("Blind ladder cord",[(-10.455,y+dy,7.98),(-10.455,y+dy,lower)],.014,m["metal"],6))
        parts.append(p.tube("Blind pull loop",[(-10.41,y+2.02,8.00),(-10.41,y+2.02,5.91),
                            (-10.41,y+2.14,5.91),(-10.41,y+2.14,7.98)],.012,m["trim"],8,.045))
    sets.cutaway(parts,(-10.76,0,5),(1,0,0))


def entrance(m):
    parts = side_wall("Entry wall south",11,m,(-9.8,-8.91),(0,10.8))
    parts += side_wall("Entry wall north",11,m,(-4.09,9.8),(0,10.8))
    parts += side_wall("Door lintel",11,m,(-8.91,-4.09),(7.30,10.8))
    for x,role,width in ((10.77,"oak",.22),(11.09,"trim",.13)):
        for y in (-8.90,-4.10):
            parts.append(p.box("Door jamb",(x,y,3.66),(.41,width,7.33),m[role],.024))
        parts.append(p.box("Door frame header",(x,-6.5,7.32),(.41,5.03,.22),m[role],.024))
    parts.append(p.box("Brushed threshold",(11,-6.5,.013),(.49,4.59,.029),m["metal"],.01))
    for y in (2.87,7.33):
        parts.append(p.box("Library picture rail",(10.77,y,6.42),(.12,3.75,.12),m["oak"],.017))
        parts.append(p.box("Library wayfinding panel",(10.76,y,5.87),(.10,2.08,.52),m["trim"],.039))
        text = p.label("REFERENCE" if y < 5 else "SUPPLIES",(10.703,y,5.87),.205,m["ivory"],True)
        text.rotation_euler.z += math.pi/2
        parts.append(text)
    parts.append(p.box("Room number plate",(10.73,-3.27,5.63),(.10,1.28,.64),m["trim"],.05))
    plaque = p.label("204",(10.67,-3.27,5.62),.36,m["ivory"],True)
    plaque.rotation_euler.z -= math.pi/2
    parts.append(plaque)
    # The hinge is on the southern jamb. The open leaf lies outside the clear lane.
    door = []
    for x in (.16,4.26):
        door.append(p.box("Solid door stile",(x,0,3.55),(.32,.24,7.06),m["door"],.039))
    for z,h in ((.23,.43),(1.46,2.02),(3.08,1.10),(6.8,.56)):
        door.append(p.box("Door rails",(2.21,0,z),(3.91,.226,h),m["door"],.035))
    for x in (.96,3.46):
        door.append(p.box("Raised side panel",(x,0,5.03),(1.32,.234,3.1),m["door"],.041))
    for sign in (-1,1):
        yy = .128*sign
        door.append(p.box("School door raised lower panel",(2.21,yy,1.78),(3.62,.09,2.31),m["door"],.042))
        door.append(p.box("Brushed kickplate",(2.21,sign*.177,.34),(4.01,.065,.44),m["metal"],.019))
        for x in (1.64,2.78):
            door.append(p.box("Vision window glazing bead",(x,yy,5.08),(.105,.114,2.66),m["ivory"],.019))
        for z in (3.77,6.38):
            door.append(p.box("Vision window glazing bead",(2.21,yy,z),(1.23,.114,.105),m["ivory"],.017))
        door.append(p.box("Handle escutcheon",(3.92,yy,3.18),(.29,.064,.48),m["metal"],.021))
        door.append(p.tube("Return lever",[(3.92,yy,3.25),(3.92,yy+sign*.13,3.25),
                           (3.46,yy+sign*.17,3.25),(3.42,yy+sign*.12,3.25)],.044,m["metal"],12,.065))
    door.append(p.box("Tinted vision glazing",(2.21,0,5.07),(1.09,.068,2.60),m["glass"],.014))
    for z in (.71,3.56,6.52):
        hinge = p.lathe("Knuckle hinge",[(.072,0),(.075,.02),(.075,.34),(.068,.36)],m["metal"],12)
        hinge.location = (0,-.15,z)
        door.append(hinge)
    parts.append(p.group("Door held open",door,(11.01,-8.79,.045),yaw=-4))
    sets.cutaway(parts,(10.77,0,5),(-1,0,0))


def corridor(m):
    """A shallow continuation visible through the open east doorway."""
    parts = [
        p.box("Hallway floor",(13.85,-6.53,-.098),(5.36,19.4,.19),
              p.surface("flooring","#AD9D88"),.008),
        p.box("Opposite hallway wall",(16.59,-6.53,4.48),(.26,19.4,8.96),m["wall"],.018),
        p.box("Hallway dado",(16.43,-6.53,1.25),(.16,19.4,2.5),m["lower"],.023),
        p.box("Hallway oak rail",(16.32,-6.53,2.47),(.15,19.4,.144),m["oak"],.019),
        p.box("Hallway baseboard",(16.32,-6.53,.156),(.15,19.4,.31),m["trim"],.016),
    ]
    for y in (-12.5,-9.5,-6.5,-3.5,-.5):
        parts.append(p.box("Hallway floor joint",(13.85,y,.001),(5.32,.026,.005),m["edge"],0))
    for y in (-14.8,1.8):
        parts.append(p.box("Hallway return",(13.83,y,4.37),(5.44,.21,8.74),m["wall"],.011))
    for y in (-10.61,-2.88):
        parts.append(p.box("Hall pinboard mat",(16.35,y,4.68),(.13,1.78,2.18),m["oak"],.03))
        card = p.label("SCIENCE",(16.274,y,4.76),.213,m["trim"],True)
        card.rotation_euler.z += math.pi/2
        parts.append(p.box("Hall pinboard sheet",(16.268,y,4.68),(.025,1.46,1.86),m["ivory"],.014))
        card.location.x = 16.249
        parts.append(card)
    # Cut behind this wall for external cameras, and hide its ceiling independently from above.
    sets.cutaway(parts,(10.77,0,4.0),(-1,0,0))
    lid = p.box("Hallway ceiling",(13.89,-6.53,8.98),(5.4,19.35,.18),m["ivory"],.01)
    sets.cutaway([lid],(0,0,8.88),(0,0,-1))



def ceiling(m):
    parts = [p.box("Acoustic ceiling",(0,0,10.88),(22.4,20.4,.20),m["ivory"],.015)]
    for y in (-6.8,-2.25,2.25,6.8):
        parts.append(p.box("Shallow ceiling beam",(0,y,10.555),(21.6,.4,.48),m["oak"],.035))
        parts.append(p.box("Beam soffit cap",(0,y,10.30),(21.5,.46,.079),m["edge"],.018))
    for x in (-4.5,4.5):
        for y in (-4.5,3.5):
            parts.extend([
                p.box("Surface mount raceway",(x,y,10.71),(3.54,.31,.14),m["steel"],.029),
                p.box("Rolled luminaire housing",(x,y,10.36),(3.45,.71,.18),m["ivory"],.054),
                p.box("Recessed diffuser surround",(x,y,10.24),(3.27,.60,.08),m["steel"],.021),
                p.box("Opal diffuser",(x,y,10.185),(3.07,.46,.08),m["light"],.032),
            ])
            for dx in (-1.18,1.18):
                parts.append(p.tube("Pendant stem",[(x+dx,y,10.41),(x+dx,y,10.69)],.035,m["steel"]))
            for dx in (-1.64,1.64):
                parts.append(p.box("Fixture end cap",(x+dx,y,10.28),(.095,.67,.107),m["steel"],.018))
    sets.cutaway(parts,(0,0,10.53),(0,0,-1))


def poster(name, loc, size, m):
    w,h = size
    panel = p.box("Poster backing",loc,(w+.105,.069,h+.105),m["edge"],.02)
    x,y,z = loc
    # From +Y, screen left is +X.
    photo = p.mesh(name,[(x+w/2,y+.037,z-h/2),(x-w/2,y+.037,z-h/2),
                         (x-w/2,y+.037,z+h/2),(x+w/2,y+.037,z+h/2)],
                   [(0,1,2,3)],image_mat(name,"paper",str(POSTERS / f"{name}.png")))
    uv = photo.data.uv_layers.new()
    for loop, co in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):
        loop.uv = co
    return [panel,photo]


def teaching_wall(m, rng):
    parts = horizontal_wall("Teaching wall",-10,m)
    parts.append(p.box("Inlaid writing slate",(0,-9.83,5.15),(9.6,.14,3.9),m["board"],.024))
    for x in (-4.83,4.83):
        parts.append(p.box("Board extruded jamb",(x,-9.70,5.15),(.179,.25,4.06),m["oak"],.033))
        parts.append(p.box("Inner board glazing bead",(x*.979,-9.735,5.15),(.038,.14,3.9),m["edge"],.01))
    for z in (3.15,7.15):
        parts.append(p.box("Teaching slate rails",(0,-9.70,z),(9.83,.25,.164),m["oak"],.033))
    parts.extend([
        p.box("Deep chalk tray",(0,-9.55,3.124),(9.79,.45,.101),m["edge"],.026),
        p.box("Chalk tray rolled lip",(0,-9.336,3.18),(9.78,.068,.103),m["oak"],.024),
        p.box("Tray felt liner",(0,-9.50,3.181),(9.52,.29,.016),m["trim"],.006),
        p.eraser((-2.63,-9.47,3.211)),
        p.clock((0,-9.785,8.46)),
        p.label("ROOM 204  /  SCIENCE",(-7.83,-9.755,7.65),.215,m["trim"],True),
        p.label("LOOK CLOSER",(7.64,-9.752,7.66),.228,m["trim"],True),
    ])
    for x,color,yaw in ((-3.73,"#F4EEDF",93),(-3.37,"#D1A568",94),(2.22,"#F4EEDF",86)):
        chalk = p.chalk((x,-9.46,3.25),color)
        chalk.rotation_euler = (0,math.pi/2,math.radians(yaw-90))
        parts.append(chalk)
    parts += poster("poster_schedule",(-7.80,-9.766,5.42),(2.8,3.41),m)
    parts += poster("poster_science",(7.65,-9.766,5.42),(2.56,3.41),m)
    ghost = p.grain(p.surface("chalkboard","#385951"),"#385951",(27,24,31),.25,.003)
    ghost_light = p.grain(p.surface("chalkboard","#627E75"),"#627E75",(22,24,26),.23,.003)
    for row in range(66):
        x = -4.58+rng.uniform(0,.31)
        z = 3.47+rng.uniform(0,.55)
        points = [(x+j*.016,-9.759,z+.004*math.sin(row*.75+j)) for j in range(rng.randint(4,10))]
        parts.append(p.tube("Erased chalk grain",points,rng.uniform(.0025,.0080),ghost,5))
    points = [(-4.29+.19*math.cos(t),-9.752,3.75+.12*math.sin(t)) for t in (j*.18 for j in range(25))]
    for a,b in ((0,4),(4,8),(9,15),(16,19),(20,23)):
        parts.append(p.tube("Remnant chalk orbit",points[a:b],.0058,ghost_light,6))
    parts.append(p.tube("Remnant chalk orbit cross",[(-4.48,-9.756,3.67),(-4.15,-9.756,3.82)],.004,ghost,6))
    sets.cutaway(parts,(0,-9.74,5),(0,1,0))


def rear_wall(m):
    parts = horizontal_wall("Rear wall",10,m)
    parts.append(p.noticeboard((3.69,9.76,5.74),7.1))
    title = p.label("FIELD NOTES",(3.69,9.74,7.27),.37,m["trim"],True)
    title.rotation_euler.z += math.pi
    parts.append(title)
    felt = p.grain(p.surface("cotton","#BEB8A4"),"#BEB8A4",(39,39,39),.09,.006)
    for x in (-8.63,-6.63,-4.63):
        parts.append(p.box("Acoustic panel mounting cleat",(x,9.76,6.69),(1.87,.13,2.21),m["oak"],.043))
        parts.append(p.box("Wrapped acoustic panel",(x,9.66,6.69),(1.76,.18,2.08),felt,.079))
    parts.append(p.box("Hook rail",(-5.59,9.70,4.53),(7.65,.23,.39),m["oak"],.041))
    for i,x in enumerate((-8.91,-7.58,-6.25,-4.92,-3.59,-2.26)):
        parts.append(p.hook((x,9.56,4.49)))
        if i in (0,2,5):
            parts.append(p.backpack((x,9.39,3.24),{0:p.BLUE,2:p.GOLD,5:p.RUST}[i],yaw=180))
    sets.cutaway(parts,(0,9.74,5),(0,-1,0))


def courtyard(m, rng):
    def oval(name, loc, radii, mat, wobble=.1):
        return p.orb(name,loc,radii,mat,wobble)
    sets.plane("Courtyard lawn",-55,-50,-11.2,50,-.27,m["turf"])
    sets.plane("Courtyard footpath",-18,-40,-13.7,40,-.252,m["path"])
    sets.plane("School wing approach",-36,-2,-17.8,2,-.249,m["path"])
    b = sets.Batch("Courtyard paving")
    for y in range(-31,33,3):
        b.box((-15.86,y,-.244),(4.33,.022,.009),p.surface("concrete","#A89985"))
    b.box((-13.56,0,-.18),(.22,65,.18),m["ivory"])
    b.build()
    b = sets.Batch("Courtyard school wing")
    b.box((-34,1,5.62),(8.5,35,11.74),m["brick"])
    b.box((-33.9,1,11.50),(9.48,35.8,.49),m["roof"])
    b.box((-33.9,1,11.83),(9.15,35.45,.21),m["ivory"])
    for z in (.5,5.49,10.72):
        b.box((-29.69,1,z),(.22,35.3,.19),m["ivory"])
    for y in (-14,-9,-4,1,6,11,16):
        for z in (3.48,8.03):
            b.box((-29.64,y,z),(.24,3.4,2.91),m["ivory"])
            for dy in (-.78,.78):
                b.box((-29.49,y+dy,z),(.082,1.43,2.54),m["glass"])
                b.box((-29.42,y+dy,z-.42),(.073,1.44,.091),m["ivory"])
            b.box((-29.6,y,z-1.45),(.61,3.56,.16),m["path"])
    for ob in b.build():
        ob.location.x -= 5.1
        ob.location.z -= .67
    leaves = [p.grain(p.surface("vegetation",c),c,(3.9,3.9,3.9),.16,.029)
              for c in ("#687A50","#87945F","#9CA86B","#7B8E71")]
    bark = p.grain(p.surface("natural_wood","#82715D"),"#82715D",(8,8,1.8),.21,.036)
    for x,y,h,shape in ((-21.7,-8.0,6.2,"maple"),(-25.4,-.8,8.9,"poplar"),(-21.6,8.9,5.3,"ash"),(-23,15,6.3,"maple")):
        p.tube("Tapered-looking tree trunk",[(x,y,-.25),(x-.23,y+.18,h*.33),(x+.09,y,h*.79)],
               .25,bark,10,.24)
        if shape == "poplar":
            oval("Tall poplar", (x,y,h*.78),(1.28,1.21,3.20),leaves[3],.19)
            oval("Poplar low spur",(x-.58,y+.32,h*.60),(.98,1.0,1.77),leaves[0],.17)
        else:
            for i,(dx,dy,dh) in enumerate(((-.63,-1.06,.63),(.27,1.31,.67),(.25,-.21,.85),(.95,.17,.74))):
                spread = 1.44 if shape == "ash" else 1.91
                p.tube("Tree fork",[(x,y,h*.28),(x+dx*.66,y+dy*.59,h*.50),(x+dx,y+dy,h*dh)],
                       .12,bark,8,.23)
                oval(shape+" canopy",(x+dx,y+dy,h*dh),(spread,spread*.94,h*(.18+i*.011)),
                     leaves[1+i%3],.14)
    for y in (-14,-11.6,-9.2,-6.8,5.5,7.9,10.3,12.7,15.1):
        oval("Hedge mound",(-27,y,.56),(1.05,1.49,rng.uniform(.77,1.02)),leaves[0],.13)
    sky = p.box("Courtyard sky panel",(-47,0,16),(.14,100,41),m["sky"],0)
    return sky


def student_desk(m):
    parts = [p.round_top("Dark laminate edge",(0,0,2.2715),(2.45,1.6,.103),m["edge"],.101),
             p.round_top("Rounded writing surface",(0,0,2.355),(2.45,1.6,.063),m["laminate"],.091)]
    for x in (-1.02,1.02):
        parts.append(p.tube("Bent tubular desk frame",[(x,-.62,.1),(x,-.57,1.98),(x,-.50,2.23),
                            (x,.50,2.23),(x,.575,2.08),(x,.65,.10)],.056,m["steel"],12,.17))
        parts.append(p.tube("Lower frame cross brace",[(x,-.607,.61),(x,.624,.61)],.041,m["steel"]))
        for y in (-.62,.65):
            parts.append(p.box("Desk floor glide",(x,y,.061),(.171,.194,.122),m["rubber"],.048))
        for y in (-.51,.51):
            parts.append(p.box("Top fixing plate",(x,y,2.21),(.28,.284,.046),m["steel"],.017))
    for y in (-.51,.42):
        parts.append(p.tube("Desk stretcher",[(-1.03,y,2.10),(1.03,y,2.10)],.052,m["steel"]))
    for x in (-.81,.81):
        parts.append(p.tube("Wire basket suspension",[(x,-.43,2.14),(x,-.43,1.82),
                           (x,.46,1.82),(x,.46,2.14)],.025,m["steel"],8,.088))
    for y in (-.44,-.21,.02,.25,.46):
        parts.append(p.tube("Wire shelf cross wire",[(-.8,y,1.822),(.8,y,1.822)],.018,m["steel"],8))
    for i in range(9):
        x = (i-4)*.192
        parts.append(p.tube("Wire shelf finger",[(x,-.42,1.85),(x,-.403,1.82),(x,.45,1.82)],
                           .014,m["steel"],8,.016))
    parts.append(p.box("Numbered inventory tag",(1.022,.802,2.288),(.237,.006,.049),m["ivory"],.004))
    return parts


def shell(name, position, across, rise, mat):
    """Molded shell with a shaped perimeter, smooth crown, and a closed rolled edge."""
    verts = []
    seg = 40
    for side in (-1,1):
        for r in (.06,.35,.63,.86,.971,1):
            for i in range(seg):
                theta = i*math.tau/seg
                x,z = (math.copysign(abs(t)**.68,t)*r for t in (math.cos(theta),math.sin(theta)))
                verts.append(position(x*across,z*rise,side*(.030+.018*(1-r**6))))
    rings = 6*seg
    faces = [tuple(reversed(range(seg))),tuple(range(rings,rings+seg))]
    for top in (False,True):
        for j in range(5):
            b = (rings if top else 0)+j*seg
            for i in range(seg):
                k = (i+1)%seg
                face = (b+i,b+k,b+seg+k,b+seg+i)
                faces.append(face[::-1] if top else face)
    b = rings-seg
    faces.extend((b+i,b+(i+1)%seg,b+rings+(i+1)%seg,b+rings+i)[::-1] for i in range(seg))
    ob = p.mesh(name,verts,faces,mat,True)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def student_chair(m):
    parts = [
        shell("Dished molded seat",lambda x,y,t:(x*(1-.105*y),y,1.365+.15*y*y+.18*x*x+t),.657,.59,m["seat"]),
        shell("Cupped molded back",lambda x,z,t:(x*(1+.18*z),.506+.24*z-.37*x*x+t,2.21+z),.613,.45,m["seat"]),
    ]
    for x in (-.463,.463):
        parts.append(p.tube("Continuous bent chair frame",[(x,-.52,.083),(x,-.44,1.17),(x,-.37,1.32),
                            (x,.36,1.32),(x,.45,1.23),(x,.56,.082)],.048,m["steel"],12,.14))
        parts.append(p.tube("Back shell bracket",[(x,.26,1.25),(x,.38,1.45),(x,.51,2.37)],.043,m["steel"],10,.12))
        for y in (-.52,.56):
            parts.append(p.box("Chair floor glide",(x,y,.063),(.158,.184,.126),m["rubber"],.052))
        for z in (1.96,2.35):
            rivet = p.lathe("Back shell rivet",[(.03,0),(.039,.012),(.033,.024)],m["metal"],12)
            rivet.rotation_euler.x = -math.pi/2
            rivet.location = (x,.46+.22*(z-2.1),z)
            parts.append(rivet)
    for y in (-.37,.34):
        parts.append(p.tube("Seat cross tube",[(-.48,y,1.255),(.48,y,1.255)],.044,m["steel"]))
    return parts


def instance(parts,name,loc,yaw=0,scale=1):
    copies = []
    for part in parts:
        ob = part.copy()
        ob.data = part.data
        bpy.context.scene.collection.objects.link(ob)
        copies.append(ob)
    return p.group(name,copies,loc,yaw,scale)


def attach(root, parent):
    root.location -= parent.location
    root.parent = parent


def students(m):
    desks = student_desk(m)
    chairs = student_chair(m)
    for row,y in enumerate(ROWS):
        for col,x in enumerate(COLUMNS):
            i = row*3+col
            station = instance(desks,f"Student desk {i+1}",(x,y,0))
            pulled = i == 0
            chair = instance(chairs,f"Student chair {i+1}",(x+(.06 if pulled else 0),y+(1.78 if pulled else 1.19),0),
                             yaw=(14,0,-4,3,-7,2,0,5,-3)[i])
            z = 2.3865
            if i in (0,4):
                attach(p.notebook((x-.22,y,z),yaw=-14 if i==0 else 8), station)
                attach(p.writing_tool((x-.55,y+.32,z+.06),yaw=77 if i==0 else 29), station)
                attach(p.pencil_case((x+.62,y-.36,z),-8), station)
            if i in (2,3,5,7):
                attach(p.textbook((x+.2,y-.06,z),(p.RUST,p.BLUE,p.TEAL)[i%3],(i-4)*4,
                           title=("SCIENCE","EARTH","FIELD LAB")[i%3]), station)
            if i in (0,3,8):
                attach(p.bottle((x+.77,y+.3,z),p.TEAL if i!=3 else p.BLUE), station)
            if i in (0,8):
                attach(p.backpack((x-.29,y-.19,0),p.RUST if i==0 else p.BLUE,168 if i==8 else 15), station)
            if i==5:
                attach(p.papers((x-.47,y+.10,z),-11), station)
            sets.occluder([station], body=True)
            sets.occluder([chair], body=True)
    for part in desks+chairs:
        bpy.data.objects.remove(part,do_unlink=True)


def teacher(m):
    parts = [
        p.round_top("Teacher desktop edge",(0,0,2.439),(3.4,1.7,.11),m["edge"],.14),
        p.round_top("Teacher desktop laminate",(0,0,2.522),(3.4,1.7,.056),m["laminate"],.14),
        p.box("Modesty panel",(0,-.64,1.39),(3.08,.153,1.47),m["oak"],.044),
        p.box("Modesty panel trim",(0,-.555,1.42),(2.96,.043,.069),m["edge"],.013),
        p.box("Pedestal carcass",(1.031,0,1.32),(1.09,1.43,2.05),m["edge"],.041),
    ]
    for x in (-1.49,1.49):
        for y in (-.653,.653):
            parts.append(p.tube("Teacher frame legs",[(x,y,.08),(x*.954,y*.97,2.32)],.072,m["steel"],12))
            parts.append(p.box("Teacher desk floor stop",(x,y,.071),(.19,.19,.142),m["rubber"],.034))
    for z,h in ((.63,.58),(1.27,.63),(1.94,.64)):
        parts.append(p.box("Inset drawer front",(1.03,.745,z),(1,.099,h),m["oak"],.027))
        parts.append(p.tube("Cast drawer pull",[(.80,.803,z+.08),(.80,.872,z+.08),
                            (1.26,.872,z+.08),(1.26,.803,z+.08)],.025,m["metal"],10,.056))
    desk = p.group("Teacher desk",parts,(7.8,-4.2,0))
    mug = p.mug((6.41,-3.58,2.55),-32,.56)
    register = p.notebook((6.42,-4.13,2.55),145,register=True)
    register.scale = (.55,)*3
    for root in (mug,register,p.pen_holder((9.28,-3.51,2.55))):
        attach(root, desk)
    # The desk's class-facing side is the chair position, leaving the entrance lane open.
    m_chair = dict(m,seat=p.grain(p.surface("cotton","#415769"),"#415769",(42,42,42),.09,.007))
    chair = p.group("Teacher chair",student_chair(m_chair),(8.08,-2.55,0),-13,1.12)
    sets.occluder([desk])
    sets.occluder([chair], body=True)


def storage(m, rng):
    parts = [p.box("Library backing",(10.62,2.85,2.44),(.14,3.56,4.88),m["edge"],.028)]
    x,y = 10.16,2.85
    for yy in (1.06,4.64):
        parts.append(p.box("Bookcase upright",(x,yy,2.53),(1.0,.17,4.81),m["oak"],.041))
    for z in (.30,1.36,2.46,3.56,4.91):
        parts.append(p.box("Nosing on solid shelf",(x,y,z),(1.16,3.71,.14),m["oak"],.036))
    parts.append(p.box("Library toe kick",(10.24,y,.12),(.80,3.53,.24),m["trim"],.013))
    for row,z in enumerate((.37,1.43,2.53,3.63)):
        if row==0:
            parts.extend(p.storage_box((10,yy,z),color,-90) for yy,color in ((1.62,p.TEAL),(2.85,p.BLUE),(4.07,p.RUST)))
            continue
        spine_y = 1.25
        for i in range(9-row):
            width, height = rng.uniform(.14,.22), rng.uniform(.57,.91)
            # Leave a single browsing gap. Lean the book at its edge into its neighbour.
            tilt = 104 if i == 3 else 90
            if i == 3:
                spine_y += .26
            z_center = z+height*.5+(.012 if tilt != 90 else 0)
            parts.append(p.textbook((10.03,spine_y+width*.5,z_center),
                         (p.RUST,p.TEAL,p.GOLD,p.BLUE)[(i+row)%4], size=(.53,height,width), upright=tilt,
                         title=("EARTH","FIELD","MOTION","LIGHT")[i%4]))
            spine_y += width + rng.uniform(.014,.045)
        if row in (2,3):
            parts.append(p.textbook((10.10,4.01,z),p.RUST if row==2 else p.GOLD, 90,size=(.72,.63,.11)))
            parts.append(p.textbook((10.11,4.03,z+.11),p.TEAL,83,size=(.66,.54,.09)))
    sets.occluder(parts, body=True)
    parts = [p.box("Low cabinet carcass",(10.11,7.29,1.51),(1.23,3.57,2.82),m["door"],.055),
             p.box("Low cabinet toe kick",(10.24,7.29,.15),(1.03,3.42,.30),m["trim"],.026),
             p.box("Oak countertop",(10.08,7.29,2.96),(1.38,3.70,.14),m["oak"],.053)]
    for y in (6.418,8.163):
        parts.append(p.box("Paneled cabinet front",(9.465,y,1.57),(.12,1.67,2.28),m["door"],.039))
        parts.append(p.box("Inset painted cabinet panel",(9.391,y,1.57),(.057,1.41,1.99),m["seat"],.025))
        parts.append(p.tube("Cabinet pull",[(9.35,y-.24,2.26),(9.26,y-.24,2.26),
                           (9.26,y+.24,2.26),(9.35,y+.24,2.26)],.033,m["metal"],10,.065))
    parts.extend([p.globe((10.04,6.36,3.031)),p.storage_box((10.04,7.48,3.031),p.TEAL,-90),
                  p.storage_box((10.04,8.55,3.031),p.GOLD,-90),p.papers((9.75,5.85,3.031),94)])
    sets.occluder(parts, body=True)


def build(rng, lk, variant="bright_daytime_classroom"):
    variant = (lk or {}).get("lighting") or variant
    m = materials(variant in ("supernatural_mystery", "night_interior", "suspense") or "mystery" in variant)
    floor(m,rng)
    teaching_wall(m,rng)
    rear_wall(m)
    window_wall(m)
    entrance(m)
    corridor(m)
    ceiling(m)
    prior = set(bpy.context.scene.objects)
    sky = courtyard(m,rng)
    exterior = set(bpy.context.scene.objects) - prior
    for ob in exterior:
        ob["classroom_exterior"] = True
    sets.cutaway(exterior-{sky},(-19.6,0,6),(1,0,0))
    sets.cutaway([sky],(-46.9,0,6),(1,0,0))
    students(m)
    teacher(m)
    storage(m,rng)
    scene = bpy.context.scene
    lighting_presets.add_classroom_lights(scene,scene.collection,variant)
    return scene.collection
