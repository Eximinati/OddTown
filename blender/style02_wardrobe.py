"""Style 02 wardrobe meshes in R6 part-local coordinates."""
import math
from pathlib import Path

try:
    import bpy
except ModuleNotFoundError as exc:
    if exc.name != "bpy":
        raise
    bpy = None  # Host texture generator imports the shared UV layout.
else:
    from mathutils import Vector
    from mathutils.geometry import interpolate_bezier

from style02_materials import ROOT, image_mat, token_mat

ASSET_DIR = Path(ROOT) / "assets/style02/wardrobe"
OUTFITS = {
    "outfit-s02-kai-hoodie": {"label": "Kai / zip hoodie"},
    "outfit-s02-nora-cardigan": {"label": "Nora / longline cardigan"},
    "outfit-s02-vance-waistcoat": {"label": "Vance / tailored waistcoat"},
    "outfit-s02-captain-armor": {"label": "Captain / gold-trimmed guild armor"},
    "outfit-s02-marcus-varsity": {"label": "Marcus / slate-navy varsity jacket"},
}
ACCESSORIES = {
    "acc-s02-backpack": {"label": "Canvas backpack", "part": "Torso"},
    "acc-s02-satchel": {"label": "Crossbody satchel", "part": "Torso"},
    "acc-s02-glasses": {"label": "Rectangular glasses", "part": "Head"},
    "acc-s02-headphones-neck": {"label": "Neck headphones", "part": "Torso"},
}

# Horizontal rounded-rectangle rings. x is a pair to preserve the inner joint plane.
def _ring(x, back, front, z, radius):
    lo, hi = x if isinstance(x, tuple) else (-x, x)
    r = min(radius, (hi - lo) * .49, (front - back) * .49)
    corners = ((hi-r, front-r), (lo+r, front-r), (lo+r, back+r), (hi-r, back+r))
    return [(cx + r*math.cos(a), cy + r*math.sin(a), z)
            for k, (cx, cy) in enumerate(corners)
            for a in (math.pi/2 * (k + j/4) for j in range(5))]


