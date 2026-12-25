import numpy as np, trimesh, manifold3d as mf
from shapely.geometry import box as sbox, Polygon
from shapely import affinity

# ---------------- parameters ----------------
INNER_W, INNER_L = 66.0, 91.5
WALL = 3.0
FLOOR = 3.0
CORNER_R = 7.5
BOT_FILLET = 2.4
RIM_INSET = 1.5
USABLE = 20.5
RIM_TO_LID_GAP = 0.5
RIM_H = 11.5
CLEAR = 0.20
LID_TOP = 3.0
PROT = 0.60
SNAP_LEN = 10.3
SCOOP_R = 10.0
HEX_R = 4.25
HEX_PX = 7.8
HEX_PY = 9.01
BORDER = 6.0

OUT_W, OUT_L = INNER_W + 2*WALL, INNER_L + 2*WALL          # 72 x 97.5
RIM_W, RIM_L = OUT_W - 2*RIM_INSET, OUT_L - 2*RIM_INSET    # 69 x 94.5
Z_RIM_TOP = FLOOR + USABLE - RIM_TO_LID_GAP        # 23.0
Z_SHOULDER = Z_RIM_TOP - RIM_H                             # 11.5
LID_INNER_ASM = FLOOR + USABLE                             # 23.5
SKIRT_DEPTH = LID_INNER_ASM - Z_SHOULDER                   # 12.0
LID_H = LID_TOP + SKIRT_DEPTH                              # 15.0
C_SEAT = Z_SHOULDER + LID_H                                # assembled: box_z = C_SEAT - lid_z

def rrect(w, l, r, n=24):
    r = max(r, 0.05)
    p = sbox(-w/2 + r, -l/2 + r, w/2 - r, l/2 - r).buffer(r, quad_segs=n)
    return p

def cs(poly):
    polys = [poly] if poly.geom_type == 'Polygon' else list(poly.geoms)
    rings = []
    for p in polys:
        e = np.asarray(p.exterior.coords)[:-1]
        if not p.exterior.is_ccw:
            e = e[::-1]
        rings.append(e)
        for h in p.interiors:
            hh = np.asarray(h.coords)[:-1]
            if h.is_ccw:
                hh = hh[::-1]
            rings.append(hh)
    return mf.CrossSection(rings)

def ext(poly, z0, z1):
    return mf.Manifold.extrude(cs(poly), z1 - z0).translate([0, 0, z0])

def to_tri(m):
    me = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)
    return t

def body_with_bottom_fillet(w, l, r, z0, z1, fillet, steps=24):
    # outer edge rounds from inset 'fillet' at z0 to full size at z0+fillet
    parts = []
    zs = np.linspace(z0, z0 + fillet, steps + 1)
    for a, b in zip(zs[:-1], zs[1:]):
        zm = (a + b) / 2
        d = fillet - zm + z0  # height above bottom
        inset = fillet - np.sqrt(max(fillet**2 - (fillet - d)**2, 0))
        parts.append(ext(rrect(w - 2*inset, l - 2*inset, r - inset), a, b + 1e-4))
    parts.append(ext(rrect(w, l, r), z0 + fillet, z1))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)

# ---------------- BOX ----------------
lower = body_with_bottom_fillet(OUT_W, OUT_L, CORNER_R, 0.0, Z_SHOULDER, BOT_FILLET)
# flat shoulder step from lower outer wall to rim (lid lip seats flat on it)
lower = lower + ext(rrect(OUT_W, OUT_L, CORNER_R), Z_SHOULDER - 1e-3, Z_SHOULDER)
ch_parts = []
rim = ext(rrect(RIM_W, RIM_L, CORNER_R - RIM_INSET), Z_SHOULDER - 1e-3, Z_RIM_TOP)
box = mf.Manifold.batch_boolean([lower] + ch_parts + [rim], mf.OpType.Add)
# rounded top edge of rim: small 0.4 round via steps
# cavity
cav = ext(rrect(INNER_W, INNER_L, CORNER_R - WALL), FLOOR, Z_RIM_TOP + 5)
box = box - cav

# finger scoops on the long side walls (+/-X), semicircular, centered at rim top
def scoop(sign):
    cyl = mf.Manifold.cylinder(WALL + 6.0, SCOOP_R, SCOOP_R, 128)
    # cylinder axis along z -> rotate to x
    cyl = cyl.rotate([0, 90, 0])
    x0 = sign * (INNER_W/2 - 3.0)
    cyl = cyl.translate([x0, 0, Z_RIM_TOP])
    return cyl
for s in (+1, -1):
    box = box - scoop(s)

