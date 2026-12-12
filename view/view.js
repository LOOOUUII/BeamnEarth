import * as T from './three.module.min.js'
import {OrbitControls} from './OrbitControls.js'
const message=document.querySelector('#load')
const presets=[
 [[-335,-64,63],[-196,-70,5]],
 [[-247,-141,31],[-203,-77,5]],
 [[-303,422,51],[-322,329,5]],
 [[-192,-292,372],[-143,-70,0]]
]
async function start(){
 const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})
 document.body.append(renderer.domElement)
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(54,1,.65,2100)
 camera.up.set(0,0,1)
 const controls=new OrbitControls(camera,renderer.domElement)
 controls.minDistance=10;controls.maxDistance=870;controls.maxPolarAngle=1.485
 scene.background=new T.Color(0xd1e4f2)
 scene.fog=new T.FogExp2(0xd1e4f2,.00094)
 const sun=new T.DirectionalLight(0xffefd6,2.25)
 sun.position.set(-270,-260,390)
 const sky=new T.HemisphereLight(0xe4f1ff,0xb6a78b,1.55);sky.position.set(0,0,1);scene.add(sun,sky)
 renderer.shadowMap.enabled=true
 renderer.shadowMap.type=T.PCFShadowMap
 sun.castShadow=true;sun.shadow.mapSize.set(1536,1536)
 Object.assign(sun.shadow.camera,{left:-420,right:420,top:420,bottom:-420,near:1,far:1320})
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.25
 const [meta,res]=await Promise.all([fetch('scene.json').then(r=>r.json()),fetch('scene.bin.gz')])
 if(!res.ok)throw Error('Geometrie konnte nicht geladen werden.')
 const raw=await res.arrayBuffer()
 const bytes=new Uint8Array(raw)
 const buf=bytes[0]===31&&bytes[1]===139?await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer():raw
 const materials={},loader=new T.TextureLoader()
 message.textContent='Texturen und Bäume werden geladen …'
 await Promise.all(Object.entries(meta.materials).map(async ([name,fields])=>{
  const alpha=['be_leaves','be_needles'].includes(name)
  const opts={side:T.DoubleSide,roughness:.93,alphaTest:alpha?.27:0}
  for(const [field,url] of Object.entries(fields)){
   const tex=await loader.loadAsync(url)
   tex.wrapS=tex.wrapT=T.RepeatWrapping
   tex.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy())
   if(field==='baseColorMap'){tex.colorSpace=T.SRGBColorSpace;opts.map=tex}
   else opts[field]=tex
  }
  if(name==='be_steel'){opts.metalness=.35;opts.roughness=.45}
  if(name==='be_paint'){opts.polygonOffset=true;opts.polygonOffsetFactor=-2;opts.polygonOffsetUnits=-2}
  materials[name]=new T.MeshStandardMaterial(opts)
 }))
 const batches=[]
 for(const m of meta.meshes){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(new Float32Array(buf,...m.p),3))
  g.setAttribute('normal',new T.BufferAttribute(new Int8Array(buf,...m.n),3,true))
  g.setAttribute('uv',new T.BufferAttribute(new Float32Array(buf,...m.uv),2))
  g.setIndex(new T.BufferAttribute(new Uint32Array(buf,...m.i),1))
  const obj=m.tree?new T.InstancedMesh(g,materials[m.k],meta.trees[m.tree].length):new T.Mesh(g,materials[m.k])
  if(m.tree){batches.push([obj,m]);obj.frustumCulled=false}
  obj.castShadow=!!m.tree||['be_wall','be_roof','be_concrete'].includes(m.k)
  obj.receiveShadow=!m.tree;scene.add(obj)
 }
 const helper=new T.Object3D()
 let scheduled=false
 function draw(){
  scheduled=false
  for(const [obj,m] of batches){
   let count=0
   for(const [x,y,z,sx,sy,sz,a] of meta.trees[m.tree]){
    const distance=Math.hypot(x-camera.position.x,y-camera.position.y,z-camera.position.z)
    if(distance>1050||Number(distance>145)!==m.lod)continue
    helper.position.set(x,y,z);helper.scale.set(sx,sy,sz);helper.rotation.z=a
    helper.updateMatrix();obj.setMatrixAt(count++,helper.matrix)
   }
   obj.count=count;obj.instanceMatrix.needsUpdate=true
  }
  renderer.render(scene,camera)
 }
 function request(){if(!scheduled){scheduled=true;requestAnimationFrame(draw)}}
 function resize(){
  camera.aspect=document.documentElement.clientWidth/document.documentElement.clientHeight;camera.updateProjectionMatrix()
  renderer.setPixelRatio(Math.min(1.6,devicePixelRatio));renderer.setSize(document.documentElement.clientWidth,document.documentElement.clientHeight,false)
  request()
 }
 const buttons=document.querySelectorAll('button')
 function show(i){
  buttons.forEach((b,j)=>b.classList.toggle('active',i===j))
  camera.position.fromArray(presets[i][0]);controls.target.fromArray(presets[i][1])
  scene.fog.density=i===3?.00062:.00094
  controls.update();request()
 }
 buttons.forEach((b,i)=>b.onclick=()=>show(i))
 controls.addEventListener('change',request)
 window.addEventListener('resize',resize)
 resize();show(0);draw();message.hidden=true
}
start().catch(e=>{message.textContent='3D benötigt aktuelles Safari mit WebGL 2. '+e.message;console.error(e)})
