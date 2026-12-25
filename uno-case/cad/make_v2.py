
import trimesh, numpy as np, manifold3d as mf

SRC='/workspace/uno-case/meshes/obj2_Box.stl'
OUT='/workspace/uno-case/uno_box_v2.stl'

box = trimesh.load(SRC)

def to_man(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,dtype=np.float64), tri_verts=np.asarray(t.faces,dtype=np.uint32)))
def from_man(mm):
    me=mm.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:,:3], np.asarray(me.tri_verts), process=True)

WALL = 46.44
TIP = 47.22          # +0.78 protrusion, +0.28 over the previous 0.50
P = TIP - WALL       # 0.80
Z0 = 27.55           # underside start, just above groove lower lip (~27.51)
Z_TIP0 = Z0 + P      # 28.35  45 deg underside
Z_TIP1 = 28.62       # crest end
# top ramp: 45 deg from horizontal
Z_TOP = 28.98        # steep top ramp, stays inside groove upper ramp
HALF_LEN = 5.15      # length 10.30 mm, groove ~10.85
EMBED = 0.35         # bury root into wall

def bump_polygon():
    # polygon in (radial, z), root inside wall
    r_in = WALL - EMBED
    pts = [
        (r_in, Z0),
        (WALL, Z0),
        (TIP, Z_TIP0),
        (TIP, Z_TIP1),
        (WALL, Z_TOP),
        (r_in, Z_TOP),
    ]
    return pts

def make_bump(sign):
    pts = bump_polygon()
    # extrude polygon along X. Build a prism manually.
    # cross section in YZ, extrude along X from -HALF_LEN to HALF_LEN
    n = len(pts)
    verts=[]
    for x in (-HALF_LEN, HALF_LEN):
        for (r,z) in pts:
            verts.append([x, sign*r, z])
    faces=[]
    # side quads
    for i in range(n):
        j=(i+1)%n
        a=i; b=j; c=n+j; d=n+i
        faces.append([a,b,c]); faces.append([a,c,d])
    # caps
    for i in range(1,n-1):
        faces.append([0,i+1,i])
        faces.append([n, n+i, n+i+1])
    m=trimesh.Trimesh(np.array(verts,float), np.array(faces), process=True)
    m.fix_normals()
    if m.volume < 0:
        m.invert()
    return m

# cutter to remove the previous bumps: outside the rim wall, around the bump
def cutter(sign):
    # box from WALL+0.001 outward, x -6.2..6.2, z 27.70..29.05
    x0,x1=-6.3,6.3
    z0,z1=27.70,29.10
    if sign>0:
        y0,y1=WALL+0.002, 48.5
    else:
        y0,y1=-48.5, -(WALL+0.002)
    c=trimesh.creation.box(extents=[x1-x0, y1-y0, z1-z0])
    c.apply_translation([(x0+x1)/2, (y0+y1)/2, (z0+z1)/2])
    return c

M = to_man(box)
for s in (+1,-1):
    M = M - to_man(cutter(s))
cut = from_man(M)
print('after cut', cut.is_watertight, cut.is_volume, np.round(cut.bounds,3).tolist(), round(cut.volume,2))

for s in (+1,-1):
    b=make_bump(s)
    print('bump', s, b.is_watertight, b.is_volume, round(b.volume,3), np.round(b.bounds,3).tolist())
    M = M + to_man(b)

out = from_man(M)
out.merge_vertices()
print('out', out.is_watertight, out.is_volume, out.body_count, np.round(out.bounds,3).tolist(), np.round(out.extents,3).tolist(), 'minz', out.bounds[0][2])
out.export(OUT)
print('wrote', OUT)
