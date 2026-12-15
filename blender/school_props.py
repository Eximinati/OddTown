"""Original Style 02 school objects. Local +Y is the front, Z=0 is contact."""
import math
import random

import bmesh
import bpy
from mathutils import Vector
from style02_materials import lin, shade, token_mat
import sets

INK = "#354851"
CREAM = "#F1E7CF"
TEAL = "#407B78"
RUST = "#AE5A46"
GOLD = "#D3A34E"
BLUE = "#496B8F"


def surface(family, color, **settings):
    name = f"School/{family}/{color}" + "".join(f"/{k}={v}" for k, v in settings.items())
    return bpy.data.materials.get(name) or token_mat(name, family, color, **settings)


def grain(mat, color, scale, amount=.09, bump=.018):
    """Quiet grain aligned by a local-space scale so it follows animated props."""
    if mat.get("school_grain"):
        return mat
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    pos = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = scale
    links.new(pos.outputs["Object"], stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1
    noise.inputs["Detail"].default_value = 2
    links.new(stretch.outputs[0], noise.inputs["Vector"])
    colors = nodes.new("ShaderNodeValToRGB")
    for stop, factor in zip(colors.color_ramp.elements, (1-amount, 1+amount)):
        stop.color = (*lin(shade(color, factor)), 1)
    links.new(noise.outputs["Fac"], colors.inputs["Fac"])
    links.new(colors.outputs[0], bsdf.inputs["Base Color"])
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = .18
    relief.inputs["Distance"].default_value = bump
    links.new(noise.outputs["Fac"], relief.inputs["Height"])
    links.new(relief.outputs[0], bsdf.inputs["Normal"])
    mat["school_grain"] = True
    return mat


def mesh(name, verts, faces, mat, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    data.update()
    for polygon in data.polygons:
        polygon.use_smooth = smooth
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, loc, size, mat, bevel=.025):
    ob = sets.box(name, loc, size, mat, bevel=min(bevel, min(size)*.42))
    if bevel:
        ob.modifiers[0].harden_normals = True
    return ob


def round_top(name, loc, size, mat, radius):
    """A plan-rounded slab with a separate, small edge break."""
    w, d, h = size
    verts = []
    for inset,z in ((.012,-h/2),(0,-h/2+.012),(0,h/2-.012),(.012,h/2)):
        for sx,sy,start in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
            for k in range(7):
                angle = math.radians(start+90*k/6)
                verts.append((sx*(w/2-radius)+(radius-inset)*math.cos(angle),
                              sy*(d/2-radius)+(radius-inset)*math.sin(angle),z))
    n = 28
    faces = [tuple(reversed(range(n))),tuple(range(3*n,4*n))]
    for ring in range(3):
        b = ring*n
        faces.extend((b+i,b+(i+1)%n,b+n+(i+1)%n,b+n+i) for i in range(n))
    ob = mesh(name,verts,faces,mat)
    ob.location = loc
    for face in list(ob.data.polygons)[2:]:
        face.use_smooth = True
    return ob


def group(name, parts, loc=(0, 0, 0), yaw=0, scale=1):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for ob in parts:
        ob.parent = root
    root.location = loc
    root.rotation_euler.z = math.radians(yaw)
    root.scale = (scale,)*3
    return root


def lathe(name, profile, mat, sides=40, wobble=0):
    """Revolve a bottom-to-top outer profile, then fold over the rim for hollow objects."""
    angles = [i*math.tau/sides for i in range(sides)]
    verts = [((r+d)*math.cos(a), (r+d)*math.sin(a), z+dz)
             for r,z in profile for a in angles
             for d,dz in [(min(r*.4, wobble)*(.65*math.sin(7*a)+.35*math.cos(13*a)),
                           wobble*.21*math.cos(9*a)*min(1,r*5))]]
    faces = [tuple(reversed(range(sides)))]
    for j in range(len(profile)-1):
        lo, hi = j*sides, (j+1)*sides
        faces.extend((lo+i, lo+(i+1)%sides, hi+(i+1)%sides, hi+i) for i in range(sides))
    faces.append(tuple(range(len(verts)-sides, len(verts))))
    ob = mesh(name, verts, faces, mat, smooth=True)
    ob.data.polygons[0].use_smooth = ob.data.polygons[-1].use_smooth = False
    return ob


def tube(name, points, radius, mat, sides=10, bend=0):
    """Sweep a round profile with optional rounded polyline corners."""
    points = [Vector(p) for p in points]
    if bend:
        rounded = [points[0]]
        for a, b, c in zip(points, points[1:], points[2:]):
            start = b.lerp(a, min(bend/(a-b).length, .45))
            end = b.lerp(c, min(bend/(c-b).length, .45))
            rounded.extend(start.lerp(b, t).lerp(b.lerp(end, t), t) for t in (0,.25,.5,.75,1))
        points = rounded + [points[-1]]
    verts = []
    normal = (points[1]-points[0]).normalized().orthogonal().normalized()
    for i, p in enumerate(points):
        axis = (points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        normal = (normal - axis * normal.dot(axis)).normalized()
        if normal.length < .1:
            normal = axis.orthogonal().normalized()
        binormal = axis.cross(normal)
        for j in range(sides):
            theta = j*math.tau/sides
            verts.append(p + radius*(math.cos(theta)*normal+math.sin(theta)*binormal))
    faces = [tuple(reversed(range(sides)))]
    for i in range(len(points)-1):
        b = i*sides
        faces.extend((b+j,b+(j+1)%sides,b+sides+(j+1)%sides,b+sides+j) for j in range(sides))
    faces.append(tuple(range(len(verts)-sides,len(verts))))
    return mesh(name, verts, faces, mat, True)


def orb(name, loc, scale, mat, irregular=0, detail=20):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=detail,v_segments=max(5,detail*3//5),radius=1)
    for v in bm.verts:
        x,y,z = v.co
        f = 1 + irregular*(math.sin(x*7+y*4+z*5)+.5*math.cos(y*10-z*4))
        v.co = (x*scale[0]*f, y*scale[1]*f, z*scale[2]*f)
    for face in bm.faces:
        face.smooth = True
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mat)
    ob = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    return ob


def label(body, loc, size, mat, wall=False):
    font = bpy.data.curves.new(body, "FONT")
    font.body, font.size, font.align_x, font.align_y = body, size, "CENTER", "CENTER"
    font.resolution_u = 3
    ob = bpy.data.objects.new(body, font)
    bpy.context.scene.collection.objects.link(ob)
    font.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = (math.pi/2, 0, math.pi) if wall else (0, 0, math.pi)
    return ob


def textbook(loc, color=BLUE, yaw=0, size=(.67,.86,.12), title=None, upright=0):
    w,d,h = size
    cover = surface("paper", color)
    paper = surface("paper", CREAM)
    parts = [box("Bound page block", (.016,0,h*.5), (w-.066,d-.051,h*.73), paper, .011),
             box("Cloth spine", (-w/2+.022,0,h*.5), (.062,d,h), cover, .025)]
    for z in (.009,h-.009):
        parts.append(box("Book cover", (0,0,z), (w,d,.018), cover, .007))
    for z in (h*.28,h*.42,h*.59,h*.71):
        parts.append(box("Leaf edges", (w/2-.015,0,z), (.002,d-.074,.003), surface("paper","#C1AD91"), 0))
    for y in (-d*.32,d*.32):
        parts.append(box("Spine rule", (-w/2-.01,y,h*.5), (.003,.017,h*.65), surface("paper",GOLD), 0))
    if title and upright:
        spine = label(title,(-w/2-.011,0,h*.5),min(.064,h*.45),surface("paper",CREAM),True)
        spine.rotation_euler.z += math.pi/2
        parts.append(spine)
    elif title:
        parts.extend([label(title, (0,.16,h+.001), .093, surface("paper", CREAM)),
                      box("Cover title rule",(0,.064,h+.001),(w*.72,.012,.003),surface("paper",GOLD),0)])
    root = group("Textbook", parts, loc, yaw)
    root.rotation_euler.x = math.radians(upright)
    return root


def notebook(loc, yaw=0, register=False):
    cover = surface("paper", RUST if register else TEAL)
    paper = surface("paper", "#FAEFD9")
    rule = surface("paper", "#809BA4")
    ink = surface("paper", BLUE)
    w,d = (.59,.79) if register else (.51,.66)
    parts = [box("Notebook backing",(0,0,.018),(2*w+.035,d+.04,.036),cover,.018)]
    def height(u):
        return .056 + .061*math.exp(-6*u) + (.021*u**8 if not register else 0)
    for sign in (-1,1):
        for j in range(3):
            verts = [(sign*w*i/16,y,height(i/16)-j*.009)
                     for i in range(17) for y in (-d/2+j*.006,d/2-j*.006)]
            faces = [(2*i,2*i+2,2*i+3,2*i+1)[::sign] for i in range(16)]
            parts.append(mesh("Bent paper leaf", verts, faces, paper))
        for row in range(9):
            y = -d*.36+row*d*.083
            parts.append(tube("Printed rule", [(sign*w*u,y,height(u)+.001) for u in (.10,.18,.26,.38,.5,.65,.8,.92)],
                              .0018,rule,4))
            if (row+sign)%3:
                for segment in range(3):
                    start = .18+segment*.21
                    length = .13+(row+segment)%3*.016
                    parts.append(tube("Ink notes",[(sign*w*u,y-.008+(i%2)*.003,height(u)+.003)
                                                   for i,u in enumerate(start+length*j/7 for j in range(8))],
                                      .0032,ink,4))
    if register:
        for u in (.33,.63):
            for sign in (-1,1):
                parts.append(box("Register column",(sign*w*u,0,height(u)+.003),(.004,d*.75,.002),rule,0))
    else:
        verts = [(w*.98 + (.17 if ix else 0), y, height(.98) + (.04+.23*(1-abs(y)*1.6) if ix else 0))
                 for y in (-d*.47,-d*.18,d*.15,d*.46) for ix in (0,1)]
        parts.append(mesh("Half-turned page",verts,[(i,i+1,i+3,i+2) for i in (0,2,4)],paper))
    return group("Attendance register" if register else "Open notebook", parts, loc, yaw)


def writing_tool(loc, yaw=0, pen=False):
    length = .51 if pen else .59
    lacquer = surface("plastic", BLUE if pen else GOLD)
    wood = surface("natural_wood", "#DEB579")
    dark = surface("painted_metal", INK)
    profile = [(0.020,0),(.024,.013),(.024,length-.09),(.019,length-.065),
               (.011,length-.019),(.003,length)]
    body = lathe("Pen barrel" if pen else "Hexagonal pencil", profile, lacquer, sides=12 if pen else 6)
    body.data.materials.append(dark if pen else wood)
    body.data.materials.append(dark)
    for p in list(body.data.polygons)[1:]:
        if p.center.z > length:
            continue
        i = (p.index-1)//(12 if pen else 6)
        p.material_index = 1 if i in (2,3) else 2 if i >= 4 else 0
        p.use_smooth = pen
    band = lathe("Ferrule",[(.025,.035),(.026,.042),(.026,.082),(.024,.089)],surface("brushed_metal","#A29D88"),12)
    end = lathe("Cap" if pen else "Eraser",[(.014,0),(.022,.006),(.023,.041)],surface("plastic",BLUE if pen else "#BD7773"),12)
    mount = group("Pen upright" if pen else "Pencil upright",[body,band,end])
    if pen:
        clip = tube("Pen clip",[(.014,0,.031),(.031,0,.042),(.034,0,.15),(.027,0,.166)],.007,dark,bend=.009)
        clip.parent = mount
    mount.rotation_euler.x = -math.pi/2
    mount.location = (0,-length/2,.027)
    return group("Pen" if pen else "Pencil",[mount],loc,yaw)


def pencil_case(loc, yaw=0):
    fabric = surface("cotton", BLUE)
    zipmat = surface("painted_metal", INK)
    parts = [box("Canvas lower shell",(0,0,.073),(.75,.32,.146),fabric,.059),
             box("Case piping",(0,0,.122),(.754,.324,.019),zipmat,.009),
             box("Canvas lid",(0,0,.168),(.75,.32,.093),fabric,.042),
             box("Zipper tab",(.31,.18,.132),(.102,.054,.026),surface("brushed_metal","#AC8B60"),.011),
             box("Woven label",(-.19,.04,.216),(.173,.09,.006),surface("cotton",CREAM),.002)]
    return group("Zip pencil case",parts,loc,yaw)


def bottle(loc, color=TEAL):
    shell = surface("painted_metal",color)
    cap = surface("plastic",INK)
    parts = [lathe("Insulated bottle",[(.112,0),(.143,.023),(.147,.07),(.143,.49),(.123,.55),
                                      (.093,.575),(.088,.62)],shell,28),
             lathe("Grip cap",[(.091,.576),(.105,.586),(.105,.665),(.091,.679)],cap,28),
             lathe("Bottle identification band",[(.146,.15),(.147,.156),(.147,.207),(.145,.213)],
                   surface("plastic",CREAM),28),
             tube("Carry loop",[(x,0,z) for x,z in ((-.055,.657),(-.07,.73),(0,.77),(.07,.73),(.055,.657))],
                  .018,cap,bend=.035)]
    return group("Water bottle",parts,loc)


def backpack(loc, color=RUST, yaw=0):
    fabric = grain(surface("cotton",color),color,(56,56,56),.14,.006)
    seam = surface("cotton",shade(color,.70))
    web = surface("cotton",INK)
    body = orb("Shaped canvas body",(0,0,.61),(.48,.233,.61),fabric)
    for v in body.data.vertices:
        for i in range(3):
            v.co[i] = math.copysign(abs(v.co[i])**.78, v.co[i]) * (.48,.233,.61)[i]**.22
    parts = [body,box("Reinforced bag base",(0,0,.104),(.83,.415,.208),seam,.087),
             box("Gusseted front pouch",(0,.205,.38),(.68,.22,.49),fabric,.105)]
    for y,z,width in ((.222,.61,.33),(.234,.955,.335)):
        parts.append(tube("Coil zipper",[(-width,y,z-.06),(-width*.8,y+.021,z),
                                        (width*.82,y+.021,z),(width,y,z-.06)],.011,web,bend=.048))
        parts.append(box("Zip pull",(width*.83,y+.027,z-.027),(.041,.023,.077),
                         surface("brushed_metal","#B59A78"),.009))
    parts.append(tube("Grab handle",[(-.144,-.025,1.08),(-.14,-.027,1.27),(.14,-.027,1.27),(.144,-.025,1.08)],
                      .028,web,bend=.09))
    for x in (-.26,.26):
        strap = tube("Padded shoulder strap",[(x,-.09,1.095),(x,-.28,.99),(x,-.363,.78),
                      (x,-.35,.46),(x,-.24,.23),(x,-.13,.15)],.049,web,bend=.092)
        for v in strap.data.vertices:
            v.co.x = x + 1.47*(v.co.x-x)
        parts.append(strap)
        parts.append(box("Strap adjuster",(x,-.316,.39),(.126,.049,.096),
                         surface("plastic","#52616A"),.012))
    parts.append(tube("Pouch welt",[(-.305,.301,.25),(-.24,.318,.19),(.24,.318,.19),(.305,.301,.25)],
                      .011,seam,bend=.039))
    parts.append(box("Canvas name patch",(0,.319,.41),(.17,.009,.085),surface("cotton",CREAM),.003))
    return group("Canvas backpack",parts,loc,yaw)


def mug(loc=(0,0,0), yaw=0, scale=1):
    glaze = surface("ceramic","#E7D8B8",roughness=.43)
    clay = grain(surface("ceramic","#B88160",roughness=.68),"#B88160",(31,31,46),.14,.006)
    teal = surface("ceramic",TEAL,roughness=.46)
    coffee = surface("ceramic","#4F2B1B",roughness=.32)
    profile = [(.23,0),(.259,0),(.275,.017),(.284,.05),(.295,.09),(.302,.145),(.308,.17),
               (.313,.24),(.316,.30),(.316,.43),(.318,.61),(.32,.755),(.319,.784),(.309,.8),(.287,.8),(.275,.785),
               (.274,.755),(.272,.60),(.252,.16),(.231,.122),(.164,.112),(.04,.112)]
    cup = lathe("Thrown ceramic cup",profile,glaze,72,.0017)
    cup.data.materials.append(clay)
    cup.data.materials.append(teal)
    for p in list(cup.data.polygons)[1:-1]:
        band = (p.index-1)//72
        p.material_index = 1 if band < 3 else 2 if 5 <= band <= 6 else 0
    handle = tube("Pull formed D handle",[(x,0,z) for x,z in
        ((.295,.61),(.389,.631),(.475,.604),(.515,.541),(.522,.475),(.506,.397),
         (.463,.33),(.396,.275),(.304,.244))],.052,glaze,16,bend=.024)
    liquid = lathe("Coffee and meniscus",[(.257,.638),(.271,.661),(.2715,.671),(.266,.666),(.254,.662)],
                   coffee,56)
    highlight = tube("Coffee crema edge",[(.263*math.cos(i*.08),.263*math.sin(i*.08),.666)
                     for i in range(15,42)],.004,surface("ceramic","#936141"),6)
    return group("Ceramic coffee mug",[cup,handle,liquid,highlight],loc,yaw,scale)


def roll_book(loc=(0,0,0), yaw=0, scale=1):
    """Hardbound class roll register, closed: green cloth boards, rounded spine, gold corners, a rust ribbon and a label plate.
    About 1.1 x 1.45 studs, 0.22 thick, lying flat. Local +Y is the front edge. (Oddtown original, 2026-12-05.)"""
    cloth = grain(surface("cotton","#2F5A4E",roughness=.74),"#2F5A4E",(22,22,30),.1,.005)
    edge = surface("paper","#CDB896")
    plate = surface("paper",CREAM)
    brass = surface("paper",GOLD)
    ribbon = surface("cotton",RUST)
    w,d,h = 1.1,1.45,.22
    parts = [box("Page block",(.014,0,h*.5),(w-.075,d-.07,h-.07),edge,.01),
             box("Back board",(0,0,.02),(w,d,.04),cloth,.012),
             box("Front board",(0,0,h-.02),(w,d,.04),cloth,.012),
             box("Rounded spine",(-w/2+.03,0,h*.5),(.075,d,h),cloth,.032)]
    for sx in (-1,1):
        for sy in (-1,1):
            parts.append(box("Brass corner",(sx*(w/2-.055),sy*(d/2-.055),h-.04),(.11,.11,.012),brass,.004))
    for z in (h*.3,h*.5,h*.7):
        parts.append(box("Leaf edge line",(w/2-.012,0,z),(.002,d-.1,.003),surface("paper","#B09A7A"),0))
    parts.append(box("Label plate",(.06,.18,h+.003),(.62,.4,.008),plate,.003))
    parts.append(box("Label frame",(.06,.18,h+.001),(.68,.46,.006),brass,.003))
    parts.append(label("ROLL",(.06,.2,h+.012),.15,surface("paper",INK)))
    parts.append(box("Ribbon bookmark",(.1,-d/2-.055,h*.45),(.09,.12,.016),ribbon,.004))
    return group("Class roll register",parts,loc,yaw,scale)


def exam_folder(loc=(0,0,0), yaw=0, scale=1):
    """Crimson confidential exam portfolio folder with cream inner pages, brass corner clasp and 'EXAM' tab.
    About 1.2 x 1.55 studs, 0.18 thick, lying flat. Local +Y is the front edge. (Oddtown original, 2026-12-06.)"""
    cover = grain(surface("paper","#9B3B3A"),"#9B3B3A",(18,18,24),.08,.004)
    inner = surface("paper",CREAM)
    brass = surface("paper",GOLD)
    label_bg = surface("paper","#F5ECD8")
    w,d,h = 1.2,1.55,.18
    parts = [box("Folder back", (0,0,.018), (w,d,.036), cover, .01),
             box("Inner exam sheets", (.02,0,h*.5), (w-.1,d-.12,h-.08), inner, .008),
             box("Folder front", (0,0,h-.018), (w,d,.036), cover, .01),
             box("Index tab", (.32,d/2+.045,.025), (.44,.12,.03), cover, .008),
             box("Elastic clasp strap", (.40,0,h*.5), (.065,d+.03,h+.015), brass, .006),
             box("Label plate", (-.06,.16,h+.003), (.66,.38,.008), label_bg, .003),
             box("Label border", (-.06,.16,h+.001), (.72,.44,.006), surface("paper",INK), .003),
             label("EXAM", (-.06,.18,h+.012), .14, surface("paper","#9B3B3A"))]
    return group("Crimson exam folder",parts,loc,yaw,scale)


def library_slip(loc=(0,0,0), yaw=0, scale=1):
    """Torn cream-and-teal library reserve slip / pass with red DUE stamp.
    About 0.85 x 1.15 studs, 0.05 thick. Local +Y is the front edge. (Oddtown original, 2026-12-06.)"""
    paper = surface("paper","#F5EEDB")
    stripe = surface("paper",TEAL)
    stamp = surface("paper","#A33944")
    w,d,h = .85,1.15,.05
    parts = [box("Reserve slip body", (0,0,h*.5), (w,d,h), paper, .006),
             box("Teal header band", (0,d*.32,h+.002), (w-.04,.22,.006), stripe, .002),
             box("Stamp box", (-.04,-.12,h+.002), (.54,.24,.006), stamp, .002),
             label("DUE", (-.04,-.10,h+.009), .11, paper)]
    return group("Library reserve slip",parts,loc,yaw,scale)


def _brass_key_parts():
    """Shared geometry for brushed brass key lying in XY (local +Y = key blade)."""
    brass = surface("brushed_metal", "#C99D44")
    shadow = surface("brushed_metal", "#8B6924")
    trim = surface("brushed_metal", "#E6BE68")
    bow = [(.22 * math.cos(t), -.26 + .19 * math.sin(t), .055)
           for t in (k * math.tau / 18 for k in range(19))]
    return [
        tube("Key bow ring", bow, .048, brass),
        box("Key bow collar", (0, -.05, .055), (.17, .07, .11), trim, .018),
        box("Key bow nib L", (-.21, -.26, .055), (.06, .08, .09), trim, .015),
        box("Key bow nib R", (.21, -.26, .055), (.06, .08, .09), trim, .015),
        box("Key shaft", (0, .215, .055), (.105, .51, .085), brass, .02),
        box("Key flute", (-.02, .20, .096), (.028, .42, .016), shadow, .004),
        box("Key tooth near", (.105, .23, .052), (.13, .055, .076), brass, .01),
        box("Key tooth mid", (.085, .34, .052), (.09, .05, .076), shadow, .008),
        box("Key tooth tip", (.12, .435, .052), (.16, .062, .078), trim, .01),
    ]


def brass_key(loc=(0,0,0), yaw=0, scale=1):
    """Plain Style 02 brushed-brass key (~0.48 x 0.96 studs, flat in XY, local +Y tip). (Oddtown original, 2026-12-08.)"""
    return group("Brass key", _brass_key_parts(), loc, yaw, scale)


def tagged_key(loc=(0,0,0), yaw=0, scale=1):
    """Brass key with Nora's knotted teal library slip tag (~0.78 x 1.38 studs). (Oddtown original, 2026-12-08.)"""
    parts = _brass_key_parts()
    ring_mat = surface("brushed_metal", "#B8964A")
    cord_mat = surface("cotton", TEAL)
    paper = surface("paper", "#F5EEDB")
    stamp = surface("paper", "#A33944")
    ring = [(-.04 + .07 * math.cos(t), -.46 + .07 * math.sin(t), .055)
            for t in (k * math.tau / 14 for k in range(15))]
    tag = group("Teal library key tag", [
        box("Key tag plate", (0, 0, .026), (.42, .62, .052), cord_mat, .008),
        box("Key tag band", (0, .14, .054), (.36, .18, .008), paper, .003),
        box("Key tag stripe", (0, -.12, .054), (.32, .12, .008), stamp, .003),
        box("Key tag eyelet", (0, .24, .055), (.08, .08, .014), ring_mat, .004),
    ], loc=(-.20, -.82, 0.0), yaw=-20)
    parts += [
        tube("Key jump ring", ring, .022, ring_mat),
        tube("Key tag cord", [(-.08, -.50, .055), (-.14, -.55, .048), (-.18, -.61, .038)], .020, cord_mat),
        tag,
    ]
    return group("Tagged brass key", parts, loc, yaw, scale)


def chalk(loc=(0,0,0), color="#F4EEDF"):
    ob = lathe("White chalk",[(.046,0),(.058,.015),(.058,.36),(.050,.409),(.036,.426)],
               surface("paper",color),16,wobble=.002)
    ob.location = loc
    return ob


def eraser(loc):
    body = box("Felt pad",(0,0,.047),(.46,.22,.094),surface("cotton","#625D53"),.028)
    cap = box("Eraser grip",(0,0,.114),(.48,.232,.077),surface("natural_wood","#AF8359"),.023)
    ridge = box("Finger recess lip",(0,0,.151),(.364,.142,.012),surface("natural_wood","#916948"),.006)
    return group("Chalk felt eraser",[body,cap,ridge],loc)


def storage_box(loc, color=TEAL, yaw=0):
    body = surface("painted_wood",color)
    lid = surface("painted_wood",shade(color,1.15))
    parts = [box("Supply bin",(0,0,.28),(1.0,.66,.56),body,.064),
             box("Overlapping lid",(0,0,.575),(1.05,.705,.091),lid,.033),
             box("Bin label frame",(0,.341,.35),(.35,.026,.155),surface("painted_metal",INK),.014),
             box("Bin paper label",(0,.357,.35),(.302,.007,.105),surface("paper",CREAM),.003)]
    return group("Labelled supply box",parts,loc,yaw)


def hook(loc):
    metal = surface("painted_metal",INK)
    backing = box("Hook backplate",(0,0,0),(.14,.06,.28),metal,.024)
    prong = tube("Bent coat hook",[(0,0,-.084),(0,.11,-.076),(0,.2,.026),(0,.23,.127)],
                 .042,metal,bend=.056)
    return group("Coat hook",[backing,prong],loc,180)


def clock(loc):
    metal = surface("painted_metal",INK)
    face = surface("paper","#F7EAD4")
    rim = lathe("Clock powder-coated bezel",[(.66,0),(.72,.02),(.74,.06),(.74,.122),(.71,.167),
                  (.654,.168),(.642,.145),(.641,.111)],metal,56)
    dial = lathe("Clock dial",[(.64,.116),(.654,.126)],face,56)
    for part in (rim,dial):
        part.rotation_euler.x = -math.pi/2
    parts = [rim,dial]
    for t in range(60):
        a = t*math.tau/60
        r = .561 if t%5 else .547
        mark = box("Minute index",(r*math.sin(a),.136,r*math.cos(a)),
                   (.012 if t%5 else .026,.007,.039 if t%5 else .073),metal,.003)
        mark.rotation_euler.y = a
        parts.append(mark)
    for hour in range(1,13):
        a = hour*math.tau/12
        parts.append(label(str(hour),(-.428*math.sin(a),.139,.428*math.cos(a)),.115,metal,True))
    for name,length,width,angle,depth,color in (
        ("Clock_Hand_Hour",.30,.045,-54,.163,metal),
        ("Clock_Hand_Minute",.46,.029,62,.177,metal),
        ("Clock_Hand_Second",.50,.013,-130,.190,surface("painted_metal",RUST)),
    ):
        hand = box(name,(0,0,0),(width,.018,length+.085),color,.005)
        for v in hand.data.vertices:
            v.co.z += (length-.085)*.5
        hand.location.y = depth
        hand.rotation_euler.y = math.radians(angle)
        parts.append(hand)
    pin = lathe("Clock hub",[(.038,.19),(.033,.212)],metal,14)
    pin.rotation_euler.x = -math.pi/2
    parts.append(pin)
    return group("Classroom clock",parts,loc)


def noticeboard(loc, width=5.8, yaw=180):
    wood = surface("natural_wood","#A87850")
    cork = grain(surface("natural_wood","#B78E61"),"#B78E61",(31,31,31),.22,.012)
    parts = [box("Cork panel",(0,0,0),(width,.109,2.44),cork,.042)]
    for z in (-1.23,1.23):
        parts.append(box("Corkboard frame",(0,.038,z),(width+.15,.14,.107),wood,.025))
    for x in (-width/2,width/2):
        parts.append(box("Corkboard frame",(x,.038,0),(.105,.14,2.39),wood,.025))
    rng = random.Random(39)
    for i in range(5):
        x = (i-2)*width*.178
        z = .16 if i%2 else -.20
        w,h = width*.153,1.31 if i%2 else 1.49
        paper = surface("paper",("#EFF1DA","#E8D8A9","#F2E1CB")[i%3])
        parts.append(box("Pinned student sheet",(x,.067,z),(w,.018,h),paper,.007))
        parts.append(orb("Push pin",(x,.087,z+h*.445),(.047,.032,.047),surface("plastic",(RUST,BLUE,GOLD)[i%3])))
        if i%3 == 0:
            for j in range(3):
                q = [0,.15,.42][j]
                line = [(x-w*.39+k*w*.13,.083,z-.30+q+.11*rng.uniform(-1,1)) for k in range(7)]
                parts.append(tube("Crayon hillside",line,.024,surface("paper",(TEAL,BLUE,GOLD)[j]),6))
            parts.append(orb("Painted sun",(x+.12,.084,z+.43),(.116,.003,.116),surface("paper",GOLD)))
        elif i%3 == 1:
            for j in range(5):
                bar = .22+.46*rng.random()
                parts.append(box("Temperatures graph bar",(x+(j-2)*w*.137,.084,z-.37+bar*.5),
                                 (w*.10,.008,bar),surface("paper",(TEAL,GOLD,RUST)[j%3]),0))
            title = label("WEATHER",(x,.084,z+.40),.10,surface("paper",INK),True)
            parts.append(title)
        else:
            for j in range(4):
                r = .075+.035*j
                points = [(x+r*math.cos(t),.084,z+r*math.sin(t)) for t in (k*math.tau/36 for k in range(37))]
                parts.append(tube("Pencil orbit",points,.007,surface("paper",BLUE),5))
                parts.append(orb("Painted planet",points[(6+j*9)%36],(.034,.003,.034),surface("paper",GOLD)))
    return group("Student art board",parts,loc,yaw)


def globe(loc):
    stand = surface("brushed_metal","#A68454")
    ocean = surface("painted_wood","#619B9B")
    land = surface("painted_wood","#BDB577")
    r = .325
    sphere = orb("Globe with printed land",(0,0,.48),(r,r,r),ocean)
    sphere.data.materials.append(land)
    for face in sphere.data.polygons:
        v = sum((sphere.data.vertices[i].co for i in face.vertices),Vector())/len(face.vertices)
        x,y,z = (c/r for c in v)
        field = math.sin(x*5+z*3)+.64*math.cos(y*5-z*7)+.32*math.sin(x*9-y*11)
        face.material_index = int(field > .39 and abs(z) < .88)
    sphere.rotation_euler = (.18,.28,2.5)
    arc = [(.369*math.sin(t),0,.48+.369*math.cos(t))
           for t in (math.radians(-22+i*180/24) for i in range(25))]
    return group("Desk globe",[sphere,tube("Tilted meridian",arc,.017,stand),
                 lathe("Globe pedestal",[(.18,0),(.181,.036),(.152,.058),(.064,.086),(.048,.15)],stand,28)],loc)


def papers(loc, yaw=0):
    paper = surface("paper",CREAM)
    ink = surface("paper",BLUE)
    parts = [box("Graded sheet",(0,i*.007,.006+i*.006),(.59,.73,.006),paper,.002) for i in range(8)]
    for j in range(6):
        parts.append(box("Handwriting",(0,-.24+j*.067,.053),(.35-(j%3)*.048,.008,.003),ink,0))
    mark = surface("paper",RUST)
    parts.append(tube("Red grading check",[(.131,.16,.056),(.169,.122,.056),(.244,.224,.056)],.009,mark))
    return group("Marked work",parts,loc,yaw)


def pen_holder(loc):
    basket = lathe("Rolled-rim pencil cup",[(.12,0),(.149,.013),(.154,.24),(.150,.251),(.136,.248),
                  (.133,.234),(.128,.021)],surface("painted_metal",INK),32)
    parts = [basket]
    for i in range(4):
        pen = writing_tool((0,0,0),pen=i%2==0)
        pen.rotation_euler = (math.radians(84+i*4),math.radians(i*4-6),i*1.9)
        pen.location = ((i%2-.5)*.051,(i//2-.5)*.049,.306)
        parts.append(pen)
    return group("Pen holder",parts,loc)


def pizza_box(parent, filled=True):
    """The lid tilts back at the hinge; the +Y front has a folded thumb notch."""
    cardboard = grain(surface("paper","#CFA777"),"#CFA777",(21,20,27),.12,.011)
    liner = surface("paper","#E1BD8B")
    edge = surface("paper","#A97850")
    ink = surface("paper","#853E36")
    parts = [box("Carton base",(0,0,.032),(2.4,2.4,.064),cardboard,.017),
             box("Parchment liner",(0,0,.072),(2.22,2.18,.015),liner,.008),
             box("Rear fold",(0,-1.165,.16),(2.4,.07,.23),cardboard,.009)]
    for x in (-1.164,1.164):
        parts.extend((box("Double fold sidewall",(x,0,.166),(.064,2.264,.24),cardboard,.014),
                      box("Sidewall rolled edge",(x,0,.287),(.065,2.26,.021),edge,.006)))
        tab = box("Inner locking flap",(x*.903,1.004,.156),(.205,.072,.173),liner,.014)
        tab.rotation_euler.z = x*.23
        parts.append(tab)
    for x in (-.684,.684):
        parts.append(box("Folded front lip",(x,1.165,.138),(1.028,.069,.205),cardboard,.015))
    parts.append(box("Thumb notch bridge",(0,1.165,.104),(.34,.069,.14),cardboard,.015))
    lid_panel = box("Carton lid",(0,0,1.117),(2.39,.061,2.234),cardboard,.017)
    lip = box("Tuck flap",(0,.052,2.284),(2.24,.13,.102),liner,.016)
    stamp = box("Pizzeria ink stamp",(0,.034,1.41),(1.45,.005,.57),ink,.002)
    title = label("ODDTOWN",(0,.039,1.48),.204,surface("paper",CREAM),True)
    subtitle = label("STONE OVEN",(0,.04,1.27),.102,surface("paper",CREAM),True)
    lid = group("Hinged lid",[lid_panel,lip,stamp,title,subtitle],(0,-1.15,.23))
    lid.rotation_euler.x = math.radians(8)
    parts.append(lid)
    rng = random.Random(16)
    crumb = surface("paper","#B97437")
    if filled:
        dough = grain(surface("paper","#C98542"),"#C98542",(16,16,22),.31,.021)
        cheese = grain(surface("painted_wood","#E9AE4F",roughness=.70),"#E9AE4F",(13,13,26),.26,.024)
        red = grain(surface("paper","#A63B2E"),"#A63B2E",(29,31,32),.19,.013)
        sauce = surface("paper","#B45736")
        parts.extend((lathe("Hand-stretched raised crust",[(.98,.083),(1.04,.102),(1.073,.15),(1.069,.219),
                       (1.037,.28),(.986,.303),(.933,.266),(.898,.225),(.84,.21)],dough,68,.035),
                      lathe("Tomato layer",[(.89,.197),(.934,.223),(.928,.238)],sauce,64,.028),
                      lathe("Melted mozzarella",[(.879,.220),(.907,.234),(.892,.247),(.81,.256),(.05,.262)],
                            cheese,68,.026)))
        for i in range(15):
            angle = i*2.39996
            r = .82*math.sqrt(i/15)+rng.uniform(-.028,.027)
            x,y = r*math.cos(angle),r*math.sin(angle)
            radius = rng.uniform(.091,.134)
            slice_ = lathe("Cupped pepperoni",[(radius*.86,0),(radius,.013),(radius*.95,.04),
                         (radius*.83,.033),(radius*.65,.019),(.009,.016)],red,32,.010)
            slice_.location = (x,y,.252)
            slice_.rotation_euler = (rng.uniform(-.1,.1),rng.uniform(-.1,.1),angle)
            parts.append(slice_)
            for j in range(rng.randrange(2,6)):
                a = rng.random()*math.tau
                r_fleck = rng.uniform(.018,radius*.71)
                parts.append(orb("Rendered fat fleck",(x+r_fleck*math.cos(a),y+r_fleck*math.sin(a),.273),
                                 (rng.uniform(.006,.013),rng.uniform(.004,.009),.003),liner,detail=8))
        toast = surface("paper","#B77A40")
        for i in range(24):
            a = rng.uniform(0,math.tau)
            r = rng.uniform(.979,1.022)
            parts.append(orb("Crust blister",(r*math.cos(a),r*math.sin(a),.271),
                              (rng.uniform(.022,.058),rng.uniform(.021,.050),rng.uniform(.014,.029)),toast,.19,detail=12))
        for i in range(34):
            a = rng.uniform(0,math.tau)
            r = rng.uniform(.17,.859)
            parts.append(orb("Toasted cheese blister",(r*math.cos(a),r*math.sin(a),.254),
                              (rng.uniform(.016,.041),rng.uniform(.012,.032),rng.uniform(.008,.024)),crumb,.19,detail=8))
    else:
        for i in range(12):
            parts.append(orb("Crumb",(rng.uniform(-.92,.92),rng.uniform(-.92,.92),.081),
                             (.027,.018,.016),crumb,.29,detail=8))
    for part in parts:
        part.parent = parent

