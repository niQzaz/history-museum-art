"""Final museum based on V7 layout/assets. Rebuilds unchanged galleries and adds a classical facade and title lobby."""
import argparse, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

p=argparse.ArgumentParser(); p.add_argument('--preview',action='store_true'); p.add_argument('--preview-width',type=int,default=1440);p.add_argument('--output',type=Path,default=None);p.add_argument('--preview-all',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
base=Path(__file__).resolve().parent; assets=base/'assets'; entries=json.loads((base/'layout.json').read_text(encoding='utf-8'))
assert [e['slide'] for e in entries]==list(range(2,23))
for e in entries:
    for n in [e['panel']]+[i['file'] for i in e['images']]:
        if not (assets/n).is_file(): raise FileNotFoundError(assets/n)
if not (assets/'title_final.png').is_file(): raise FileNotFoundError(assets/'title_final.png')
out=(a.output or base.parent/'Museum_final_educational.blend').resolve(); out.parent.mkdir(parents=True,exist_ok=True)
if out.exists(): raise RuntimeError(f'Output exists: {out}. Move it aside or use --output to avoid overwriting.')
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=48; s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.03;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.use_animated_seed=False
s.render.resolution_x=1440;s.render.resolution_y=810;s.render.resolution_percentage=100;s.render.fps=30;s.render.fps_base=1;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.use_motion_blur=False
s.view_settings.view_transform='AgX'
world=bpy.data.worlds.new('Museum | daylight');s.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.55,.64,.78,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=.28

def coll(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
arch=coll('01 Architecture'); facade=coll('02 Exterior'); lamps=coll('08 Lighting'); cameras=coll('09 Camera'); galleries={i:coll(f'{i+2:02d} Gallery {i}') for i in range(1,6)}
def move(o,c):
    for u in list(o.users_collection):u.objects.unlink(o)
    c.objects.link(o);return o

def matte(n,color,rough=.8,metal=0):
    m=bpy.data.materials.new(n);m.diffuse_color=(*color,1);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
stone=matte('Warm limestone',(.63,.58,.49));floor=matte('Warm oak tone',(.27,.18,.105),.68);ceiling=matte('Ceiling',(.86,.84,.79));frame=matte('Dark walnut frame',(.10,.065,.039),.65);trim=matte('Museum teal trim',(.034,.105,.102));walls=[matte(f'Gallery wall {i}',col) for i,col in enumerate([(.82,.79,.72),(.79,.82,.80),(.78,.80,.84),(.79,.74,.69),(.84,.82,.78)],1)]
def box(n,loc,dim,mat,c=arch):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return move(o,c)
def texmat(n,file,emission=False):
    m=bpy.data.materials.new(n);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();im=bpy.data.images.load(str(assets/file),check_existing=True);im.pack();t=nt.nodes.new('ShaderNodeTexImage');t.image=im;t.interpolation='Linear';out=nt.nodes.new('ShaderNodeOutputMaterial')
    if emission:
        node=nt.nodes.new('ShaderNodeEmission');node.inputs['Strength'].default_value=.85;nt.links.new(t.outputs['Color'],node.inputs['Color']);nt.links.new(node.outputs[0],out.inputs['Surface'])
    else:
        node=nt.nodes.new('ShaderNodeBsdfPrincipled');node.inputs['Roughness'].default_value=.88;nt.links.new(t.outputs['Color'],node.inputs['Base Color']);nt.links.new(t.outputs['Color'],node.inputs['Emission Color']);node.inputs['Emission Strength'].default_value=.12;nt.links.new(node.outputs[0],out.inputs['Surface'])
    return m
# Panel/painting planes have explicit UVs, front normal -Y, no camera parenting.
def face(n,x,y,z,w,h,mat,c):
    verts=[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)];me=bpy.data.meshes.new(n);me.from_pydata(verts,[],[(0,1,2,3)]);me.update();uv=me.uv_layers.new(name='UVMap')
    for j,coord in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[j].uv=coord
    o=bpy.data.objects.new(n,me);c.objects.link(o);me.materials.append(mat);return o
Y=4.1; wall_face=Y-.14; bay=6.2; H=4.5; entries_count=len(entries); length=entries_count*bay
# Five independent rooms in a connected enfilade, central door opening in each partition.
starts=[0]+[i*bay for i,e in enumerate(entries) if i and e['hall']!=entries[i-1]['hall']]; ends=starts[1:]+[length]
for h,(x0,x1) in enumerate(zip(starts,ends),1):
    mid=(x0+x1)/2; span=x1-x0;c=galleries[h]
    box(f'Room {h} north wall',(mid,Y,H/2),(span,.28,H),walls[h-1],c);box(f'Room {h} south wall',(mid,-Y,H/2),(span,.28,H),walls[h-1],c)
    box(f'Room {h} floor',(mid,0,-.11),(span,8.48,.22),floor,c);box(f'Room {h} ceiling',(mid,0,H+.10),(span,8.48,.20),ceiling,c)
    for sign in [-1,1]:box(f'Room {h} skirting {sign}',(mid,sign*(Y-.18),.09),(span,.07,.18),trim,c)
# Passages centered at y=-0.8; minimum clear width 3 m, height 3.2 m.
for j,x in enumerate(starts):
    for lo,hi in [(-4.24,-2.4),(.8,4.24)]:box(f'Partition {j} side {lo}',(x,(lo+hi)/2,H/2),(.32,hi-lo,H),stone)
    box(f'Partition {j} lintel',(x,-.8,(3.2+H)/2),(.32,3.2,H-3.2),stone)
    for y in [-2.4,.8]:box(f'Door {j} jamb {y}',(x,y,1.6),(.42,.13,3.2),trim)
box('End wall',(length,0,H/2),(.28,8.48,H),stone)
# New vestibule outside the unchanged V7 exhibition footprint (x >= 0).
# The existing partition at x=0 is the internal gallery entrance.
lobby=coll('10 Entrance lobby'); exterior_stone=matte('Facade | pale limestone',(.76,.71,.62),.68)
column_stone=matte('Facade | ivory columns',(.87,.83,.75),.62)
bronze=matte('Entrance | bronze details',(.30,.20,.09),.42,.45)
plaza=matte('Forecourt | pale paving',(.52,.53,.51),.88)
# Lobby floor / ceiling / long side walls; main opening at x=-9, y=0.
box('Lobby floor',(-4.5,0,-.11),(9,8.48,.22),floor,lobby)
box('Lobby ceiling',(-4.5,0,H+.10),(9,8.48,.20),ceiling,lobby)
for sign in [-1,1]:
    box(f'Lobby side wall {sign}',(-4.5,sign*Y,H/2),(9,.28,H),walls[0],lobby)
    box(f'Lobby skirting {sign}',(-4.5,sign*(Y-.18),.09),(9,.07,.18),trim,lobby)
# Physical title board on the north wall. Wide texture, no floating text or animation.
box('Title board | walnut backing',(-4.5,wall_face-.052,2.26),(5.46,.104,3.10),frame,lobby)
face('Title board | permanent title and author',-4.5,wall_face-.116,2.26,5.32,5.32*9/16,texmat('Title | presentation','title_final.png',True),lobby)
# Classical facade, no text above the entry. Opening width 3.4 m.
front=-9.0
for sign in [-1,1]:
    box(f'Facade masonry {sign}',(front,sign*3.68,H/2),(.46,3.96,H),exterior_stone,facade)
    box(f'Facade entrance jamb {sign}',(front-.30,sign*1.76,1.7),(.20,.12,3.4),trim,facade)
box('Facade doorway lintel',(front,0,3.96),(.46,3.4,1.12),exterior_stone,facade)
box('Entrance lintel bronze trim',(front-.30,0,3.43),(.20,3.64,.10),bronze,facade)
# Wide forecourt, four broad stairs up to the portico, and level landing.
box('Forecourt',(-17.6,0,-.87),(18,18,.30),plaza,facade)
for j in range(4):
    x=-15.225+j*.55; top=-.54+j*.18
    box(f'Portico stair {j+1}',(x,0,(-.72+top)/2),(.55,11.5,top+.72),exterior_stone,facade)
box('Portico landing',(-11.15,0,-.36),(4.3,11.5,.72),exterior_stone,facade)
# Portico extends to x=-13.3; two pairs of classical round columns clear the central path.
def ring(n,x,y,z,r,depth,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=depth,location=(x,y,z));o=bpy.context.object;o.name=n;o.data.materials.append(mat)
    for poly in o.data.polygons: poly.use_smooth=len(poly.vertices)==4
    return move(o,facade)
def shaft(n,x,y):
    # Tapered, fluted columns. Moderate mesh count, no costly modifiers.
    N=96; rings=[(.40,.32),(.75,.30),(2.1,.29),(3.7,.255),(3.94,.25)]
    vs=[]; fs=[]
    for z,r in rings:
        for i in range(N):
            ang=2*math.pi*i/N;rad=r-.019*(.5+.5*math.cos(16*ang))
            vs.append((x+rad*math.cos(ang),y+rad*math.sin(ang),z))
    for j in range(len(rings)-1):
        for i in range(N):
            k=(i+1)%N;fs.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    fs.extend([tuple(reversed(range(N))),tuple((len(rings)-1)*N+i for i in range(N))])
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);facade.objects.link(o);me.materials.append(column_stone)
    for poly in me.polygons:poly.use_smooth=len(poly.vertices)==4
