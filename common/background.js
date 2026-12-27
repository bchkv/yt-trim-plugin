'use strict'
const api = globalThis.browser || chrome
const host = 'local.yt_trim.export'
const popup = api.runtime.getURL('popup.html')
let active = null

function handoff(request) {
  return new Promise(resolve => {
    let port
    let done = false
    const end = response => {
      if (done) return
      done = true
      try {port?.disconnect()} catch {}
      resolve(response)
    }
    const missing = () => end({ok:false, missing:true, message:'Cannot reach the Mac helper. Run Install Helper.command and retry.'})
    try {
      port = api.runtime.connectNative(host)
      port.onMessage.addListener(r => end(r))
      port.onDisconnect.addListener(() => {
        void api.runtime.lastError
        missing()
      })
      port.postMessage(request)
    } catch {missing()}
  })
}
function videoID(url) {
  try {
    const u = new URL(url)
    if (!['https://www.youtube.com','https://m.youtube.com','https://youtube.com'].includes(u.origin)) return null
    if (u.pathname === '/watch') return u.searchParams.get('v')
    return u.pathname.match(/^\/(?:shorts|live)\/([A-Za-z0-9_-]{11})(?:\/|$)/)?.[1]
  } catch {return null}
}
function valid(cut) {
  return cut && typeof cut.video === 'string' && /^[A-Za-z0-9_-]{11}$/.test(cut.video) &&
    Number.isSafeInteger(cut.start) && Number.isSafeInteger(cut.end) &&
    cut.start >= 0 && cut.end > cut.start && cut.end <= 604800000
}
async function badge(text,color) {
  try {
    await api.action.setBadgeBackgroundColor({color})
    await api.action.setBadgeText({text})
  } catch {}
}
async function finish(tabId,cut,signedIn) {
  const request = {action:'export',video:cut.video,start:cut.start,end:cut.end,signedIn}
  const job = {tabId,cut}
  active = job
  try {
    await badge('…','#007B68')
    const result = await handoff(request)
    const update = {notice:result.message, good:!!result.ok}
    if (result.ok && result.name) update.last = result.name
    await api.storage.session.set(update)
    await badge(result.ok?'✓':'!',result.ok?'#007B68':'#B54726')
    try {await api.tabs.sendMessage(tabId,{type:'finished',result,cut})} catch {}
  } finally {active = null}
}
async function handle(q,from) {
  if (!q || from.id !== api.runtime.id) return {ok:false}
  const isPopup = from.url===popup
  if (isPopup && q.type === 'status') {
    const data=await api.storage.session.get(['last','notice','good'])
    return {ok:true,...data,active:active?.cut || null}
  }
  if (isPopup && q.type === 'health') return handoff({action:'check'})
  if (isPopup && q.type === 'recopy' && !active) {
    const {last}=await api.storage.session.get('last')
    if (!last) return {ok:false,message:'Export a clip first.'}
    return handoff({action:'copy',name:last})
  }
  if (isPopup && q.type === 'export' && valid(q.cut) && Number.isInteger(q.tabId)) {
    const tab=await api.tabs.get(q.tabId)
    if (!tab.active || videoID(tab.url)!==q.cut.video) return {ok:false,message:'Select the same YouTube tab and try again.'}
    if (active) return {ok:false,message:'An export is already running.'}
    void finish(q.tabId,q.cut,q.signedIn===true)
    return {ok:true}
  }
  if (q.type === 'quick' && from.frameId===0 && from.tab && valid(q.cut) && !active) {
    // Sender.url can refer to the first YouTube page before SPA navigation.
    const tab=await api.tabs.get(from.tab.id)
    if (!tab.active || videoID(tab.url)!==q.cut.video) return {ok:false,message:'Select the current YouTube video and try again.'}
    if (active) return {ok:false,message:'An export is already running.'}
    void finish(tab.id,q.cut,false)
    return {ok:true}
  }
  return {ok:false,message:active?'Finish the current export first.':'Select a YouTube video.'}
}
api.runtime.onMessage.addListener((q,from,reply)=>{
  handle(q,from).then(reply,()=>reply({ok:false,message:'Reload the YouTube tab and check site access.'}))
  return true
})
