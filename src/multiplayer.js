// One public gallery. No accounts, nicknames, storage, or room codes.
export const MAX_PLAYERS=40;
export const MAX_STATE_BYTES=32768;
export const validState=m=>m&&m.type==='state'&&Number.isInteger(m.limit)&&m.limit>=1&&m.limit<=MAX_PLAYERS&&Array.isArray(m.players)&&m.players.length<=m.limit&&typeof m.you==='string';
export const wrapAngle=a=>Math.atan2(Math.sin(a),Math.cos(a));
export const angleStep=(a,b,k)=>a+wrapAngle(b-a)*k;
export function socketURL(value,here){
 if(!value)return null;
 try{const base=new URL(here),u=value==='same-origin'?new URL('/ws',base):new URL(value);
  if(value==='same-origin')u.protocol=base.protocol==='https:'?'wss:':'ws:';
  if(u.protocol==='wss:'||(u.protocol==='ws:'&&base.protocol==='http:'&&u.host===base.host))return u.href;
 }catch{}
 return null;
}
export function validPlayer(a){
 return a&&typeof a.id==='string'&&/^[a-z0-9]{1,20}$/.test(a.id)&&Number.isInteger(a.color)&&a.color>=0&&a.color<5&&[a.x,a.y,a.z,a.yaw].every(Number.isFinite)&&a.x>=-26.35&&a.x<=130.01&&Math.abs(a.z)<=8.75&&a.y>=.7&&a.y<=2.1&&Math.abs(a.yaw)<=Math.PI+.001&&typeof a.moving==='boolean';
}
export class Multiplayer{
 constructor(status){this.status=status;this.remote=new Map();this.running=false;this.generation=0;this.lastSent=null;this.lastTime=0;this.prev=0;this.socket=null;this.retry=null;this.full=false;}
 say(s){if(this.status)this.status.textContent=s;}
 start(){
  if(this.running)return;this.running=true;const gen=++this.generation;
  this.say('Подключение…');
  if(!/^https?:$/.test(location.protocol)){this.say('Одиночная экскурсия');return;}
  fetch('data/multiplayer.json',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('config');return r.json()}).then(c=>{
   if(!this.running||gen!==this.generation)return;
   this.url=socketURL(c.url,location.href);if(this.url)this.connect();else this.say('Одиночная экскурсия');
  }).catch(()=>{if(this.running&&gen===this.generation)this.say('Одиночная экскурсия');});
 }
 stop(){
  this.running=false;++this.generation;clearTimeout(this.retry);this.retry=null;const ws=this.socket;this.socket=null;
  if(ws)ws.close();this.remote.clear();this.lastSent=null;this.prev=0;this.full=false;this.say('');
 }
 connect(){
  if(!this.running||!this.url||this.socket)return;
  this.full=false;this.say('Подключение…');let ws;
  try{ws=new WebSocket(this.url);}catch{this.later();return;}
  this.socket=ws;
  const watchdog=setTimeout(()=>{if(ws.readyState===0)ws.close();},12000);
  ws.onopen=()=>{clearTimeout(watchdog);if(this.socket!==ws)return;this.lastSent=null;this.say('Подключено · ожидание участников');};
  ws.onmessage=e=>{
   if(this.socket!==ws||typeof e.data!=='string'||e.data.length>MAX_STATE_BYTES)return;
   let m;try{m=JSON.parse(e.data);}catch{return;}
   if(m.type==='full'){this.full=true;this.say('Музей заполнен · одиночный режим');return;}
   if(!validState(m))return;
   const ids=new Set();
   for(const a of m.players){
    if(!validPlayer(a)||a.id===m.you)continue;
    ids.add(a.id);const old=this.remote.get(a.id);
    if(old){if(Math.hypot(old.x-a.x,old.z-a.z)>3){old.x=a.x;old.y=a.y;old.z=a.z;old.yaw=a.yaw;}old.target=a;}
    else this.remote.set(a.id,{...a,target:a});
   }
   for(const id of this.remote.keys())if(!ids.has(id))this.remote.delete(id);
   this.say('Посетители: '+(this.remote.size+1)+'/'+m.limit);
  };
  ws.onerror=()=>{if(this.socket===ws)ws.close();};
  ws.onclose=()=>{clearTimeout(watchdog);if(this.socket!==ws)return;this.socket=null;this.remote.clear();this.lastSent=null;this.say(this.full?'Музей заполнен · одиночный режим':'Одиночный режим · повтор подключения');this.later();};
 }
 later(){if(!this.running)return;clearTimeout(this.retry);this.retry=setTimeout(()=>this.connect(),5000+Math.random()*2500);}
 update(t,p,yaw,moving){
  const ws=this.socket;if(!ws||ws.readyState!==1||!p||t-this.lastTime<200||ws.bufferedAmount>4096)return;
  const v={type:'pose',x:+p[0].toFixed(3),y:+p[1].toFixed(3),z:+p[2].toFixed(3),yaw:+wrapAngle(yaw).toFixed(3),moving:!!moving};
  const raw=JSON.stringify(v);if(raw===this.lastSent&&t-this.lastTime<15000)return;
  try{ws.send(raw);this.lastSent=raw;this.lastTime=t;}catch{}
 }
 sample(t){
  const k=1-Math.exp(-Math.min(.1,(t-this.prev)/1000||.016)*12);this.prev=t;
  for(const a of this.remote.values()){
   for(const n of ['x','y','z'])a[n]+=(a.target[n]-a[n])*k;
   a.yaw=angleStep(a.yaw,a.target.yaw,k);a.moving=a.target.moving;
  }
  return [...this.remote.values()];
 }
}
