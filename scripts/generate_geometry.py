"""Deterministic web geometry from the supplied final Blender builder, without bpy.
Run from project root: python scripts/generate_geometry.py. Requires numpy.
The executed slices are the original reviewed procedural layout, not arbitrary uploads.
"""
import json, math, struct, re
from pathlib import Path
from collections import defaultdict
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
entries=json.loads((ROOT/'source/layout.json').read_text())
source=(ROOT/'source/build_museum_final.py').read_text()
meshes=[]; colliders=[]; exhibits=[]; materials={}
def matte(n,color,rough=.8,metal=0):
    materials[n]={'color':color,'rough':rough,'metal':metal};return n
def coll(n):return n
arch='Architecture';facade='Exterior';galleries={i:f'Gallery {i}' for i in range(1,6)}
def texmat(n,file,emission=False):
    asset=('textures/' if file.endswith('.png') else 'artworks/')+Path(file).stem+'.jpg'
    materials[n]={'color':(1,1,1),'asset':asset,'emission':emission};return n
class Mesh:
    def __init__(self,n,v,f,m,c,uv=None,loc=None):
        self.name=n;self.v=np.array(v,dtype=float);self.f=f;self.m=m;self.c=c;self.uv=uv;self.loc=loc;self.rotation_euler=SimpleNamespace(x=0);meshes.append(self)
    def vertices(self):
        v=self.v.copy();a=self.rotation_euler.x
        if a:
            l=np.array(self.loc);v-=l;v=v@np.array([[1,0,0],[0,math.cos(a),math.sin(a)],[0,-math.sin(a),math.cos(a)]]);v+=l
        return v[:,[0,2,1]]*np.array([1,1,-1])
def box(n,loc,dim,mat,c=arch):
    x,y,z=loc;dx,dy,dz=np.array(dim)/2
    v=[(x+i*dx,y+j*dy,z+k*dz) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    o=Mesh(n,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,c,loc=loc)
    if re.search(r'wall|Partition .* side|Door .* jamb|Facade masonry|entrance jamb|column .* plinth|frame|panel backing|Title board .* backing',n,re.I) and not re.search(r'wall wash|skirting',n,re.I):
        colliders.append([x-dx,-y-dy,x+dx,-y+dy,n])
    return o
def face(n,x,y,z,w,h,mat,c):
    o=Mesh(n,[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],[(0,1,2,3)],mat,c,[(0,0),(1,0),(1,1),(0,1)])
    m=re.match(r'S(\d+) .* art (\d+)$',n)
    if m:
        sid,k=map(int,m.groups());exhibits.append({'id':f'art-{sid:02}-{k}','slide':sid,'index':k,'name':n,'center':[x,z,-y],'width':w,'height':h,'visit':[x,1.65,-.5]})
    return o
def ring(n,x,y,z,r,depth,mat):
    N=64;v=[(x+r*math.cos(2*math.pi*i/N),y+r*math.sin(2*math.pi*i/N),z+dz) for dz in (-depth/2,depth/2) for i in range(N)]
    return Mesh(n,v,[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]+[tuple(reversed(range(N))),tuple(range(N,2*N))],mat,facade)
def shaft(n,x,y):
    N=96;rs=[(.40,.32),(.75,.30),(2.1,.29),(3.7,.255),(3.94,.25)]
    v=[(x+(r-.019*(.5+.5*math.cos(16*2*math.pi*i/N)))*math.cos(2*math.pi*i/N),y+(r-.019*(.5+.5*math.cos(16*2*math.pi*i/N)))*math.sin(2*math.pi*i/N),z) for z,r in rs for i in range(N)]
    return Mesh(n+' fluted shaft',v,[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(rs)-1) for i in range(N)]+[tuple(reversed(range(N))),tuple(range((len(rs)-1)*N,len(rs)*N))],column_stone,facade)