# snap detents on short sides (+/-Y)
EMB = 0.4
def bump_profile(wall, prot):
    tip = wall + prot
    z0 = Z_SHOULDER + RIM_INSET + 0.4
    zt0 = z0 + prot
    zt1 = zt0 + 0.3
    ztop = zt1 + prot * 0.5   # steeper top ramp (returns in half the protrusion)
    return [(wall - EMB, z0), (wall, z0), (tip, zt0), (tip, zt1), (wall, ztop), (wall - EMB, ztop)], (z0, zt0, zt1, ztop)

def prism_along_x(pts_rz, half_len, sign):
    n = len(pts_rz)
    verts = []
    for x in (-half_len, half_len):
        for (r, z) in pts_rz:
            verts.append([x, sign * r, z])
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j], [i, n + j, n + i]]
    for i in range(1, n - 1):
        faces += [[0, i + 1, i], [n, n + i, n + i + 1]]
    t = trimesh.Trimesh(np.array(verts, float), np.array(faces), process=True)
    t.fix_normals()
    if t.volume < 0:
        t.invert()
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, dtype=np.float64), tri_verts=np.asarray(t.faces, dtype=np.uint32)))

bp, (bz0, bzt0, bzt1, bztop) = bump_profile(RIM_L/2, PROT)
for s in (+1, -1):
    box = box + prism_along_x(bp, SNAP_LEN/2, s)

box_t = to_tri(box)
box_t.export('poker_box.stl')

# ---------------- LID ----------------
lid = body_with_bottom_fillet(OUT_W, OUT_L, CORNER_R, 0.0, LID_H, BOT_FILLET)
lid_cav_poly = rrect(RIM_W + 2*CLEAR, RIM_L + 2*CLEAR, CORNER_R - RIM_INSET + CLEAR)
lid = lid - ext(lid_cav_poly, LID_TOP, LID_H + 1)

# honeycomb holes through top plate, clipped to border region
keep = rrect(OUT_W - 2*BORDER, OUT_L - 2*BORDER, max(CORNER_R - BORDER, 1.0))
def hexagon(cx, cy):
    ang = np.deg2rad(np.arange(0, 360, 60))
    return Polygon(np.c_[cx + HEX_R*np.cos(ang), cy + HEX_R*np.sin(ang)])
holes = []
ni = int(np.ceil(OUT_W / HEX_PX)) + 1
nj = int(np.ceil(OUT_L / HEX_PY)) + 1
for i in range(-ni, ni + 1):
    for j in range(-nj, nj + 1):
        cx = i * HEX_PX
        cy = j * HEX_PY + (HEX_PY/2 if i % 2 else 0)
        h = hexagon(cx, cy).intersection(keep)
        if h.is_empty or h.area < 6.0:
            continue
        if h.geom_type != 'Polygon':
            h = max(h.geoms, key=lambda g: g.area)
        holes.append(h)
hc = mf.Manifold.batch_boolean([ext(h, -1, LID_TOP + 1) for h in holes], mf.OpType.Add)
lid = lid - hc

# grooves in lid inner wall on short sides, aligned with box detents when seated
GW = RIM_L/2 + CLEAR          # lid inner wall
GDEPTH = PROT + 0.10         # groove floor beyond detent tip
# box z -> lid z = C_SEAT - box z
def lidz(bz):
    return C_SEAT - bz
GV = 0.15  # vertical clearance
g_top_box = bztop + GV
g_bot_box = bz0 - GV
# groove profile in (radial, lid_z): opening at inner wall, floor deeper
gpts_box = [
    (GW - EMB, g_bot_box),
    (GW, g_bot_box),
    (GW + GDEPTH, g_bot_box + GDEPTH),
    (GW + GDEPTH, g_top_box - GDEPTH),
    (GW, g_top_box),
    (GW - EMB, g_top_box),
]
gpts = [(r, lidz(z)) for (r, z) in gpts_box]
GLEN = SNAP_LEN + 0.8
for s in (+1, -1):
    lid = lid - prism_along_x(gpts, GLEN/2, s)

lid_t = to_tri(lid)
lid_t.export('poker_lid_honeycomb.stl')

np.savez('params.npz', **{k: v for k, v in dict(Z_SHOULDER=Z_SHOULDER, Z_RIM_TOP=Z_RIM_TOP, LID_H=LID_H, C_SEAT=C_SEAT,
    bz0=bz0, bzt0=bzt0, bzt1=bzt1, bztop=bztop, GW=GW, GDEPTH=GDEPTH, GLEN=GLEN, nholes=len(holes)).items()})
for nm, t in [('box', box_t), ('lid', lid_t)]:
    print(nm, 'wt', t.is_watertight, 'vol', t.is_volume, 'bodies', t.body_count, 'bounds', np.round(t.bounds, 3).tolist(), 'extents', np.round(t.extents, 3).tolist(), 'volume_mm3', round(t.volume, 1))
print('holes', len(holes), 'snap z', bz0, bzt0, bzt1, bztop, 'shoulder', Z_SHOULDER, 'rim top', Z_RIM_TOP, 'lid H', LID_H, 'C', C_SEAT)
