// Model output is only bounded JSON data. All executables are fixed source slices.
import {readFileSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {compare,compareDispatch} from '../reviewer-cpu/witness.mts';
import {oldReject,newReject} from '../reviewer-cpu/pr144/predicates.mts';

const baselines={dispatch:['','0'.repeat(40),'a'.repeat(40)],rotation:[-1,0,1,0.5,Number.MAX_SAFE_INTEGER,Number.MAX_SAFE_INTEGER+1],wake:[null,-1,0,1,0.5,Number.MAX_SAFE_INTEGER,Number.MAX_SAFE_INTEGER+1],budget:[0,1,2,3]};
export function parseValues(role,output,finish){
 if(finish!=='stop'||!Object.hasOwn(baselines,role)||typeof output!=='string'||output.length>4096)throw Error('incomplete or invalid receipt');
 const values=JSON.parse(output.trim().replace(/^```json\r?\n/,'').replace(/\r?\n```$/,''));
 if(!Array.isArray(values)||values.length<1||values.length>10)throw Error('invalid list');
 for(const v of values){
  const numeric=typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e20;
  if(!(role==='dispatch'?typeof v==='string'&&v.length<=128&&!v.includes('\0'):role==='wake'?v===null||numeric:numeric))throw Error('invalid value');
 }
 return [...new Set(values)];
}
function execute(role,values){
 if(role==='dispatch')return compareDispatch(values).filter(x=>x.origin==='model').map(({value,old,new:next})=>({value,old,new:next}));
 if(role==='rotation'||role==='wake')return compare({rotation:role==='rotation'?values:[],wake:role==='wake'?values:[]});
 return values.map(value=>{
  const next={workFingerprint:'id',attemptedPasses:value,nextRotation:0,decision:'COMMITTED',wakeAtMs:null};
  return {value,old:oldReject(next,'id',value,2),new:newReject(next,'id',value,2)};
 });
}
export function baseline(role){return execute(role,baselines[role]);}
const pair=x=>JSON.stringify([x.decision??null,x.old,x.new]);
export function evaluate(role,values){
 const tested=execute(role,[...new Set(values)]);const known=new Set(baseline(role).map(pair));
 return {tested,differences:tested.filter(x=>x.old!==x.new),newOutcomePairs:[...new Set(tested.map(pair).filter(x=>!known.has(x)))]};
}
export function collect(dir,source){
 const suite=JSON.parse(readFileSync(new URL('./jit-tasks.json',import.meta.url),'utf8'));
 const expected=new Set(suite.models.flatMap(m=>Object.keys(suite.tasks).map(r=>m+'-'+r)));
 const rows=[];const seen=new Set();
 for(const name of readdirSync(dir).sort()){
  if(!name.startsWith('jit-'))continue;
  let r;try{r=JSON.parse(readFileSync(join(dir,name,'result.json'),'utf8'));}catch(e){if(e.code==='ENOENT')continue;throw e;}
  if(!expected.has(r.worker)||seen.has(r.worker)||r.worker!==r.model+'-'+r.role||r.source_sha!==source||r.target!==suite.target||r.target_head!==suite.head)throw Error('receipt identity mismatch');
  seen.add(r.worker);
  let values;try{values=parseValues(r.role,r.output,r.finish);}catch{rows.push({worker:r.worker,status:r.finish==='stop'?'INVALID':'INCOMPLETE'});continue;}
  rows.push({worker:r.worker,status:'EXECUTED',...evaluate(r.role,values)});
 }
 return {source,target:suite.target,fixtures:suite.fixtures,baseline:Object.fromEntries(Object.keys(suite.tasks).map(r=>[r,baseline(r)])),missing:[...expected].filter(x=>!seen.has(x)),rows};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(collect(process.argv[2],process.argv[3]),null,2));