# Original material definitions and architecture, exact parameters from original builder.
exec(source[source.index("stone=matte('Warm limestone'"):source.index('def box(')])
exec(source[source.index('Y=4.1;'):source.index('def ring(')])
exec(source[source.index('for i,y in enumerate([-4.65'):source.index('me=bpy.data.meshes.new(\'Pediment\')')])
Mesh('Classical triangular pediment',vs,[(0,4,2),(1,3,5),(0,2,3,1),(0,1,5,4),(2,4,5,3)],exterior_stone,facade)
exec(source[source.index('# Two sloping limestone'):source.index('def area(')])
def area(*a):pass
exec(source[source.index('# One independent 6.2'):source.index('# Camera stops')])
# Optional new furniture, absent from the original final builder; clear of circulation.
for h,(a,b) in enumerate(zip(starts,ends),1):
    x=(a+b)/2; y=-2.9;c=galleries[h]
    box(f'Bench {h} seat',(x,y,.49),(2.05,.62,.14),frame,c)
    for dx in (-.75,.75):box(f'Bench {h} leg',(x+dx,y,.22),(.13,.49,.44),trim,c)
    colliders.append([x-1.025,-y-.31,x+1.025,-y+.31,f'Bench {h}'])
# glTF 2.0 binary; merge untextured static geometry by room and material.
batches=defaultdict(list)
for m in meshes:batches[(m.c,m.m,m.name if 'asset' in materials[m.m] else '')].append(m)
buf=bytearray();views=[];accessors=[];gmeshes=[];nodes=[];mats=[];images=[];textures=[];matids={}
def acc(a,typ):
    a=np.asarray(a,dtype='<f4');raw=a.tobytes();off=len(buf);buf.extend(raw);views.append({'buffer':0,'byteOffset':off,'byteLength':len(raw),'target':34962});d={'bufferView':len(views)-1,'componentType':5126,'count':len(a),'type':typ}
    if typ=='VEC3':d.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
    accessors.append(d);return len(accessors)-1
for n,m in materials.items():
    p={'baseColorFactor':[*m['color'],1],'metallicFactor':m.get('metal',0),'roughnessFactor':m.get('rough',.85)};out={'name':n,'pbrMetallicRoughness':p,'doubleSided':True}
    if 'asset' in m:
        images.append({'uri':'../'+m['asset']});textures.append({'source':len(images)-1});p['baseColorTexture']={'index':len(textures)-1};out['extras']={'asset':m['asset'],'emission':m['emission']}
        if m['emission']:out['extensions']={'KHR_materials_unlit':{}}
    matids[n]=len(mats);mats.append(out)
triangles=0
for (group,mat,unique),batch in batches.items():
    pos=[];normal=[];uv=[]
    for m in batch:
        v=m.vertices()
        for f in m.f:
            for j in range(1,len(f)-1):
                ids=[f[0],f[j],f[j+1]];t=v[ids];n=np.cross(t[1]-t[0],t[2]-t[0]);l=np.linalg.norm(n)
                if l<1e-9:continue
                pos.extend(t);normal.extend([n/l]*3);uv.extend([(m.uv[k][0],1-m.uv[k][1]) if m.uv else (0,0) for k in ids]);triangles+=1
    name=unique or group+' | '+mat
    prim={'attributes':{'POSITION':acc(pos,'VEC3'),'NORMAL':acc(normal,'VEC3'),'TEXCOORD_0':acc(uv,'VEC2')},'material':matids[mat]}
    gmeshes.append({'name':name,'primitives':[prim]});nodes.append({'name':name,'mesh':len(gmeshes)-1,'extras':{'group':group}})
gltf={'asset':{'version':'2.0','generator':'history-museum-art source geometry'},'extensionsUsed':['KHR_materials_unlit'],'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':gmeshes,'materials':mats,'textures':textures,'images':images,'buffers':[{'byteLength':len(buf)}],'bufferViews':views,'accessors':accessors}
j=json.dumps(gltf,separators=(',',':')).encode();j+=b' '*(-len(j)%4);buf+=b'\0'*(-len(buf)%4)
glb=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
(ROOT/'public/models/museum.glb').write_bytes(glb)
manifest={'coordinateSystem':'glTF Y-up; x=Blender x, z=-Blender y','spawn':[-21,0.93,0],'bounds':[-26.35,-8.75,length-.2,8.75],'rooms':[{'id':0,'start':-9,'end':0,'visit':[-4.5,1.65,.8]}]+[{'id':i,'start':a,'end':b,'visit':[a+1.2,1.65,.8]} for i,(a,b) in enumerate(zip(starts,ends),1)],'colliders':colliders,'exhibits':exhibits,'geometry':{'triangles':triangles,'sourceObjects':len(meshes),'batches':len(nodes),'bytes':len(glb),'materials':len(mats),'textures':len(textures)}}
(ROOT/'public/data/scene.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print(manifest['geometry'])
