import * as T from 'three'
import { closeIdle, idleFrames, idleKnee } from './idle'
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { asset } from './resource'
import type { chase } from './chase'
import rigData from './chase.json' with { type:'json' }

const clips=['Idle_Left','Idle_Back','Idle_Right','Fire_Left','Fire_Back','Fire_Right',
  'Turn_Left_Back','Turn_Back_Right','Settle_Left','Settle_Right']
const rows=[0,37,74,111,123,135,147,202,257,292]
type Drivers={parts:string[],drivers:Record<string,Record<string,[string,number,number,number]>>}

async function unpack(path:string){
  const response=await fetch(asset(path+'.gz'))
  if (!response.ok || !response.body) throw new Error(path)
  if(response.headers.get("Content-Encoding")==="gzip")return response.arrayBuffer()
  return new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
}

async function loadRider(id:string){
  const path='/riders/'+id+'-'
  const rose=id==='rose', amber=id==='amber'
  const [model,meta,coverage,...files]=await Promise.all([
    unpack(path+'model.glb').then(data=>new GLTFLoader().parseAsync(data,'')),
    fetch(asset(path+'rig.json')).then(r=>r.json() as Promise<Drivers>),
    new T.TextureLoader().loadAsync(asset(path+'coverage.png')),
    ...clips.map(name=>unpack(path+name+'.fbx'))
  ])
  const loader=new FBXLoader()
  const rigs=files.map(file=>loader.parse(file,''))
  const rig=rigs[0]
  const holder=new T.Group()
  holder.scale.setScalar(.01) // FBX centimetres
  holder.add(rig)
  const body=new T.Group()
  body.add(holder)
  const bones=new Map<string,T.Bone>()
  rig.traverse(o=>{if(o instanceof T.Bone)bones.set(o.name,o)})
  function bone(name:string){
    const obj=bones.get(T.PropertyBinding.sanitizeNodeName(name))
    if(!obj) throw new Error('缺少骨骼 '+name)
    return obj
  }
  const mixer=new T.AnimationMixer(rig)
  const actions=rigs.map((source,i)=>{
    const clip=source.animations[0]
    clip.name=clips[i]
    if(i<3)closeIdle(clip)
    const action=mixer.clipAction(clip)
    action.setLoop(T.LoopOnce,1)
    action.clampWhenFinished=true
    action.paused=true
    return action
  })

  // Local translations in the Blender bone's rest coordinates drive shape keys.
  const channels=new Map<T.Bone,()=>void>()
  const values=new Map<T.Bone,T.Vector3>()
  function channel(name:string){
    const b=bone(name)
    if(!values.has(b)){
      const origin=b.position.clone(), inv=b.quaternion.clone().invert(), value=new T.Vector3()
      channels.set(b,()=>value.subVectors(b.position,origin).applyQuaternion(inv))
      values.set(b,value)
    }
    return values.get(b)!
  }
  const shapes:((view:number)=>void)[]=[]
  const gates:((row:number)=>void)[]=[]
  const table=document.createElement('canvas')
  table.width=coverage.image.width
  table.height=coverage.image.height
  const ctx=table.getContext('2d')!
  ctx.drawImage(coverage.image,0,0)
  const pixels=ctx.getImageData(0,0,table.width,table.height).data
  const tableWidth=table.width
  let previousRow=-1
  const maps=new Set<T.Texture>([coverage])
  const sole={value:new T.Vector4()},orbit={value:new T.Vector2()}
  const materials=new Map<string,T.MeshBasicMaterial>()
  let skeleton:T.Skeleton|undefined
  const meshes:T.SkinnedMesh[]=[]
  model.scene.traverse(o=>{if(o instanceof T.SkinnedMesh)meshes.push(o)})
  for(const mesh of meshes){
    const original=mesh.material as T.MeshStandardMaterial
    if(original.normalMap)maps.add(original.normalMap)
    const name=mesh.userData.name as string
    const geo=mesh.geometry
    // GLB supplies inverse binds and weights. All pieces share one FBX pose.
    skeleton??=new T.Skeleton(mesh.skeleton.bones.map(b=>bone(b.name)),mesh.skeleton.boneInverses)
    mesh.bind(skeleton,mesh.bindMatrix)
    mesh.frustumCulled=false
    body.add(mesh)
    let mat=materials.get(original.name)
    if(!mat){
      maps.add(original.map!)
      mat=new T.MeshBasicMaterial({map:original.map,side:T.DoubleSide,alphaTest:.32,
        color:original.name.includes('Flash')?0xffffff:0xe3cad5,fog:false,vertexColors:true})
      if(rose){
        // V109 "Puppet projection • foot contact" is evaluated after the
        // armature. The FBX contains layer depths for ordering parts, which
        // would move the turn meshes toward the lens without this modifier.
        mat.onBeforeCompile=shader=>{
          shader.uniforms.sole=sole
          shader.uniforms.orbit=orbit
          shader.vertexShader=`
            attribute float depthDrift;
            uniform vec4 sole;
            uniform vec2 orbit;
          `+shader.vertexShader.replace('#include <skinning_vertex>',`
            #include <skinning_vertex>
            float lateral=smoothstep(sole.x,sole.y,transformed.x);
            float foot=mix(sole.z,sole.w,lateral)*(1.-smoothstep(.05,.62,transformed.y));
            float knee=(1.-smoothstep(-.19,-.05,transformed.x))*
              smoothstep(.18,.52,transformed.y)*(1.-smoothstep(.52,.90,transformed.y));
            transformed.x+=orbit.x*depthDrift+orbit.y*knee;
            transformed.z=transformed.z*.032-foot*3.3;
            transformed.y-=foot;
          `)
        }
      }
      materials.set(original.name,mat)
    }
    mesh.material=mat
    const alpha=geo.getAttribute('color') as T.BufferAttribute
    const column=meta.parts.indexOf(name)
    if(rose){
      const drift=(rigData.drift as Record<string,number>)[name]
      if(drift===undefined)throw new Error('缺失车载修正 '+name)
      geo.setAttribute('depthDrift',new T.BufferAttribute(new Float32Array(alpha.count).fill(drift),1))
      const uv=geo.getAttribute('uv1')
      const offsets=new Int32Array(alpha.count)
      for(let i=0;i<alpha.count;i++){
        offsets[i]=4*(Math.floor(uv.getX(i)*tableWidth)+Math.floor(uv.getY(i)*7)*327*tableWidth)
      }
      gates.push(row=>{
        let on=false
        for(let i=0;i<offsets.length;i++){
          const a=pixels[offsets[i]+row*tableWidth*4]/255
          alpha.setW(i,a)
          if(a>.01)on=true
        }
        mesh.visible=on
        alpha.needsUpdate=true
      })
    }else{
      const cut=geo.getAttribute('_coverage'), sweep=geo.getAttribute('_sweep')
      gates.push(row=>{
        const offset=(row*tableWidth+column)*4
        mesh.visible=column<0 ? row>=111&&row<147&&(row-111)%12<4&&name==='Pulse.'+['L','B','R'][Math.floor((row-111)/12)] : pixels[offset]>0
        if(!mesh.visible)return
        for(let i=0;i<alpha.count;i++){
          const value=amber&&column>=0 ?
            T.MathUtils.clamp(cut.getX(i)+14*pixels[offset+1]/255,0,1)*
            T.MathUtils.clamp(sweep.getX(i)+2.6*pixels[offset+2]/255-.8,0,1):1
          alpha.setW(i,value)
        }
        alpha.needsUpdate=true
      })
    }
    for(const [key,index] of Object.entries(mesh.morphTargetDictionary??{})){
      const weights=mesh.morphTargetInfluences!
      const driver=meta.drivers[name]?.[key]
      if(driver){
        const [source,axis,gain,gate]=driver, value=channel(source)
        shapes.push(view=>{
          const v=value.getComponent(axis)*gain
          weights[index]=gate<0?v:gate===view?1-v:0
        })
      }else if(id==='rosalia'){
        const event=channel('FX.Case')
        shapes.push(()=>{
          const t=T.MathUtils.clamp(event.y,0,1)
          weights[index]=key==='Arc'?4*t*(1-t):t
        })
      }
    }
  }
  let current=-1
  function pose(index:number,t:number){
    const action=actions[index]
    if(index!==current){
      if(current>=0)actions[current].stop()
      current=index
      action.play()
    }
    // Frame zero is a bind pose. Keep fractional time for mixer interpolation.
    const frame=t*(Math.round(action.getClip().duration*24)-1)
    action.time=(1+frame)/24
    mixer.update(0)
    if(rose && index<3)orbit.value.y=index===0?idleKnee(frame):0
    const row=rows[index]+(index<3?Math.round(frame)%idleFrames:Math.round(frame))
    if(row!==previousRow){
      previousRow=row
      for(const apply of gates)apply(row)
    }
    const view=index<6?index%3:index<8?index-6+Number(frame>=28):index===8?0:2
    channels.forEach(apply=>apply())
    for(const apply of shapes)apply(view)
  }
  function dispose(){
    mixer.stopAllAction()
    mixer.uncacheRoot(rig)
    skeleton?.dispose()
    for(const m of meshes)m.geometry.dispose()
    materials.forEach(m=>m.dispose())
    maps.forEach(m=>m.dispose())
    body.removeFromParent()
  }
  return {body,pose,dispose,sole,orbit}
}