# Slots use equal texel density across a garment's six nominal box faces.
def uv_rects(width, depth, height):
    sizes = ((width, height), (width, height), (depth, height),
             (depth, height), (width, depth), (width, depth))
    scale = min(304 / max(w for w, _ in sizes), 470 / max(h for _, h in sizes))
    return [(i % 3 * 341 + (341-round(w*scale))//2,
             i // 3 * 512 + (512-round(h*scale))//2, round(w*scale), round(h*scale))
            for i, (w, h) in enumerate(sizes)]


class Garment:
    def __init__(self, collection, name):
        self.collection, self.name = collection, name
        self.objects = []

    def mesh(self, label, vertices, faces, mat, bevel=0, uv=None):
        name = f"{self.name} {label}"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        ob = bpy.data.objects.new(name, mesh)
        self.collection.objects.link(ob)
        mesh.materials.append(mat)
        self.objects.append(ob)
        for poly in mesh.polygons:
            poly.use_smooth = True
        if uv:
            self.unwrap(mesh, uv)
        if bevel:
            mod = ob.modifiers.new("Soft edge", "BEVEL")
            mod.width, mod.segments = bevel, 1 if bevel < .008 else 3
        normals = ob.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
        return ob

    @staticmethod
    def unwrap(mesh, dims):
        width, depth, height = dims
        slots = uv_rects(width, depth, height)
        vertices = [v.co for v in mesh.vertices]
        bounds = [(min(v[i] for v in vertices), max(v[i] for v in vertices)) for i in range(3)]
        layer = mesh.uv_layers.new(name="Garment panels")
        for face in mesh.polygons:
            nx, ny, nz = face.normal
            # Side gussets retain their own artwork around the rounded corners.
            if abs(nz) > .82:
                slot, axes, reverse = (4 if nz > 0 else 5), (0, 1), False
            elif abs(ny) >= abs(nx):
                slot, axes, reverse = (0 if ny > 0 else 1), (0, 2), ny < 0
            else:
                slot, axes, reverse = (2 if nx > 0 else 3), (1, 2), nx > 0
            sx, sy, sw, sh = slots[slot]
            for i in face.loop_indices:
                v = vertices[mesh.loops[i].vertex_index]
                u, t = [(v[a]-bounds[a][0])/(bounds[a][1]-bounds[a][0]) for a in axes]
                if reverse:
                    u = 1-u
                layer.uv[i].vector = ((sx+.5+u*(sw-1))/1024, 1-(sy+.5+(1-t)*(sh-1))/1024)

    def rings(self, label, rings, mat, uv=None, closed=False):
        n = len(rings[0])
        faces = [(j*n+i, j*n+(i+1)%n, ((j+1)%len(rings))*n+(i+1)%n, ((j+1)%len(rings))*n+i)
                 for j in range(len(rings) if closed else len(rings)-1) for i in range(n)]
        if not closed:
            faces += [tuple(reversed(range(n))), tuple(range((len(rings)-1)*n, len(rings)*n))]
        return self.mesh(label, [v for ring in rings for v in ring], faces, mat, uv=uv)

    def loft(self, label, rows, mat, uv=None):
        return self.rings(label, [_ring(x, back, front, z, r) for z, x, back, front, r in rows], mat, uv)

    def box(self, label, center, size, mat, bevel=.02):
        x, y, z = center
        w, d, h = (v/2 for v in size)
        return self.mesh(label, [(x+a*w, y+b*d, z+c*h) for c in (-1, 1)
                                for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))],
                         [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], mat, bevel)

    def plate(self, label, points, depth, mat, bevel=.01):
        """Thicken an X/Z cut-pattern in Y. Input path traverses the visible face."""
        n = len(points)
        faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
        faces += [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
        # Normalize winding in the X/Z projection, including mirrored panels.
        area = sum(a[0]*b[2]-b[0]*a[2] for a,b in zip(points, points[1:]+points[:1]))
        if area > 0:
            faces = [f[::-1] for f in faces]
        return self.mesh(label, points + [(x,y-depth,z) for x,y,z in points], faces, mat, bevel)

    def insert(self, label, sections, mat):
        """Fit a wide cloth panel by controlling its front depth at each height."""
        rings = [[(w,y,z),(-w,y,z),(-w,y-.126,z),(w,y-.126,z)] for z,w,y in sections]
        return self.rings(label, rings, mat)

    def tube(self, label, points, radius, mat, *, cyclic=False, smooth=True, wide=1, sides=8):
        """Baked spline trim. Lateral oval cross sections make flat woven straps."""
        points = list(map(Vector, points))
        if smooth:
            source, points = points, []
            for i in range(len(source) if cyclic else len(source)-1):
                p, q = source[i], source[(i+1)%len(source)]
                prev = source[i-1] if cyclic or i else p
                nxt = source[(i+2)%len(source)] if cyclic or i+2 < len(source) else q
                points.extend(interpolate_bezier(p, p+(q-prev)/6, q-(nxt-p)/6, q, 5)[:-1])
            if not cyclic:
                points.append(source[-1])
        rings = []
        for i, p in enumerate(points):
            a = points[i-1] if cyclic or i else p
            b = points[(i+1)%len(points)] if cyclic or i+1 < len(points) else p
            direction = (b-a).normalized()
            side = direction.cross(Vector((0,1,0)))
            if side.length < .001:
                side = direction.cross(Vector((0,0,1)))
            side.normalize()
            normal = direction.cross(side)
            rings.append([p + radius*(wide*math.cos(t)*side + math.sin(t)*normal)
                          for t in (2*math.pi*j/sides for j in range(sides))])
        return self.rings(label, rings, mat, closed=cyclic)

    def ring_band(self, label, rows, mat, ribs=0):
        rings = [_ring(x,b,f,z,r) for z,x,b,f,r in rows]
        ob = self.rings(label, rings, mat)
        if ribs:
            # Distance-weighted perimeter UV, with a wrap seam on the back corner.
            layer = ob.data.uv_layers.new(name="Rib direction")
            distances = [0.]
            for a,b in zip(rings[1], rings[1][1:]+rings[1][:1]):
                distances.append(distances[-1]+math.dist(a,b))
            size = len(rings[1])
            for poly in ob.data.polygons:
                seam = {v%size for v in poly.vertices} == {0,size-1}
                for index in poly.loop_indices:
                    vid = ob.data.loops[index].vertex_index
                    i = vid%size
                    u = distances[size if seam and i == 0 else i]/distances[-1]
                    layer.uv[index].vector = (u*ribs, ob.data.vertices[vid].co.z)
        return ob


def _flat(label, family, hex_color):
    name = f"Wardrobe / {label} / {hex_color}"
    return bpy.data.materials.get(name) or token_mat(name, family, hex_color)


def _atlas(key, family="cotton"):
    name = f"Wardrobe / {key}"
    return bpy.data.materials.get(name) or image_mat(name, family, str(ASSET_DIR / f"{key}--basecolor--1024.png"))


def _rib(label, color, horizontal=False, insert=False):
    name = f"Wardrobe / {label} / Rib"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = token_mat(name, "cotton", color)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    uv = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z" if horizontal else "X"
    wave.inputs["Scale"].default_value = 6.8 if horizontal else (9.8 if insert else .6283)
    links.new(uv.outputs["Object" if horizontal or insert else "UV"], wave.inputs["Vector"])
    value = bsdf.inputs["Base Color"].default_value[:]
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*(c*.70 for c in value[:3]), 1)
    ramp.color_ramp.elements[1].color = value
    links.new(wave.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .28
    bump.inputs["Distance"].default_value = .007
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _neck(g, label, mat, low, high, x, y, front_dip=0, ribs=0):
    rings = []
    for z, inset in ((low,.025), (low+.023,0), (high-.014,0), (high,.018), (high-.008,.062), (low,.064)):
        ring = []
        for i in range(48):
            a = 2*math.pi*i/48
            ring.append(((x-inset)*math.cos(a), (y-inset)*math.sin(a),
                         z-front_dip*max(0,math.sin(a))**2))
        rings.append(ring)
    ob = g.rings(label, rings, mat, closed=True)
    if ribs:
        layer = ob.data.uv_layers.new()
        for poly in ob.data.polygons:
            seam = {v%48 for v in poly.vertices} == {0,47}
            for index in poly.loop_indices:
                vid = ob.data.loops[index].vertex_index
                i = vid%48
                layer.uv[index].vector = ((48 if seam and i == 0 else i)*ribs/48, vid//48/5)


def _button(g, label, x, y, z, radius, mat, thread):
    g.tube(label, [(x,y-.014,z),(x,y,z),(x,y+.011,z)], radius, mat, smooth=False)
    g.tube("button thread", [(x-.011,y+.011,z-.008),(x+.011,y+.014,z+.008)], .005, thread)


def _kai(g):
    fabric = _atlas("kai-torso")
    mustard = _flat("Golden fleece", "cotton", "#DCA128")
    folded = _flat("Hood lining", "cotton", "#AE7227")
    seam = _flat("Golden topstitch", "cotton", "#F0B85B")
    rib = _rib("Golden fleece", "#BF832A")
    white = _flat("Undershirt", "cotton", "#F3EBDA")
    metal = _flat("Warm nickel", "brushed_metal", "#B9A685")
    dark = _flat("Zip tape", "cotton", "#815224")
    g.loft("fleece body", [
        (-1,.89,-.46,.46,.075),(-.94,.96,-.50,.52,.09),(-.72,.981,-.515,.54,.10),
        (-.35,.96,-.51,.534,.12),(.04,.95,-.515,.519,.11),(.45,.984,-.53,.535,.12),
        (.83,.988,-.52,.525,.11),(.94,.96,-.48,.48,.12),(1,.90,-.435,.43,.12)
    ], fabric, (2,1,2))
    g.ring_band("ribbed waistband", [
        (-1,.921,-.475,.482,.09),(-.977,.953,-.51,.521,.09),(-.85,.969,-.517,.565,.10),
        (-.809,.945,-.493,.533,.10)], rib, ribs=72)
    # Open neckline insert, before the rolled lip and zip stop.
    g.insert("white tee inset",[(.473,.027,.553),(.605,.163,.554),
             (.77,.283,.551),(.91,.378,.54),(1.006,.36,.482),(1.051,.32,.438)],white)
    g.tube("undershirt collar welt", [(-.28,.552,.822),(-.177,.56,.769),
                (0,.564,.746),(.17,.56,.773),(.28,.554,.824)],.009,
           _flat("Crewneck binding","cotton","#E0D1BD"))
    _neck(g,"roll at neck", mustard,.89,1.096,.533,.486,.153)
    # Draped shell. The wide upper rings step forward into the neckline, while
    # the low tip lies on the back and the mouth folds inward on itself.
    g.loft("folded hood shell", [
        (.14,.115,-.551,-.488,.046),(.25,.275,-.589,-.476,.08),(.41,.452,-.613,-.460,.13),
        (.61,.558,-.60,-.423,.115),(.77,.586,-.573,-.35,.130),
        (.89,.543,-.541,-.284,.13),(1.01,.415,-.469,-.214,.12)
    ], mustard)
    g.plate("hood return lining", [(-.524,-.549,.728),(-.326,-.589,.845),(-.07,-.590,.885),
             (.159,-.589,.869),(.416,-.573,.786),(.512,-.53,.728),(.278,-.587,.776),
             (.02,-.599,.791),(-.24,-.588,.768)], .018, folded, .009)
    g.tube("hood folded mouth", [(-.52,-.551,.73),(-.32,-.578,.847),(-.07,-.586,.886),
                                  (.16,-.583,.871),(.42,-.562,.789),(.51,-.538,.732)], .017, mustard)
    g.tube("hood crown seam", [(.05,-.552,.233),(.038,-.594,.365),(.039,-.604,.49),
                               (.041,-.596,.65),(.034,-.57,.758)], .006, seam)
    g.tube("zip tape", [(0,.55,-.93),(0,.555,-.73),(0,.55,-.25),(0,.543,.20),(0,.554,.449)],
           .026, dark, wide=1.48)
    for i in range(33):
        z = -.925 + i*.041
        x = .007 if i%2 else -.007
        g.box("zip tooth",(x,.573,z),(.044,.017,.015),metal,.004)
    g.box("zip slider",(0,.573,.418),(.064,.031,.054),metal,.007)
    g.tube("zip pull", [(-.018,.591,.407),(-.024,.599,.367),(0,.6,.352),
                         (.023,.598,.365),(.02,.592,.408)], .008, metal, cyclic=True)
    for s in (-1,1):
        g.tube("neckline binding", [(s*.388,.499,.924),(s*.317,.537,.783),
                                    (s*.177,.556,.597),(s*.028,.556,.451)], .021, mustard)
        g.tube("cord eyelet", [(s*.24+.022*math.cos(t),.549,.733+.022*math.sin(t))
                               for t in (i*math.pi/4 for i in range(8))],.006,metal,cyclic=True)
        end = .237 if s < 0 else .174
        g.tube("round cotton cord", [(s*.24,.551,.733),(s*.25,.573,.657),(s*.29,.585,.50),
                                     (s*.28,.578,.363),(s*.295,.578,end)],.013,folded)
        g.tube("cord aglet",[(s*.295,.579,end+.023),(s*.297,.579,end-.021)],.013,metal,smooth=False)
        # Sewn edge sits against the body. The slanted free edge is spaced ahead of it.
        pts = [(s*x,y,z) for x,y,z in ((.057,.558,-.797),(.675,.549,-.789),
                (.71,.565,-.64),(.609,.592,-.447),(.491,.586,-.332),(.074,.549,-.329))]
        g.plate("floating kangaroo pouch",pts,.025,mustard,.009)
        g.tube("bound pocket entry",pts[2:5],.013,folded)
        g.tube("pouch topstitch",[(s*.077,.563,-.778),(s*.074,.566,-.59),
                                  (s*.087,.558,-.355),(s*.30,.571,-.358),(s*.463,.588,-.36)],.0055,seam)


def _sleeve(g, style, side, skin):
    if style == "captain":
        mat = _flat("Captain sleeve", "cotton", "#1E3A5F")
        rib = _flat("Captain cuff", "ceramic", "#F59E0B")
        shoulder, wrist, elbow = (.53, .45, .47)
    elif style == "marcus":
        mat = _flat("Varsity cream sleeve", "cotton", "#EDE8DF")
        rib = _rib("Varsity navy cuff", "#253348")
        shoulder, wrist, elbow = (.545, .470, .482)
    else:
        fabrics = {"kai":("kai-sleeve", "#BF832A"), "nora":("nora-sleeve", "#61447F"),
                   "vance":("vance-sleeve", "#DAD5C8")}
        key, color = fabrics[style]
        mat = _atlas(key)
        rib = _rib(key,color) if style != "vance" else _flat("Poplin cuffs","cotton",color)
        widths = {"kai":(.556,.478,.487), "nora":(.482,.444,.466), "vance":(.505,.452,.461)}
        shoulder, wrist, elbow = widths[style]

    def xs(out, inner):
        return (-inner,out) if side > 0 else (-out,inner)

    g.loft("sleeve", [
        (-.57,xs(wrist-.03,.407),-.40,.411,.071),(-.46,xs(wrist,.447),-.443,.449,.081),
        (-.22,xs(elbow,.467),-.479,.485,.095),(.03,xs(elbow+.012,.474),-.501,.505,.103),
        (.26,xs(shoulder-.018,.482),-.494,.511,.109),
        (.79,xs(shoulder,.482),-.522,.525,.12),(.922,xs(shoulder-.017,.477),-.495,.495,.12),
        (1,xs(shoulder-.072,.436),-.428,.431,.092)
    ],mat,(.98,.98,1.57))
    g.ring_band("cuff", [
        (-.574,xs(wrist-.022,.416),-.433,.435,.069),
        (-.552,xs(wrist+.009,.451),-.457,.464,.077),
        (-.427,xs(wrist+.017,.456),-.461,.47,.084),
        (-.407,xs(wrist-.008,.438),-.432,.445,.079)],rib,ribs=37 if style not in ("vance", "captain") else 0)
    if style == "captain":
        gold = _flat("Captain bracer gold", "ceramic", "#F59E0B")
        g.ring_band("armored bracer", [
            (-.46,xs(wrist+.03,.47),-.47,.48,.07),
            (-.14,xs(elbow+.03,.48),-.49,.50,.08)], _flat("Captain bracer steel", "brushed_metal", "#334155"))
        g.box("bracer crest", (side*.34, .49, -.30), (.16, .05, .28), gold, .015)
    if style == "vance":
        _button(g,"cuff button",side*.287,.464,-.487,.028,
                _flat("Cuff pearl","ceramic","#EEE8D6"),rib)
    g.loft("hand", [
        (-1,xs(.365,.369),-.36,.368,.078),(-.961,xs(.408,.411),-.41,.417,.079),
        (-.598,xs(.410,.412),-.417,.427,.082),(-.55,xs(.385,.39),-.398,.402,.08)
    ], skin)


def _leg_x(half, side, inward=.49):
    return (-min(inward,half),half) if side > 0 else (-half,min(inward,half))


def _leg(g, style, side):
    if style == "captain":
        pants = _flat("Captain greaves", "leather", "#1E293B")
        x = lambda w: _leg_x(w,side)
        bottom, ankle, knee, hip = (-.70, .46, .48, .50)
    elif style == "marcus":
        pants = _flat("Varsity slate chinos", "cotton", "#353D47")
        x = lambda w: _leg_x(w,side)
        bottom, ankle, knee, hip = (-.60, .480, .500, .506)
    else:
        pants = _atlas({"kai":"kai-denim","nora":"nora-trouser","vance":"vance-trouser"}[style],
                       "denim" if style == "kai" else "cotton")
        x = lambda w: _leg_x(w,side)
        bottom, ankle, knee, hip = {"kai":(-.599,.482,.504,.508),"nora":(-.46,.393,.411,.482),
                                    "vance":(-.73,.443,.463,.488)}[style]
    rows = [(bottom,x(ankle-.026),-.371,.382,.065),(bottom+.052,x(ankle),-.411,.422,.069),
            (-.26,x(knee),-.442,.466,.082),(-.03,x(knee+.009),-.453,.479,.078),
            (.34,x(knee+.005),-.457,.452,.081),(.76,x(hip),-.473,.485,.082),
            (.947,x(hip),-.485,.484,.071),(1,x(hip-.018),-.450,.452,.062)]
    if style == "vance":
        rings = []
        for z,extent,back,front,r in rows:
            row = _ring(extent,back,front,z,r)
            height = .021 if -.65 < z < .95 else .009
            row[5:5] = [(.047,front,z),(.006,front+height,z),(-.038,front,z)]
            rings.append(row)
        g.rings("pressed trouser leg",rings,pants,(.98,.98,1-bottom))
    else:
        g.loft("trouser leg",rows,pants,(.98,.98,1-bottom))
    if style not in ("vance", "captain", "marcus"):
        cuff = _flat("Washed denim turnup","denim","#56677A") if style == "kai" else _flat(
            "Trouser turnup","cotton","#354C50")
        g.ring_band("turned hem", [
            (bottom-.04,x(ankle-.015),-.406,.419,.060),
            (bottom-.021,x(ankle+.022),-.442,.453,.073),
            (bottom+.077,x(ankle+.019),-.447,.460,.072),
            (bottom+.099,x(ankle+.005),-.426,.438,.067)],cuff)
        thread = _flat("Turnup topstitch","cotton","#A18A6B" if style == "kai" else "#637479")
        g.tube("cuff topstitch",[(q,y,bottom+.052) for q,y,_ in _ring(_leg_x(ankle+.016,side,.483),-.444,.456,0,.072)],
               .0045,thread,cyclic=True,smooth=False)
    if style == "captain":
        gold = _flat("Captain knee gold", "ceramic", "#F59E0B")
        g.box("knee guard", (side*.03, .49, -.16), (.42, .12, .24), gold, .03)
    _shoe(g,style,side)


def _shoe(g, style, side, custom=None):
    x = lambda w: _leg_x(w,side)
    sneaker, boot = style in ("kai", "marcus"), style in ("nora", "captain")
    if custom:                                      # data-driven outfits (style02_outfit_kit): own kind and colours
        sneaker, boot = custom["kind"] == "sneaker", custom["kind"] == "boot"
        style = "custom_%s_%s" % (custom["kind"], "_".join(c.lstrip("#") for c in custom["colors"]))
    spec = {"kai":("#2C414D","#EEE5D1","#C36643","#243239"),
            "nora":("#6E493B","#926A4E","#C29B77","#322923"),
            "vance":("#1A2026","#222930","#353E43","#171B20"),
            "captain":("#1E293B","#D97706","#FACC15","#111827"),
            "marcus":("#253348","#EDE8DF","#B8554B","#1A2026")}
    color, trim, accent, rubber = custom["colors"] if custom else spec[style]
    main = _flat(style+" upper","cotton" if sneaker else "leather",color)
    toe = _flat(style+" toe","plastic" if sneaker else "leather",trim)
    outsole = _flat(style+" outsole","plastic",rubber)
    accent_mat = _flat(style+" accent","cotton" if sneaker else "leather",accent)
    lace = _flat(style+" lace","cotton","#F2E9D4" if sneaker else ("#CFAB8A" if boot else "#444B53"))
    eyelet = _flat("Boot bronze eyelets","brushed_metal","#A78767") if boot else None
    width = .554 if sneaker else (.466 if boot else .503)
    front = .607 if sneaker else .598
    sole_top = -.833 if sneaker else -.908
    sole_bottom = -1 if sneaker else -.969
    sole_rows = [(sole_bottom,x(width-.021),-.474,front-.028,.16),
                 (sole_bottom+.028,x(width),-.513,front,.16)]
    if sneaker:
        sole_rows += [(-.947,x(width),-.516,front,.16),(-.923,x(width),-.518,front,.16)]
    sole_rows += [(sole_top-.021,x(width-.008),-.511,front-.007,.153),
                  (sole_top,x(width-.039),-.473,front-.031,.147)]
    sole = g.loft("molded sole",sole_rows,outsole)
    if sneaker:
        sole.data.materials.append(toe)
        sole.data.materials.append(accent_mat)
        for poly in sole.data.polygons:
            if -.948 < poly.center.z < sole_top+.001:
                poly.material_index = 2 if -.946 < poly.center.z < -.924 else 1
    else:
        g.loft("stacked heel",[(-1,x(width-.074),-.465,-.092,.055),
                              (-.982,x(width-.038),-.486,-.061,.063),
                              (-.925,x(width-.048),-.486,-.038,.065)],outsole)

    # The upper is cut in continuous sections from heel to toe. Cap material starts
    # on a shared edge in the mesh and the laces sit on the sloped vamp.
    high = -.639 if sneaker else (-.442 if boot else -.708)
    toe_z = -.752 if sneaker else (-.812 if boot else -.811)
    shank = sole_top-.027
    rows = [(-.486,width-.113,shank+.016,high-.165,.073),
            (-.447,width-.054,shank,high-.088,.073),
            (-.357,width-.040,shank,high-.017,.083),(-.21,width-.053,shank,high,.083),
            (.18,width-.048,shank,high-.013,.082),(.363,width-.044,shank,high-.035,.078),
            (.445,width-.026,shank,toe_z+.055,.069),
            (.515,width-.034,shank,toe_z+.019,.063),
            (front-.035,width-.072,shank+.005,toe_z,.054),
            (front-.004,width-.142,shank+.028,toe_z-.044,.037)]
    upper_rings = [[(a,y,b) for a,b,_ in reversed(_ring(x(w),z,t,0,r))] for y,w,z,t,r in rows]
    upper = g.rings("continuous footwear upper",upper_rings,main)
    upper.data.materials.append(toe)
    for poly in upper.data.polygons:
        if poly.center.y > .51:
            poly.material_index = 1
    g.tube("cap stitch",[(-.32,.514,toe_z+.001),(-.25,.515,toe_z+.025),
                        (0,.515,toe_z+.027),(.25,.515,toe_z+.025),
                        (.32,.514,toe_z+.001)],.0055,accent_mat)
    top_y, base_y = (.385,.502) if not boot else (.382,.499)
    top_z, base_z = high-.026,toe_z+.032
    if sneaker:
        top_y,top_z = .432,-.641
    g.tube("tongue",[(0,top_y-.025,top_z+.037),(0,top_y,top_z+.013),
                     (0,(top_y+base_y)/2,(top_z+base_z)/2+.008),
                     (0,base_y,base_z)],.016,main,wide=7)
    for sign in (-1,1):
        g.tube("eyestay",[(sign*.134,top_y-.003,top_z+.016),
                          (sign*.148,(top_y+base_y)/2,(top_z+base_z)/2+.019),
                          (sign*.156,base_y,base_z)],.016,accent_mat,wide=1.5)
    for i in range(4):
        t = i/4+.04
        for sign in (-1,1):
            if boot:
                y = top_y+(base_y-top_y)*t
                z = top_z+(base_z-top_z)*t+.021
                g.tube("boot eyelet rim",[(sign*.143+.012*math.cos(a),y+.011,z+.011*math.sin(a))
                       for a in (j*math.pi/4 for j in range(8))],.0037,eyelet,
                       cyclic=True,smooth=False)
            points = [(sign*.143,top_y+(base_y-top_y)*t,top_z+(base_z-top_z)*t+.025),
                      (0,top_y+(base_y-top_y)*(t+.08),top_z+(base_z-top_z)*(t+.08)+.03),
                      (-sign*.145,top_y+(base_y-top_y)*(t+.16),top_z+(base_z-top_z)*(t+.16)+.024)]
            g.tube("crossed lace",points,.0085,lace)
    if sneaker:
        s = side
        g.tube("quarter panel binding",[(s*.490,-.352,-.791),(s*.501,-.197,-.755),
                (s*.505,.083,-.766),(s*.514,.282,-.789),(s*.524,.406,-.801)],
               .0065,accent_mat)
    if sneaker or boot:
        g.tube("heel pull", [(-.055,-.427,high-.08),(-.05,-.445,high+.023),
                              (.051,-.443,high+.027),(.055,-.426,high-.075)],
               .015,accent_mat,wide=1.30)


def _nora(g):
    fabric = _atlas("nora-torso")
    knit = _flat("Plum knit", "cotton", "#7A5C9E")
    lapel = _rib("Plum lapel", "#9170AE", horizontal=True)
    pearl = _flat("Cardigan horn","ceramic","#B89C9C")
    cream = _rib("Cream sweater", "#EEE0C5", insert=True)
    rib_cream = _rib("Cream neck", "#EEE0C5")
    g.loft("cardigan body", [
        (-1,.975,-.466,.456,.089),(-.86,1.0,-.504,.501,.109),
        (-.46,.982,-.501,.484,.116),(.12,.972,-.487,.483,.122),
        (.65,1.0,-.514,.511,.118),(.895,.995,-.474,.469,.111),(1,.89,-.412,.416,.103)
    ],fabric,(2,1,2))
    g.insert("cream sweater front",[(-.96,.228,.541),(-.45,.228,.553),
             (.17,.228,.543),(.57,.27,.542),(.832,.324,.539),(.996,.337,.455)],cream)
    _neck(g,"folded rib turtleneck",rib_cream,.908,1.11,.521,.535,.018,ribs=48)
    for s in (-1,1):
        line = [(s*.408,.412,1.005),(s*.365,.507,.81),(s*.296,.541,.543),
                (s*.263,.556,.15),(s*.269,.554,-.421),
                (s*.282,.545,-.925),(s*.326,.527,-1.141)]
        g.tube("ribbed open front band",line,.033,lapel,wide=2.1)
        g.plate("longline front drop",[(s*.24,.521,-.883),(s*.893,.481,-.851),
                (s*.944,.464,-.972),(s*.839,.504,-1.107),(s*.633,.531,-1.169),
                (s*.357,.539,-1.173),(s*.267,.536,-1.126)],.026,knit,.014)
        hem = [(s*.318,.543,-1.136),(s*.48,.544,-1.15),(s*.677,.53,-1.14),
               (s*.851,.519,-1.08),(s*.913,.489,-.985)]
        g.tube("lower knit binding",hem,.019,lapel,wide=1.45)
        pocket = [(s*.439,.549,-.426),(s*.781,.539,-.405),(s*.783,.529,-.718),
                  (s*.735,.551,-.773),(s*.494,.561,-.782),(s*.443,.554,-.73)]
        g.plate("cardigan patch pocket",pocket,.036,knit,.014)
        g.tube("pocket rib",pocket[:2],.020,lapel,wide=1.15)
    g.plate("longline back drop", [(-.91,-.497,-.878),(-.92,-.509,-1.03),
            (-.78,-.533,-1.135),(-.39,-.54,-1.164),(.31,-.546,-1.174),
            (.74,-.534,-1.143),(.91,-.509,-1.035),(.92,-.497,-.88)],.023,knit,.013)
    g.tube("back knit binding",[(-.88,-.493,-1.048),(-.7,-.536,-1.143),
                                 (-.39,-.545,-1.154),(0,-.552,-1.164),
                                 (.42,-.547,-1.157),(.72,-.537,-1.126),(.88,-.497,-1.052)],
           .015,lapel)
    for z in (.208,-.105,-.412,-.722,-1.019):
        _button(g,"cardigan button",.273,.576,z,.036,pearl,knit)
        g.tube("opposite buttonhole",[(-.289,.58,z),(-.247,.58,z)],.006,knit,smooth=False)


def _vance(g):
    fabric = _atlas("vance-torso")
    edge = _flat("Waistcoat piping","cotton","#424950")
    poplin = _flat("White poplin","cotton","#F0EEE3")
    shadow = _flat("Collar underside","cotton","#CECCC2")
    bordeaux = _flat("Burgundy tie","cotton","#7C2F3A")
    knot = _flat("Burgundy knot","cotton","#923D45")
    oxhorn = _flat("Suit horn buttons","ceramic","#606369")
    belt = _flat("Dress belt","leather","#393135")
    silver = _flat("Buckle","brushed_metal","#B8A896")
    vest_rows = [
        (-.895,.904,-.474,.537,.071),(-.866,.936,-.501,.541,.071),
        (-.596,.921,-.492,.493,.073),(-.237,.917,-.489,.487,.074),
        (.236,.948,-.502,.503,.068),(.81,.976,-.499,.514,.064),
        (.944,.953,-.465,.472,.059),(1,.887,-.421,.415,.057)]
    rings = []
    for z,x,b,f,r in vest_rows:
        row = _ring(x,b,f,z,r)
        row[5:5] = [(u*x,f,z) for u in (.63,.24,0,-.24,-.63)]
        rings.append(row)
    vest = g.rings("fitted suiting",rings,fabric,(2,1,2))
    for vert in vest.data.vertices:
        x,y,z = vert.co
        if y > .42 and z < -.85:
            point = max(0,1-abs(abs(x)-.53)/.54)
            vert.co.z -= .11*point
    vest.data.update()
    g.insert("white shirt bib",[(.123,.027,.543),(.433,.255,.555),(.813,.412,.548),
                                (.981,.457,.501),(1.008,.453,.439)],poplin)
    _neck(g,"standing poplin collar",shadow,.909,1.087,.50,.449,.047)
    for s in (-1,1):
        g.plate("folded poplin collar point",[(s*.108,.584,.902),(s*.219,.498,1.076),
                (s*.395,.491,1.033),(s*.368,.563,.877),(s*.218,.59,.707)],
                .027,poplin,.008)
        g.tube("suiting V edge",[(s*.461,.473,.992),(s*.413,.557,.811),
                                  (s*.259,.562,.439),(s*.023,.55,.123)],.011,edge)
        g.tube("welt pocket lip",[(s*.362,.528,-.477),(s*.535,.535,-.468),
                                   (s*.739,.516,-.429)],.021,edge,wide=1.10)
        g.tube("welt opening",[(s*.370,.538,-.451),(s*.535,.547,-.443),
                                (s*.721,.53,-.407)],.007,belt)
    g.plate("tie blade",[(-.079,.56,.791),(-.108,.574,.477),(-.152,.566,.298),
                         (0,.584,.163),(.154,.57,.304),(.102,.579,.484),(.075,.564,.791)],
                         .030,bordeaux,.013)
    g.plate("faceted tie knot",[(-.117,.588,.937),(-.116,.604,.866),(-.064,.613,.785),
                                (.064,.613,.785),(.121,.604,.866),(.111,.588,.933),(0,.609,.955)],
                                .047,knot,.016)
    g.tube("vest closure",[(0,.51,-.814),(0,.519,-.31),(0,.535,.094)],.009,edge)
    for z in (-.015,-.198,-.385,-.587,-.774):
        _button(g,"waistcoat button",-.022,.532,z,.032,oxhorn,edge)
    g.ring_band("leather belt",[(-.994,.899,-.49,.505,.068),(-.98,.938,-.513,.524,.07),
                               (-.88,.935,-.513,.524,.07),(-.871,.909,-.483,.509,.067)],belt)
    g.tube("square buckle",[(-.074,.544,-.982),(-.074,.544,-.922),(.074,.544,-.922),
                            (.074,.544,-.982)],.011,silver,cyclic=True,smooth=False)
    g.tube("buckle pin",[(-.005,.551,-.954),(.069,.551,-.954)],.008,silver,smooth=False)


def _captain(g):
    """Guild Captain: cobalt coat, sculpted warm gold chestplate, pauldrons and crimson guild capelet."""
    navy = _flat("Guild tunic", "cotton", "#1E3A5F")
    white = _flat("High collar", "cotton", "#F1F5F9")
    gold = _flat("Captain gold plate", "ceramic", "#F59E0B")
    amber = _flat("Captain gold trim", "ceramic", "#FDE047")
    crimson = _flat("Guild cape", "cotton", "#991B1B")
    belt = _flat("Armor belt", "leather", "#292524")
    g.loft("guild tunic torso", [
        (-1.0, .92, -.48, .50, .08), (-.78, .96, -.51, .53, .09), (-.25, .95, -.50, .52, .09),
        (.35, .98, -.52, .54, .09), (.86, .99, -.51, .53, .08), (1.0, .91, -.45, .46, .07)
    ], navy, (2, 1, 2))
    _neck(g, "standing guild collar", white, .90, 1.08, .51, .46, .08)
    g.box("gold chestplate", (0, .54, .34), (1.68, .18, .92), gold, .04)
    g.box("chestplate crest", (0, .64, .36), (.44, .10, .62), amber, .025)
    g.box("chestplate core", (0, .68, .44), (.20, .08, .22), _flat("Core gem", "ceramic", "#38BDF8"), .02)
    for s in (-1, 1):
        g.box("gold pauldron", (s * .88, .02, .88), (.54, 1.18, .38), gold, .05)
        g.box("pauldron ridge", (s * .96, .02, 1.04), (.46, 1.08, .14), amber, .03)
    g.plate("crimson guild cape", [(-.88, -.56, .92), (.88, -.56, .92), (.98, -.64, -.85),
            (0, -.68, -.96), (-.98, -.64, -.85)], .06, crimson, .02)
    g.ring_band("armor belt", [(-.98, .96, -.52, .55, .07), (-.76, .98, -.53, .56, .07)], belt)
    g.box("guild belt buckle", (0, .57, -.87), (.32, .08, .22), gold, .02)


def _marcus(g):
    """Marcus: slate-navy varsity jacket over cream tee, striped ribbed collar/hem, crimson chest crest."""
    navy = _flat("Varsity navy", "cotton", "#253348")
    cream = _flat("Varsity cream", "cotton", "#EDE8DF")
    rib_navy = _rib("Varsity cuff rib", "#253348")
    crimson = _flat("Varsity crimson", "cotton", "#B8554B")
    snap = _flat("Varsity snap", "brushed_metal", "#C8C1B4")
    g.loft("varsity jacket body", [
        (-.995, .945, -.475, .475, .075), (-.86, .985, -.515, .515, .088),
        (-.35, .980, -.510, .512, .092), (.35, .985, -.512, .514, .090),
        (.85, .990, -.495, .505, .085), (.995, .910, -.435, .445, .070),
    ], navy, (2, 1, 2))
    g.insert("varsity tee bib", [(.52, .04, .528), (.72, .22, .532), (.92, .38, .515), (1.005, .43, .455)], cream)
    _neck(g, "varsity ribbed collar", rib_navy, .895, 1.065, .515, .465, .055, ribs=36)
    g.ring_band("varsity ribbed hem", [
        (-1.00, .955, -.485, .485, .076), (-.94, .978, -.515, .515, .084),
        (-.84, .982, -.522, .522, .084), (-.82, .965, -.502, .502, .078)
    ], rib_navy)
    g.tube("varsity hem stripe", [(-.88, .526, -.905), (0, .532, -.905), (.88, .526, -.905),
                                   (.98, .22, -.905), (.90, -.522, -.905), (0, -.528, -.905),
                                   (-.90, -.522, -.905), (-.98, .22, -.905)], .016, cream, cyclic=True, smooth=False)
    g.box("varsity placket", (0, .524, -.16), (.13, .035, 1.46), cream, .012)
    for z in (.46, .18, -.10, -.38, -.66):
        _button(g, "varsity snap", 0.0, .544, z, .034, snap, navy)
    for s in (-1, 1):
        g.tube("varsity welt pocket", [(s * .38, .532, -.56), (s * .56, .535, -.45), (s * .73, .516, -.35)],
               .022, cream, wide=1.15)
    g.box("varsity crest shield", (.46, .538, .44), (.28, .034, .34), crimson, .025)
    g.box("varsity crest border", (.46, .546, .44), (.21, .026, .26), cream, .015)
    g.box("varsity crest mark", (.46, .556, .44), (.14, .018, .18), crimson, .008)


def build(outfit_id, skin_hex, collection, name):
    """Build the five dressed R6 parts, primary mesh first in each list."""
    torso_builder = {"outfit-s02-kai-hoodie":_kai, "outfit-s02-nora-cardigan":_nora,
                     "outfit-s02-vance-waistcoat":_vance, "outfit-s02-captain-armor":_captain,
                     "outfit-s02-marcus-varsity":_marcus}.get(outfit_id)
    if torso_builder is None:
        import style02_outfit_kit
        if style02_outfit_kit.exists(outfit_id):    # Phase 3B: outfits as data (assets/style02/outfit_configs/<id>.json)
            return style02_outfit_kit.build(style02_outfit_kit.load(outfit_id), skin_hex, collection, name)
        raise ValueError(f"Unknown Style 02 outfit: {outfit_id!r}")
    style = outfit_id.split("-")[2]
    skin = _flat("Skin","skin",skin_hex)
    torso = Garment(collection,f"{name} Torso")
    torso_builder(torso)
    parts = {"Torso":torso.objects}
    for limb, builder in (("Arm",_sleeve),("Leg",_leg)):
        for label, side in (("Left",-1),("Right",1)):
            part = f"{label} {limb}"
            g = Garment(collection,f"{name} {part}")
            if limb == "Arm":
                builder(g,style,side,skin)
            else:
                builder(g,style,side)
            parts[part] = g.objects
    return parts


def _backpack(g):
    canvas = _flat("Pack canvas","cotton","#3E7776")
    flap = _flat("Pack flap","cotton","#56918D")
    dark = _flat("Pack webbing","cotton","#294A4F")
    thread = _flat("Pack stitching","cotton","#81A69D")
    brass = _flat("Bag hardware","brushed_metal","#B9915F")
    g.loft("canvas backpack shell",[
        (-.739,.53,-.972,-.54,.10),(-.696,.637,-1.047,-.476,.137),
        (-.29,.66,-1.078,-.465,.141),(.405,.631,-1.065,-.466,.133),
        (.702,.565,-.993,-.466,.153),(.782,.429,-.904,-.535,.129)],canvas)
    g.loft("curved backpack flap", [
        (.328,.529,-1.084,-.984,.045),(.415,.609,-1.116,-.881,.073),
        (.625,.599,-1.094,-.641,.108),(.756,.53,-1.006,-.50,.13),
        (.797,.431,-.913,-.53,.112)],flap)
    g.loft("gusseted outer pocket", [
        (-.541,.336,-1.10,-1.02,.044),(-.473,.415,-1.155,-.99,.058),
        (-.098,.433,-1.169,-1.02,.063),(.025,.385,-1.143,-1.03,.051)],flap)
    g.tube("outer pocket zipper",[(-.367,-1.141,-.041),(-.19,-1.164,-.015),
                                  (.20,-1.165,-.018),(.36,-1.148,-.048)],.011,dark)
    g.tube("outer pocket pull",[(.293,-1.17,-.037),(.301,-1.184,-.121)],.017,brass)
    g.tube("haul loop",[(-.188,-.753,.753),(-.15,-.758,.881),(-.07,-.771,.915),
                         (.085,-.771,.915),(.16,-.76,.876),(.195,-.751,.75)],.025,dark)
    for s in (-1,1):
        g.tube("padded shoulder webbing",[(s*.525,-.82,.68),(s*.563,-.607,.966),
              (s*.565,-.243,1.052),(s*.566,.199,1.067),(s*.585,.461,.965),
              (s*.639,.571,.688),(s*.679,.564,.308),(s*.687,.542,-.065),
              (s*.697,.432,-.47),(s*.716,.043,-.59),(s*.618,-.537,-.623)],
              .017,dark,wide=3.4)
        g.box("strap adjuster",(s*.675,.581,.295),(.134,.035,.077),brass,.013)
        g.tube("stitched pocket corner",[(s*.392,-1.145,-.139),(s*.387,-1.15,-.341),
                                         (s*.344,-1.11,-.481)],.006,thread)


def _satchel(g):
    canvas = _flat("Satchel cloth","cotton","#A87954")
    flap = _flat("Satchel flap","leather","#8A5A46")
    strap = _flat("Satchel webbing","cotton","#59403D")
    brass = _flat("Satchel hardware","brushed_metal","#C0A275")
    thread = _flat("Satchel topstitch","cotton","#CEA17C")
    g.tube("crossbody webbing",[(.604,.337,1.048),(.541,.495,.937),(.386,.565,.681),
            (.171,.581,.334),(-.129,.584,-.018),(-.394,.59,-.382),(-.664,.618,-.699),
            (-.794,.623,-.833)],.016,strap,wide=3.0)
    g.tube("rear crossbody webbing",[(.604,.337,1.048),(.605,-.03,1.073),(.572,-.382,1.042),
            (.48,-.538,.874),(.239,-.552,.538),(-.154,-.554,.143),(-.47,-.552,-.265),
            (-.751,-.513,-.613),(-.817,-.224,-.762),(-.801,.366,-.825)],.016,strap,wide=2.9)
    g.loft("rounded gusseted hip satchel", [
        (-1.348,(-.977,-.367),.581,.821,.072),(-1.301,(-1,-.302),.559,.86,.091),
        (-1.026,(-1.007,-.302),.558,.864,.079),(-.805,(-.985,-.335),.546,.828,.08),
        (-.748,(-.938,-.385),.561,.782,.063)],canvas)
    g.plate("satchel leather flap",[(-.968,.808,-.779),(-.955,.867,-.953),(-.874,.88,-1.045),
            (-.758,.886,-1.08),(-.438,.868,-1.054),(-.343,.846,-.963),(-.367,.81,-.78)],.049,flap,.022)
    g.tube("flap topstitch",[(-.926,.867,-.849),(-.922,.878,-.944),(-.853,.885,-1.011),
              (-.732,.891,-1.048),(-.46,.878,-1.024),(-.381,.861,-.947),(-.391,.853,-.851)],
              .0055,thread)
    g.box("satchel keeper",(-.644,.878,-1.007),(.132,.045,.085),brass,.014)


def _glasses(g):
    main = _flat("Frame acetate","plastic","#302A31")
    hinge = _flat("Temple hinge","brushed_metal","#BA9A77")
    for s in (-1,1):
        rect = ((.046,-.101),(.076,-.133),(.413,-.133),(.456,-.102),
                (.456,.093),(.423,.123),(.076,.123),(.046,.095))
        g.tube("thin rectangular rim",[(s*x,.617-.068*(x/.66)**3,z)
                                        for x,z in rect],.014,main,cyclic=True,smooth=False)
        g.tube("endpiece",[(s*.456,.594,.09),(s*.561,.529,.096),(s*.643,.456,.10)],
               .015,main)
        g.tube("temple arm",[(s*.643,.456,.1),(s*.663,.38,.095),(s*.667,.073,.087),
                              (s*.666,-.284,.072),(s*.638,-.419,.018),(s*.581,-.438,-.074)],
               .015,main,wide=.9)
        g.box("small hinge",(s*.642,.453,.095),(.035,.039,.031),hinge,.006)
    g.tube("bridge",[(-.050,.614,.057),(-.027,.627,.075),(.027,.627,.075),(.050,.614,.057)],
           .012,main)


def _headphones(g):
    dark = _flat("Headphone housing","plastic","#29383C")
    pad = _flat("Headphone cushions","leather","#394D50")
    green = _flat("Headphone enamel","painted_metal","#59898A")
    silver = _flat("Headphone hardware","brushed_metal","#B9AEA0")
    g.tube("cushioned neck band",[(-.65,.51,.862),(-.63,.399,1.016),(-.57,.202,1.069),
            (-.53,-.13,1.078),(-.429,-.414,1.07),(0,-.532,1.065),(.429,-.414,1.07),
            (.53,-.13,1.078),(.57,.202,1.069),(.63,.399,1.016),(.65,.51,.862)],
            .025,dark,wide=1.71)
    for s in (-1,1):
        x = s*.65
        axis = Vector((s*.24,.96,-.136)).normalized()
        center = Vector((x,.54,.738))
        points = lambda steps: [center+axis*d for d in steps]
        g.tube("padded ear cushion",points((-.03,-.021,.011,.035)),.146,pad,smooth=False,sides=20)
        g.tube("cup enamel shell",points((.028,.037,.068,.08)),.131,green,smooth=False,sides=20)
        g.tube("recessed cup badge",points((.075,.085,.089)),.082,dark,smooth=False,sides=20)
        g.tube("cup slider",[(s*.635,.464,.993),(x,.507,.914),(x,.528,.85)],.018,silver)
        for z in (.73,.749,.767):
            g.tube("badge slots",[(x-.023,.627,z),(x+.024,.627,z)],.0048,silver,smooth=False)


def build_accessory(acc_id, collection, name):
    """Build an accessory and return its R6 attachment part and mesh objects."""
    builder = {"acc-s02-backpack":_backpack, "acc-s02-satchel":_satchel,
               "acc-s02-glasses":_glasses, "acc-s02-headphones-neck":_headphones}.get(acc_id)
    if builder is None:
        raise ValueError(f"Unknown Style 02 accessory: {acc_id!r}")
    g = Garment(collection,name)
    builder(g)
    return ACCESSORIES[acc_id]["part"], g.objects



