// The public client reads only public data. GitHub handles sign-in and submission.
const cloud=fetch('cloud.json').then(r=>r.json())
function pathfind(nodes,points){
 const ids=points.map(([x,y])=>{
  let best=180,index=-1
  const scale=111320*Math.cos(y*Math.PI/180)
  nodes.forEach(([a,b,edges],i)=>{
   const d=Math.hypot((x-a)*scale,(y-b)*111300)
   if(d>180)return
   const score=d+16*Math.min(...edges.map(e=>e[1]/e[2]),1.8)
   if(index<0||score<best){best=score;index=i}
  })
  if(index<0)throw Error('Keine Straße im Umkreis von 180 m.')
  return index
 })
 let meters=0,path=[ids[0]]
 for(const end of ids.slice(1)){
  const start=path.at(-1),dist=new Float64Array(nodes.length).fill(Infinity),prev=[]
  dist[start]=0
  const open=new Set([start])
  while(open.size){
   let u
   for(const i of open)if(u===undefined||dist[i]<dist[u])u=i
   if(u===end)break
   open.delete(u)
   for(const [v,w] of nodes[u][2]){
    if(dist[u]+w>=dist[v])continue
    dist[v]=dist[u]+w;prev[v]=u;open.add(v)
   }
  }
  if(!Number.isFinite(dist[end]))throw Error('Keine befahrbare Verbindung.')
  for(let v=end;v!==start;v=prev[v])meters+=nodes[prev[v]][2].find(e=>e[0]===v)[2]
  if(meters>12000)throw Error('Maximal 12 km.')
  const part=[]
  for(let v=end;v!==start;v=prev[v])part.push(v)
  path.push(...part.reverse())
 }
 if(!meters)throw Error('Punkte liegen zu nah beieinander.')
 return {meters,path:path.map(i=>nodes[i].slice(0,2))}
}
async function cloudApi(url,data){
 if(url==='/region')return fetch('region.json').then(r=>r.json())
 const c=await cloud
 if(url==='/demo')return c.demo
 if(url==='/route')return pathfind(c.nodes,data.points)
 throw Error('Unbekannte Anfrage')
}
async function cloudInit(){
 const {repo}=await cloud, owner=repo.split('/')[0]
 const base='https://github.com/'+repo, key='beamearth:'+repo
 const bar=document.querySelector('progress')
 let job=JSON.parse(localStorage.getItem(key)||'null'),timer,checking=false
 const stop=document.createElement('button')
 stop.textContent='Verfolgung beenden';stop.hidden=true
 $('note').after(stop)
 function finish(){
  document.querySelector('section').classList.remove('tracking');clearTimeout(timer);localStorage.removeItem(key);job=null;busy=false
  bar.hidden=stop.hidden=true
  document.querySelectorAll('section button,nav button,input,select').forEach(el=>el.disabled=false)
  refresh()
 }
 stop.onclick=()=>{finish();note('Verfolgung beendet. Laufende Aufträge bleiben auf GitHub aktiv.')}
 async function check(){
  if(!job||checking)return
  clearTimeout(timer)
  const current=job
  if(Date.now()-job.time>2100000){finish();note('Zeitlimit erreicht. Bitte GitHub Issues prüfen.');return}
  checking=true
  try{
   const r=await fetch('https://api.github.com/repos/'+repo+'/issues?state=all&creator='+owner+'&sort=updated&per_page=30',{cache:'no-store'})
   if(!r.ok)throw Error('GitHub API '+r.status)
   const issue=(await r.json()).find(i=>!i.pull_request&&i.user.login.toLowerCase()===owner.toLowerCase()&&i.title.startsWith('BeamEarth '+current.id+' '))
   if(job!==current)return
   if(issue){
    const status=issue.title.split(' ').at(-1)
    if(status==='Fehler'){finish();note('Export fehlgeschlagen. Details in GitHub Actions.');return}
    if(status==='100%'){
     $('zip').href=base+'/releases/download/map-'+issue.number+'/BeamEarth.zip'
     $('zip').hidden=false;finish();$('zip').scrollIntoView({block:'nearest'});note('Karte fertig · Öffentlicher Download');return
    }
    bar.value=Math.min(99,parseInt(status)||0)
    note('GitHub Actions · '+bar.value+' % · Auftrag #'+issue.number)
   }
  }catch(e){if(job===current)note('Status momentan nicht verfügbar. Automatischer Neuversuch.')}
  finally{checking=false;if(job)timer=setTimeout(check,job===current?20000:0)}
 }
 function track(){
  busy=true;refresh();bar.hidden=false;bar.removeAttribute('value')
  document.querySelectorAll('section button,nav button,input,select').forEach(el=>el.disabled=true)
  stop.hidden=stop.disabled=false;document.querySelector('section').classList.add('tracking')
  note('Auf GitHub Issue erstellen, dann hierher zurückkehren.')
  check()
 }
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)check()})
 $('export').textContent='Mit GitHub generieren ↗'
 $('export').onclick=()=>{
  if(!confirm('Nur für '+owner+'. Route und ZIP werden öffentlich. Erstelle das vorausgefüllte Issue auf GitHub und kehre für den Fortschritt zurück.'))return
  const id=crypto.randomUUID().replaceAll('-','')
  const data=settings()
  data.points=data.points.map(p=>p.map(x=>+x.toFixed(7)))
  const query=new URLSearchParams({title:'BeamEarth '+id+' 0%',body:JSON.stringify(data)})
  job={id,time:Date.now(),data};localStorage.setItem(key,JSON.stringify(job))
  $('zip').hidden=true
  window.open(base+'/issues/new?'+query,'_blank','noopener,noreferrer')
  track()
 }
 if(job){$('hq').checked=!!job.data.hq;points=job.data.points;$('margin').value=job.data.margin;$('grid').value=job.data.grid;await update(true);track()}
}
