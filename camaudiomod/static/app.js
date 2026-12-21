const el=id=>document.getElementById(id)
function add(parent,tag,text=''){const node=document.createElement(tag);node.textContent=text;parent.append(node);return node}
let revision
async function api(url,body){
 const res=await fetch(url,body?{method:'POST',headers:{'X-Cammod':'1','Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 if(!res.ok)throw Error('Request failed ('+res.status+'). Check permissions, policy values and revision.')
 return res.json()
}
function table(id,rows){
 const root=el(id);root.replaceChildren()
 if(!rows.length){root.textContent='No entries';return}
 const t=add(root,'table'),head=add(t,'tr')
 const keys=['cam','stamp','path','status','action','cats','scores','reason','error','elapsed','expiry','held']
 for(const k of keys)add(head,'th',k)
 for(const row of rows){
  const tr=add(t,'tr')
  for(const k of keys)add(tr,'td',row[k]&&['stamp','expiry'].includes(k)?new Date(row[k]*1000).toLocaleString():k==='elapsed'?row[k]?.toFixed(2):row[k])
  const cell=add(tr,'td')
  for(const act of ['hold','restore']){
   if(act==='restore'?row.status!=='quarantined':row.held||row.action==='deleted')continue
   add(cell,'button',act).onclick=async()=>{if(confirm(act+' '+row.path+'?'))try{await api('/job/'+row.id+'/'+act,{});await refresh()}catch(e){el('notice').textContent=e.message}}
  }
 }
}
async function refresh(){
 try{
 const d=await api('/data')
 el('system').textContent=d.mode+'  ·  Whisper '+d.model+'  ·  '+(d.gpu.used_mb?d.gpu.utilization_percent+'% GPU / '+d.gpu.used_mb+' MiB used':'GPU unavailable')
 el('cards').replaceChildren()
 for(const [cam,s] of Object.entries(d.cameras)){
 const card=add(el('cards'),'article');add(card,'strong',cam)
 for(const [k,v] of Object.entries(s))add(card,'div',k.replaceAll('_',' ')+'  '+Number(v.toFixed(2)))
 }
 el('chart').replaceChildren()
 for(const [k,v] of Object.entries(d.categories)){
 const line=add(el('chart'),'div'),bar=add(line,'meter');bar.max=Math.max(...Object.values(d.categories));bar.value=v;add(line,'span',k+' · '+v)
 }
 if(!el('chart').children.length)el('chart').textContent='No detections'
 for(const id of ['flags','storage','jobs','errors','logs'])table(id,d[id])
 if(!revision){
 revision=d.revision;el('mode').value=d.mode;el('fields').replaceChildren()
 for(const [k,v] of Object.entries(d.policy)){
 if(k==='thresholds'){
  add(el('fields'),'h3','Detection thresholds')
  const grid=add(el('fields'),'div');grid.className='thresholds'
  for(const [category,value] of Object.entries(v)){
   const input=add(add(grid,'label',category.replaceAll('_',' ')),'input')
   Object.assign(input,{type:'number',min:'0',max:'1',step:'0.01',name:category,value})
  }
 }else{
  const box=add(add(el('fields'),'label',k+' (JSON)'),'textarea');box.id=k;box.value=JSON.stringify(v,null,2)
 }
 }}
 }catch(e){el('notice').textContent=e.message}
}
el('save').onclick=async()=>{
 try{
 const mode=el('mode').value,policy={thresholds:{}}
 for(const input of document.querySelectorAll('.thresholds input')){if(!input.value||!input.reportValidity())throw Error('Enter a threshold between 0 and 1');policy.thresholds[input.name]=Number(input.value)}
 for(const box of document.querySelectorAll('textarea'))policy[box.id]=JSON.parse(box.value)
 if(!confirm('Apply policy in '+mode+' mode?'))return
 await api('/settings',{policy,revision,mode});revision=null;el('notice').textContent='Policy saved';await refresh()
 }catch(e){el('notice').textContent=e.message}
}
refresh();setInterval(refresh,15000)
