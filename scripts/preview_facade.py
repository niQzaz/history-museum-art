"""CPU projection of the original generated GLB, for the home-page cover."""
import json,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1];b=(root/'public/models/museum.glb').read_bytes();n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);start=28+n
W,H=1400,1100;im=Image.new('RGB',(W,H),'#d8e3e1');draw=ImageDraw.Draw(im);eye=np.array([-24.,2.9,0.]);direction=np.array([1.,-.015,0.]);direction/=np.linalg.norm(direction);right=np.cross(direction,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,direction);f=850
polys=[]
for node in d['nodes']:
 if node['extras']['group'] not in ('Exterior','10 Entrance lobby','Architecture'):continue
 prim=d['meshes'][node['mesh']]['primitives'][0];a=d['accessors'][prim['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];pts=np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=start+v['byteOffset']).reshape(-1,3);m=d['materials'][prim['material']];rgb=np.array(m['pbrMetallicRoughness']['baseColorFactor'][:3])**(1/2.2)
 for tri in pts.reshape(-1,3,3):
  q=tri-eye;z=q@direction
  if min(z)<.1:continue
  nrm=np.cross(tri[1]-tri[0],tri[2]-tri[0]);l=np.linalg.norm(nrm)
  if l<1e-9:continue
  light=.70+.28*max(0,np.dot(nrm/l,[-.4,.85,.25]));color=tuple(np.clip(rgb*light*255,0,255).astype(int));xy=np.column_stack((W/2+f*(q@right)/z,H/2-f*(q@up)/z));polys.append((z.mean(),[tuple(t) for t in xy],color))
for _,p,c in sorted(polys,key=lambda a:-a[0]):draw.polygon(p,fill=c)
im.save(root/'public/textures/facade.jpg',quality=90,optimize=True)
