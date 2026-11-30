// Fixed source slices from Dreaming Worker PR 144, base fee6934 and head 91dbca8.
export function oldReject(next, fingerprint, used, remaining) {
 const entry={workFingerprint:fingerprint}, budget=remaining, before=0, result=(x)=>x;
if(next.workFingerprint!==entry.workFingerprint||next.attemptedPasses!==used
        ||!Number.isSafeInteger(next.nextRotation)||next.nextRotation<0
        ||(next.decision==='DEFERRED'?(next.wakeAtMs===null||!Number.isSafeInteger(next.wakeAtMs)||next.wakeAtMs<0)
          :next.wakeAtMs!==null)||
        // Stryker disable next-line ConditionalExpression, ArithmeticOperator: the synchronous bounded counter ensures used <= budget - before; retain the explicit bound (#104).
        used>budget-before)return result('STORAGE_UNKNOWN');
 return null;
}
type PooledOutcome = any;
function validPooledSummary(next: PooledOutcome, fingerprint: string, used: number, remaining: number) {
  return !(next.workFingerprint!==fingerprint||next.attemptedPasses!==used
        ||!Number.isSafeInteger(next.nextRotation)||next.nextRotation<0
        ||(next.decision==='DEFERRED'?(next.wakeAtMs===null||!Number.isSafeInteger(next.wakeAtMs)||next.wakeAtMs<0)
          :next.wakeAtMs!==null)||
        // Stryker disable next-line ConditionalExpression, ArithmeticOperator: the synchronous bounded counter ensures used <= budget - before; retain the explicit bound (#104).
        used>remaining);
}
export function newReject(next, fingerprint, used, remaining) {
 return validPooledSummary(next,fingerprint,used,remaining)?null:"STORAGE_UNKNOWN";
}
