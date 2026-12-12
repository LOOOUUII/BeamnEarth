const $=id=>document.getElementById(id), rev=([x,y])=>[y,x]
const map=L.map('map',{maxZoom:19,zoomControl:false,preferCanvas:true}).setView([51.1,10.4],6)
L.control.zoom({position:'topright'}).addTo(map)
map.attributionControl.setPrefix(false).addAttribution('© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a> contributors')
const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19})
const local=L.layerGroup()
tiles.addTo(map)
map.attributionControl.addAttribution('<a href="https://www.geonames.org/">GeoNames</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>')
const group=L.layerGroup().addTo(map)
let points=[],line,band,revision=0,busy=false,region
let snapped=null, demoMode=false
const settings=()=>({points:snapped||points,margin:+$('margin').value,grid:+$('grid').value,...($('hq').checked?{hq:true}:{})})
const note=s=>$('note').textContent=s
async function api(url,data){
 if(typeof cloudApi==="function")return cloudApi(url,data)
 const r=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 const result=await r.json()
 if(result.error)throw Error(result.error)
 return result
}
function refresh(){
 $('width').textContent=$('margin').value+' m'
 if(band)band.setStyle({weight:2*settings().margin*256*2**map.getZoom()/(40075017*Math.cos(map.getCenter().lat*Math.PI/180))})
 $('config').href='data:application/json,'+encodeURIComponent(JSON.stringify(settings()))
 $('export').disabled=!line||busy
 $('fit').disabled=!line||busy
 document.querySelector('section').classList.toggle('ready',!!line)
}
function fit(){
 if(!line)return
 const mobile=innerWidth<=680
 const bottom=mobile?innerHeight-document.querySelector("section").getBoundingClientRect().top+30:95
 map.fitBounds(line.getBounds(),{paddingTopLeft:mobile?[32,135]:[390,125],paddingBottomRight:mobile?[45,bottom]:[90,95],maxZoom:16,animate:false})
}
let nextRequest=0
async function remoteRoute(version,anchors=points){
 if(points.some(([x,y])=>x<5.8||x>15.1||y<47.2||y>55.1))throw Error('Bitte innerhalb Deutschlands zeichnen.')
 if(points.length>80)throw Error('Maximal 80 Punkte.')
 note('Straßenverlauf wird berechnet …')
 await new Promise(resolve=>setTimeout(resolve,Math.max(300,nextRequest-Date.now())))
 if(version!==revision)throw Error('Neue Route')
 nextRequest=Date.now()+1100
 const coords=anchors.map(p=>p.map(x=>x.toFixed(7)).join(',')).join(';')
 const bearings=anchors.map((p,i)=>{
  const a=anchors[Math.max(0,i-1)],b=anchors[Math.min(anchors.length-1,i+1)]
  const east=(b[0]-a[0])*Math.cos(p[1]*Math.PI/180)
  return Math.round((Math.atan2(east,b[1]-a[1])*180/Math.PI+360)%360)+',65'
 })
 const length=points.slice(1).reduce((sum,p,i)=>sum+map.distance(rev(points[i]),rev(p)),0)
 if(length>12500)throw Error('Über 12 km. Bitte kürzer zeichnen.')
 if(length<20)throw Error('Bitte eine längere Strecke zeichnen.')
 let data
 const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),10000)
 try{
  const response=await fetch('https://router.project-osrm.org/route/v1/driving/'+coords+'?geometries=geojson&overview=full&steps=true&radiuses='+anchors.map(()=>180).join(';')+'&bearings='+bearings.join(';'),{signal:controller.signal})
  data=await response.json()
 }catch{}finally{clearTimeout(timeout)}
 const r=data?.routes?.[0]
 // A finger can land on a ramp a few metres beside the intended carriageway.
 // Retry with endpoints only when the road still follows the complete stroke.
 if(anchors.length>2 && (!r||r.distance>Math.min(12000,length*1.7+200))){
  return remoteRoute(version,[anchors[0],anchors.at(-1)])
 }
 if(r&&anchors!==points){
  const shape=r.geometry.coordinates.map(p=>L.CRS.EPSG3857.project(L.latLng(rev(p))))
  const follows=points.every(p=>{
   const q=L.CRS.EPSG3857.project(L.latLng(rev(p)))
   return shape.some((v,i)=>i&&L.LineUtil.pointToSegmentDistance(q,shape[i-1],v)*Math.cos(p[1]*Math.PI/180)<100)
  })
  if(!follows)return {path:points,meters:length,rough:true}
 }
 if(!r||r.distance>12000||r.distance>length*1.7+200){
  return {path:points,meters:length,rough:true}
 }
 const refs=new Set(r.legs.flatMap(leg=>leg.steps.map(s=>s.ref).filter(ref=>/^A ?[0-9]/.test(ref))))
 const path=r.geometry.coordinates
 const via=[path[0]]
 for(const coord of path.slice(1,-1)){
  if(map.distance(rev(coord),rev(via.at(-1)))>=550 && map.distance(rev(coord),rev(path.at(-1)))>150)via.push(coord)
 }
 via.push(path.at(-1))
 return {path,meters:r.distance,snapped:via,name:[...refs].join(' · ')}
}
async function update(center=false){
 const version=++revision
 group.clearLayers();line=band=snapped=null
 $('km').textContent=points.length+' Punkte'
 $('zip').hidden=true
 points.forEach((p,i)=>L.marker(rev(p),{icon:L.divIcon({className:'pin',html:i===0?'A':i===points.length-1?'B':i+1,iconSize:[28,28]})}).addTo(group))
 refresh()
 if(points.length<2)return note(points.length?'Ziel in Fahrtrichtung antippen':'Bereit für eine neue Strecke')
 try{
 if(points.length>80)throw Error('Maximal 80 Punkte.')
 const outside=!demoMode||points.some(p=>!region.contains(rev(p)))
 const r=outside?await remoteRoute(version):await api('/route',settings())
 if(version!==revision)return
 snapped=r.snapped||null
 const path=r.path.map(rev)
 const stroke=(color,weight,opacity=1)=>L.polyline(path,{color,weight,opacity,interactive:false}).addTo(group)
 band=stroke('#2979ff',1,.15)
 stroke('white',10);line=stroke(r.rough?'#b35800':'#1262ee',6)
 if(r.rough)line.setStyle({dashArray:'8 7'})
 $('km').textContent=(r.meters/1000).toFixed(2).replace('.',',')+' km'
 note(r.rough?'Skizze · Einrasten erst beim Export. Verlauf kann abweichen.':(r.name||'Straßenroute')+' · '+points.length+' Punkte · Geodaten automatisch')
 refresh()
 if(center||innerWidth<=680)fit()
 }catch(e){if(version===revision)note(e.message)}
}
let free=false,stroke=null
function locate(latlng,zoom,label){
 if(busy)return
 $('hq').checked=false;demoMode=false;points=[];mode(false);update()
 const mobile=innerWidth<=680
 const shift=mobile?[0,Math.max(0,(innerHeight-document.querySelector('section').getBoundingClientRect().top-118)/2)]:[-150,0]
 map.setView(map.unproject(map.project(latlng,zoom).add(shift),zoom),zoom,{animate:false})
 note(label+' · Zum Zeichnen „Freihand“ oder „Punkte“ wählen.')
}
$('germany').onclick=()=>{ $('query').value='';locate([51.1,10.4],innerWidth<=680?5:6,'Deutschland') }
const search=$('query'),results=$('results')
const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replaceAll('ß','ss')
const places=fetch('places.json').then(r=>r.json()).then(rows=>rows.map(row=>[normalize(row[0]),...row])).catch(()=>[])
async function suggest(){
 const q=normalize(search.value.trim())
 results.replaceChildren()
 if(q.length<2||busy)return
 const rows=await places
 if(q!==normalize(search.value.trim()))return
 const hits=rows.filter(([k,n,zip])=>k.startsWith(q)||zip.startsWith(q)).sort((a,b)=>a[0].length-b[0].length)
 const seen=new Set()
 for(const [k,name,zip,state,lat,lng] of hits){
  const id=name+state+(isNaN(Number(q))?'':zip)
  if(seen.has(id))continue
  seen.add(id)
  const button=document.createElement('button')
  button.type='button';button.textContent=name+' · '+zip+' '+state
  button.onclick=()=>{
   results.replaceChildren();search.blur();search.value=name
   locate([lat,lng],13,name)
  }
  results.append(button)
  if(seen.size===5)break
 }
 if(!hits.length)results.textContent='Kein Treffer. Bitte PLZ oder Ort eingeben.'
}
search.oninput=suggest
search.onfocus=()=>{search.select();suggest()}
$('search').onsubmit=async e=>{e.preventDefault();await suggest();results.querySelector('button')?.click()}
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#search'))results.replaceChildren()})
$('free').onclick=()=>mode(true,true)
const canvas=map.getContainer()
function sample(e){return map.mouseEventToLatLng(e)}
canvas.addEventListener('pointerdown',e=>{
 if(!free||busy||!e.isPrimary||e.button!==0||e.target.closest('.leaflet-control'))return
 canvas.setPointerCapture(e.pointerId)
 stroke=L.polyline([sample(e)],{color:'#1262ee',dashArray:'6 5',weight:5}).addTo(map)
})
canvas.addEventListener('pointermove',e=>{
 if(!stroke||!e.isPrimary)return
 const p=sample(e)
 if(stroke.getLatLngs().at(-1).distanceTo(p)>12)stroke.addLatLng(p)
})
canvas.addEventListener('pointercancel',()=>{stroke?.remove();stroke=null})
canvas.addEventListener('pointerup',e=>{
 if(!stroke||!e.isPrimary)return
 stroke.addLatLng(sample(e))
 const raw=stroke.getLatLngs()
 stroke.remove();stroke=null
 if(raw.length<2)return
 let tolerance=Math.max(24,480/2**(map.getZoom()-10)),kept
 do{
 kept=L.LineUtil.simplify(raw.map(p=>L.CRS.EPSG3857.project(p)),tolerance)
 tolerance*=1.5
 }while(kept.length>32)
 points=kept.map(p=>{const a=L.CRS.EPSG3857.unproject(p);return [a.lng,a.lat]})
 update()
})
function mode(draw,hand=false){
 free=hand
 $('free').classList.toggle('active',free)
 if(free){map.dragging.disable();map.touchZoom.disable();canvas.style.touchAction='none'}
 else{map.dragging.enable();map.touchZoom.enable();canvas.style.touchAction=''}
 if(hand)note('Mit einem Finger der Straße in Fahrtrichtung folgen.')
 $('draw').classList.toggle('active',draw&&!free);$('pan').classList.toggle('active',!draw)
 map.getContainer().style.cursor=draw?'crosshair':'grab'
}
$('draw').onclick=()=>mode(true);$('pan').onclick=()=>mode(false)
map.on('click',e=>{if($('draw').classList.contains('active')&&!busy){points.push([e.latlng.lng,e.latlng.lat]);update()}})
$('undo').onclick=()=>{points.pop();update()}
$('clear').onclick=()=>{$('hq').checked=false;points=[];mode(true);update()}
$('fit').onclick=fit
$('hq').onchange=()=>{
 if($('hq').checked){
   if(points.some(([x,y])=>x<11.2||x>14.95||y<51.3||y>53.6)){
     $('hq').checked=false;note('HQ ist zunächst nur für Brandenburg verfügbar.')
   }else{
     $('grid').value=2
     note('HQ · Nur mit LGB-Abdeckung. Bei großen Strecken 4 m wählen.')
   }
 }
 $('zip').hidden=true;refresh()
}
$('margin').oninput=$('grid').onchange=()=>{$('zip').hidden=true;refresh()}
map.on('zoomend moveend',()=>{
 const c=map.getCenter()
 $('place').textContent=c.lat.toFixed(4)+'°  ·  '+c.lng.toFixed(4)+'°'
 if(region){
 const outside=!demoMode||!region.contains(c)||map.getZoom()<13
 if(outside&&!map.hasLayer(tiles)){map.removeLayer(local);tiles.addTo(map)}
 if(!outside&&map.hasLayer(tiles)){map.removeLayer(tiles);local.addTo(map);group.eachLayer(l=>l.bringToFront?.())}
 }
 refresh()
})
$('export').onclick=async()=>{
 const bar=document.querySelector('progress')
 const disable=v=>{busy=v;document.querySelectorAll('button,select,input').forEach(el=>el.disabled=v);refresh()}
 disable(true);bar.hidden=false;bar.value=0;$('zip').hidden=true
 try{
 const id=await api('/build',settings())
 for(;;){
 await new Promise(resolve=>setTimeout(resolve,450))
 const job=await api('/'+id)
 bar.value=job.progress
 note((bar.value<22?'Gelände':bar.value<55?'Straßen':bar.value<70?'Umgebung':'ZIP-Export')+' · '+bar.value+' %')
 if(job.result){
 $('zip').href='/'+id+'/BeamEarth.zip';$('zip').hidden=false
 note(job.result.sectors+' Sektoren · '+job.result.triangles.toLocaleString('de-DE')+' Dreiecke')
 break
 }
 }
 }catch(e){note(e.message)}finally{disable(false);bar.hidden=true}
}
async function loadDemo(){
 if(region)return
 const [[w,s,e,n],features]=await api('/region')
 region=L.latLngBounds([s,w],[n,e])
 const colors={wood:'#b6d6ac',water:'#94c7ed',building:'#d9d8d1'}
 for(const [k,p,h] of features){
 if(k==='road')continue
 L.polygon(p.map(rev),{interactive:false,stroke:false,fillOpacity:1,fillColor:colors[k]}).addTo(local)
 }
 const roads=features.filter(([k])=>k==='road')
 for(const border of [true,false])for(const [,p,h] of roads){
 const major=h==='motorway'
 L.polyline(p.map(rev),{interactive:false,opacity:1,color:border?'#deded6':major?'#ffd289':'white',weight:(major?6:h==='service'?1.5:3)+(border?2:0)}).addTo(local)
 }
}
$('demo').onclick=async()=>{
 if(busy)return
 $('demo').disabled=true
 try{
  await loadDemo()
  $('hq').checked=false;demoMode=true;mode(true);search.value='Bremen'
  points=(await api('/demo')).points.slice()
  await update(true)
 }finally{$('demo').disabled=false}
}
$('germany').click()
if(typeof cloudInit==='function')cloudInit().catch(e=>note(e.message))
