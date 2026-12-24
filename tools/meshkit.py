"""Byggsats: former -> namngivna delar -> Dirt Towns .mesh (DIGM v4).

Koordinater som i spelet: x = vanster, y = upp, z = framat, meter.
Kraver Blender som Python-modul (bpy). Se README.md.
"""
import math
import struct

import bpy  # maste laddas fore bmesh och mathutils
import bmesh
from mathutils import Matrix, Vector

V = Vector

# namn: (materialplats i spelet, lackgrupp, sRGB)
MATS = {
    "yellow": (0, "frame", "f7bc00"), "hood": (0, "hood", "f7bc00"), "blade": (0, "blade", "f7bc00"),
    "rim": (0, "rims", "b8bcc0"),
    "grey": (10, None, "42464d"), "dark": (10, None, "24262a"), "black": (10, None, "111214"),
    "tyre": (10, None, "1c1d1f"), "steel": (10, None, "8d9298"), "chrome": (10, None, "c9cdd2"),
    "galv": (10, None, "a3a9ae"), "edge": (10, None, "33363b"), "teal": (10, None, "2b95a0"),
    "red": (10, None, "c41a18"), "lime": (10, None, "e4ee1c"), "orange": (10, None, "ff7a10"),
    "white": (10, None, "e9ebec"), "lampw": (10, None, "f4f3e6"), "blue": (10, None, "2050b0"),
    "window": (10, None, "25323d"), "screen": (10, None, "15506a"), "seat": (10, None, "2b2d31"),
    "panel": (10, None, "33363a"), "floor": (10, None, "1f2022"), "oil": (10, None, "9a6420"),
    "mred": (10, None, "d8201a"), "wrap": (10, None, "f2c811"),
"hudw": (10, None, "ffffff"), "hudg": (10, None, "40ffb0"), "hudo": (10, None, "ffb01c"), "hudd": (10, None, "c3d3e3"), "hudb": (10, None, "05080c"),
    "hudx": (10, None, "0d141b"), "hudl": (10, None, "2b3946"), "hudq": (10, None, "3c4b5a"),
    "vgrey": (0, "frame", "4d5053"), "vyel": (0, "hood", "fbbb10"), "rail": (10, None, "ff5c1c"), "eyel": (10, None, "ffd200"),
    "shoe": (10, None, "26272a"), "cloth": (10, None, "24505f"), "belt": (10, None, "ff8a1c"),
    "trim": (10, None, "c4c7c5"), "trim2": (10, None, "9da19f"), "liner": (10, None, "d6d8d4"), "mat": (10, None, "5a5e60"), "grip": (10, None, "34373b"), "keys": (10, None, "4c5156"),
    **{"em%d" % i: (10, None, "%02x%02x%02x" % tuple(round(a + (b - a) * (i / 15) ** .9) for a, b in ((22, 250), (26, 252), (31, 253)))) for i in range(16)}, **{"sv%d" % i: (10, None, "%02x%02x%02x" % tuple(round(a + (b - a) * i / 23) for a, b in ((166, 232), (170, 235), (174, 238)))) for i in range(24)},
    "dgrey": (10, None, "50545b"), "vblue": (10, None, "26376e"),   # em0..em15: silver fran morkt till ljust
    "glass": (5, None, "91b2c4"),            # genomskinligt, se ALPHA
    "mirror": (11, None, "aab6bd"), "volume": (5, None, "8899aa"),
}

ALPHA = {"glass": 90}
PAINTED = {"vgrey", "vyel", "yellow", "hood", "blade", "rim"}      # skrivs vita: spelet multiplicerar med fargen i [model.paint], annars blir ytan nastan svart


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Part:
    def __init__(self, name, pivot, parent):
        self.name, self.pivot, self.parent, self.geo = name, V(pivot), parent, {}


