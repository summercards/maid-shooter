// Check the CPU skinning itself, without rasterising the entire game.
// The companion browser test covers WebGL, the panel, audio and handoff.
import assert from 'node:assert/strict'
import { mkdirSync,writeFileSync } from 'node:fs'
import { build } from 'vite'
import { runInNewContext } from 'node:vm'
import atlas from '../src/amberParts.json' with {type:'json'}

const [out]=await build({
  configFile:false,logLevel:'error',
  build:{write:false,minify:false,lib:{entry:'src/amberDialogue.ts',name:'Probe',formats:['iife']}},
  plugins:[{name:'portrait-mesh-inspection',enforce:'pre',transform(code,id){
    if(!id.endsWith('amberDialogue.ts'))return
    const model=code.slice(0,code.indexOf('let puppet:'))
    assert.ok(model.includes('renderer.render(scene,camera)'))
    return model.replace('new T.WebGLRenderer({canvas,context,alpha:true})','{setClearColor(){},render(){},setSize(){}}')
      .replace('return {canvas,draw,resize','return {canvas,draw,meshes,resize')+'\nexport {makePuppet,signals}'
  }}]
})
const context={document:{createElement:()=>({getContext:()=>({}),setAttribute(){}})},console}
runInNewContext(out.output[0].code,context)
const {makePuppet,signals}=context.Probe
const {draw,meshes}=makePuppet({})
assert.equal(meshes.length,Object.keys(atlas.parts).length)
let low=Infinity,high=0,triangles=0
for(const p of Object.values(atlas.parts)){
  assert.ok(p.u>=0&&p.v>=0&&p.u+p.w*atlas.scale<=atlas.width&&p.v+p.h*atlas.scale<=atlas.height)
}
// Measure identical points in the painted texture even when the mesh
// resolution changes. Remove root, head and breathing motion before
// evaluating the secondary movement in the local portrait frame.
function marker(name,x,y){
  const {points,pos,mesh}=meshes.find(m=>m.name===name)
  const indices=mesh.geometry.index.array
  for(let k=0;k<indices.length;k+=3){
    const i=indices[k],j=indices[k+1],l=indices[k+2]
    const a=points[i],b=points[j],c=points[l]
    const bx=b.px-a.px,by=b.py-a.py,cx=c.px-a.px,cy=c.py-a.py
    const det=bx*cy-by*cx
    const u=((x-a.px)*cy-(y-a.py)*cx)/det
    const v=((y-a.py)*bx-(x-a.px)*by)/det
    if(u< -1e-6||v< -1e-6||u+v>1.000001)continue
    const w=1-u-v, lift=w*a.lift+u*b.lift+v*c.lift
    return s=>{
      const dx=w*pos.getX(i)+u*pos.getX(j)+v*pos.getX(l)-400-s.x
      const dy=w*pos.getY(i)+u*pos.getY(j)+v*pos.getY(l)-661-s.y
      const X=380+dx*Math.cos(s.lean)+dy*Math.sin(s.lean)
      const Y=630-dx*Math.sin(s.lean)+dy*Math.cos(s.lean)
      if(name==='torso')return Y-y-lift*s.lift
      return 388+(X-388)*Math.cos(s.roll)+(Y-231-s.lift-s.bob)*Math.sin(s.roll)-x
    }
  }
  throw Error('Missing marker at '+[x,y])
}
const markers={
  near:marker('torso',401,367),far:marker('torso',548,387),
  nearEdge:marker('torso',404,429),farEdge:marker('torso',543,450),
  hem:marker('torso',430,447),belly:marker('torso',466,471),
  left:marker('backHair',248,211),right:marker('backHair',474,220),
}
const torso=meshes.find(m=>m.name==='torso')
// Include the circled shirt band, ribs and abdomen. Also probe the collar,
// far shoulder and the side of the rib cage under the near arm.
const pinned=torso.points.flatMap(({px:x,py:y},j)=>{
  const band=x>=370&&x<=541&&y>=442+Math.max(0,x-480)*.56&&y<532
  const shoulder=y>270&&y<293&&x>341&&x<455
  const deltoid=x>=495&&x<=519&&y>307&&y<316
  const side=x>305&&x<326&&y>310&&y<380
  return band||shoulder||deltoid||side?[j]:[]
})
assert.ok(pinned.length>200)
// The two rows on each side of a cut share rest coordinates and UVs.
// They may overlap during animation, but should never open a hole.
const stride=torso.mesh.geometry.parameters.widthSegments+1
const seams=[]
for(let j=stride;j<torso.points.length;j++){
  const a=torso.points[j-stride],b=torso.points[j]
  if(Math.abs(a.py-b.py)<.0001&&Math.abs(a.px-b.px)<.0001)seams.push(j)
}
assert.equal(seams.length,2*stride)
const area=new Map()
for(const {name,mesh,points} of meshes){
  const uv=mesh.geometry.getAttribute('uv'),tile=atlas.parts[name]
  for(const [j,{px,py}] of points.entries()){
    assert.ok(Math.abs(atlas.width*uv.getX(j)-tile.u-(px-tile.x)*atlas.scale)<.0001)
    assert.ok(Math.abs(atlas.height*(1-uv.getY(j))-tile.v-(py-tile.y)*atlas.scale)<.0001)
  }
  const index=mesh.geometry.index.array,base=[]
  for(let k=0;k<index.length;k+=3){
    const a=points[index[k]],b=points[index[k+1]],c=points[index[k+2]]
    const value=(c.px-a.px)*(b.py-a.py)-(b.px-a.px)*(c.py-a.py)
    assert.ok(value>0)
    base.push(value)
  }
  area.set(name,base)
}
const records=['beat,frame60,seconds,'+Object.keys(markers).join(',')+',maxPinnedError']
for(let beat=0;beat<3;beat++){
  const samples=[]
  let maxError=0
  let early=0,idle=0,locks=0,blinks=0,mouth=0
  for(let i=0;i<=360;i++){
    const t=i/60
    const s=signals(t,beat,17)
    if(i<90){
      early=Math.max(early,Math.abs(s.cloth))
      locks=Math.max(locks,Math.abs(s.locks))
    }else if(i>180)idle=Math.max(idle,Math.abs(s.cloth))
    if(s.blink>.95)blinks++
    if(s.mouth>.5)mouth++
    if(t>=3.8)assert.equal(s.mouth,0)
    draw(t,beat,17)
    const trace=Object.values(markers).map(m=>m(s))
    samples.push(trace)
    let error=0
    const cos=Math.cos(s.lean),sin=Math.sin(s.lean)
    for(const j of seams){
      const dx=torso.pos.getX(j-stride)-torso.pos.getX(j)
      const dy=torso.pos.getY(j-stride)-torso.pos.getY(j)
      assert.ok(Math.abs(dx*cos+dy*sin)<.001,'Horizontal seam drift')
      assert.ok(dy*cos-dx*sin>= -.001,'Exposed gap at a shirt fold')
    }
    for(const j of pinned){
      const {px,py,lift}=torso.points[j]
      const x=px-380,y=py+lift*s.lift-630
      error=Math.max(error,Math.hypot(torso.pos.getX(j)-(400+s.x+cos*x-sin*y),
        torso.pos.getY(j)-(661+s.y+sin*x+cos*y)))
    }
    maxError=Math.max(maxError,error)
    records.push([beat,i,...[t,...trace,error].map(x=>x.toFixed(5))].join(','))
    for(const {name,mesh,pos} of meshes){
      if(!mesh.visible)continue
      const indices=mesh.geometry.index.array,p=pos.array
      const reference=area.get(name)
      for(let k=0;k<indices.length;k+=3){
        const a=3*indices[k],b=3*indices[k+1],c=3*indices[k+2]
        const ratio=((p[c]-p[a])*(p[b+1]-p[a+1])-(p[b]-p[a])*(p[c+1]-p[a+1]))/reference[k/3]
        if(!(ratio>0))throw new Error(name+' inverted triangle at '+t+' on beat '+beat)
        low=Math.min(low,ratio)
        high=Math.max(high,ratio)
        triangles++
      }
    }
  }
  const peaks=Object.fromEntries(Object.keys(markers).map((key,index)=>{
    const entrance=samples.slice(0,90).map(row=>row[index])
    const rest=samples.slice(180).map(row=>Math.abs(row[index]))
    const min=Math.min(...entrance),max=Math.max(...entrance)
    return [key,{min:+min.toFixed(3),max:+max.toFixed(3),frame:entrance.indexOf(min),
      idle:+Math.max(...rest).toFixed(3)}]
  }))
  console.log({beat,pinned:pinned.length,maxError,peaks})
  assert.ok(maxError<.001,'Ribs or shoulders inherited spring motion')
  for(const key of ['hem','belly'])assert.ok(samples.every(row=>
    Math.abs(row[Object.keys(markers).indexOf(key)])<.001),key+' moved relative to the rib cage')
  assert.ok(early>idle*3&&idle>2&&idle<3&&locks>35&&blinks>=2&&mouth>20)
  for(const key of ['near','far']){
    assert.ok(peaks[key].min< -25&&peaks[key].max>12)
    assert.ok(peaks[key].idle<2.5&&peaks[key].idle>1)
  }
  for(const key of ['nearEdge','farEdge']){
    assert.ok(peaks[key].min< -9&&peaks[key].max>6)
  }
  assert.ok(peaks.nearEdge.frame>peaks.near.frame&&peaks.farEdge.frame>peaks.far.frame)
  for(const key of ['left','right'])assert.ok(peaks[key].max>20&&peaks[key].idle<4)
}
if(process.argv.includes('--csv')){
  const dir='playtest-output/amber-dialogue'
  mkdirSync(dir,{recursive:true})
  writeFileSync(dir+'/mesh.csv',records.join('\n')+'\n')
}
console.log('No folded triangles',{low,high,triangles})
