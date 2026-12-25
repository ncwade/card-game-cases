import trimesh, numpy as np, manifold3d as mf
m=trimesh.load('meshes/card_holder_use_orientation.stl')
def to_man(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,dtype=np.float64), tri_verts=np.asarray(t.faces,dtype=np.uint32)))
def from_man(mm):
    me=mm.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:,:3], np.asarray(me.tri_verts), process=True)
# rotate so Y -> Z : (x,y,z)->(x,-z,y)? use rotation about X by -90deg: y->z, z->-y
R=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])
mr=m.copy(); mr.apply_transform(R)
print('rotated bounds',np.round(mr.bounds,3))
Mr=to_man(mr)
cs=Mr.slice(0.0)
ext=137.12
mid=mf.Manifold.extrude(cs, ext)
mm=from_man(mid); print('mid', np.round(mm.bounds,3), mm.is_watertight, round(mm.volume,1))
neg = Mr.trim_by_plane([0,0,-1], 0.0)  # z<=0
pos = Mr.trim_by_plane([0,0,1], 0.0)   # z>=0
print('neg',np.round(from_man(neg).bounds,3),'pos',np.round(from_man(pos).bounds,3))
neg2 = neg.translate([0,0,-ext/2])
pos2 = pos.translate([0,0, ext/2])
mid2 = mid.translate([0,0,-ext/2])
U = mf.Manifold.batch_boolean([neg2,pos2,mid2], mf.OpType.Add)
u=from_man(U)
print('union', np.round(u.bounds,3), np.round(u.extents,3), u.is_watertight, u.body_count, round(u.volume,1))
# rotate back: inverse rotation
u.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
print('back', np.round(u.bounds,3), np.round(u.extents,3))
# orient: width along X -> rotate 90 about Z so long axis is X

# ---- finalize: long axis along X, centered, flat on z=0
r=u.copy()
r.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1]))
r.apply_translation([-(r.bounds[0][0]+r.bounds[1][0])/2, -(r.bounds[0][1]+r.bounds[1][1])/2, -r.bounds[0][2]])
print('final', np.round(r.bounds,3), np.round(r.extents,3), 'watertight', r.is_watertight, 'winding', r.is_winding_consistent, 'bodies', r.body_count, 'euler', r.euler_number, 'vol_cm3', round(r.volume/1000,3))
r.export('uno_wide_card_rack.stl')
# slot lengths
from shapely.geometry import Polygon
s=r.section([0,0,1.5],[0,0,1]); p2,_=s.to_2D()
for p in p2.polygons_full:
    print('outer',np.round(p.bounds,2))
    for h in p.interiors:
        a=np.array(h.coords); print('  slot', np.round([a[:,0].min(),a[:,1].min(),a[:,0].max(),a[:,1].max()],2), 'len', round(a[:,0].max()-a[:,0].min(),2), 'wid', round(a[:,1].max()-a[:,1].min(),2))
# check seam: sections near joints y? joints at |x| = ext/2 = 68.56
for x in [-68.56,-68.0,0,68.56,100]:
    ss=r.section([x,0,0],[1,0,0])
    print('x',x,'loops',len(ss.discrete))