for i,y in enumerate([-4.65,-2.65,2.65,4.65],1):
    x=-12.45;n=f'Classical column {i}'
    box(n+' plinth',(x,y,.11),(.91,.91,.22),exterior_stone,facade)
    ring(n+' base lower',x,y,.27,.40,.14,column_stone);ring(n+' base upper',x,y,.38,.35,.10,column_stone)
    shaft(n+' fluted shaft',x,y)
    ring(n+' capital collar',x,y,3.96,.30,.13,column_stone);ring(n+' capital',x,y,4.07,.38,.12,column_stone)
    box(n+' abacus',(x,y,4.20),(.83,.83,.14),exterior_stone,facade)
# Roof, layered cornice and triangular pediment. Completely text-free.
box('Portico entablature',(-10.9,0,4.43),(4.8,11.55,.34),exterior_stone,facade)
box('Portico cornice lower',(-10.9,0,4.66),(5.05,11.83,.12),column_stone,facade)
box('Portico cornice upper',(-10.9,0,4.80),(5.28,12.0,.16),column_stone,facade)
# Triangular prism, with front face outward and roof edges closed.
x0,x1=-13.55,-8.30; half=5.85; z0,z1=4.88,6.18
vs=[(x,-half,z0) for x in (x0,x1)]+[(x,half,z0) for x in (x0,x1)]+[(x,0,z1) for x in (x0,x1)]
me=bpy.data.meshes.new('Pediment');me.from_pydata(vs,[],[(0,4,2),(1,3,5),(0,2,3,1),(0,1,5,4),(2,4,5,3)]);me.update();o=bpy.data.objects.new('Classical triangular pediment',me);facade.objects.link(o);me.materials.append(exterior_stone)
# Two sloping limestone edge mouldings on the front gable.
for sign in [-1,1]:
    y0=sign*half; y1=0; dy=y1-y0; dz=z1-z0
    ob=box(f'Pediment rake moulding {sign}',(x0-.065,(y0+y1)/2,(z0+z1)/2),(.18,math.hypot(dy,dz)+.08,.12),column_stone,facade)
    ob.rotation_euler.x=math.atan2(dz,dy)
