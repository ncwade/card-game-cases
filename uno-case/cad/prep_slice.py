
import json, trimesh, numpy as np, shutil, os

base='/workspace/uno-case'
os.makedirs(base+'/v2/profiles', exist_ok=True)
os.makedirs(base+'/v2/out', exist_ok=True)

lid=trimesh.load(base+'/meshes/obj15_Honeycomb_lid.stl')
box=trimesh.load(base+'/uno_box_v2.stl')

def place(m, cx, cy):
    m=m.copy()
    c=(m.bounds[0]+m.bounds[1])/2
    m.apply_translation([cx-c[0], cy-c[1], -m.bounds[0][2]])
    return m

# right nozzle X 25..330. Lid left, box right, gap 130 mm between part edges.
lid_cx = 25 + 5 + 32.36 + 8
gap = 130.0
box_left = lid_cx + 32.36 + gap
box_cx = box_left + 32.36
print('lid_cx', lid_cx, 'box_cx', box_cx, 'box right', box_cx+32.36)

lid_p=place(lid, lid_cx, 160)
box_p=place(box, box_cx, 160)
print('lid', np.round(lid_p.bounds,3).tolist(), lid_p.is_watertight)
print('box', np.round(box_p.bounds,3).tolist(), box_p.is_watertight)
print('gap', round(box_p.bounds[0][0]-lid_p.bounds[1][0],3))
lid_p.export(base+'/v2/lid_placed.stl')
box_p.export(base+'/v2/box_v2_placed.stl')

proc=json.load(open(base+'/slice/profiles/process_uno_H2C_right.json'))
proc['name']='0.20mm UNO box v2 @BBL H2C right'
proc['print_sequence']='by object'
proc['reduce_crossing_wall']='1'
proc['seam_position']='aligned'
proc['outer_wall_speed']=['120']*len(proc.get('outer_wall_speed', ['120']))
# overhang speeds ~30-40
def setlist(key, val):
    cur=proc.get(key)
    if isinstance(cur, list):
        proc[key]=[val]*len(cur)
    else:
        proc[key]=val
setlist('overhang_1_4_speed','40')
setlist('overhang_2_4_speed','35')
setlist('overhang_3_4_speed','30')
setlist('overhang_4_4_speed','20')
proc['layer_height']='0.2'
proc['wall_loops']='2'
proc['sparse_infill_density']='15%'
proc['sparse_infill_pattern']='gyroid'
proc['enable_support']='0'
proc['brim_type']='outer_only'
proc['brim_width']='5'
json.dump(proc, open(base+'/v2/profiles/process_uno_box_v2.json','w'), indent=4)

fil=json.load(open(base+'/slice/profiles/filament_PETG_Matte_white_H2C.json'))
def setf(d, key, val):
    cur=d.get(key)
    if isinstance(cur, list):
        d[key]=[val]*len(cur)
    else:
        d[key]=[val]
setf(fil,'nozzle_temperature','238')
setf(fil,'nozzle_temperature_initial_layer','238')
setf(fil,'filament_retraction_length','1.0')
setf(fil,'filament_retraction_speed','35')
setf(fil,'filament_wipe','1')
setf(fil,'filament_wipe_distance','2')
json.dump(fil, open(base+'/v2/profiles/filament_PETG_Matte_white_H2C_v2.json','w'), indent=4)

mach=json.load(open('/workspace/lazy-susan/right-nozzle/startup-fix/profiles/machine_H2C_0.4_stock_gcode.json'))
def setm(key,val):
    cur=mach.get(key)
    if isinstance(cur, list):
        mach[key]=[val]*len(cur)
    else:
        mach[key]=val
setm('retraction_length','1.0')
setm('retraction_speed','35')
setm('z_hop','0.4')
setm('wipe','1')
setm('wipe_distance','2')
json.dump(mach, open(base+'/v2/profiles/machine_H2C_0.4_stock_gcode_v2.json','w'), indent=4)
print('profiles written')
print('machine start has M620', 'M620' in mach.get('machine_start_gcode',''))
