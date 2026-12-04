import assert from 'node:assert/strict';
function producer(pricing){const m={id:'synthetic:free',pricing}; assert.ok(m?.id.endsWith(':free')&&m.pricing&&Object.keys(m.pricing).length&&Object.values(m.pricing).every(v=>v===0||v==='0')); }
function verifier(pricing){const rows=[{pricing}]; assert.ok(Object.values(rows[0].pricing).every(v=>v===0||v==='0'));}
function outcome(fn,v){try{fn(v);return 'ACCEPT'}catch(e){return e.name;}}
const cases=[['complete',{prompt:'0',completion:'0'}],['empty',{}],['partial',{prompt:'0'}],['absent',undefined],['null',null]];
console.log(JSON.stringify(cases.map(([label,pricing])=>({label,producer:outcome(producer,pricing),verifier:outcome(verifier,pricing)}))));
