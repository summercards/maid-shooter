// Node 24. Run node tests/frost-check.mjs /tmp/frost-support.json
// Compare decoded GLBs, then sample the game's own street.update without a GPU.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {createRequire,registerHooks} from 'node:module'
import {dirname,resolve} from 'node:path'
import {parseArgs} from 'node:util'
import {gunzipSync} from 'node:zlib'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {lanes,spacing,stages} from '../src/game.ts'

const {values,positionals}=parseArgs({options:{out:{type:'string'}},allowPositionals:true})
const out=values.out??positionals[0]
const root=resolve(import.meta.dirname,'..')
const read=path=>readFileSync(resolve(root,path))
const assets='live2d/Scenes/Frostline/Assets/'
const city=JSON.parse(read(assets+'city.json'))
const supports=JSON.parse(read(assets+'../Review/city-supports.json'))
const coastBytes=read('public/street/coast.glb'),cityBytes=read('public/street/frostline.glb')
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const require=createRequire(new URL('../tools/street/package.json',import.meta.url))
const {NodeIO}=require('@gltf-transform/core')
const {EXTMeshoptCompression,EXTTextureWebP,KHRMeshQuantization,KHRMaterialsUnlit}=require('@gltf-transform/extensions')
const {MeshoptDecoder}=await import(require.resolve('meshoptimizer'))
await MeshoptDecoder.ready
const io=new NodeIO().registerExtensions([EXTMeshoptCompression,EXTTextureWebP,KHRMeshQuantization,KHRMaterialsUnlit])
  .registerDependencies({'meshopt.decoder':MeshoptDecoder})
