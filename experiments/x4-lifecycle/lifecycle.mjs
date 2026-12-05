// X4 bounded trace induction and versioned lifecycle pilot. Run: node experiments/x4-lifecycle/lifecycle.mjs
// Synthetic trusted fixtures; finite candidate enumeration, not LLM learning.
function pilot(){
 const assert=(p,msg)=>{if(!p)throw Error(msg)};
 // A deliberately small trusted DSL. Inputs are integers, output is integer.
 const forms=[
  {id:"sum",cost:1,run:(a,b)=>a+b},
  {id:"difference",cost:1,run:(a,b)=>a-b},
  {id:"product",cost:1,run:(a,b)=>a*b},
  {id:"double_sum",cost:2,run:(a,b)=>2*(a+b)},
  {id:"sum_squares",cost:3,run:(a,b)=>a*a+b*b},
  {id:"square_sum",cost:2,run:(a,b)=>(a+b)*(a+b)}
 ];
 const ops=new Map(forms.map(f=>[f.id,f]));
 const trace=[{a:1,b:1,out:4},{a:2,b:0,out:4}];
 // Only training traces are available to the synthesizer. No eval oracle argument.
 function induce(examples){
  return forms.filter(f=>examples.every(t=>f.run(t.a,t.b)===t.out))
    .sort((a,b)=>a.cost-b.cost||a.id.localeCompare(b.id)).map(x=>({op:x.id,effect:"pure",version:2}));
 }
 // Deliberately ambiguous training traces: double_sum and square_sum both match.
 const proposals=induce(trace);
 // Oracle is defined outside the inducer; withheld from candidate selection.
 const acceptance=[{a:3,b:1,out:8},{a:0,b:0,out:0},{a:-3,b:1,out:-4},{a:7,b:2,out:18},{a:2,b:3,out:10}];
 const regression=[{a:1,b:1,out:4},{a:2,b:0,out:4}];
 const suites=[...acceptance,...regression];
 function check(c,tests){
  if(!c||c.effect!=="pure"||!ops.has(c.op)||!Number.isSafeInteger(c.version))return {ok:false,reason:"INVALID",passed:0,total:tests.length};
  const passed=tests.filter(t=>ops.get(c.op).run(t.a,t.b)===t.out).length;
  return {ok:passed===tests.length,reason:passed===tests.length?"PASS":"REGRESSION_OR_GENERALIZATION",passed,total:tests.length};
 }
 // Registry maintains immutable snapshots; compare expected current revision.
 let rev=1;
 const original=Object.freeze({op:"double_sum",effect:"pure",version:1});
 // Original library is a curated reference; no candidate can replace policy.
 const history=new Map([[rev,original]]),quarantine=new Map(),invalid=new Set();
 let active=1,nextId=2;
 function stage(c){const id=nextId++;quarantine.set(id,Object.freeze({...c}));return id;}
 function promote(id,expected,approval){
  if(expected!==rev)return "STALE";
  if(!approval)return "UNAPPROVED";
  const c=quarantine.get(id);if(!c)return "NOT_STAGED";
  if(c.version!==rev+1)return "VERSION";
  const e=check(c,suites);if(!e.ok)return e.reason;
  history.set(++rev,c);active=rev;quarantine.delete(id);return "PROMOTED";
 }
 function invalidateAndRollback(bad,fallback,expected){
  if(expected!==rev)return "STALE";
  if(bad!==active||bad===fallback||!history.has(fallback)||invalid.has(fallback))return "INVALID_ROLLBACK";
  if(!check(history.get(fallback),suites).ok)return "BAD_FALLBACK";
  invalid.add(bad);history.set(++rev,history.get(fallback));active=rev;return "ROLLED_BACK";
 }
 const tests=[];
 function test(name,actual,expected){tests.push({name,actual,expected,pass:JSON.stringify(actual)===JSON.stringify(expected)});}
 test("ambiguity",proposals.map(p=>p.op),["double_sum","square_sum"]);
 const bad=stage(proposals.find(p=>p.op==="square_sum"));
 const good=stage(proposals.find(p=>p.op==="double_sum"));
 const unsafe=stage({op:"shell",effect:"write",version:2});
 const badEval=check(quarantine.get(bad),suites),goodEval=check(quarantine.get(good),suites);
 test("ambiguous candidate rejected",promote(bad,1,true),"REGRESSION_OR_GENERALIZATION");
 test("unsafe candidate rejected",promote(unsafe,1,true),"INVALID");
 test("unapproved candidate rejected",promote(good,1,false),"UNAPPROVED");
 test("active unaffected",active,1);
 test("candidate promoted",promote(good,1,true),"PROMOTED");
 test("old revision retained",history.get(1),original);
 test("stale request rejected",promote(bad,1,true),"STALE");
 test("same id replay rejected",promote(good,2,true),"NOT_STAGED");
 test("rollback stale rejected",invalidateAndRollback(2,1,1),"STALE");
 test("rollback invalid target",invalidateAndRollback(2,99,2),"INVALID_ROLLBACK");
 // Simulated external revocation, not a newly discovered numerical regression.
 test("rollback after revocation",invalidateAndRollback(2,1,2),"ROLLED_BACK");
 test("rollback restores original",history.get(active),original);
 test("revoked revision recorded",invalid.has(2),true);
 test("revoked revision not reusable",invalidateAndRollback(3,2,3),"INVALID_ROLLBACK");
 test("post rollback oracle",check(history.get(active),suites).ok,true);
 assert(tests.every(t=>t.pass),"lifecycle test failed");
 return {trainingTraces:trace.length,candidateForms:forms.length,proposals:proposals.map(p=>p.op),acceptanceCases:acceptance.length,regressionCases:regression.length,badCandidate:badEval,goodCandidate:goodEval,lifecycleChecks:tests.length,lifecyclePassed:tests.filter(t=>t.pass).length,finalRegistryRevision:rev,revoked:[...invalid],tests};
}
console.log(JSON.stringify(pilot(),null,2));
