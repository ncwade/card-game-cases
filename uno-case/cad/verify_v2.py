
import trimesh, numpy as np
v2=trimesh.load('/workspace/uno-case/uno_box_v2.stl')
st=trimesh.load('/workspace/uno-case/meshes/obj2_Box.stl')
lid=trimesh.load('/workspace/uno-case/meshes/obj15_Honeycomb_lid.stl')
print('watertight', v2.is_watertight, 'volume', v2.is_volume, 'winding', v2.is_winding_consistent, 'bodies', v2.body_count)
print('bounds', np.round(v2.bounds,3).tolist(), 'zmin', v2.bounds[0][2])
print('vol v1', round(st.volume,2), 'v2', round(v2.volume,2), 'delta', round(v2.volume-st.volume,2))

def allhits(m, origin, direction):
    loc, idx, _ = m.ray.intersects_location([origin],[direction], multiple_hits=True)
    if len(loc)==0: return []
    d = np.dot(loc-np.array(origin), np.array(direction))
    return sorted(set(np.round(d,3).tolist()))

C=43.913
print('\nz  v1+Y  v2+Y  v2-Y  groove  clearance_to_groove')
for bz in np.arange(27.40, 29.60, 0.05):
    s=allhits(st,[0,0,bz],[0,1,0])
    a=allhits(v2,[0,0,bz],[0,1,0])
    b=allhits(v2,[0,0,bz],[0,-1,0])
    g=allhits(lid,[0,0,C-bz],[0,1,0])
    av=a[-1] if a else None
    gv=g[0] if g else None
    clr = None if av is None or gv is None else round(gv-av,3)
    print(round(float(bz),2), s[-1] if s else None, av, b[-1] if b else None, gv, clr)

print('\nlength at crest z=28.5')
prev='s'
for x in np.arange(-7,7.01,0.05):
    h=allhits(v2,[x,0,28.5],[0,1,0])
    v=h[-1] if h else None
    if v!=prev:
        print(round(float(x),2), v); prev=v

print('\ninterior check: inner wall along +Y at x=0')
for bz in [10, 27, 28.4, 30, 36]:
    print(bz, 'v1', allhits(st,[0,0,bz],[0,1,0]), 'v2', allhits(v2,[0,0,bz],[0,1,0]))
print('short side +X y=20')
for bz in [28, 30, 36]:
    print(bz, allhits(st,[0,20,bz],[1,0,0]), allhits(v2,[0,20,bz],[1,0,0]))

# rim clearance
print('rim outer long', allhits(v2,[15,0,30],[0,1,0]), 'lid inner', allhits(lid,[15,0,8],[0,1,0]))
print('rim outer short', allhits(v2,[0,20,30],[1,0,0]), 'lid inner', allhits(lid,[0,20,8],[1,0,0]))

# downward faces overhang angle on new bump
n=v2.face_normals; c=v2.triangles_center
# region of bumps
reg=(np.abs(c[:,1])>46.3) & (c[:,2]>27.4) & (c[:,2]<29.6) & (np.abs(c[:,0])<6.5)
down=reg & (n[:,2]<-0.01)
print('downward bump faces', down.sum())
if down.sum():
    # angle from horizontal of the face: normal angle from -Z
    # slope from horizontal = 90 - angle between normal and horizontal? 
    # face inclination from horizontal = angle between face normal and vertical
    ang_from_horiz = np.degrees(np.arccos(np.clip(-n[down,2],-1,1)))
    print('down faces angle from horizontal deg min/max', round(ang_from_horiz.min(),1), round(ang_from_horiz.max(),1))
    print('z', round(c[down,2].min(),2), round(c[down,2].max(),2))
