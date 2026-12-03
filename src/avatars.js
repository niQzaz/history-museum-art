// Procedural, original rabbit mascot inspired by the supplied proportions.
// Meshes are shared between all remote visitors, and never added to collision geometry.
export const palette=[[.32,.58,.43],[.68,.34,.23],[.26,.48,.74],[.69,.52,.21],[.52,.34,.68]];
const ivory=[.93,.88,.78],pink=[.79,.53,.44],white=[1,1,1],blue=[.025,.29,.61],black=[.015,.012,.01],mouth=[.12,.025,.025];
function ellipsoid(out,center,scale,tilt=0,nx=10,ny=6){
 const sn=Math.sin(tilt),cs=Math.cos(tilt);
 const rot=(x,y,z)=>[x,y*cs-z*sn,y*sn+z*cs];
 function vertex(i,j){
  const a=Math.PI*i/ny,b=2*Math.PI*j/nx,u=[Math.sin(a)*Math.cos(b),Math.cos(a),Math.sin(a)*Math.sin(b)];
  const p=rot(...u.map((x,k)=>x*scale[k])),n=rot(...u.map((x,k)=>x/scale[k])),l=Math.hypot(...n);
  out.p.push(...p.map((x,k)=>x+center[k]));out.n.push(...n.map(x=>x/l));out.uv.push(0,0);
 }
 for(let i=0;i<ny;i++)for(let j=0;j<nx;j++){
  if(i!==0){vertex(i,j);vertex(i+1,j);vertex(i,j+1);}
  if(i!==ny-1){vertex(i,j+1);vertex(i+1,j);vertex(i+1,j+1);}
 }
}
export function rabbitGeometry(low=false){
 const groups=[];
 function part(color,shapes,limb=null){const mesh={p:[],n:[],uv:[],color,limb};for(const [c,s,a] of shapes)ellipsoid(mesh,c,s,a,low?6:10,low?4:6);groups.push(mesh);}
 part(ivory,[
  [[0,.43,0],[.23,.31,.25]],[[0,.84,0],[.31,.31,.30]],
  [[-.02,1.22,-.17],[.10,.26,.09],-.33],[[ -.02,1.22,.17],[.10,.26,.09],.33],
  [[-.24,.28,0],[.10,.10,.10]]
 ]);
 part(pink,[
  [[.065,1.23,-.17],[.025,.20,.057],-.33],[[.065,1.23,.17],[.025,.20,.057],.33],
  [[.192,.42,0],[.055,.19,.16]],[[.252,.70,0],[.067,.097,.157]]
 ]);
 part(white,[[[.26,.89,-.166],[.105,.10,.105]],[[.26,.89,.166],[.105,.10,.105]]]);
 part(blue,[[[.349,.89,-.166],[.035,.069,.069]],[[.349,.89,.166],[.035,.069,.069]]]);
 part(black,[[[.376,.89,-.166],[.02,.039,.039]],[[.376,.89,.166],[.02,.039,.039]]]);
 part(mouth,[[[.31,.70,0],[.045,.060,.121]]]);
 part(white,[[[.347,.726,-.037],[.022,.035,.031]],[[.347,.726,.037],[.022,.035,.031]]]);
 part('accent',[[[.224,.54,0],[.035,.043,.095]],[[.235,.49,.03],[.027,.065,.027]]]);
 for(const side of [-1,1]){
  part(ivory,[[[0,-.13,side*.025],[.077,.17,.073]]],{pivot:[0,.57,side*.245],side,arm:true});
  part(ivory,[[[.025,-.075,0],[.12,.115,.095]]],{pivot:[0,.19,side*.115],side,arm:false});
 }
 return groups;
}
export function modelMatrix(x,y,z,yaw,pivot=[0,0,0],swing=0){
 const c=Math.cos(yaw),s=Math.sin(yaw),a=Math.cos(swing),b=Math.sin(swing),[px,py,pz]=pivot;
 return new Float32Array([c*a,b,s*a,0,-c*b,a,-s*b,0,-s,0,c,0,x+c*px-s*pz,y+py,z+s*px+c*pz,1]);
}
const identity=modelMatrix(0,0,0,0);
export {identity};
export class Rabbits{
 constructor(renderer){
  this.r=renderer;const g=renderer.gl;
  const buffer=(arr,size)=>{const b=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,new Float32Array(arr),g.STATIC_DRAW);return {b,size,count:arr.length/size};};
  const upload=low=>rabbitGeometry(low).map(m=>({a:buffer(m.p,3),b:buffer(m.n,3),c:buffer(m.uv,2),color:m.color,limb:m.limb}));
  this.parts=upload(false);this.lowParts=upload(true);
 }
 draw(players,eye,t){
  const r=this.r,g=r.gl;let draws=0;
  g.uniform1f(r.u.uTextured,0);g.uniform1f(r.u.uUnlit,0);g.bindTexture(g.TEXTURE_2D,r.blank);
  for(const a of players){
   const dist=Math.hypot(a.x-eye[0],a.z-eye[2]);if(dist<.42||dist>40)continue;
   const low=dist>(r.quality==='low'?5:10)|| (r.quality==='low'&&players.length>15&&dist>3);
   const phase=t*.009+Number.parseInt(a.id,36),wave=a.moving?Math.sin(phase)*.52:Math.sin(phase*.25)*.045;
   const y=a.y-1.65+(a.moving?Math.abs(Math.sin(phase))*.025:0);
   for(const m of low?this.lowParts:this.parts){
    const swing=m.limb?wave*m.limb.side*(m.limb.arm?-1:1):0;
    g.uniformMatrix4fv(r.u.uModel,false,modelMatrix(a.x,y,a.z,a.yaw,m.limb?.pivot,swing));
    g.uniform3fv(r.u.uColor,m.color==='accent'?palette[a.color]:m.color);
    for(const [name,b] of [['aPos',m.a],['aNorm',m.b],['aUV',m.c]]){
     g.bindBuffer(g.ARRAY_BUFFER,b.b);g.enableVertexAttribArray(r.a[name]);g.vertexAttribPointer(r.a[name],b.size,g.FLOAT,false,0,0);
    }
    g.drawArrays(g.TRIANGLES,0,m.a.count);draws++;
   }
  }
  g.uniformMatrix4fv(r.u.uModel,false,identity);
  return draws;
 }
}
