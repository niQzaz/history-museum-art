import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const manifest=JSON.parse(readFileSync('tests/full-assets.sha256.json','utf8'));
test('approved reproductions and full information panels are tracked build inputs',()=>{
 for(const [path,sha] of Object.entries(manifest)){
   assert.equal(createHash('sha256').update(readFileSync('public/'+path)).digest('hex'),sha,path);
 }
});
test('standard Pages build contains all full exhibition assets and enables full mode',()=>{
 execFileSync(process.execPath,['scripts/build.mjs']);
 assert.equal(JSON.parse(readFileSync('dist/data/mode.json','utf8')).local,true);
 for(const [path,sha] of Object.entries(manifest)){
   assert.equal(createHash('sha256').update(readFileSync('dist/'+path)).digest('hex'),sha,path);
 }
 const content=JSON.parse(readFileSync('dist/data/content.json','utf8'));
 for(const item of content.items){for(const path of [item.image,item.sceneImage])assert(manifest[path],path);}
});
