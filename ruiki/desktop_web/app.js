"use strict";
const $ = id => document.getElementById(id);
const token=document.querySelector('meta[name="ruiki-token"]').content;
let selected=null, attached=null;
async function api(action,data={}){
  const r=await fetch("/api/"+action,{method:"POST",headers:{"Content-Type":"application/json","X-Ruiki-Token":token},body:JSON.stringify(data)});
  const j=await r.json(); if(!r.ok) throw Error(j.error||"HTTP "+r.status); return j.result;
}
function write(id,v){$(id).textContent=typeof v==="string"?v:JSON.stringify(v,null,2)}
function on(id,fn,err="libmsg"){$(id).addEventListener("click",async()=>{const btn=$(id);btn.disabled=true;try{await fn()}catch(e){write(err,"Lỗi: "+e.message)}finally{btn.disabled=false}})}
function append(role,s){const el=document.createElement("div");el.className="entry";el.textContent=role+": "+s;$("chatlog").append(el);$("chatlog").scrollTop=$("chatlog").scrollHeight}
function clearctx(){attached=null;write("ctx","")}
function show(row){selected={id:row.id,rev:row.rev};$("title").value=row.title;$("body").value=row.body;$("kind").value=row.kind;write("libmsg","Phiên bản "+row.rev);$("versions").replaceChildren()}
async function render(rows){$("items").replaceChildren();for(const row of rows){const d=document.createElement("div");d.className="entry";const b=document.createElement("button");b.textContent=row.title+" · v"+row.rev+" · "+row.kind;b.onclick=async()=>{try{show(await api("get",{id:row.id}))}catch(e){write("libmsg",e.message)}};d.append(b);if(row.snippet){const s=document.createElement("small");s.textContent=row.snippet;d.append(s)}$("items").append(d)}if(!rows.length)write("items","Không có kết quả")}
async function list(){await render(await api("list"))}
function fresh(){selected=null;$("title").value="";$("body").value="";$("kind").value="note";$("versions").replaceChildren();write("libmsg","Ghi chú mới")}
on("new",fresh);on("list",list);on("search",async()=>render(await api("search",{query:$("query").value})));
on("save",async()=>{const r=await api("save",{id:selected?.id||"",expected:selected?.rev||0,title:$("title").value,body:$("body").value,kind:$("kind").value});show(r);await list()});
on("delete",async()=>{if(!selected||!confirm("Thu hồi phiên bản hiện hành? Lịch sử vẫn được giữ."))return;await api("delete",{id:selected.id,expected:selected.rev});fresh();clearctx();await list()});
on("history",async()=>{if(!selected)throw Error("Chọn tài liệu đã lưu");const rows=await api("history",{id:selected.id});$("versions").replaceChildren();for(const r of rows){const b=document.createElement("button");b.textContent="v"+r.rev+(r.deleted?" · Thu hồi":"");b.onclick=async()=>{try{const old=await api("revision",{id:r.id,rev:r.rev});write("libmsg",JSON.stringify(old,null,2))}catch(e){write("libmsg",e.message)}};$("versions").append(b)}});
$("file").onchange=async()=>{try{const f=$("file").files[0];if(!f)return;if(f.size>65536)throw Error("Tệp vượt 64 KiB");const content=new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer());fresh();$("title").value=f.name;$("kind").value="document";$("body").value=content;write("libmsg","Xem lại nội dung rồi bấm Lưu; chưa nhập vào model.")}catch(e){write("libmsg",e.message)}finally{$("file").value=""}};
on("attach",async()=>{if(!selected)throw Error("Chọn phiên bản đã lưu");const c=await api("context",{id:selected.id,rev:selected.rev});if(confirm("Cho phép gửi đoạn trích này tới model LOCAL ở lượt kế tiếp?\n\n"+c.title+" v"+c.revision+"\n"+c.excerpt+(c.truncated?"\n[Đã cắt]":""))){attached={id:c.id,rev:c.revision};write("ctx","Đính kèm: "+c.title+" v"+c.revision+" (chỉ một lượt)")}});
on("clearctx",clearctx);
on("send",async()=>{const text=$("chattext").value.trim();if(!text)return;const context=attached;clearctx();append("Bạn",text);$("chattext").value="";try{const r=await api("chat",{text,context});append("Ruiki · chưa kiểm chứng",r.text+(r.truncated?"\n[Output bị cắt]":""))}catch(e){append("Lỗi",e.message)}},"chatlog");
on("reset",async()=>{await api("reset");$("chatlog").replaceChildren();clearctx()},"chatlog");
const labels={subnet:["CIDR",""],rpm:["Tần số (Hz)","Xung/vòng"],scale:["Chiều dài (mm)","Hệ số"],ohm:["Dòng (A)","Điện trở (Ω)"],current:["Điện áp (V)","Điện trở (Ω)"],resistance:["Điện áp (V)","Dòng (A)"],power:["Điện áp (V)","Dòng (A)"],transfer:["Dung lượng (GB)","Tốc độ (Mbit/s)"]};
function labelsUpdate(){const t=$("tool").value;const [a,b]=labels[t];$("alabel").firstChild.nodeValue=a;$("blabel").firstChild.nodeValue=b;$("blabel").hidden=!b;$("confirm").checked=false;$("a").value=t==="subnet"?"192.168.1.10/24":"";$("b").value=""}
$("tool").onchange=labelsUpdate;labelsUpdate();
on("calc",async()=>{const tool=$("tool").value;const a=$("a").value.trim(),b=$("b").value.trim();if(!a||(tool!=="subnet"&&!b))throw Error("Thiếu tham số");write("calcresult",await api("calculate",{tool,a:tool==="subnet"?a:Number(a),b:tool==="subnet"?0:Number(b),confirm:$("confirm").checked}))},"calcresult");
async function status(){const s=await api("status");write("sysresult",s);write("status",s.version+" · "+s.model)}
on("sys",status,"sysresult");
for(const b of document.querySelectorAll("[data-app]"))b.onclick=async()=>{if(confirm("Mở "+b.dataset.app+" trên máy này?"))try{write("sysresult",await api("open",{app:b.dataset.app,confirm:true}))}catch(e){write("sysresult",e.message)}};
status().catch(e=>write("status",e.message));list().catch(e=>write("libmsg",e.message));