def area(name,loc,target,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);lamps.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
sun=bpy.data.lights.new('Exterior sun','SUN');sun.energy=1.7;sun.angle=math.radians(12);ob=bpy.data.objects.new('Exterior sun',sun);lamps.objects.link(ob);ob.rotation_euler=(math.radians(28),math.radians(-28),math.radians(-35))
# Large area lights keep the lobby text and facade readable in Cycles.
area('Lobby | title wall wash',(-4.5,1.0,4.25),(-4.5,wall_face,2.25),520,3.0)
area('Lobby | ceiling ambient',(-4.5,-1.4,4.22),(-4.5,-.5,0),360,3.1)
area('Portico | soft fill',(-17.2,0,5.8),(-11.9,0,2.5),950,5.0)
# One independent 6.2 m exhibit bay for each stop; all labels are physically mounted.
for idx,e in enumerate(entries):
    x=(idx+.5)*bay;c=galleries[e['hall']];n=f"S{e['slide']:02d} {e['name']}";imgs=e['images'];panel=e['panel']; z=2.1
    if not imgs:
        w,h=4.7,4.7*1100/2000;box(n+' backing',(x,wall_face-.045,z),(w+.1,.09,h+.1),trim,c);face(n+' final panel',x,wall_face-.10,z,w,h,texmat(n+' text',panel,True),c)
    else:
        px=x+1.47;pw=2.44;ph=2.44
        box(n+' panel backing',(px,wall_face-.045,z),(pw+.09,.09,ph+.09),trim,c);face(n+' permanent text panel',px,wall_face-.10,z,pw,ph,texmat(n+' text',panel,True),c)
        if len(imgs)==1:positions=[(x-1.45,2.55,2.48)]
        else:positions=[(x-2.13,1.23,2.35),(x-.77,1.23,2.35)]
        for k,(im,(ax,mw,mh)) in enumerate(zip(imgs,positions)):
            ratio=im['aspect'];w=min(mw,mh*ratio);h=w/ratio
            box(n+f' frame {k}',(ax,wall_face-.055,z),(w+.11,.11,h+.11),frame,c);face(n+f' art {k}',ax,wall_face-.12,z,w,h,texmat(n+f' art {k}',im['file']),c)
    # Large area lights with diffuse, stable illumination; no glossy mirrors or small high-energy spots.
    area(n+' wall wash',(x,1.75,4.15),(x,wall_face,2.1),470,2.6);area(n+' ambient',(x,-1.8,4.25),(x,-.7,0),260,3.1)
