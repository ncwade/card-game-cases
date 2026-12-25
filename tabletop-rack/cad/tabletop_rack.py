
import trimesh, numpy as np, manifold3d as mf
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

TH=np.radians(14.0); s,c=np.sin(TH),np.cos(TH)
U=np.array([s,c]); V=np.array([c,-s])
W=2.4; HW=W/2; CH=1.0
FRONT_WALL=6.0; WALL=7.5; HEEL=19.0; BACK_WALL=4.5; HEEL_H=5.0; R=1.2
floors_z=[3.5,11.0,18.5]; front_lip_z=[14.0,21.5,30.0]; rear_lip_z=[21.5,30.0,30.0]

def t_at_z(C,z,off): return (z - C[1] + off*s)/c
def P(C,t,off): return C + t*U + off*V

centers=[]
for i in range(3):
    Cz=floors_z[i]; zf=front_lip_z[i]
    if i==0: y_fm=FRONT_WALL
    else:
        Cp=np.array(centers[i-1]); zr=rear_lip_z[i-1]
        y_rm=P(Cp,t_at_z(Cp,zr,HW),HW)[0]
        y_fm=y_rm+WALL
    t=t_at_z(np.array([0,Cz]),zf,-HW)
    Cy=y_fm + HW*c - t*s
    centers.append(np.array([Cy,Cz]))

def cutter(C,zf,zr):
    EXT=40.0
    # chamfer starts CH (vertical) below lip top on the wall, ends CH outward (perp) on the lip top
    tf=t_at_z(C,zf-CH,-HW); tb=t_at_z(C,zr-CH,HW)
    tf_top=t_at_z(C,zf,-HW-CH); tb_top=t_at_z(C,zr,HW+CH)
    return Polygon([P(C,0,-HW),P(C,tf,-HW),P(C,tf_top,-HW-CH),P(C,EXT,-HW-CH),
                    P(C,EXT,HW+CH),P(C,tb_top,HW+CH),P(C,tb,HW),P(C,0,HW)])
cuts=[cutter(centers[i],front_lip_z[i],rear_lip_z[i]) for i in range(3)]

Cb=centers[2]
y_back=P(Cb,t_at_z(Cb,30.0,HW),HW)[0]+BACK_WALL
y_heel=y_back+HEEL
def rear_y_at(i,z):
    C=centers[i]; return P(C,t_at_z(C,z,HW),HW)[0]
r1=rear_y_at(0,14.0); r2=rear_y_at(1,21.5)
outer=Polygon([
 (0,0),(y_heel,0),(y_heel,HEEL_H-0.8),(y_heel-0.8,HEEL_H),(y_back+R,HEEL_H),(y_back,HEEL_H+R),
 (y_back,30.0-R),(y_back-R,30.0),
 (r2+R,30.0),(r2,30.0-R),(r2,21.5+R),(r2-R,21.5),
 (r1+R,21.5),(r1,21.5-R),(r1,14.0+R),(r1-R,14.0),
 (R,14.0),(0,14.0-R)])
prof=outer
for cu in cuts: prof=prof.difference(cu)
prof=orient(prof,1.0); outer=orient(outer,1.0)
assert prof.geom_type=='Polygon' and outer.is_valid

def to_man(poly,h):
    rings=[np.asarray(poly.exterior.coords)[:-1]]+[np.asarray(r.coords)[:-1] for r in poly.interiors]
    return mf.Manifold.extrude(mf.CrossSection(rings),h)
def from_man(m):
    me=m.to_mesh(); return trimesh.Trimesh(np.asarray(me.vert_properties)[:,:3],np.asarray(me.tri_verts),process=True)
INNER=224.0; CAP=3.0
M=to_man(prof,INNER).translate([0,0,CAP])
E1=to_man(outer,CAP); E2=to_man(outer,CAP).translate([0,0,CAP+INNER])
rack=from_man(mf.Manifold.batch_boolean([M,E1,E2],mf.OpType.Add))
rack.apply_transform(np.array([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]],float))
rack.apply_translation([-115, -(rack.bounds[0][1]+rack.bounds[1][1])/2, -rack.bounds[0][2]])
rack.export('uno_tabletop_rack.stl')
yoff=-(0+y_heel)/2
np.savez('tabletop_rack_profile.npz', outer=np.asarray(outer.exterior.coords)+[yoff,0], prof=np.asarray(prof.exterior.coords)+[yoff,0],
         centers=np.array(centers)+[yoff,0], y_back=y_back+yoff, y_heel=y_heel+yoff, r1=r1+yoff, r2=r2+yoff)
print('bounds',np.round(rack.bounds,3)); print('extents',np.round(rack.extents,3))
print('watertight',rack.is_watertight,'volume?',rack.is_volume,'winding',rack.is_winding_consistent,'bodies',rack.body_count,'euler',rack.euler_number)
print('vol cm3',round(rack.volume/1000,2),'area cm2',round(rack.area/100,2))
A=rack.area/100; V=rack.volume/1000
shell=min(A*0.084,V); mass=1.27*(shell+0.15*(V-shell))
print('mass est g',round(mass,1), 'solid mass g', round(V*1.27,1))
# overhangs: faces with downward normal, not on bed
n=rack.face_normals; zc=rack.triangles[:,:,2].mean(1)
down=(n[:,2]<-1e-3)&(zc>0.01)
ang=np.degrees(np.arcsin(np.clip(-n[:,2],0,1)))  # angle from vertical? overhang angle from horizontal
print('downward faces',down.sum(),'area mm2',round(rack.area_faces[down].sum(),1))
if down.sum():
    tilt_from_horiz=np.degrees(np.arccos(np.clip(-n[down,2],0,1)))  # 0 = horizontal ceiling
    print('min angle of downward faces from horizontal (0=flat ceiling):',round(tilt_from_horiz.min(),2))
    print('z range of downward faces', zc[down].min(), zc[down].max())
# bottom flat
bot=np.isclose(rack.triangles[:,:,2],0).all(1)
print('bottom area', round(rack.area_faces[bot].sum(),1))
print('prof coords', np.round(np.asarray(prof.exterior.coords),2).tolist())
