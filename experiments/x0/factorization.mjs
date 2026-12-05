// Ruiki X0 structural factorization smoke test. Run: node experiments/x0/factorization.mjs
// Synthetic, deliberately repetitive fixture. No claim of semantic transfer or LLM performance.
function pilot() {
  // Synthetic research fixture only; no I/O effects, models, or imported code.
  const defs=[
    {family:"scale",body:["validate_same_dimension","normalize_units","check_reference_nonzero","compute_dimensionless_ratio","apply_ratio_to_target","verify_inverse_and_uncertainty"],domains:[["drawing","projected_reference"],["CAD","physical_reference"],["photography","camera_calibrated"],["mechanics","tolerance_known"]]},
    {family:"contrast",body:["validate_color_profile","decode_transfer_function","convert_to_linear_color","compute_relative_luminance","compute_contrast_ratio","verify_output_range"],domains:[["UI","sRGB_profile"],["rendering","display_transform_known"],["photography","camera_profile_known"],["print","proof_profile_known"]]},
    {family:"feedback",body:["observe_measured_state","compare_with_target","check_allowed_action","choose_bounded_action","observe_response","verify_stop_condition"],domains:[["software","test_oracle_available"],["fan_simulation","tachometer_valid"],["robot_simulation","state_observable"],["agent_evaluation","independent_oracle_available"]]}
  ];
  const flat=defs.flatMap(d=>d.domains.map(([domain,guard])=>({id:d.family+"."+domain,domain,guard,effects:"none",body:d.body.slice()})));
  const library={},lookup=new Map(),records=[];
  for(const {body,...meta} of flat){const key=JSON.stringify(body);if(!lookup.has(key)){const id="p"+lookup.size;lookup.set(key,id);library[id]=body;}records.push({...meta,ref:lookup.get(key)});}
  const factored={library,records};
  const restored=records.map(({ref,...meta})=>({...meta,body:library[ref]}));
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const exact=restored.filter((x,i)=>equal(x,flat[i])).length;
  const allowed=(skill,context)=>skill.effects==="none" && context[skill.guard]===true;
  const tests=restored.flatMap((skill,i)=>[{id:skill.id+".valid",pass:allowed(skill,{[flat[i].guard]:true})},{id:skill.id+".missing",pass:!allowed(skill,{})},{id:skill.id+".false",pass:!allowed(skill,{[flat[i].guard]:false})}]);
  // Deliberately overgeneralized negative control: discard the domain guard.
  const unsafeAllowed=(skill,context)=>skill.effects==="none";
  const negativeFalseAccepts=flat.filter(s=>unsafeAllowed(s,{})).length;
  // UTF-8 bytes: fixture is ASCII, so string length exactly equals UTF-8 bytes.
  const flatBytes=JSON.stringify(flat).length, factoredBytes=JSON.stringify(factored).length;
  // Include common invariants in both forms. No token, latency, or model claims.
  const result={skills:flat.length,uniqueBodies:Object.keys(library).length,flatBytes,factoredBytes,reductionPercent:Number((100*(1-factoredBytes/flatBytes)).toFixed(2)),exactReconstruction:exact,guardChecks:tests.length,guardChecksPassed:tests.filter(t=>t.pass).length,negativeControlFalseAccepts:negativeFalseAccepts};
  if(exact!==flat.length||tests.some(t=>!t.pass)||negativeFalseAccepts!==flat.length)throw Error("fixture failure");
  return result;
}
console.log(JSON.stringify(pilot(), null, 2));
