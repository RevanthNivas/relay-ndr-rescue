const $=id=>document.getElementById(id);
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const reasons={CUSTOMER_NOT_REACHABLE:'Customer unreachable',ADDRESS_ISSUE:'Address issue',CUSTOMER_REFUSED:'Delivery refused',COD_NOT_READY:'Cash unavailable',FUTURE_DELIVERY_REQUESTED:'Later delivery requested'};
const langs={hi:'Hindi',en:'English',ta:'Tamil',hinglish:'Hinglish'};
const states={active:'Active',human:'Needs desk',resolved:'Resolved',closed:'Closed',blocked:'Opted out'};
const results={prepaid:'Payment link sent · payment pending',reattempt:'Re-attempt scheduled',address_update:'Address updated',rto:'Return confirmed',opt_out:'Messaging stopped',close_politely:'Chat closed',desk_closed:'Closed by desk',no_reply:'No response'};
const tag=s=>'<span class="tag '+esc(s.state)+'">'+esc(states[s.state])+'</span>';
const clock=x=>new Date(x*1000).toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit',timeZone:'Asia/Kolkata'});
const stamp=x=>new Date(x*1000).toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'Asia/Kolkata'})+' · '+clock(x);
let cid='', items=[], timeline=false, errorTimer, polling=false, snapshot='';
const client=location.pathname==='/chat';
function error(msg){
  $('error').textContent=msg;$('error').hidden=false;
  clearTimeout(errorTimer); errorTimer=setTimeout(()=>$('error').hidden=true,5000);
}
async function api(path,data){
  const headers={'Content-Type':'application/json'};
  if(!client && sessionStorage.ops) headers.Authorization='Bearer '+sessionStorage.ops;
  const res=await fetch('/api/'+path,{headers,method:data?'POST':'GET',body:data?JSON.stringify(data):undefined,cache:'no-store'});
  if(res.status===401&&!client){
    $('signin').hidden=false;$('desk').hidden=true;sessionStorage.removeItem('ops');
    throw Error('Enter the operations token to continue.');
  }
  const result=await res.json();
  if(!res.ok)throw Error(result.detail||'Unable to load this conversation.');
  return result;
}
const icons=[
  'M3 3h18v13H9l-6 5z M7 8h10M7 12h6',
  'M22 11v1a10 10 0 1 1-5-9M22 4 12 14l-3-3',
  'M2 17 9 10l4 4 9-10M15 4h7v7',
  'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2'
];
function metrics(m){
  const reply=items.filter(s=>s.replied).length;
  const duration=m.median==null?'—':m.median>=3600?(m.median/3600).toFixed(1)+' h':m.median<60?Math.round(m.median)+' s':Math.round(m.median/60)+' min';
  $('metrics').innerHTML=[['Contacted',m.contacted,reply+' replied'+(m.measured?' · '+m.within+' within 30 min':'')],['Resolved',m.resolved,items.filter(s=>s.state==='human').length+' need desk review'],['Rescue rate',m.percent+'%',m.rescued+' of '+m.contacted+' with a recovery action'],['Median resolution',duration,'From first chat to TMS update']].map(([label,val,caption],i)=>
  '<div class="metric '+(i===2?'best':'')+'"><b>'+label+'</b><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[i]+'"/></svg><strong>'+val+'</strong><span>'+caption+'</span></div>').join('');
  $('cost').textContent=m.cost?'₹'+m.cost+' per recovery action':'';
}
let promoted=[], queuedRefresh=false, samples=false;
function matches(rows){
  const q=$('search').value.toLowerCase().trim(),f=$('filter').value;
  return rows.filter(s=>(!f||s.state===f)&&[s.awb,s.brand,reasons[s.reason],langs[s.lang]].join(' ').toLowerCase().includes(q));
}
function list(){
  const byId=new Map(items.map(s=>[s.id,s]));
  const top=promoted.map(id=>byId.get(id)).filter(Boolean);
  const visible=matches([...top,...items.filter(s=>!promoted.includes(s.id))]);
  if(!visible.some(s=>s.id===cid))cid=visible[0]?.id||'';
  $('count').textContent=visible.length;
  $('cases').innerHTML=visible.map(s=>'<button data-id="'+esc(s.id)+'" class="case '+(s.id===cid?'active':'')+'"><div class="row"><strong>'+esc(s.brand)+(samples?' · Demo':'')+'</strong>'+tag(s)+'</div><p>'+esc(reasons[s.reason]||s.reason)+'</p><div class="row meta"><span>'+esc(s.awb)+' &nbsp; · &nbsp; '+esc(langs[s.lang])+'</span>'+clock(s.updated)+'</div></button>').join('')||'<div class="empty">No matching shipments</div>';
  $('tabs').hidden=!cid;
  if(!cid){
    $('actions').dataset.last='';
    $('info').innerHTML=$('actions').innerHTML='';
    $('stream').innerHTML='<div class="empty">Select a shipment to see its conversation.</div>';
    snapshot='';
  }
}
function stream(s){
  const box=$(client?'thread':'stream');
  const sig=cid+timeline+JSON.stringify(s.history);
  if(sig===snapshot)return;
  snapshot=sig;
  box.innerHTML=s.history.map(m=>{
    const label={event:'System',customer:'Customer',desk:'Delivery desk',agent:'Relay assistant'}[m.kind];
    if(timeline)return '<div class="entry"><div class="stamp">'+stamp(m.at)+'</div><b>'+label+'</b><p>'+esc(m.audit||results[m.text]||reasons[m.text]||m.text)+'</p></div>';
    if(m.kind==='event')return '';
    const mine=client?m.kind==='customer':m.kind!=='customer';
    return '<div class="bubble '+(mine?'mine':'')+'"><small>'+(client?(mine?'You':'Dellivery'):label)+' · '+clock(m.at)+'</small><p>'+esc(m.text)+'</p></div>';
  }).join('');
  if(timeline&&s.attempted)box.insertAdjacentHTML("afterbegin",'<div class="entry"><div class="stamp">'+stamp(Date.parse(s.attempted)/1000)+'</div><b>Courier</b><p>Delivery attempt failed</p></div>');
  box.scrollTop=box.scrollHeight;
}
const control=(key,title,cls='')=>'<button class="'+cls+'" data-cmd="'+key+'">'+title+'</button>';
async function detail(){
  if(!cid)return;
  const s=await api('desk/'+cid);
  if(s.id!==cid)return;
  $('info').innerHTML='<div class="row"><h2>'+esc(s.brand)+' &nbsp;·&nbsp; '+esc(s.awb)+'</h2>'+tag(s)+'</div><p>'+esc([reasons[s.reason]||s.reason,s.city,langs[s.lang],s.demo?'Demo':'Sandbox'].join('  ·  '))+'</p>';
  $('customer').href='/chat#'+s.id;
  stream(s);
  const a=$('actions');
  let html='';
  if(s.state==='active')html='<span>● &nbsp; Assistant active</span><span class="spacer"></span>'+control('take','Take over');
  else if(s.state==='human'){
    if(s.retry)html='TMS result uncertain. '+control('retry','Retry confirmed action');
    else html='<select id="reply" aria-label="Approved response"><option value="redirect">Offer options</option><option value="ADDRESS_ISSUE">Request address</option><option value="slot">Request slot</option><option value="no_promise">Explain policy</option><option value="human">Confirm handoff</option></select>'+control('send','Send')+'<span class="spacer"></span>'+control('resume','Resume bot','light')+control('close','Close','light');
  }else html=esc(results[s.outcome]||s.outcome)+(s.retry?' · TMS sync pending':'');
  if(a.dataset.last!==cid+html){a.innerHTML=html;a.dataset.last=cid+html;}
}
// Preserve the current selection and order during automatic polling.
function showNextBatch(previous,created){
  const visible=matches(items);
  const before=new Set(previous);
  const front=new Set([...$('cases').querySelectorAll('.case')].slice(0,3).map(b=>b.dataset.id));
  const current=visible.findIndex(s=>s.id===cid);
  const rotated=visible.slice(current+1).concat(visible.slice(0,current+1));
  const fresh=visible.filter(s=>!before.has(s.id));
  const different=rotated.filter(s=>!front.has(s.id)&&s.id!==cid);
  const candidates=[...fresh,...different,...rotated.filter(s=>s.id!==cid),...visible];
  promoted=[...new Set(candidates.map(s=>s.id))].slice(0,3);
  cid=promoted[0]||'';
  $('cases').scrollTop=0;
  const label=created.length&&fresh.length ? fresh.length+' new demo tickets' :
    fresh.length ? fresh.length+' new matches' :
    visible.length>1 ? 'Showing next tickets' : visible.length?'One matching ticket':'No matching tickets';
  const button=$('refresh');
  button.textContent=label;
  clearTimeout(button.resetTimer);
  button.resetTimer=setTimeout(()=>button.textContent='↻  Refresh',2200);
}
async function refresh(manual=false){
  if(polling){if(manual===true)queuedRefresh=true;return;}
  if(manual)$('refresh').disabled=true;
  polling=true;
  try{
    if(client){
      if(!cid)throw Error('Open the private link from the recovery desk.');
      const s=await api('chat/'+encodeURIComponent(cid));
      $('sub').textContent=s.brand+' · '+(s.state==='human'?'Delivery desk':states[s.state]);
      stream(s);
      $('chips').hidden=s.state!=='active';
      $('composer').hidden=['closed','blocked'].includes(s.state);
      const suggestions=({en:['Yes','No','Talk to a human','STOP'],hi:['हाँ','नहीं','प्रतिनिधि','STOP'],ta:['ஆம்','இல்லை','மனித உதவி','STOP'],hinglish:['Haan','Nahi','Agent','STOP']})[s.lang];
      $('chips').innerHTML=suggestions.map(x=>'<button class="light">'+x+'</button>').join('');
    }else{
      const previous=items.map(s=>s.id);
      let data=await api('desk'), created=[];
      if(manual && data.mode.can_sample && !$('search').value.trim() && ['','active'].includes($('filter').value)){
        ({created}=await api('desk/refresh',{}));
        data=await api('desk');
      }
      samples=!!data.mode.samples;
      items=data.items;
      if(manual)showNextBatch(previous,created);
      $('signin').hidden=true;$('desk').hidden=false;
      $('sync').textContent=samples?(data.mode.status==='Demo'?'Demo workspace':'Demo tickets · '+(data.mode.status==='Waiting'?'No TMS key':data.mode.status)):data.mode.status;
      list();metrics(data.metrics);await detail();
    }
  }catch(e){error(e.message)}finally{
    polling=false;
    if(manual)$('refresh').disabled=false;
    if(queuedRefresh){queuedRefresh=false;refresh(true)}
  }
}
function choose(val){
  cid=val;list();detail().catch(e=>error(e.message));
}
$('cases').onclick=e=>{const b=e.target.closest('[data-id]');if(b){choose(b.dataset.id);if(innerWidth<800)$('info').scrollIntoView({behavior:'smooth'})}};
$('filter').onchange=$('search').oninput=()=>choose(cid);
$('refresh').onclick=()=>refresh(true);
$('talk').onclick=$('timeline').onclick=e=>{
  timeline=e.target.id==='timeline';
  $('talk').classList.toggle('selected',!timeline);$('timeline').classList.toggle('selected',timeline);
  detail().catch(e=>error(e.message));
};
$('actions').onclick=async e=>{
  let cmd=e.target.dataset.cmd;if(!cmd)return;
  if(cmd==='send')cmd=$('reply').value;
  e.target.disabled=true;
  try{await api('desk/'+cid+'/'+cmd,{});await refresh()}catch(e){error(e.message)}finally{e.target.disabled=false}
};
$('signin').onsubmit=e=>{e.preventDefault();sessionStorage.ops=$('token').value;$('token').value='';refresh()};
$('chips').onclick=e=>{if(e.target.tagName==='BUTTON'){$('text').value=e.target.textContent;$('composer').requestSubmit()}};
$('composer').onsubmit=async e=>{
  e.preventDefault();const field=$('text');
  if(field.disabled||!field.value.trim())return;
  field.disabled=true;
  try{await api('chat/'+encodeURIComponent(cid),{text:field.value});field.value='';await refresh()}
  catch(err){error(err.message)}finally{field.disabled=false;field.focus()}
};
if(client){document.body.className='customer';$('mobile').hidden=false;cid=location.hash.slice(1)}
refresh();
setInterval(()=>{if(!document.hidden&&$('signin').hidden)refresh()},4000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
