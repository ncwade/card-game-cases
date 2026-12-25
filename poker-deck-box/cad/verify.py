import trimesh, numpy as np
from shapely.geometry import Polygon
b=trimesh.load('poker_box.stl'); l=trimesh.load('poker_lid_honeycomb.stl')
P=np.load('params.npz')
C=float(P['C_SEAT'])
for nm,t in [('box',b),('lid',l)]:
    print(nm,'watertight',t.is_watertight,'is_volume',t.is_volume,'winding',t.is_winding_consistent,'bodies',t.body_count,'zmin',t.bounds[0][2],'extents',np.round(t.extents,3).tolist())
    # flat bottom area
    m=(t.triangles_center[:,2]<1e-4)&(t.face_normals[:,2]<-0.99)
    print('  bottom flat area',round(t.area_faces[m].sum(),1))
def H(m,o,d):
    loc,_,_=m.ray.intersects_location([o],[d],multiple_hits=True)
    if len(loc)==0: return []
    dd=np.dot(loc-np.array(o), d)
    return sorted(set(np.round(dd,3).tolist()))
def V(m,x,y):
    loc,_,_=m.ray.intersects_location([[x,y,-1]],[[0,0,1]],multiple_hits=True)
    return sorted(set(np.round(loc[:,2],3).tolist()))
print('cavity inner X at y=30 z=8', H(b,[0,30,8],[1,0,0]), ' inner Y at x=20 z=8', H(b,[20,0,8],[0,1,0]))
print('floor top', V(b,0,0))
print('rim outer long +X y=30 z=18', H(b,[0,30,18],[1,0,0]), 'rim outer short +Y x=20 z=18', H(b,[20,0,18],[0,1,0]))
print('lid inner long +X y=30 lid z=8', H(l,[0,30,8],[1,0,0]), 'lid inner short +Y x=20 lid z=8', H(l,[20,0,8],[0,1,0]))
print('\nSNAP cross-section at x=0: box z | box outer +Y | box outer -Y | lid_z | lid inner +Y | clearance(lid inner - box outer)')
for bz in np.arange(12.0, 15.01, 0.1):
    lz=C-bz
    a=H(b,[0,0,bz],[0,1,0]); a2=H(b,[0,0,bz],[0,-1,0]); g=H(l,[0,0,lz],[0,1,0])
    av=a[-1] if a else None; gv=g[0] if g else None
    print(round(float(bz),2), av, a2[-1] if a2 else None, round(float(lz),2), gv, None if av is None or gv is None else round(gv-av,3))
print('\nsnap length along x at crest z=13.45')
prev=None
for x in np.arange(-7,7.01,0.1):
    h=H(b,[x,0,13.45],[0,1,0]); v=h[-1] if h else None
    if v!=prev: print(round(float(x),2),v); prev=v
print('groove length along x at lid z', round(C-13.45,2))
prev=None
for x in np.arange(-7,7.01,0.1):
    h=H(l,[x,0,C-13.45],[0,1,0]); v=h[0] if h else None
    if v!=prev: print(round(float(x),2),v); prev=v
# overhang check on detents: downward faces
n=b.face_normals; c=b.triangles_center
reg=(np.abs(c[:,1])>47.0)&(c[:,2]>12.0)&(c[:,2]<14.5)&(np.abs(c[:,0])<5.5)
down=reg&(n[:,2]<-0.01)
ang=np.degrees(np.arccos(np.clip(-n[down,2],-1,1)))
print('detent downward faces',down.sum(),'angle from horizontal min',round(ang.min(),1) if down.sum() else None)
# global overhang: downward faces not on bed
downall=(n[:,2]<-0.01)&(c[:,2]>0.05)
angall=np.degrees(np.arccos(np.clip(-n[downall,2],-1,1)))
bad=angall<44
print('box downward faces below 44deg from horizontal (overhang>46):', int(bad.sum()))
if bad.sum():
    cc=c[downall][bad]; print('  z range', round(cc[:,2].min(),2), round(cc[:,2].max(),2), 'sample', np.round(cc[:5],2).tolist())
n=l.face_normals; c=l.triangles_center
downall=(n[:,2]<-0.01)&(c[:,2]>0.05)
angall=np.degrees(np.arccos(np.clip(-n[downall,2],-1,1)))
bad=angall<44
print('lid downward faces below 44deg:', int(bad.sum()))
if bad.sum():
    cc=c[downall][bad]; print('  z range', round(cc[:,2].min(),2), round(cc[:,2].max(),2))
# scoop
def top(x,y):
    v=V(b,x,y); return v[-1] if v else None
print('scoop profile along +X wall x=34.5:', [(y, top(34.5,y)) for y in range(-14,15,2)])
print('scoop profile along +Y wall y=47:', [(x, top(x,47.0)) for x in range(-10,11,5)])
# honeycomb border
s=l.section(plane_origin=[0,0,1.5],plane_normal=[0,0,1]); p,_=s.to_2D()
hs=[Polygon(h) for poly in p.polygons_full for h in poly.interiors]
xs=max(h.bounds[2] for h in hs); ys=max(h.bounds[3] for h in hs)
print('honeycomb holes',len(hs),'max |x|',round(xs,2),'max |y|',round(ys,2),'border x',round(36-xs,2),'border y',round(48.75-ys,2))
