"use strict";
const el=id=>document.getElementById(id);
const token=document.querySelector('meta[name="ruiki-token"]').content;
const profileKeys=["tone","register","detail","humor","initiative","temperature"];
const moodLabels={calm:"Bình tĩnh",focused:"Tập trung",cheerful:"Phấn chấn",concerned:"Quan tâm"};
const errors={TRANSPORT:"Không kết nối được tới model local đã chọn.",HTTP_STATUS:"Model trả lỗi HTTP; kiểm tra tiến trình và alias model.",MODEL_DEADLINE:"Model chưa trả lời trong thời hạn. Chưa có kết quả.",MODEL_OUTPUT_LIMIT:"Model chạm giới hạn sinh token (có thể do thinking hoặc ngữ cảnh). Chưa có câu trả lời hoàn chỉnh.",MODEL_BUSY:"Đang có một yêu cầu khác được xử lý.",REQUEST_SIZE:"Ngữ cảnh vượt ngân sách. Hãy rút ngắn câu hỏi hoặc xóa hội thoại.",RESPONSE_SCHEMA:"Model trả cấu trúc không hợp lệ; chưa có câu trả lời.",ADAPTIVE_SCHEMA:"Câu trả lời vượt giới hạn hoặc trống.",MODEL_CANCELED:"Lượt xử lý đã bị hủy."};
let ready=false,busy=false,dirty=false;
function status(text,error=false){el("status").textContent=text;el("status").classList.toggle("error",error)}
function enabled(){for(const id of ["send","message","role","settings","reset","event","set-event"])el(id).disabled=!ready||busy;
  if(dirty)for(const id of ["send","reset","event","set-event"])el(id).disabled=true;
}
async function api(path,data){
  const response=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json","X-Ruiki-Token":token},body:JSON.stringify(data),cache:"no-store",credentials:"same-origin"});
  const result=await response.json();
  if(!response.ok)throw new Error(result.error||"REQUEST_FAILED");
  return result;
}
function renderState(s){
  dirty=false;
  for(const key of profileKeys)el(key).value=s.profile[key];
  el("emotion").value=s.emotion;
  el("temp-value").value=Number(s.profile.temperature).toFixed(2);
  el("mood").textContent=moodLabels[s.mood]||s.mood;
  el("endpoint").textContent="Giao tiếp: "+s.endpoints.social.model+" @ "+s.endpoints.social.port+
    " · Kỹ thuật: "+s.endpoints.technical.model+" @ "+s.endpoints.technical.port+
    " (cấu hình, chưa xác nhận model)";
}
function message(kind,text){
  el("empty")?.remove();
  const b=document.createElement("div");b.className="bubble "+kind;
  const tag=document.createElement("span");tag.className="label";tag.textContent=kind==="user"?"Bạn":kind==="error"?"Chưa có kết quả":"Ruiki";
  const body=document.createElement("div");body.textContent=text;b.append(tag,body);el("messages").append(b);
  while(el("messages").children.length>80)el("messages").firstElementChild.remove();
  el("messages").scrollTop=el("messages").scrollHeight;
}
function failure(e){return errors[e.message]||("Yêu cầu chưa hoàn thành ("+e.message+").")}
async function run(label,fn){
  if(!ready||busy)return;
  busy=true;enabled();status(label);
  try{await fn();status("Control Center sẵn sàng")}
  catch(e){status(failure(e),true)}
  finally{busy=false;enabled()}
}
el("temperature").addEventListener("input",()=>{el("temp-value").value=Number(el("temperature").value).toFixed(2)});
el("settings-form").addEventListener("input",()=>{dirty=true;enabled();status("Cấu hình chưa áp dụng")});
el("message").addEventListener("input",()=>{el("count").textContent=el("message").value.length+" / 2048"});
el("settings-form").addEventListener("submit",e=>{e.preventDefault();run("Đang áp dụng…",async()=>{
  const profile=Object.fromEntries(profileKeys.map(key=>[key,key==="temperature"?Number(el(key).value):el(key).value]));
  renderState(await api("settings",{profile,emotion:el("emotion").value}));
})});
el("chat-form").addEventListener("submit",e=>{e.preventDefault();const task=el("message").value;if(!task.trim()||busy||dirty||!ready)return;
  run("Ruiki đang trả lời…",async()=>{
    message("user",task);const start=performance.now();
    let r;try{r=await api("chat",{text:task,role:el("role").value})}
    catch(e){message("error",failure(e));throw e}
    message("assistant",r.text);el("message").value="";el("count").textContent="0 / 2048";
    const elapsed=((performance.now()-start)/1000).toFixed(2);
    el("meter").textContent=r.model+" @ "+r.port+" · "+elapsed+" s · "+(r.usage?.total_tokens??"—")+" token tổng (model báo cáo) · không thực thi";
    renderState(await api("state",{}))
  })
});
el("message").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();el("chat-form").requestSubmit()}});
el("set-event").addEventListener("click",()=>run("Đang đặt trạng thái…",async()=>renderState(await api("event",{event:el("event").value}))));
el("reset").addEventListener("click",()=>{if(!confirm("Xóa toàn bộ hội thoại, trạng thái và dữ kiện phiên?"))return;run("Đang xóa…",async()=>{
  renderState(await api("reset",{}));el("messages").replaceChildren();el("meter").textContent="Đã xóa phiên. Cấu hình cách nói được giữ.";el("message").value="";el("count").textContent="0 / 2048";
})});
(async()=>{try{renderState(await api("state",{}));ready=true;status("Control Center sẵn sàng · model chưa kiểm tra")}catch(e){status(failure(e),true)}finally{enabled()}})();
