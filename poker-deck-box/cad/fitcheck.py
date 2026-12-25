import trimesh, numpy as np, manifold3d as mf
b=trimesh.load('poker_box.stl'); l=trimesh.load('poker_lid_honeycomb.stl')
C=26.5
def to_man(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,dtype=np.float64), tri_verts=np.asarray(t.faces,dtype=np.uint32)))
def seated(dz=0.0):
    m=l.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0]))
    m.apply_translation([0,0,C+dz])
    return m
B=to_man(b)
for dz in [0.0, 0.3, 0.6, 1.0, 1.5, 2.0, 3.0]:
    L=seated(dz)
    inter=B ^ to_man(L)
    print('lid lift',dz,'intersection vol',round(inter.volume(),3), 'lid z range', np.round(L.bounds[:,2],3).tolist())
# sweep: insertion path, check interference above seated
Ls=seated(0)
print('seated lid bounds', np.round(Ls.bounds,3).tolist())
# snap length
def H(m,o,d):
    loc,_,_=m.ray.intersects_location([o],[d],multiple_hits=True)
    if len(loc)==0: return []
    dd=np.dot(loc-np.array(o), d)
    return sorted(set(np.round(dd,3).tolist()))
prev=None
print('snap length at crest z=14.15')
for x in np.arange(-7,7.01,0.05):
    h=H(b,[x,0,14.15],[0,1,0]); v=h[-1] if h else None
    if v!=prev: print(round(float(x),2),v); prev=v
prev=None
print('groove at lid z', C-14.15)
for x in np.arange(-7,7.01,0.05):
    h=H(l,[x,0,C-14.15],[0,1,0]); v=h[0] if h else None
    if v!=prev: print(round(float(x),2),v); prev=v
# long side clearance
print('long side rim outer', H(b,[0,30,18],[1,0,0]), 'lid inner', H(l,[0,30,8],[1,0,0]))
# corner clearance: sample angles
for ang in [30,45,60]:
    a=np.deg2rad(ang)
    d=[np.cos(a),np.sin(a),0]
    print('corner',ang,'box rim', H(b,[0,0,18],d)[-1], 'lid inner', H(l,[0,0,8],d)[0])
