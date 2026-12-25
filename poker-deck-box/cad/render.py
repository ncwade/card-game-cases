import trimesh, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
b=trimesh.load('poker_box.stl'); l=trimesh.load('poker_lid_honeycomb.stl')
C=26.5
def shade(mesh, base, light=np.array([0.3,-0.5,0.8])):
    light=light/np.linalg.norm(light)
    it=np.clip(mesh.face_normals@light,0,1)
    col=np.array(base)[None,:]*(0.45+0.55*it)[:,None]
    return np.c_[np.clip(col,0,1), np.ones(len(col))]
def add(ax,m,base):
    pc=Poly3DCollection(m.triangles, facecolors=shade(m,base), edgecolors='none')
    ax.add_collection3d(pc)
def setup(ax, meshes, title, elev=28, azim=-55):
    allv=np.vstack([m.vertices for m in meshes])
    mn=allv.min(0); mx=allv.max(0); ctr=(mn+mx)/2; r=(mx-mn).max()/2*1.05
    ax.set_xlim(ctr[0]-r,ctr[0]+r); ax.set_ylim(ctr[1]-r,ctr[1]+r); ax.set_zlim(ctr[2]-r,ctr[2]+r)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev,azim); ax.set_axis_off(); ax.set_title(title,fontsize=12)
fig=plt.figure(figsize=(22,13))
ax=fig.add_subplot(2,3,1,projection='3d'); add(ax,b,(0.93,0.93,0.90)); setup(ax,[b],'Poker box 72.0 x 97.5 x 23.0 mm')
ax=fig.add_subplot(2,3,2,projection='3d'); add(ax,l,(0.93,0.93,0.90)); setup(ax,[l],'Honeycomb lid, print orientation (outside face down)',elev=35,azim=-60)
# lid in use orientation
lu=l.copy(); lu.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); lu.apply_translation([0,0,-lu.bounds[0][2]])
ax=fig.add_subplot(2,3,3,projection='3d'); add(ax,lu,(0.93,0.93,0.90)); setup(ax,[lu],'Honeycomb lid, outside face up',elev=35,azim=-60)
# exploded assembly
be=b.copy(); le=seated=l.copy(); le.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); le.apply_translation([0,0,C+14])
ax=fig.add_subplot(2,3,4,projection='3d'); add(ax,be,(0.93,0.93,0.90)); add(ax,le,(0.85,0.88,0.95)); setup(ax,[be,le],'Exploded: lid over box',elev=22,azim=-55)
# closed
lc=l.copy(); lc.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); lc.apply_translation([0,0,C])
ax=fig.add_subplot(2,3,5,projection='3d'); add(ax,b,(0.93,0.93,0.90)); add(ax,lc,(0.85,0.88,0.95)); setup(ax,[b,lc],'Closed assembly 72.0 x 97.5 x 26.5 mm',elev=22,azim=-55)
# snap cross-section x=0, assembled
ax=fig.add_subplot(2,3,6)
for m,col,lab in [(b,'k','box'),(lc,'tab:blue','lid (seated)')]:
    s=m.section(plane_origin=[0,0,0],plane_normal=[1,0,0])
    for e in s.discrete:
        ax.plot(e[:,1],e[:,2],color=col,lw=1.0)
ax.set_xlim(44.5,49.5); ax.set_ylim(10.5,17.5); ax.set_aspect('equal')
ax.set_xticks(np.arange(44.5,49.51,0.5)); ax.set_yticks(np.arange(10.5,17.51,0.5))
ax.grid(True,lw=0.4); ax.set_xlabel('+Y (mm)'); ax.set_ylabel('Z (mm)')
ax.set_title('Snap cross-section at x=0 (+Y short side): 0.60 mm detent, 45° underside,\n0.20 mm rim clearance, 0.40 mm snap engagement',fontsize=11)
fig.suptitle('Poker deck box (52-54 cards, 63.5 x 88.9 mm) - matching UNO honeycomb style - white PETG Matte',fontsize=15)
plt.tight_layout()
plt.savefig('poker_box_render.png',dpi=110)
