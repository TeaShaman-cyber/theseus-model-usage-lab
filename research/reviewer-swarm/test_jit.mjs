import test from 'node:test';
import assert from 'node:assert/strict';
import { parseValues, evaluate, baseline } from './jit.mjs';

test('accept only bounded data and never count incomplete output',()=>{
 assert.deepEqual(parseValues('dispatch','["","abc"]','stop'),['','abc']);
 assert.deepEqual(parseValues('rotation','```json\n[-1,0]\n```','stop'),[-1,0]);
 for(const [role,value] of [['dispatch','[1]'],['dispatch','["\\u0000"]'],['rotation','[true]'],['budget','[1e999]'],['wake','[]']]){
  assert.throws(()=>parseValues(role,value,'stop'));
 }
 assert.throws(()=>parseValues('dispatch','[""]','length'));
});
test('baseline reproduces historical regression, model receives credit only for proposed input',()=>{
 const controls=baseline('dispatch');
 assert.equal(controls.filter(x=>x.old!==x.new).length,1);
 assert.equal(evaluate('dispatch',['abc']).differences.length,0);
 assert.equal(evaluate('dispatch',['']).differences.length,1);
 assert.equal(evaluate('dispatch',['']).newOutcomePairs.length,0);
});
test('actual validator extraction is unchanged on tested states',()=>{
 for(const role of ['rotation','wake','budget'])assert.equal(evaluate(role,[-1,0,1,3]).differences.length,0);
 assert.equal(evaluate('rotation',[0,0]).tested.length,1);
});