const coast=(await io.readBinary(coastBytes)).getRoot()
const model=(await io.readBinary(cityBytes)).getRoot()
const report={sha256:{coast:sha(coastBytes),frostline:sha(cityBytes)},units:'metres',objects:city.objects.length}
const strips=['Strip0','Strip1','Strip2','Strip3']
const loop=246,section=loop/4,fps=24,speed=stages[0].speed
const near=(a,b,tol,what)=>assert.ok(Math.abs(a-b)<=tol,what+' '+a+' versus '+b)
const identity=new T.Matrix4().toArray()
const top=model.getDefaultScene().listChildren()
const pick=(list,fn,label)=>{
  const matches=list.filter(fn)
  assert.equal(matches.length,1,label)
  return matches[0]
}
for(const name of [...strips,'Highway','Horizon','Frostline']){
  assert.deepEqual(pick(top,n=>n.getName()===name,name).getWorldMatrix(),identity)
}
assert.ok(!city.white&&!top.some(n=>n.getName()==='FrostlineWhite'))
const primitive=n=>n.getMesh().listPrimitives()[0]
const attr=(p,k)=>p.getAttribute(k)?.getArray()
const unused=new Set(model.listNodes().filter(n=>n.getMesh()))
function take(name,hasColor){
  // Original wreck shadows and new sidewalk shadows both use StripN_Contact.
  const node=pick([...unused],n=>n.getName()===name&&!!attr(primitive(n),'COLOR_0')===hasColor,name)
  unused.delete(node)
  assert.equal(node.getMesh().listPrimitives().length,1)
  return node
}
const textures=new Set()
function texture(map,expected,label){
  if(!expected)return assert.equal(map,null,label)
  assert.equal(map.getMimeType(),'image/webp')
  assert.ok(Buffer.from(map.getImage()).equals(expected),label+' texture')
  textures.add(map)
}
const geometry={inherited:0,salvage:0,environment:0,zeroArea:{inherited:0,salvage:0,environment:0},cyclicIndexRotations:0}
const types=Object.keys(geometry.zeroArea)
const clearance=Object.fromEntries(strips.map(name=>[name,Object.fromEntries(types.map(k=>[k,Infinity]))]))
function triangles(node,indices,kind){
  const group=node.getParentNode().getName(),p=primitive(node),name=node.getName()
  const pos=attr(p,'POSITION'),actual=p.getIndices().getArray()
  assert.equal(p.getMode(),4,name)
  assert.ok(pos.length&&pos.length%3===0&&pos.every(Number.isFinite),name)
  assert.equal(actual.length,indices.length,name)
  assert.ok(actual.length&&actual.length%3===0&&actual.every(i=>i<pos.length/3),name)
  geometry[kind]+=actual.length/3
  const uv=attr(p,'TEXCOORD_0')
  if(p.getMaterial().getBaseColorTexture())assert.ok(uv,name+' requires UV')
  if(uv)assert.ok(uv.length===pos.length/3*2&&uv.every(Number.isFinite),name+' UV')
  const wind={Palms:.087*1.34,Drape:.15*1.34}[p.getMaterial().getName()]??0
  const a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3()
  for(let i=0;i<actual.length;i+=3){
    // Meshopt can rotate the starting vertex, but cannot flip the winding.
    let r=0
    while(r<3&&(actual[i]!==indices[i+r]||actual[i+1]!==indices[i+(r+1)%3]||actual[i+2]!==indices[i+(r+2)%3]))r++
    if(r===3)assert.fail(name+' index mismatch at '+i)
    if(r)geometry.cyclicIndexRotations++
    if(kind==='environment'){
      const x=actual[i]*2,y=actual[i+1]*2,z=actual[i+2]*2
      const area=(uv[y]-uv[x])*(uv[z+1]-uv[x+1])-(uv[y+1]-uv[x+1])*(uv[z]-uv[x])
      assert.ok(area>0,name+' reversed or collapsed UV at '+i)
    }
    a.fromArray(pos,actual[i]*3)
    b.fromArray(pos,actual[i+1]*3)
    c.fromArray(pos,actual[i+2]*3)
    // A projected triangle interval also catches faces spanning the road with all vertices outside.
    if(clearance[group]&&Math.max(a.y,b.y,c.y)>.025){
      const x=Math.max(0,Math.min(a.x,b.x,c.x),-Math.max(a.x,b.x,c.x))
      clearance[group][kind]=Math.min(clearance[group][kind],x-wind)
    }
    if(!b.sub(a).cross(c.sub(a)).lengthSq()){
      assert.notEqual(kind,'environment',name+' zero area at '+i)
      geometry.zeroArea[kind]++
    }
  }
}
const inherited=[]
const oldNodes=coast.listNodes().filter(n=>/^(Pickup|Wheel|Strip[0-3]_(Retired|Contact|Glass)$)/.test(n.getName()))
for(const old of oldNodes){
  const name=old.getName()
  const node=old.getMesh()?take(name,!!attr(primitive(old),'COLOR_0')):pick(top,n=>n.getName()===name,name)
  assert.deepEqual(node.getWorldMatrix(),old.getWorldMatrix(),name)
  assert.equal(node.getParentNode()?.getName(),old.getParentNode()?.getName(),name)
  if(!old.getMesh())continue
  inherited.push(name)
  const p=primitive(node),q=primitive(old)
  triangles(node,q.getIndices().getArray(),'inherited')
  assert.deepEqual(p.listSemantics().sort(),q.listSemantics().sort(),name)
  for(const key of p.listSemantics()){
    assert.deepEqual(attr(p,key),attr(q,key),name+' '+key)
    assert.equal(p.getAttribute(key).getNormalized(),q.getAttribute(key).getNormalized(),name)
  }
  const m=p.getMaterial(),original=q.getMaterial()
  for(const key of ['getName','getAlphaMode','getDoubleSided','getBaseColorFactor','getRoughnessFactor','getMetallicFactor']){
    assert.deepEqual(m[key](),original[key](),name)
  }
  for(const key of ['getBaseColorTexture','getNormalTexture']){
    const bytes=original[key]()?.getImage()
    texture(m[key](),bytes&&Buffer.from(bytes),name+' '+key)
  }
}
assert.equal(inherited.length,25)
// The wheels and chassis of roadside vehicles were originally baked into
// Paint. Verify the object ranges from the V109 extraction independently.
const trim=JSON.parse(gunzipSync(read(assets+'references.json.gz')))
const bounds=JSON.parse(read(assets+'reference-bounds.json'))
const referenceFeet=[]
for(const group of strips){
  const node=take(group+'_SalvageTrim',true),p=primitive(node),source=trim[group]
  assert.deepEqual(node.getWorldMatrix(),identity)
  assert.equal(node.getParentNode().getName(),group)
  assert.equal(p.getMaterial().getName(),'SalvageTrim')
  assert.equal(p.getMaterial().getBaseColorTexture(),null)
  const pos=attr(p,'POSITION'),idx=p.getIndices().getArray()
  assert.deepEqual(pos,new Float32Array(source.pos))
  assert.deepEqual(attr(p,'NORMAL'),new Int8Array(source.normal))
  assert.deepEqual(attr(p,'COLOR_0'),new Uint8Array(source.color))
  triangles(node,source.idx,'salvage')
  let start=0
  for(const {limits,object,triangles:count} of bounds.filter(b=>b.group===group)){
    const end=start+3*count
    const base=new T.Vector3(0,Infinity,0)
    for(let k=start;k<end;k++){
      const n=idx[k]*3
      if(pos[n+1]<base.y)base.fromArray(pos,n)
      for(const [axis,v] of [pos[n],-pos[n+2],pos[n+1]].entries()){
        assert.ok(v>=limits[axis][0]-.00025&&v<=limits[axis][1]+.00025,object)
      }
    }
    near(base.y,limits[2][0],.00025,object+' height')
    referenceFeet.push({i:strips.indexOf(group),base,y:-base.z,label:object})
    start=end
  }
  assert.equal(start,idx.length)
}
report.roadside=Object.fromEntries(['Wreck','Traffic','Shoulder'].map(k=>[k,bounds.filter(b=>b.object.startsWith(k)).length]))
assert.deepEqual(report.roadside,{Wreck:18,Traffic:3,Shoulder:39})
const sheets={Pacific:'Sky',Asphalt:'Road',Buildings:'Shops',Town:'Towers',Palms:'Props',Drape:'Props'}
const maps=Object.fromEntries([...new Set(Object.values(sheets))].map(s=>[s,read(assets+'../Textures/'+s+'.webp')]))
const sheetOrder=new Map()
for(const [name,sheet] of Object.entries(sheets)){
  assert.equal(city.tiles[name],'../Textures/'+sheet+'.webp')
  assert.ok(!coast.listTextures().some(t=>maps[sheet].equals(t.getImage())),sheet+' reused a coast map')
}
// Cross-check individual parts against their batch offsets before testing their support points.
const parts=[]
for(const batch of city.batches){
  const name=batch.group+'_'+batch.name
  const node=take(name,true),p=primitive(node),m=p.getMaterial()
  assert.deepEqual(node.getWorldMatrix(),identity,name)
  assert.equal(node.getParentNode().getName(),batch.group,name)
  assert.equal(m.getName(),batch.name,name)
  assert.ok(m.getDoubleSided()&&m.getExtension('KHR_materials_unlit')&&!p.getAttribute('NORMAL'),name)
  if(['Town','Buildings','Palms','Drape'].includes(batch.name)){
    assert.equal(m.getAlphaMode(),'MASK')
    assert.equal(m.getAlphaCutoff(),.4)
  }
  if(batch.name==='Contact')assert.equal(m.getAlphaMode(),'BLEND')
  const expected=batch.name==='Contact'?Buffer.from(coast.listTextures().find(t=>t.getName()==='Contact').getImage()):maps[sheets[batch.name]]
  texture(m.getBaseColorTexture(),expected,name)
  if(sheets[batch.name]&&!sheetOrder.has(sheets[batch.name]))sheetOrder.set(sheets[batch.name],batch.name)
  const pos=attr(p,'POSITION'),uv=attr(p,'TEXCOORD_0')
  assert.deepEqual(pos,new Float32Array(batch.pos),name)
  assert.ok(batch.color.length===pos.length&&batch.color.every(c=>c>=0&&c<=1),name)
  assert.deepEqual(attr(p,'COLOR_0'),Uint8Array.from(batch.color,c=>Math.round(c*255)),name)
  assert.deepEqual(uv,new Float32Array(batch.uv),name)
  assert.ok(uv.every((v,i)=>batch.name==='Asphalt'&&i%2||v>=0&&v<=1),name+' atlas overflow')
  triangles(node,batch.index,'environment')
  let offset=0,index=0
  for(const part of city.objects.filter(o=>o.group===batch.group&&o.name===batch.name)){
    const vertices=pos.subarray(offset,offset+part.pos.length)
    assert.deepEqual(vertices,new Float32Array(part.pos),part.label)
    assert.ok(part.index.every(i=>batch.index[index++]===i+offset/3),part.label)
    assert.deepEqual(uv.subarray(offset/3*2,(offset+part.pos.length)/3*2),new Float32Array(part.uv),part.label)
    // Facades use a 2 by 2 atlas. Each quad must stay inside its selected
    // tile, including the 0.008 UV gutter for oblique views.
    if(['Buildings','Town'].includes(part.name)){
      const tile=Number(part.label.split('_')[1])
      for(let j=0;j<part.uv.length;j+=8){
        const id=part.label.startsWith('FarStreet_')?3-j/8:
          part.name==='Buildings'&&j?(tile===2?3:2):tile
        const u=(id%2)*.5,v=Math.floor(id/2)*.5
        const corners=[u+.008,v+.008,u+.492,v+.008,u+.492,v+.492,u+.008,v+.492]
        assert.deepEqual(part.uv.slice(j,j+8),corners,part.label+' atlas')
      }
    }
    parts.push({...part,pos:vertices})
    offset+=part.pos.length
  }
  assert.equal(offset,pos.length)
  assert.equal(index,batch.index.length)
}
assert.equal(parts.length,city.objects.length)
assert.equal(unused.size,0,'unlisted meshes')
assert.equal(model.listMeshes().length,city.batches.length+inherited.length+strips.length)
assert.equal(textures.size,12)
assert.equal(model.listTextures().length,textures.size,'unused textures')
const images=model.listTextures().map(t=>t.getName())
assert.deepEqual(images,['Top','TopNormal','Side','SideNormal','Glass','Retired','Contact',...sheetOrder.values()])
const halfWidth=Math.max(...lanes.map(Math.abs))*spacing+spacing/2
for(const s of strips)for(const kind of types){
  assert.ok(Number.isFinite(clearance[s][kind])&&clearance[s][kind]>halfWidth,s+' '+kind+' clearance')
}
Object.assign(report,{inherited,geometry,sheets,images,
  corridor:{lanes:lanes.map(i=>i*spacing),halfWidth,above:.025,minimumAbsX:clearance}})