# Camera stops at eye height. Focal length chosen to fit the 5.5m wide art+panel composition.
d=bpy.data.cameras.new('Visitor camera');cam=bpy.data.objects.new('Visitor camera',d);cameras.objects.link(cam);s.camera=cam;d.lens=30;d.sensor_width=36;d.clip_end=250
# 30fps source timeline, all markers odd -> 15fps exact frame selection. 90 frames ordinary, 144 cross-hall, 180 entrance.
markers=[(1,'Slide_01_Facade'),(211,'Slide_02_Title')];f=211
for idx,e in enumerate(entries):
    f+=120 if idx==0 else 144 if e['hall']!=entries[idx-1]['hall'] else 90
    markers.append((f,f"Slide_{e['slide']+1:02d}_Gallery_{e['hall']}"))
prev_q=None

def pose(f,loc,target,lens=30):
    global prev_q
    cam.location=loc;q=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y')
    if prev_q is not None and q.dot(prev_q)<0:q.negate()
    prev_q=q.copy();cam.rotation_mode='QUATERNION';cam.rotation_quaternion=q;d.lens=lens
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);d.keyframe_insert('lens',frame=f)
# Exterior establishing shot, then a continuous entry through the central portico.
pose(1,(-26.0,0,2.65),(-11.9,0,2.72),30)
pose(70,(-17.0,0,2.0),(-9.0,0,2.15),30)
pose(125,(-11.0,0,1.95),(-4.7,0,2.0),30)
pose(160,(-6.4,-.35,1.95),(-4.5,3.0,2.2),32)
pose(211,(-4.5,-2.65,1.98),(-4.5,wall_face,2.26),34)
# From title to gallery: turn toward the central passage, then turn toward Bacon.
pose(249,(-2.25,-.8,1.9),(2.0,-.8,1.95),30)
pose(285,(.75,-.8,1.9),(3.8,2.0,2.0),30)
for idx,e in enumerate(entries):
    frame_no=markers[idx+2][0];x=(idx+.5)*bay
    if idx and e['hall']!=entries[idx-1]['hall']:
        prev=markers[idx+1][0];bound=idx*bay
        pose(prev+49,(bound-1.25,-.8,1.9),(bound+3,0,2),30);pose(prev+95,(bound+1.25,-.8,1.9),(bound+3.4,2.2,2),30)
    # eye-level viewpoint. Aim slightly above camera to center artworks/panels.
    pose(frame_no,(x,-.8,1.9),(x,wall_face,2.1),29)
# Blender 4.4+ layered actions and legacy fallback.
def fcurves(idblock):
    ad=idblock.animation_data
    if not ad or not ad.action:return []
    ac=ad.action
    if hasattr(ac,'layers') and ac.layers:
        result=[]
        for layer in ac.layers:
            for strip in layer.strips:
                bag=strip.channelbag(ad.action_slot)
                if bag:result.extend(bag.fcurves)
        return result
    return list(getattr(ac,'fcurves',[]))
for block in (cam,d):
    for fc in fcurves(block):
        for k in fc.keyframe_points:k.interpolation='BEZIER';k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
assert len(markers)==23 and all(fr%2==1 for fr,_ in markers)
for fr,name in markers:s.timeline_markers.new(name,frame=fr)
s.frame_start=1;s.frame_end=markers[-1][0];s.frame_set(1)
# Save before previews; no external dependency in the new blend.
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out));print('SAVED',out,'MARKERS',markers,flush=True)
if a.preview or a.preview_all:
    pr=out.parent/'museum_final_previews';pr.mkdir(exist_ok=True);s.render.engine='BLENDER_EEVEE';s.render.resolution_x=a.preview_width;s.render.resolution_y=a.preview_width*9//16
    for i,(fr,name) in enumerate(markers,1):
        if not a.preview_all and i > 3: break
        s.frame_set(fr);s.render.filepath=str(pr/f'{i:02d}.png');bpy.ops.render.render(write_still=True);print('PREVIEW',i,flush=True)
