(() => {
  'use strict'
  const api=globalThis.browser || chrome
  let start=null, range=null, banner, timer
  function notify(message,kind='normal',ttl=3600) {
    clearTimeout(timer)
    banner?.remove()
    banner=document.createElement('div')
    banner.dataset.ytTrim='status'
    banner.setAttribute('aria-label',message)
    banner.setAttribute('role','status')
    banner.style.cssText='all:initial;position:fixed;z-index:2147483647;top:24px;right:24px;pointer-events:none;display:block'
    const note=document.createElement('div')
    note.textContent=message
    const bg=kind==='error'?'#902E24':kind==='good'?'#006453':'#112C2D'
    note.style.cssText='max-width:min(390px,80vw);border-radius:14px;padding:13px 18px;font:600 14px/1.5 system-ui;color:#fff;background:'+bg+';box-shadow:0 6px 24px #0005;border:1px solid #fff3'
    banner.attachShadow({mode:'closed'}).append(note)
    ;(document.fullscreenElement || document.body).append(banner)
    timer=setTimeout(()=>banner?.remove(),ttl)
  }
  function time(ms) {
    const sec=Math.floor(ms/1000)
    return [Math.floor(sec/3600), Math.floor(sec/60)%60, sec%60].map(n=>String(n).padStart(2,'0')).join(':')
  }
  function current() {
    const u=new URL(location.href)
    const video=u.pathname==='/watch'?u.searchParams.get('v'):u.pathname.match(/^\/(?:shorts|live)\/([A-Za-z0-9_-]{11})(?:\/|$)/)?.[1]
    if (!video || !/^[A-Za-z0-9_-]{11}$/.test(video)) throw Error('Open a video on YouTube.')
    const player=(u.pathname.startsWith('/shorts/') && document.querySelector('ytd-reel-video-renderer[is-active] video')) ||
      document.querySelector('#movie_player video.html5-main-video') || document.querySelector('video.html5-main-video')
    const blocked=document.querySelector('yt-playability-error-supported-renderers#error-screen,.ytp-error-content-wrap')
    if (blocked?.clientWidth && blocked.innerText?.trim()) throw Error('YouTube is blocking playback. Resolve the notice in the video player first.')
    if (!player || !Number.isFinite(player.currentTime) || !Number.isFinite(player.duration) || player.readyState<1 || player.seeking) throw Error('Wait for a recorded video to load or finish seeking.')
    if (player.closest('.ad-showing,.ad-interrupting')) throw Error('Wait for the ad to finish.')
    if ((start && start.video!==video) || (range && range.video!==video)) {start=null;range=null}
    return {video,ms:Math.round(player.currentTime*1000),total:Math.round(player.duration*1000)}
  }
  function reset() {start=null;range=null}
  function mark() {
    const t=current()
    if (!start) {
      start={video:t.video,ms:t.ms}
      range=null
      notify('Start  '+time(t.ms)+'   ·   Seek ahead and press ⌥S')
      return {first:true}
    }
    if (t.ms<=start.ms) throw Error('Choose an end after '+time(start.ms)+' or press Esc to reset.')
    range={video:t.video,start:start.ms,end:t.ms}
    start=null
    return {cut:range}
  }
  async function key(e) {
    if (!e.isTrusted || e.repeat || e.isComposing || e.ctrlKey || e.metaKey || e.shiftKey) return
    if (e.target?.closest?.('input,textarea,select,[contenteditable="true"],[role="textbox"]') || e.target?.isContentEditable) return
    if (e.key==='Escape' && start) {reset();notify('Start cleared');return}
    if (!e.altKey || e.code!=='KeyS') return
    if (!['/watch','/live','/shorts'].some(p=>location.pathname===p || location.pathname.startsWith(p+'/'))) return
    e.preventDefault()
    e.stopImmediatePropagation()
    try {
      const {cut}=mark()
      if (!cut) return
      notify('Exporting MP4   ·   '+time(cut.start)+' – '+time(cut.end))
      const answer=await api.runtime.sendMessage({type:'quick',cut})
      if (!answer?.ok) notify(answer?.message || 'Check YT Trim in the toolbar.','error')
    } catch(err) {notify(err.message || 'Reload this YouTube tab.','error')}
  }
  api.runtime.onMessage.addListener((req,sender,reply)=>{
    if (sender.id !== api.runtime.id) return false
    try {
      if (req.type==='finished') {
        notify(req.result.message,req.result.ok?'good':'error',req.result.ok?5000:7600)
        reply({ok:true})
      } else if (req.type==='read') {
        reply({ok:true,...current(),mark:start?.ms??null,range})
      } else if (req.type==='reset') {
        reset();reply({ok:true})
      } else if (req.type==='manual') {
        const video=current().video
        if (video===req.cut.video) {start=null;range=req.cut}
        reply({ok:true})
      } else if (req.type==='mark') {reply({ok:true,...mark()})}
    } catch(err) {reply({ok:false,message:err.message})}
    return false
  })
  window.addEventListener('keydown',key,true)
  window.addEventListener('yt-navigate-finish',()=>{
    try {current()} catch {}
  })
})()
