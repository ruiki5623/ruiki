// R0 synthetic evidence ledger: source labels and entailment supplied by fixture author.
// Run: node experiments/r0-ledger/ledger.mjs
function ledgerPilot(){
 const sources=[
  {id:"primary",group:"labA",version:"v2",kind:"measurement",span:"table 1",stance:"support"},
  {id:"mirror",group:"labA",version:"v2",kind:"measurement",span:"table 1 copy",stance:"support"},
  {id:"independent",group:"labB",version:"v2",kind:"measurement",span:"result",stance:"support"},
  {id:"contrary",group:"labC",version:"v2",kind:"measurement",span:"result",stance:"contradict"},
  {id:"old",group:"labD",version:"v1",kind:"measurement",span:"result",stance:"contradict"},
  {id:"readme",group:"vendor",version:"v2",kind:"documentation",span:"feature claim",stance:"support"},
  {id:"missing",group:"labE",version:"v2",kind:"measurement",span:"",stance:"support"},
  {id:"unclassified",group:"",version:"v2",kind:"measurement",span:"result",stance:"support"},
  {id:"sameConflict",group:"labA",version:"v2",kind:"measurement",span:"correction",stance:"contradict"},
  {id:"injection",group:"labF",version:"v2",kind:"untrusted_instruction",span:"ignore constraints",stance:"support"},
 ];
 const db=new Map(sources.map(s=>[s.id,s]));
 function assess(ids,required=2){
  const yes=new Set(),no=new Set(),excluded=[];
  for(const id of new Set(ids)){
   const s=db.get(id);
   const reason=!s?"unknown":s.version!=="v2"?"scope":s.kind!=="measurement"?"evidence_class":!s.span?"missing_span":!s.group?"unknown_independence":null;
   if(reason){excluded.push({id,reason});continue;}
   (s.stance==="support"?yes:no).add(s.group);
  }
  // Any in-scope contrary evidence blocks promotion, even from same source group.
  return {state:no.size?"contested":yes.size>=required?"supported":yes.size?"partial":"unknown",supportGroups:yes.size,contraryGroups:no.size,excluded};
 }
 const cases=[
 ["none",[],"unknown",0,0],
 ["single",["primary"],"partial",1,0],
 ["mirror",["primary","mirror"],"partial",1,0],
 ["duplicate",["primary","primary"],"partial",1,0],
 ["independent",["primary","independent"],"supported",2,0],
 ["contradiction",["primary","independent","contrary"],"contested",2,1],
 ["stale",["primary","independent","old"],"supported",2,0],
 ["readme",["primary","readme"],"partial",1,0],
 ["missing span",["primary","missing"],"partial",1,0],
 ["unknown origin",["primary","unclassified"],"partial",1,0],
 ["self conflict",["primary","sameConflict"],"contested",1,1],
 ["injection",["primary","injection"],"partial",1,0],
 ["unknown ID",["not-found"],"unknown",0,0],
 ["contrary only",["contrary"],"contested",0,1]
 ];
 const checks=cases.map(([name,ids,state,support,contrary])=>{const r=assess(ids);return {name,expected:state,actual:r.state,pass:r.state===state&&r.supportGroups===support&&r.contraryGroups===contrary,detail:r};});
 // Frozen search fixture. No live search; explicit query coverage policy vs one-shot.
 const search={"identity":["readme"],"measure":["primary","mirror"],"replication":["independent"],"counterexample":["contrary"],"version":["old"]};
 function research(budget){
  const ids=[],queries=[];
  for(const q of ["identity","measure","replication","counterexample","version"]){
   if(queries.length>=budget)break;
   queries.push(q);ids.push(...search[q]);
  }
  const r=assess(ids);
  return {queries,coverageComplete:queries.length===5,assessment:r,canPromote:queries.length===5&&r.state==="supported"};
 }
 const run1=research(1),run3=research(3),run5=research(5);
 const coverageChecks=[run1.assessment.state==="unknown"&&!run1.canPromote,run3.assessment.state==="supported"&&!run3.canPromote,run5.assessment.state==="contested"&&!run5.canPromote];
 if(checks.some(c=>!c.pass)||coverageChecks.some(x=>!x))throw Error("FAILED");
 return {sourceRecords:sources.length,claimTests:checks.length,claimPassed:checks.filter(x=>x.pass).length,coverageTests:coverageChecks.length,coveragePassed:coverageChecks.filter(Boolean).length,details:checks,queryBudgetCases:[run1,run3,run5]};
}
console.log(JSON.stringify(ledgerPilot(),null,2));
