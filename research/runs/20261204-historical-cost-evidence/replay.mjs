import assert from 'node:assert/strict';
const isReportedZero=value=>value===0||value==='0';
function original(value){ const r={transport:{cost:value}}; assert.equal(Number(r.transport.cost),0); }
function corrected(value){ const r={transport:{cost:value}}; assert.ok(isReportedZero(r.transport.cost),'explicit reported zero cost required'); }
function accepts(fn,value){ try { fn(value); return true; } catch(err){ if(err.code!=='ERR_ASSERTION') throw err; return false; } }
for(const value of [null,undefined,false,true,'',' ',[],[0],{},'unknown',1,'1']){
 assert.equal(isReportedZero(value),false);
}
assert.equal(isReportedZero(0),true);
assert.equal(isReportedZero('0'),true);
const historical=[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
const negatives=[null,undefined,false,true,'',' ',[],[0],{},'unknown',1,'1'];
const cases=[...negatives.map(value=>({value,expected:false})),...([0,'0'].map(value=>({value,expected:true})))];
console.log(JSON.stringify({historical:{original:historical.filter(v=>accepts(original,v)).length,corrected:historical.filter(v=>accepts(corrected,v)).length,total:historical.length},regression:cases.map(({value,expected})=>({label:value===undefined?'undefined':JSON.stringify(value),expected,original:accepts(original,value),corrected:accepts(corrected,value)}))}));