// Work from the decoded vertices in each part. The foot of a tree is the
// intersection of its two crossed cards, not the centre of either rectangle.
const point=(p,i)=>new T.Vector3().fromArray(p,3*i)
const mean=(p,...ids)=>ids.reduce((sum,i)=>sum.add(point(p,i)),new T.Vector3()).divideScalar(ids.length)
const cross=(a,b)=>a.x*b.z-a.z*b.x
function foot({pos:p},kind){
  if(kind==='Lamp'||kind==='ConcreteBarricade')return mean(p,2,3,10,11)
  if(kind!=='WinterTree')return mean(p,2,3)
  const a=point(p,2),b=point(p,6),u=point(p,3).sub(a),v=point(p,7).sub(b)
  const t=cross(b.sub(a),v)/cross(u,v)
  assert.ok(t>0&&t<1)
  return a.addScaledVector(u,t)
}
const counts={},anchors=[]
const labels={Block:'Shop',Lamp:'Lamp|Signal',WinterTree:'WinterTree',Sandbags:'Sandbags',Masonry:'Masonry',ConcreteBarricade:'ConcreteBarricade'}
const matched=new Set()
let maxFootError=0,maxShadeError=0
for(const [group,kind,x,y,h] of supports){
  const expected=new T.Vector3(x,h,-y)
  const pattern=new RegExp('^('+labels[kind]+')_')
  const part=pick(parts,o=>o.group===group&&pattern.test(o.label)&&foot(o,kind).distanceTo(expected)<.0001,group+' '+kind+' '+y)
  const base=foot(part,kind)
  assert.ok(!matched.has(part),part.label)
  matched.add(part)
  maxFootError=Math.max(maxFootError,base.distanceTo(expected))
  counts[kind]=(counts[kind]??0)+1
  const i=strips.indexOf(group)
  assert.ok(i>=0&&y>=3+i*section&&y<3+(i+1)*section,part.label)
  let shade
  if(kind!=='Block'){
    const shadow=pick(parts,o=>o.group===group&&o.label.startsWith('GroundShade_')&&
      mean(o.pos,0,1,2,3).setY(h).distanceTo(expected)<.0001,part.label+' shadow')
    shade=mean(shadow.pos,0,1,2,3)
    maxShadeError=Math.max(maxShadeError,Math.hypot(base.x-shade.x,base.z-shade.z))
  }
  anchors.push({i,base,y,shade,label:part.label})
}
assert.equal(anchors.length,148)
assert.equal(parts.filter(o=>o.label.startsWith('GroundShade_')).length,anchors.filter(o=>o.shade).length)

