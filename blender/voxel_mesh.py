"""Merged cube meshes for the voxel style: cells {(i, j, k): "#rrggbb"} -> one object, hidden faces left out.
Each colour comes in three close shades, picked by cell position, so flat areas read as separate blocks.
"""
import bpy

from style02_materials import shade, token_mat

SIDES = (((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))), ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
         ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))), ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
         ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))), ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))))
_MATS = {}


def material(color, family="cotton", **over):
    key = (color, family, tuple(sorted(over.items())))
    try:
        if _MATS[key].name:                     # a removed datablock raises
            return _MATS[key]
    except (KeyError, ReferenceError):
        pass
    _MATS[key] = token_mat("vox_%s_%s" % (family, color[1:]), family, color, **over)
    return _MATS[key]


def mesh_object(name, cells, size, origin, family="cotton", vary=(0.94, 1.0, 1.05), link=None, families=None, quads=()):
    """`families` maps a colour to another material family (e.g. skin). `link` = collection to link into.
    `quads` = [(4 corners, 4 uvs, material)] added to the same mesh (the face picture lives on the head object)."""
    verts, faces, mats, mat_of = [], [], [], []
    slots = {}
    for (i, j, k), color in cells.items():
        v = vary[(i * 7 + j * 13 + k * 17) % len(vary)] if vary else 1.0
        c = shade(color, v) if v != 1.0 else color
        fam = (families or {}).get(color, family)
        if (c, fam) not in slots:
            slots[(c, fam)] = len(mats)
            mats.append(material(c, fam))
        for (di, dj, dk), corners in SIDES:
            if (i + di, j + dj, k + dk) in cells:
                continue
            base = len(verts)
            verts += [(origin[0] + (i + a) * size, origin[1] + (j + b) * size, origin[2] + (k + c2) * size)
                      for a, b, c2 in corners]
            faces.append((base, base + 1, base + 2, base + 3))
            mat_of.append(slots[(c, fam)])
    uvs = {}
    for corners, uv, mat in quads:
        base = len(verts)
        verts += list(corners)
        uvs[len(faces)] = uv
        faces.append((base, base + 1, base + 2, base + 3))
        mats.append(mat)
        mat_of.append(len(mats) - 1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    for poly, idx in zip(me.polygons, mat_of):
        poly.material_index = idx
    if uvs:
        layer = me.uv_layers.new(name="UVMap")
        for n, poly in enumerate(me.polygons):      # -1,-1 = outside the face picture (clipped to transparent)
            for k, li in enumerate(poly.loop_indices):
                layer.data[li].uv = uvs[n][k] if n in uvs else (-1.0, -1.0)
    me.update()
    ob = bpy.data.objects.new(name, me)
    (link or bpy.context.scene.collection).objects.link(ob)
    return ob


def fill(cells, i0, i1, j0, j1, k0, k1, color):
    """Paint the half-open box [i0,i1) x [j0,j1) x [k0,k1)."""
    for i in range(i0, i1):
        for j in range(j0, j1):
            for k in range(k0, k1):
                cells[(i, j, k)] = color
