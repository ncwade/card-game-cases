
import trimesh, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import Polygon

d=np.load('tabletop_rack_profile.npz')
prof=Polygon(d['prof']); cen=d['centers']
rack=trimesh.load('uno_tabletop_rack.stl')
W,D,H=rack.extents
th=np.radians(14)

def shade(m, base, alpha=1.0):
    n=m.face_normals; light=np.array([0.35,-0.65,0.7]); light/=np.linalg.norm(light)
    fill=np.array([-0.6,0.3,0.25]); fill/=np.linalg.norm(fill)
    it=0.40+0.50*np.clip(n@light,0,1)+0.12*np.clip(n@fill,0,1)
    c=np.clip(np.array(base)[None,:]*it[:,None],0,1)
    return np.concatenate([c,np.full((len(c),1),alpha)],1)
def show(ax,m,color,alpha=1.0,edge=0.10):
    pc=Poly3DCollection(m.triangles, shade=False)
    pc.set_facecolor(shade(m,color,alpha)); pc.set_edgecolor((0.25,0.25,0.28,edge)); pc.set_linewidth(0.12)
    ax.add_collection3d(pc)
def card(cx, C):
    w,h,t=55.72,86.88,0.30
    b=trimesh.creation.box(extents=[w,t,h]); b.apply_translation([0,0,h/2])
    b.apply_transform(trimesh.transformations.rotation_matrix(-th,[1,0,0]))
    b.apply_translation([cx,C[0],C[1]+0.05])
    return b

fig=plt.figure(figsize=(24,17), facecolor='white')
fig.text(0.5,0.975,'UNO tabletop card rack — sturdy 3-row stepped design (printed separately from the honeycomb storage box)',ha='center',fontsize=21)

WHITE=[0.93,0.93,0.90]
# (a)
ax=fig.add_axes([-0.02,0.47,0.54,0.44], projection='3d')
show(ax,rack,WHITE)
ax.set_xlim(-118,118); ax.set_ylim(-118,118); ax.set_zlim(-30,42); ax.set_box_aspect((1,1,1))
ax.set_proj_type('ortho'); ax.view_init(30,-62); ax.set_axis_off()
fig.text(0.25,0.925,'(a) Rack alone — 230.0 W × 55.9 D × 30.0 H mm',ha='center',fontsize=16,weight='bold')
fig.text(0.25,0.905,'3 stepped rows · 3 mm solid end caps · solid flat base · 19 mm back heel',ha='center',fontsize=13)
fig.text(0.07,0.49,'Width 230 mm (224 mm slot length + 3 mm end caps)\nDepth 55.9 mm including back heel\nHeight 30.0 mm at back wall\n~87 g PETG Matte (2 walls, 15% infill)',fontsize=12.5,va='bottom',bbox=dict(boxstyle='round',fc='white',ec='#999'))

# (b)
ax=fig.add_axes([0.49,0.45,0.52,0.47], projection='3d')
cols=[[0.86,0.13,0.13],[0.96,0.76,0.08],[0.13,0.55,0.22],[0.13,0.33,0.80]]
cards=[]
for k in range(3):
    for cx,col in zip([-83.6,-27.9,27.9,83.6], cols[k:]+cols[:k]):
        cards.append((card(cx,cen[k]),col))
show(ax,rack,WHITE)
for m,col in reversed(cards):
    show(ax,m,col,alpha=0.78,edge=0.45)
ax.set_xlim(-125,125); ax.set_ylim(-125,125); ax.set_zlim(-15,105); ax.set_box_aspect((1,1,1))
ax.set_proj_type('ortho'); ax.view_init(20,-62); ax.set_axis_off()
fig.text(0.75,0.925,'(b) Loaded — 4 UNO cards (55.7 × 86.9 mm) side-by-side in each row',ha='center',fontsize=16,weight='bold')
fig.text(0.75,0.905,'12 cards, no overlap · rows step up 7.5 mm · slots lean back 14°',ha='center',fontsize=13)

# (c)
ax=fig.add_axes([0.27,0.035,0.46,0.41])
x,y=prof.exterior.xy
ax.add_patch(MPoly(np.c_[x,y], closed=True, fc='#dcdcd8', ec='#222', lw=1.4, zorder=2))
U=np.array([np.sin(th),np.cos(th)]); V=np.array([np.cos(th),-np.sin(th)])
for k,col in enumerate(cols[:3]):
    C=cen[k]; t=0.30; h=86.88
    pts=[C-V*t/2, C+V*t/2, C+V*t/2+U*h, C-V*t/2+U*h]
    ax.add_patch(MPoly(np.array(pts), closed=True, fc=col, ec=col, alpha=0.55, zorder=3))
ax.plot([-40,42],[0,0],'k-',lw=2.5,zorder=1)
ax.set_aspect('equal'); ax.set_xlim(-42,46); ax.set_ylim(-11,112)
ax.grid(alpha=.2); ax.set_xlabel('depth, front → back (mm)'); ax.set_ylabel('height (mm)')
fig.text(0.5,0.462,'(c) Side cross-section through the slots',ha='center',fontsize=16,weight='bold')

def ann(text, xy, xt, **kw):
    ax.annotate(text, xy=xy, xytext=xt, fontsize=11, arrowprops=dict(arrowstyle='->', lw=1.1, color='#333'),
                bbox=dict(boxstyle='round,pad=0.25', fc='#fffbe6', ec='#bbb'), zorder=5, **kw)
yb=d['y_back']; yh=d['y_heel']
ann('Front lip 14.0 mm high\nslot floor Z = 3.5 mm\nslot depth 10.5 mm', (cen[0][0]-3.0, 13.6), (-41.5, 36))
ann('Middle row top 21.5 mm\nslot floor Z = 11.0 mm (+7.5)\nslot depth 10.5 mm', (cen[1][0]-4.0, 21.2), (-41.5, 52))
ann('Back wall 30.0 mm high\nslot floor Z = 18.5 mm (+7.5)\nslot depth 11.5 mm', (cen[2][0]-3.2, 29.6), (-41.5, 68))
ann('Slot width 2.4 mm\n~1 mm 45° lead-in chamfer\nat each slot mouth', (cen[1][0]+1.6, 20.8), (17, 58))
ann('All slots tilted 14° backward\nfrom vertical — cards lean\ngently back, never forward', (cen[2][0]+66*np.sin(th), 18.5+66*np.cos(th)), (22, 96))
C=cen[2]; ax.plot([C[0],C[0]],[C[1],C[1]+34],'k--',lw=0.9,zorder=4)
ann('Divider walls ~7.2 mm thick', (-14.6, 19.0), (-41.5, 24))
ann('Solid base: 3.2 mm min.\nunder the front slot floor', (cen[0][0]-0.3, 1.6), (-41.5, 8))
ann(f'Back heel extends {yh-yb:.0f} mm behind\nthe back wall, 5 mm tall', ((yb+yh)/2, 5.0), (20, 30))
ann('Stability, cards only in back row:\nsystem COM stays ~30 mm ahead of\nthe heel edge (tips only past ~60°)', (19, 0.4), (15, 12))
ax.annotate('', xy=(-27.95,-4.0), xytext=(27.95,-4.0), arrowprops=dict(arrowstyle='<->', lw=1.2))
ax.text(0,-6.3,f'overall depth {D:.1f} mm', ha='center', fontsize=11.5)
# row step markers on right? heights marked via annotations
plt.savefig('tabletop_rack_render.png', dpi=130)
print('saved')