// Load the real update and material setup under Node. Only replace browser
// resource lookup and image decoding; embedded WebP bytes are checked above.
async function runtime(scene){
  const hooks=registerHooks({resolve(id,context,next){
    return next(id==='./resource'?'./resource.ts':id,context)
  }})
  const original=GLTFLoader.prototype.loadAsync
  try{
    globalThis.location={search:''}
    globalThis.document={getElementById:()=>null}
    GLTFLoader.prototype.loadAsync=function(path){
      assert.equal(path,'/street/frostline.glb')
      this.register(()=>({name:'EXT_texture_webp',loadTexture:()=>Promise.resolve(new T.Texture())}))
      return this.parseAsync(cityBytes.buffer.slice(cityBytes.byteOffset,cityBytes.byteOffset+cityBytes.byteLength),'')
    }
    const {createStreet}=await import('../src/street.ts')
    return await createStreet(scene)
  }finally{
    hooks.deregister()
    GLTFLoader.prototype.loadAsync=original
    delete globalThis.location
    delete globalThis.document
  }
}
const scene=new T.Scene(),street=await runtime(scene)
const sections=strips.map(s=>scene.getObjectByName(s))
const road=scene.getObjectByName('Highway_Asphalt'),walk=scene.getObjectByName('Highway_Paint')
const map=road.material.map
assert.equal(map.wrapT,T.MirroredRepeatWrapping)
scene.updateMatrixWorld(true)
const range=(p,k)=>[p.geometry.boundingBox.min[k],p.geometry.boundingBox.max[k]]
const surfaceRange=[road,walk].map(mesh=>range(mesh,'z').reverse().map(z=>-z))
const ray=new T.Raycaster(new T.Vector3(),new T.Vector3(0,-1,0))
function surface(mesh,x,y){
  ray.ray.origin.set(x,2,-y)
  const hit=ray.intersectObject(mesh,false)[0]
  assert.ok(hit,mesh.name+' hole at '+x+', '+y)
  return hit.point.y
}
const asphalt=surface(road,0,0)
const walkHeight=surface(walk,10,0)
near(asphalt,-.005,1e-6,'road')
near(walkHeight,.129,1e-6,'pavement')
// Check the decorative slabs as well as the fixed load-bearing pavement.
// The slabs travel with the support, so local overlap is invariant.
const slabs=parts.filter(o=>o.label.startsWith('Paving_'))
for(const anchor of anchors){
  const {i,base}=anchor
  anchor.top=walkHeight
  for(const {group,pos} of slabs){
    if(group!==strips[i])continue
    for(let j=0;j<pos.length;j+=12){
      if((base.x-pos[j])*(base.x-pos[j+6])<=0&&(base.z-pos[j+2])*(base.z-pos[j+8])<=0){
        anchor.top=Math.max(anchor.top,pos[j+1])
      }
    }
  }
}
const decks=sections.map((s,i)=>{
  const mesh=s.getObjectByName(s.name+'_Shade')
  const [end,begin]=range(mesh,'z').map(z=>-z)
  near(begin,3+i*section,1e-5,s.name+' start')
  near(end-begin,section,1e-5,s.name+' length')
  for(const side of [-1,1]){
    const sideVertices=mesh.geometry.attributes.position
    const y=[]
    for(let n=0;n<sideVertices.count;n++)if(sideVertices.getX(n)*side>0)y.push(-sideVertices.getZ(n))
    assert.deepEqual([Math.min(...y),Math.max(...y)],[begin,end])
  }
  return [begin,end]
})
const allFeet=[...anchors,...referenceFeet]
const frames=Math.ceil(loop*fps/speed)+1
assert.equal(frames,931)
const samples={sidewalk:0,roadside:0,shadows:0,behindFixedSurface:0}
const worst={},recycles=[]
function record(key,error,frame,label){
  if(!worst[key]||Math.abs(worst[key].error)<Math.abs(error))worst[key]={error,frame,label}
}
let first,previous
const coverage={rear:[Infinity,-Infinity],front:[Infinity,-Infinity]}
const include=(interval,x)=>{
  interval[0]=Math.min(interval[0],x)
  interval[1]=Math.max(interval[1],x)
}
const uv=road.geometry.attributes.uv
const vertices=road.geometry.attributes.position
for(let i=0;i<uv.count;i++)near(uv.getY(i)*19,vertices.getZ(i),.00002,'asphalt mapping')
for(let frame=0;frame<frames;frame++){
  const distance=frame*speed/fps
  street.update(distance)
  const offsets=sections.map(s=>s.position.z)
  if(!frame)first=offsets
  const ranges=decks.map(([a,b],i)=>[a-offsets[i],b-offsets[i]]).sort((a,b)=>a[0]-b[0])
  include(coverage.rear,ranges[0][0])
  include(coverage.front,ranges.at(-1)[1])
  if(previous)offsets.forEach((z,i)=>{
    const delta=z-previous[i]
    if(delta<0)recycles.push({frame,strip:strips[i],distance})
    near(delta+(delta<0?loop:0),speed/fps,1e-9,'unexpected strip motion')
  })
  previous=offsets
  for(let i=1;i<ranges.length;i++){
    const joint=ranges[i][0]
    record('seam',joint-ranges[i-1][1],frame,'joint '+i)
    for(const lane of lanes)near(surface(road,lane*spacing,joint),asphalt,1e-6,'seam height')
  }
  // Measure road displacement modulo two UV units for mirrored repeat.
  const phase=map.offset.y+distance/19
  record('asphaltScroll',(phase-2*Math.round(phase/2))*19,frame,road.name)
  for(const anchor of allFeet){
    const {i,base,y,shade,label}=anchor
    const forward=-base.z-offsets[i]
    const error=forward+distance-y
    record('longitudinal',error-loop*Math.round(error/loop),frame,label)
    const onRoad=anchor.top===undefined
    const [rear,front]=surfaceRange[onRoad?0:1]
    // A strip can wait for recycling behind the rear edge of both fixed
    // meshes. Count these cases separately, never as ground hits.
    if(forward<rear){
      assert.ok(forward<-14)
      samples.behindFixedSurface++
      continue
    }
    assert.ok(forward<=front,'overran fixed surface '+label)
    const h=surface(onRoad?road:walk,base.x,forward)
    if(onRoad){
      samples.roadside++
      record('roadside',base.y-h,frame,label)
    }else{
      samples.sidewalk++
      record('sidewalk',base.y-h,frame,label)
      record('paverOverlay',base.y-Math.max(h,anchor.top),frame,label)
      if(shade){
        samples.shadows++
        record('shadowLift',shade.y-Math.max(h,anchor.top),frame,label)
        near(shade.y-Math.max(h,anchor.top),.002,.00201,label+' shadow height')
      }
    }
  }
}
assert.equal(samples.sidewalk+samples.roadside+samples.behindFixedSurface,frames*allFeet.length)
assert.deepEqual(recycles.map(r=>r.strip).sort(),strips)
assert.ok(coverage.rear[1]<=-14&&coverage.front[0]>=loop-section-14)
const tolerances={seam:1e-6,asphaltScroll:1e-6,longitudinal:.0001,roadside:.00025,sidewalk:.00001,paverOverlay:.00401,shadowLift:.00401}
for(const [metric,tolerance] of Object.entries(tolerances))near(worst[metric].error,0,tolerance,metric)
street.update(loop)
const final=sections.map(s=>s.position.z)
assert.deepEqual(final,first,'strip closure at exactly 246 m')
Object.assign(report,{
  supports:{counts,total:anchors.length,shadows:anchors.filter(o=>o.shade).length,maxFootError,maxShadeError},
  timeline:{fps,speed,frames,firstFrame:0,lastFrame:frames-1,lastDistance:(frames-1)*speed/fps,
    exactLoop:{distance:loop,initialOffsets:first,finalOffsets:final},coverage,recycles},
  surfaces:{asphalt,walkHeight,roadRange:surfaceRange[0],sidewalkRange:surfaceRange[1]},
  samples,worst,tolerances,passed:true,
})
const json=JSON.stringify(report,null,2)+'\n'
if(out){
  mkdirSync(dirname(out),{recursive:true})
  writeFileSync(out,json)
  console.log('PASS',out,frames+' frames',allFeet.length+' supports')
}else process.stdout.write(json)