export function riderLayer(scene:T.Scene,renderer:T.WebGLRenderer){
  let active:Awaited<ReturnType<typeof loadRider>>
  let requested=''
  async function select(id:string){
    if(requested===id)return
    requested=id
    const next=await loadRider(id)
    if(requested!==id){next.dispose();return}
    // Prime the skinning and morph shader variants for all views before play.
    // The first switch to a hidden part would otherwise upload it mid-turn.
    const target=new T.WebGLRenderTarget(16,16,{samples:2,colorSpace:T.SRGBColorSpace})
    const camera=new T.OrthographicCamera(-2,2,2,-2,.01,10)
    camera.position.z=4
    const stage=new T.Scene()
    stage.add(next.body)
    const prior=renderer.getRenderTarget()
    renderer.setRenderTarget(target)
    renderer.render(stage,camera)
    renderer.setRenderTarget(prior)
    target.dispose()
    active?.dispose()
    active=next
    scene.add(active.body)
  }
  const aim=new T.Vector3()
  let idleStart=0, idleView=-1, previousTime=0
  function sync(p:ReturnType<typeof chase>,time:number,last:number,period:number,settled:number){
    const {body,pose}=active
    active.sole.value.fromArray(p.contact)
    active.orbit.value.fromArray(p.contact,4)
    const angle=p.angle
    const view=p.view
    const duration=Math.min(.235,period)
    const reset=time<previousTime || idleView!==view
    previousTime=time
    idleView=-1
    if(p.motion && settled===0){
      pose(p.motion.index,p.motion.t)
    }else if(last<duration)pose(3+view,last/duration)
    else if(settled>0&&settled<.55&&view!==1)pose(view===0?8:9,settled/.55)
    else {
      if(reset)idleStart=time
      idleView=view
      pose(view,((time-idleStart)*24%idleFrames)/idleFrames)
    }
    body.position.set(p.x,p.y,p.z)
    body.quaternion.copy(p.rotation)
    body.scale.setScalar(p.scale)
    aim.set((angle>0?.48:-.31)*T.MathUtils.smoothstep(Math.abs(angle),.2,.85),1.28,view===1?-.17:.008)
    return body.localToWorld(aim)
  }
  return {select,sync}
}
