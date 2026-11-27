"""Run with Blender, opens a source .blend read-only in a separate process.
blender -b Museum_final_educational.blend --python-exit-code 1 --python scripts/export_blender.py -- --out /tmp/museum-export
Exports a standard comparison GLB (not the compact web runtime subset).
"""
import bpy,sys,argparse,json,re
from pathlib import Path
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.out.mkdir(parents=True,exist_ok=True)
if not bpy.data.filepath:raise RuntimeError('Open the original .blend first')
source=bpy.data.filepath;scene=bpy.context.scene;items=[];stats={'source':source,'meshes':0,'polygons':0,'triangles':0,'materials':len(bpy.data.materials),'images':len(bpy.data.images)};colliders=[]
for o in list(scene.objects):
 if o.type in {'CAMERA','LIGHT'}:bpy.data.objects.remove(o,do_unlink=True);continue
 if o.type!='MESH':continue
 o.animation_data_clear();stats['meshes']+=1;ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();stats['polygons']+=len(me.polygons);stats['triangles']+=len(me.loop_triangles);ev.to_mesh_clear()
 corners=[o.matrix_world@Vector(v) for v in o.bound_box];center=sum(corners,Vector())/8;m=re.match(r'S(\d+) .* art (\d+)$',o.name)
 if m:
  i,k=map(int,m.groups());o['exhibit_id']=f'art-{i:02}-{k}';items.append({'id':o['exhibit_id'],'object':o.name,'center':[center.x,center.z,-center.y]})
 if re.search(r'wall|Partition .* side|Door .* jamb|Facade masonry|column .* plinth|Bench|frame|panel backing',o.name,re.I):colliders.append({'object':o.name,'bounds':[min(v.x for v in corners),-max(v.y for v in corners),max(v.x for v in corners),-min(v.y for v in corners)]})
# Replace pure emission surface nodes with a glTF-friendly Principled surface, retaining texture.
for mat in bpy.data.materials:
 if not mat.use_nodes:continue
 nt=mat.node_tree;out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
 if not out or not out.inputs['Surface'].is_linked:continue
 src=out.inputs['Surface'].links[0].from_node
 if src.type=='EMISSION':
  bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.inputs['Roughness'].default_value=1;bs.inputs['Emission Strength'].default_value=1
  if src.inputs['Color'].is_linked:
   socket=src.inputs['Color'].links[0].from_socket;nt.links.new(socket,bs.inputs['Base Color']);nt.links.new(socket,bs.inputs['Emission Color'])
  else:bs.inputs['Base Color'].default_value=src.inputs['Color'].default_value
  nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
path=a.out/'museum-blender.glb';bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_animations=False,export_extras=True,export_lights=False,export_cameras=False);stats['bytes']=path.stat().st_size
(a.out/'blender-audit.json').write_text(json.dumps({'stats':stats,'exhibits':items,'colliders':colliders,'coordinateSystem':'glTF Y-up'},ensure_ascii=False,indent=2));print(stats)
