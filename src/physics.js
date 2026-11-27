export const EYE=1.65,RADIUS=.25;
export function floorAt(x){if(x>=-13.3)return 0;if(x< -15.5)return -.72;return -.54+Math.min(3,Math.floor((x+15.5)/.55))*.18;}
export function walkable(x,z,scene){if(x<scene.bounds[0]||x>scene.bounds[2])return false;const max=x>=-9?3.70:x>=-15.5?5.45:8.65;if(Math.abs(z)>max)return false;return !scene.colliders.some(([a,b,c,d])=>x>a-RADIUS&&x<c+RADIUS&&z>b-RADIUS&&z<d+RADIUS);}
export function move(p,dx,dz,scene){const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.12));for(let i=0;i<steps;i++){if(walkable(p[0]+dx/steps,p[2],scene))p[0]+=dx/steps;if(walkable(p[0],p[2]+dz/steps,scene))p[2]+=dz/steps;}return p;}
export function roomAt(x,scene){return scene.rooms.find(r=>x>=r.start&&x<r.end)?.id??-1;}
export function targetAt(p,dir,scene,max=5){let best=null,dist=max;for(const e of scene.exhibits){const [x,y,z]=e.center;if(dir[2]>=-.0001)continue;const t=(z-p[2])/dir[2];if(t<=0||t>dist)continue;const hx=p[0]+dir[0]*t,hy=p[1]+dir[1]*t;if(Math.abs(hx-x)>e.width/2||Math.abs(hy-y)>e.height/2)continue; // reject occlusion from partition or furniture
 let blocked=false;for(let s=.12;s<t-.2;s+=.12){const xx=p[0]+dir[0]*s,zz=p[2]+dir[2]*s;if(scene.colliders.some(([a,b,c,d,n])=>!(/frame|panel backing/i.test(n))&&xx>a&&xx<c&&zz>b&&zz<d)){blocked=true;break;}}if(!blocked){best=e;dist=t;}}
return best;}
