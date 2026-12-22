// Local, same-origin, read-only-communication bridge. No generic proxy.
export const runtime = "nodejs"
const UI_ORIGIN = "http://127.0.0.1:3090"
const MIND_ORIGIN = "http://127.0.0.1:3091"
const ACTIONS = new Set(["state", "settings", "chat", "event", "reset"])
const REQUEST_LIMIT = 12288
const RESPONSE_LIMIT = 32768

function reply(error: string, status: number) {
  return Response.json({error}, {status, headers: {"Cache-Control":"no-store"}})
}

async function limitedText(body: ReadableStream<Uint8Array> | null, max: number) {
  if (!body) throw new Error("EMPTY_BODY")
  const reader = body.getReader()
  const decoder = new TextDecoder("utf-8", {fatal:true})
  let bytes=0, text=""
  try {
    while (true) {
      const {done,value}=await reader.read()
      if (done) break
      bytes+=value.byteLength
      if (bytes>max) throw new Error("BODY_SIZE")
      text+=decoder.decode(value,{stream:true})
    }
    return text+decoder.decode()
  } finally { await reader.cancel().catch(()=>undefined) }
}

export async function POST(request: Request) {
  if (request.headers.get("host") !== "127.0.0.1:3090" ||
      request.headers.get("origin") !== UI_ORIGIN)
    return reply("ORIGIN_OR_HOST",403)
  if (request.headers.get("content-type") !== "application/json")
    return reply("CONTENT_TYPE",400)
  let action: string, payload: Record<string, unknown>
  try {
    const body=JSON.parse(await limitedText(request.body,REQUEST_LIMIT))
    if (!body || typeof body!=="object" || Array.isArray(body) ||
        Object.keys(body).length!==2 || typeof body.action!=="string" ||
        !ACTIONS.has(body.action) || !body.payload || typeof body.payload!=="object" ||
        Array.isArray(body.payload)) return reply("ROUTE_OR_BODY",400)
    action=body.action
    payload=body.payload
  } catch { return reply("BODY",400) }
  try {
    // Fetch a fresh process token after restart. It never reaches the browser.
    const auth=await fetch(MIND_ORIGIN+"/bridge/token",{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(3000)})
    if (!auth.ok) return reply("MIND_OFFLINE",503)
    const {token}=JSON.parse(await limitedText(auth.body,1024))
    if (typeof token!=="string" || !/^[A-Za-z0-9_-]{43}$/.test(token)) return reply("MIND_AUTH",502)
    const result=await fetch(MIND_ORIGIN+"/api/"+action,{
      method:"POST",redirect:"error",cache:"no-store",signal:AbortSignal.timeout(35000),
      headers:{"Content-Type":"application/json","X-Ruiki-Token":token,Origin:MIND_ORIGIN},
      body:JSON.stringify(payload),
    })
    const data=JSON.parse(await limitedText(result.body,RESPONSE_LIMIT))
    // Fixed Mind routes return only structured non-executing JSON.
    if (!data || typeof data!=="object" || Array.isArray(data)) return reply("MIND_RESPONSE",502)
    return Response.json(data,{status:result.status,headers:{"Cache-Control":"no-store"}})
  } catch { return reply("MIND_OFFLINE",503) }
}
