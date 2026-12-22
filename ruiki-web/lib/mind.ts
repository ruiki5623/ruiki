export type MindProfile = {
  tone:"adaptive"|"colleague"|"casual"
  register:"adaptive"|"toi-ong"|"toi-ban"|"minh-ban"
  detail:"brief"|"balanced"|"detailed"
  humor:"off"|"low"|"high"
  initiative:"quiet"|"adaptive"|"high"
  temperature:number
}
export type MindRole="social"|"technical"
export type MindState={profile:MindProfile;emotion:"off"|"semi"|"on";mood:string;endpoints:Record<MindRole,{model:string;port:number}>}
export type MindReply={role:MindRole;model:string;port:number;text:string;source:"model"|"host-clock"|"capability";usage:{total_tokens?:number}|null;executed:false}
const errors:Record<string,string>={
  MIND_OFFLINE:"Chưa kết nối Mind ở 3091. Kiểm tra tiến trình R29.",
  MODEL_BUSY:"Ruiki đang xử lý lượt khác.",
  TRANSPORT:"Chưa kết nối được model local.",
  HTTP_STATUS:"Model trả lỗi HTTP; kiểm tra endpoint.",
  MODEL_OUTPUT_LIMIT:"Model chạm giới hạn sinh token, có thể do chế độ thinking hoặc ngữ cảnh. Chưa có câu trả lời hoàn chỉnh.",
  MODEL_DEADLINE:"Model chưa phản hồi trong thời hạn.",
  REQUEST_SIZE:"Ngữ cảnh vượt giới hạn. Thử phiên mới.",
  RESPONSE_SCHEMA:"Model trả phản hồi không đúng định dạng.",
  ADAPTIVE_SCHEMA:"Model trả nội dung trống hoặc quá dài.",
  WORKSPACE_SESSION_LIMIT:"Đã đạt giới hạn phiên trong RAM. Khởi động lại Mind để giải phóng.",
  COMPANION_TEXT:"Nội dung phải dài từ 1 đến 2048 ký tự hợp lệ."
}
export function mindError(error:unknown){const code=error instanceof Error?error.message:"REQUEST_FAILED";return errors[code]??"Chưa có kết quả ("+code+")."}
export async function mindRequest<T>(action:string,payload:Record<string,unknown>={}):Promise<T>{
  const r=await fetch("/api/mind",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,payload}),cache:"no-store"})
  const data=await r.json()
  if(!r.ok)throw new Error(typeof data?.error==="string"?data.error:"REQUEST_FAILED")
  return data as T
}
