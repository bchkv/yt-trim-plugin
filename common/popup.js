'use strict'
const api=globalThis.browser || chrome
const $=id=>document.getElementById(id)
const bg=q=>api.runtime.sendMessage(q)
let tab, info, working=false, last=false, started=false, helper=false, interval
const inTab=q=>api.tabs.sendMessage(tab.id,q)
function fmt(ms) {
  const s=Math.floor(ms/1000)
  return [Math.floor(s/3600),Math.floor(s/60)%60,s%60].map(n=>String(n).padStart(2,'0')).join(':')+(ms%1000?'.'+String(ms%1000).padStart(3,'0'):'')
}
function parse(raw) {
  const value=raw.trim().replace(',','.')
  if (!/^([0-9]+:){0,2}[0-9]+(\.[0-9]{1,3})?$/.test(value)) return null
  let sum=0
  for (const [i,v] of value.split(':').entries()) {
    if (i && +v>=60) return null
    sum=60*sum+Number(v)
  }
  return Math.round(sum*1000)
}
function selection() {
  const a=parse($('start').value),b=parse($('end').value)
  return info && a!==null && b!==null && b>a && b<=info.total+100 ? {video:info.video,start:a,end:b}:null
}
function show(message,err=false) {
  $('status').textContent=message
  $('status').className=err?'error':''
}
function render() {
  const clip=selection()
  $('duration').textContent=clip?fmt(clip.end-clip.start):'—'
  $('mark').textContent=started?'Mark end & copy   ⌥S':'Mark start   ⌥S'
  $('export').textContent=working?'Exporting…':'Export & copy MP4'
  $('export').disabled=$('private').disabled=working || !clip || !helper
  $('mark').disabled=working || !info || !helper
  $('start').disabled=$('end').disabled=$('clear').disabled=working || !info
  $('copy').disabled=working || !last || !helper
}
async function status(initial=false) {
  const s=await bg({type:'status'})
  const done=working && !s.active
  working=!!s.active
  last=!!s.last
  if (working) show('Exporting the selected range. You can close this panel.')
  else if (done || (initial && !started && info && s.notice)) show(s.notice || 'Ready.',!s.good)
  if (working && !interval) interval=setInterval(()=>status().catch(()=>{}),700)
  if (!working && interval) { clearInterval(interval);interval=null }
  render()
}
async function loadTab() {
  const data=await inTab({type:'read'})
  if (!data?.ok) {show(data?.message || 'Reload the YouTube tab and try again.',true);return}
  info=data
  started=data.mark!==null
  $('start').value=started?fmt(data.mark):data.range?fmt(data.range.start):''
  $('end').value=data.range?fmt(data.range.end):''
  show(started?'Seek to the end and press ⌥S. Esc clears the start.':'Press ⌥S to mark the start, skip ahead, then press ⌥S to export. You can also type times here.')
  render()
}
function problem(e) {show(e?.message || 'Reload YouTube and try again.',true)}
async function launch(cut,signedIn) {
  if (!cut || working) return
  working=true
  render()
  try {
    const r=await bg({type:'export',tabId:tab.id,cut,signedIn})
    if (!r?.ok) {working=false;render();show(r?.message || 'Export unavailable.',true);return}
    started=false
    await inTab({type:'manual',cut})
    await status()
  } catch(e) {working=false;render();problem(e)}
}
$('mark').onclick=async () => {
  try {
    const r=await inTab({type:'mark'})
    if (!r?.ok) return show(r?.message || 'Try again after the video loads.',true)
    await loadTab()
    if (r.cut) await launch(r.cut,false)
  } catch(e) {problem(e)}
}
$('clear').onclick=async () => {
  try {await inTab({type:'reset'});await loadTab()} catch(e){problem(e)}
}
$('export').onclick=()=>launch(selection(),false)
$('private').onclick=()=>launch(selection(),true)
$('copy').onclick=async () => {
  try {const r=await bg({type:'recopy'});show(r.message,!r.ok)} catch(e){problem(e)}
}
for(const input of [$('start'),$('end')]){
  input.oninput=()=>{
    render()
    if (selection()) show('Ready to export. Use sign-in only for an authorized private video.')
    else show('Set the start and end within the video. Use seconds or HH:MM:SS.')
  }
  input.onkeydown=e=>{if(e.key==='Enter' && !$('export').disabled) $('export').click()}
}
async function init() {
  const check=bg({type:'health'}).catch(()=>null)
  ;[tab]=await api.tabs.query({currentWindow:true,active:true})
  try {await loadTab()} catch {show('Open or reload a YouTube video. In Firefox, allow YT Trim to run on youtube.com.')}
  await status(true)
  const r=await check
  helper=!!r?.ok
  $('health').textContent=helper?'●  Ready':'Setup needed'
  $('health').className=helper?'good':'error'
  if (!helper) show(r?.message || 'Run Install Helper.command once on your Mac.',true)
  render()
}
init().catch(problem)