class Model:
    def __init__(self):
        self.parts = {}
        self.xf = None      # valfri 4x4-matris som laggs pa allt som ritas

    def part(self, name, pivot=(0, 0, 0), parent=None):
        assert name not in self.parts, name
        assert len(name) < 32 and (parent is None or parent in self.parts), (name, parent)
        self.parts[name] = Part(name, pivot, parent)
        return name

    # -- grunden: slutet stycke, normaler utat, ev. fasade kanter
    def add(self, part, mat, verts, faces, bevel=0.0, closed=True, seg=1):
        if self.xf:
            verts = [self.xf @ V(v) for v in verts]
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            bm.faces.new([vs[i] for i in f])
        if closed:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel:
            es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
            bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=seg, profile=0.7, affect="EDGES", clamp_overlap=True)
        bm.verts.index_update()
        G = self.parts[part].geo.setdefault(mat, ([], []))
        n = len(G[0])
        G[0].extend(v.co.copy() for v in bm.verts)
        G[1].extend([n + v.index for v in f.verts] for f in bm.faces)
        bm.free()

    def box(self, part, mat, at, half, rot=(0, 0, 0), bevel=0.008):
        m = rotm(rot)
        c = [V(at) + m @ V((sx * half[0], sy * half[1], sz * half[2])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        self.add(part, mat, c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
                 min(bevel, min(half) * .45))

    def loft(self, part, mat, rings, bevel=0.0, caps=True, closed=True):
        n = len(rings[0])
        vs = [v for r in rings for v in r]
        fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
              for i in range(len(rings) - 1) for j in range(n)]
        if caps:
            fs += [tuple(range(n)), tuple((len(rings) - 1) * n + j for j in range(n))]
        self.add(part, mat, vs, fs, bevel, closed)

    def side(self, part, mat, zy, x0, x1, bevel=0.01):
        """profil i (z, y) utdragen fran x0 till x1"""
        self.loft(part, mat, [[V((x, y, z)) for z, y in zy] for x in (x0, x1)], bevel)

    def plan(self, part, mat, xz, y0, y1, bevel=0.01):
        self.loft(part, mat, [[V((x, y, z)) for x, z in xz] for y in (y0, y1)], bevel)

    def cyl(self, part, mat, a, b, r, r2=None, n=20, bevel=0.0):
        a, b = V(a), V(b)
        u, w = frame(b - a)
        ring = lambda p, q: [p + q * (math.cos(t) * u + math.sin(t) * w) for t in (2 * math.pi * i / n for i in range(n))]
        self.loft(part, mat, [ring(a, r), ring(b, r if r2 is None else r2)], bevel)

    def tube(self, part, mat, pts, r, n=8, smooth=0):
        pts = [V(p) for p in pts]
        if smooth:
            out = []
            for i in range(len(pts) - 1):
                p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
                for k in range(smooth):
                    t = k / smooth
                    out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                     + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            pts = out + [pts[-1]]
        u, w = frame(pts[1] - pts[0])
        rings = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (u - d * u.dot(d)).normalized()
            w = d.cross(u)
            rings.append([p + r * (math.cos(t) * u + math.sin(t) * w) for t in (2 * math.pi * k / n for k in range(n))])
        self.loft(part, mat, rings)

    def lathe(self, part, mat, prof, at, axis, n=32, ring=True):
        """prof: (langs axeln, radie); ring = profilen ar ett slutet varv"""
        at, axis = V(at), V(axis).normalized()
        u, w = frame(axis)
        k = len(prof)
        vs = [at + axis * a + r * (math.cos(t) * u + math.sin(t) * w)
              for t in (2 * math.pi * i / n for i in range(n)) for a, r in prof]
        last = k if ring else k - 1
        fs = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j)
              for i in range(n) for j in range(last)]
        if not ring:
            fs += [tuple(i * k for i in range(n)), tuple(i * k + k - 1 for i in range(n))]
        self.add(part, mat, vs, fs)

    def quad(self, part, mat, pts):
        """oppet, ensidigt: hornen moturs sett fran den synliga sidan"""
        self.add(part, mat, [V(p) for p in pts], [tuple(range(len(pts)))], closed=False)

    def text(self, part, mat, s, at, right, up, size, bold=0.0, shear=0.0):
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y = s, size, getattr(self, "align", "CENTER"), "CENTER"
        if getattr(self, "font", None): cu.font = bpy.data.fonts.load(self.font, check_existing=True)
        cu.offset, cu.shear, cu.resolution_u = bold, shear, 2
        if size < .05 and mat.startswith("hud"): cu.space_character = 1.10
        ob = bpy.data.objects.new("t", cu)
        bpy.context.collection.objects.link(ob)
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        r, q, at = V(right).normalized(), V(up).normalized(), V(at)
        flip = [tuple(p.vertices) for p in me.polygons]
        if flip and sum(p.normal.z for p in me.polygons) < 0:
            flip = [f[::-1] for f in flip]
        self.add(part, mat, [at + r * v.co.x + q * v.co.y for v in me.vertices], flip, closed=False)
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)

    # -- farre anrop i modellen
    def bolts(self, part, pts, axis, r=0.012, mat="steel"):
        a = V(axis).normalized()
        for p in pts:
            self.cyl(part, mat, V(p), V(p) + a * r * .9, r, n=6)

    def meshes(self):
        """(del, material, bpy-mesh i spelkoordinater, normaler per horn)"""
        for p in self.parts.values():
            for mat, (vs, fs) in p.geo.items():
                me = bpy.data.meshes.new(p.name + "." + mat)
                me.from_pydata([v[:] for v in vs], [], fs)
                me.shade_smooth()
                me.set_sharp_from_angle(angle=math.radians(35))
                me.calc_loop_triangles()
                yield p, mat, me

    def write(self, path):
        names = list(self.parts)
        groups = sorted({g for _, g, _ in MATS.values() if g})
        ranges, vb, ib, gr = [], bytearray(), [], []
        nv = 0
        stats = {}
        for p, mat, me in self.meshes():
            slot, group, col = MATS[mat]
            c = bytes((rgb(col) if mat not in PAINTED else (255, 255, 255)) + (ALPHA.get(mat, 255),))
            cn, seen, idx = me.corner_normals, {}, []
            base = nv
            for t in me.loop_triangles:
                if t.area < 1e-10:
                    continue
                for li in t.loops:
                    vi, no = me.loops[li].vertex_index, cn[li].vector
                    key = (vi, round(no.x, 2), round(no.y, 2), round(no.z, 2))
                    if key not in seen:
                        seen[key] = nv - base
                        q = me.vertices[vi].co - p.pivot
                        vb += struct.pack("<6f", *q, *no) + c
                        nv += 1
                    idx.append(seen[key])
            ranges.append((names.index(p.name), slot, len(ib), len(idx), base))
            gr.append(groups.index(group) if group else -1)
            ib += idx
            stats[p.name] = stats.get(p.name, 0) + len(idx) // 3
            bpy.data.meshes.remove(me)
        with open(path, "wb") as f:
            f.write(struct.pack("<4s5I", b"DIGM", 4, len(names), len(ranges), nv, len(ib)))
            for n in names:
                p = self.parts[n]
                par = self.parts.get(p.parent)
                piv = p.pivot - (par.pivot if par else V((0, 0, 0)))
                f.write(struct.pack("<32si7f", n.encode(), names.index(p.parent) if par else -1, *piv, 0, 0, 0, 1))
            for r in ranges:
                f.write(struct.pack("<5I", *r))
            f.write(vb)
            f.write(struct.pack("<%dI" % len(ib), *ib))
            f.write(struct.pack("<I", len(groups)))
            for g in groups:
                f.write(struct.pack("<32s", g.encode()))
            f.write(struct.pack("<%di" % len(gr), *gr))
        return stats


def rotm(deg):
    x, y, z = (math.radians(a) for a in deg)
    return Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")


def frame(d):
    d = d.normalized()
    u = d.cross(V((0, 1, 0)) if abs(d.y) < .9 else V((0, 0, 1))).normalized()
    return u, d.cross(u)
