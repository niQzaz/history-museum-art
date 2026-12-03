import test from 'node:test';
import assert from 'node:assert/strict';
import {angleStep,socketURL,validPlayer,validState,MAX_STATE_BYTES} from '../src/multiplayer.js';
import {rabbitGeometry,modelMatrix} from '../src/avatars.js';
test('preview and Pages endpoints',()=>{
 assert.equal(socketURL('same-origin','https://preview.example/'),'wss://preview.example/ws');
 assert.equal(socketURL('','https://niqzaz.github.io/history-museum-art/'),null);
 assert.equal(socketURL('ws://bad.example/ws','https://niqzaz.github.io/'),null);
 assert.equal(socketURL('wss://api.example/ws','https://niqzaz.github.io/'),'wss://api.example/ws');
});
test('remote pose validation and shortest turn',()=>{
 assert.equal(validPlayer({id:'a',color:0,x:0,y:1.65,z:0,yaw:0,moving:false}),true);
 assert.equal(validPlayer({id:'a',color:0,x:NaN}),false);
 assert.ok(Math.abs(angleStep(3.1,-3.1,.5)-Math.PI)<.05);
});
test('rabbit geometry finite and compact',()=>{
 const g=rabbitGeometry();let triangles=0;
 for(const m of g){assert.equal(m.p.length,m.n.length);assert.equal(m.uv.length/2,m.p.length/3);assert.ok(m.p.every(Number.isFinite));assert.ok(m.n.every(Number.isFinite));triangles+=m.p.length/9;}
 assert.ok(triangles<3000);
 const mat=modelMatrix(1,2,3,Math.PI/2);
 assert.ok(Math.abs(mat[2]-1)<1e-5);assert.deepEqual([...mat.slice(12,15)],[1,2,3]);
});

test('classroom state and compatibility with five-player servers',()=>{
 const players=Array.from({length:40},(_,i)=>({id:(i+1).toString(36),color:i%5,x:i,y:1.65,z:0,yaw:0,moving:false}));
 const state={type:'state',limit:40,you:'1',players};
 assert.ok(validState(state));assert.ok(players.every(validPlayer));
 assert.ok(JSON.stringify(state).length<MAX_STATE_BYTES);
 assert.ok(validState({...state,limit:5,players:players.slice(0,5)}));
 assert.equal(validState({...state,limit:5}),false);
 assert.equal(validState({...state,players:[...players,players[0]]}),false);
});
test('distance LOD reduces triangles',()=>{
 const triangles=g=>g.reduce((n,m)=>n+m.p.length/9,0);
 assert.equal(triangles(rabbitGeometry()),2400);
 assert.equal(triangles(rabbitGeometry(true)),864);
});
