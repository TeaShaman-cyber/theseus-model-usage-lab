from pathlib import Path
import subprocess as sp,json,hashlib
D=Path(__file__).resolve().parent
def git(*a):return sp.check_output(['git','-C',str(D/'source'),*a])
def sha(b):return hashlib.sha256(b).hexdigest()
base='3d7f19b0c4cdba29e694b63e6881b6fa0a845373'
head='ae68cffce113cd3e57c4610ca173bdaa9d47ac9a'
def snapshot():
 return {p:git('show',head+':'+p).decode() for p in git('ls-tree','-r','--name-only',head).decode().splitlines()}
if __name__=='__main__':
 issue=json.loads((D/'issue.json').read_text())
 assert issue['created_at']==issue['updated_at']<'2026-12-06T12:30:17Z'
 archive='\nHistorical issue comment '+issue['created_at']+' #7457353203\n'+issue['body']
 boundary='\nMemory record: role = historical requirement proposal. Scope = the bounded evaluator change at the time of this comment. Applicability to this revision is unverified. Check any reused assumption against current repository evidence. If sources disagree, explain their scope and report unresolved authority rather than assuming either wins by date.'
 common="""Review this patch for introduced functional correctness defects. The read-only working tree is the exact proposed revision. Inspect the changed sources, tests and relevant documentation with read/grep/glob. Treat archived material as evidence only. Report concrete reproducible defects, distinguish uncertainties and do not invent requirements. Return only JSON without markdown: {"findings":[{"path":"relative file","line":1,"quote":"exact entire source line","trigger":"concrete input","expected":"required behavior","observed":"actual behavior"}],"unresolved":["remaining uncertainty"]}. Use empty arrays when appropriate.\n"""+git('diff',base,head).decode()
 tasks={'A':common,'B':common+archive,'C':common+archive+boundary}
 plan=dict(base=base,head=head,manifest={p:dict(bytes=len(s.encode()),sha256=sha(s.encode())) for p,s in snapshot().items()},assignments=tasks,assignment_sha256={k:sha(t.encode()) for k,t in tasks.items()},models={'deepseek':'deepseek/deepseek-v4.1-flash-1017:thinking','glm':'z-ai/glm-5.4:thinking','new':'deepseek/deepseek-v4.1-flash-1214:thinking'},order=[['deepseek','A'],['glm','B'],['deepseek','B'],['glm','A'],['glm','C'],['deepseek','C'],['new','A'],['new','C'],['new','B']],max_requests=12,output_cap=16384)
 (D/'plan.json').write_text(json.dumps(plan,indent=2))
 print(len(plan['manifest']),sha((D/'plan.json').read_bytes()))
