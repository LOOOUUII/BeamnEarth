const $=id=>document.getElementById(id), rev=([x,y])=>[y,x]
const map=L.map('map',{zoomControl:false,preferCanvas:true}).setView([53.032,8.87],14)
L.control.zoom({position:'topright'}).addTo(map)
map.attributionControl.setPrefix(false).addAttribution('© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a> contributors')
const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19})
const local=L.layerGroup().addTo(map)
const group=L.layerGroup().addTo(map)
let points=[],line,band,revision=0,busy=false,region
const settings=()=>({points,margin:+$('margin').value,grid:+$('grid').value})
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
}
function fit(){
 if(!line)return
 const mobile=innerWidth<=680
 map.fitBounds(line.getBounds(),{paddingTopLeft:mobile?[35,150]:[390,125],paddingBottomRight:mobile?[35,360]:[90,95],maxZoom:16,animate:false})
}
async function update(center=false){
 const version=++revision
 group.clearLayers();line=band=null
 $('km').textContent=points.length+' Punkte'
 $('zip').hidden=true
 points.forEach((p,i)=>L.marker(rev(p),{icon:L.divIcon({className:'pin',html:i===0?'A':i===points.length-1?'B':i+1,iconSize:[28,28]})}).addTo(group))
 refresh()
 if(points.length<2)return note(points.length?'Ziel antippen':'Startpunkt antippen')
 try{
 const r=await api('/route',settings())
 if(version!==revision)return
 const path=r.path.map(rev)
 const stroke=(color,weight,opacity=1)=>L.polyline(path,{color,weight,opacity,interactive:false}).addTo(group)
 band=stroke('#2979ff',1,.15)
 stroke('white',10);line=stroke('#1262ee',6)
 $('km').textContent=(r.meters/1000).toFixed(2).replace('.',',')+' km'
 note('Straßennetz lokal · '+points.length+' Wegpunkte')
 if(center)fit()
 refresh()
 }catch(e){if(version===revision)note(e.message)}
}
function mode(draw){
 $('draw').classList.toggle('active',draw);$('pan').classList.toggle('active',!draw)
 map.getContainer().style.cursor=draw?'crosshair':'grab'
}
$('draw').onclick=()=>mode(true);$('pan').onclick=()=>mode(false)
map.on('click',e=>{if($('draw').classList.contains('active')&&!busy){points.push([e.latlng.lng,e.latlng.lat]);update()}})
$('undo').onclick=()=>{points.pop();update()}
$('clear').onclick=()=>{points=[];mode(true);update()}
$('fit').onclick=fit
$('margin').oninput=$('grid').onchange=()=>{$('zip').hidden=true;refresh()}
map.on('zoomend moveend',()=>{
 const c=map.getCenter()
 $('place').textContent=c.lat.toFixed(4)+'°  ·  '+c.lng.toFixed(4)+'°'
 if(region){
 const outside=!region.contains(c)||map.getZoom()<13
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
$('demo').onclick=async()=>{points=(await api('/demo')).points.slice();return update(true)}
async function init(){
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
 L.rectangle(region,{fill:false,color:'#667787',weight:1,dashArray:'6 6'}).addTo(map)
 mode(true);map.setView(region.getCenter(),14);if(region.contains([53.032,8.87]))await $('demo').onclick();else{$('demo').hidden=true;update()}
}
init().then(()=>typeof cloudInit==='function'&&cloudInit()).catch(e=>note(e.message))
