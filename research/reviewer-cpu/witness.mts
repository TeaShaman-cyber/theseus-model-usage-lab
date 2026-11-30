import { readFileSync } from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { oldReject, newReject } from './pr144/predicates.mts';

export function candidates(receipt) {
 const result = Object.create(null);
 const allowed = ['rotation','wake','dispatch'];
 for (const row of receipt.response) {
  if (!allowed.includes(row.id) || Object.hasOwn(result,row.id)) throw Error('invalid case');
  const choice=row.attempts.at(-1).choices[0];
  if(choice.finish_reason!=='stop') throw Error('incomplete output');
  const text=choice.message.content.trim().replace(/^```json\r?\n/,'').replace(/\r?\n```$/,'');
  const values=JSON.parse(text);
  if(!Array.isArray(values)||values.length<1||values.length>10) throw Error('invalid list');
  for(const v of values) {
   const number=typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e20;
   if(!(row.id==='rotation'?number:row.id==='wake'?number||v===null:typeof v==='string'&&v.length<=128)) throw Error('invalid value');
  }
  result[row.id]=values;
 }
 if(allowed.some(k=>!Object.hasOwn(result,k))) throw Error('incomplete inventory');
 return {...result};
}
export function compare(values) {
 const rows=[];
 function add(field,value,decision,rotation,wakeAtMs){
  const next={workFingerprint:'id',attemptedPasses:1,nextRotation:rotation,decision,wakeAtMs};
  rows.push({field,value,decision,old:oldReject(next,'id',1,2),new:newReject(next,'id',1,2)});
 }
 for(const v of values.rotation)add('rotation',v,'COMMITTED',v,null);
 for(const v of values.wake)for(const decision of ['DEFERRED','COMMITTED'])add('wake',v,decision,0,v);
 return rows;
}
export function compareDispatch(values) {
 const script=fileURLToPath(new URL('./pr144/dispatch.sh',import.meta.url));
 const run=(side,value)=>execFileSync('sh',[script,side,value],{encoding:'utf8',timeout:5000})==='RUN';
 return [...values.map(value=>({value,origin:'model'})),{value:'',origin:'manual-control'}].map(row=>({...row,old:run('old',row.value),new:run('new',row.value)}));
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const receipt=JSON.parse(readFileSync(process.argv[2],'utf8'));
 const values=candidates(receipt);
 console.log(JSON.stringify({source:receipt.source_sha,target:receipt.target_head,model_inputs:values,typescript:compare(values),shell:compareDispatch(values.dispatch)},null,2));
}
