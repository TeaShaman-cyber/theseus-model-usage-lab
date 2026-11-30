import test from 'node:test';
import assert from 'node:assert/strict';
import { candidates, compare, compareDispatch } from './witness.mts';
const row=(id,content)=>({id,attempts:[{choices:[{finish_reason:'stop',message:{content}}]}]});
const fixture=()=>({response:[row('rotation','[-1,0,1]'),row('wake','[null,-1,0]'),row('dispatch','["","abc"]')]});
test('candidate data only and complete inventory',()=>{
 assert.deepEqual(candidates(fixture()),{rotation:[-1,0,1],wake:[null,-1,0],dispatch:['','abc']});
 for(const bad of ['[true]','[{}]','["1"]','[1e999]','[]']){
  const r=fixture();r.response[0]=row('rotation',bad);assert.throws(()=>candidates(r));
 }
 const r=fixture();r.response.pop();assert.throws(()=>candidates(r));
});
test('actual predicate comparisons preserve behavior',()=>{
 const result=compare(candidates(fixture()));
 assert.equal(result.length,9);assert.ok(result.every(x=>x.old===x.new));
 assert.equal(result[0].old,'STORAGE_UNKNOWN');assert.equal(result[1].old,null);
});

test('known dispatch regression is reproduced by fixed shell witness',()=>{
 const rows=compareDispatch(['abc']);
 assert.deepEqual(rows,[{value:'abc',origin:'model',old:true,new:true},{value:'',origin:'manual-control',old:false,new:true}]);
});
