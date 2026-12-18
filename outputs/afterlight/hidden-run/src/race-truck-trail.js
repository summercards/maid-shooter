import * as T from 'three'
import {SplatBuilder,randomStream} from './gaussian.js'
import {sampleTruck,frontAxles,rearAxles,kingpin} from './race-truck-motion.js'
const {sin,cos,min,max,exp}=Math,{smoothstep:ss}=T.MathUtils

// Positions are in the intersection's local frame, so a braked tyre leaves a
// trail on the pavement rather than dragging its cloud around with the cab.
function contact(a,x,z,front){
  const w=front?a.yaw:a.trailer,l=x-kingpin
  return [a.X+l*cos(w)+z*sin(w),a.Z-l*sin(w)+z*cos(w)]
}
function traces(group,index){
  const vertices=[],faces=[],colours=[]
  // Accumulated, interrupted rubber deposits on the damp aggregate.
  const material=new T.MeshBasicMaterial({vertexColors:true,transparent:true,opacity:.59,depthWrite:false,side:T.DoubleSide})
  const tracks=[]
  const start=.68,end=2.91
  for(const front of [true,false])for(const x of front?[frontAxles[0],frontAxles[2]]:[rearAxles[1],rearAxles[3]]){
    for(const side of [-1,1])for(const q of [-1,1])tracks.push([front,x,side*1.043+q*.097])
  }
  const state={index},n=67
  for(let j=0;j<=n;j++){
    const t=start+(end-start)*j/n
    sampleTruck(state,t)
    for(const [front,x,z] of tracks){
      const base=vertices.length/3
      const width=(.059+.021*sin(j*1.29+x))*min(1,state.slip*6)
      for(const offset of [-width,width]){
        const [u,v]=contact(state,x,z+offset,front)
        const value=.004+.008*sin(31*t+x)**2
        vertices.push(u,.019,v)
        colours.push(value,value*.92,value*.91)
      }
      if(j){
        const b=base-tracks.length*2
        faces.push(b,b+1,base,b+1,base+1,base)
      }
    }
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
  geo.setAttribute('color',new T.Float32BufferAttribute(colours,3))
  geo.setIndex(faces)
  const marks=new T.Mesh(geo,material)
  group.add(marks)
  return time=>geo.setDrawRange(0,6*tracks.length*Math.floor(n*min(1,max(0,(time-start)/(end-start)))))
}
export function truckTrail(group,index){
  const rng=randomStream(3207+index*419),signed=()=>rng()*2-1,starts=[]
  const marks=traces(group,index),anchors={index}
  const chunks=288,mesh=new T.InstancedMesh(new T.IcosahedronGeometry(1,0),new T.MeshStandardMaterial({flatShading:true,roughness:.91}),chunks)
  mesh.frustumCulled=false
  mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
  mesh.name='Skidding grit'
  group.add(mesh)
  const pebbles=[],part=new T.Object3D()
  for(let i=0;i<chunks;i++){
    const birth=.842+rng()*1.74,a=sampleTruck(anchors,birth)
    const front=i%3>0,axles=front?frontAxles:rearAxles
    const x=axles[i%axles.length],sign=i%2?1:-1
    const [u,v]=contact(a,x,sign*1.11,front),size=.012+.044*rng()**3
    const w=front?a.yaw:a.trailer,b=.18+.17*rng(),slip=a.v*a.slip
    const vx=-cos(w)*slip*b+signed()*3,vz=sin(w)*slip*b+sign*(.39+rng()*3.2)
    const lift=.73+rng()**2*3.26
    pebbles.push({u,v,vx,vz,lift,birth,size})
    const bright=.04+rng()**3*.33
    mesh.setColorAt(i,new T.Color(bright*1.13,bright,bright*.88))
  }
  // Three populations of elliptical Gaussian kernels: road spray, fine hot
  // brake smoke and low-contrast columns issuing from both exhaust stacks.
  for(let i=0;i<47;i++){
    const diesel=i>=33,kick=i>=27&&i<33
    const birth=diesel?.082+(i-33)*.557:kick?4.71+(i-27)*.28:.839+i*.071
    const a=sampleTruck(anchors,birth),front=diesel||i%3>0
    const x=diesel?-8.39:front?frontAxles[(i+1)%3]:rearAxles[i%4]
    const side=i%2?1:-1,[u,v]=contact(a,x,side*1.089,front)
    const plume=new T.Group(),cloud=new SplatBuilder()
    group.add(plume)
    const count=diesel?13:29
    for(let j=0;j<count;j++){
      const s=.128+rng()**2*.417,glint=rng()**2*.28,n=j/count
      const colour=diesel?.032+.056*rng():.218+glint
      const lift=diesel?n*1.22:.037+n*.58
      cloud.add(diesel?.16*signed():signed()*.841,lift+signed()*.171,signed()*(diesel?.173:.498),
        s*(diesel?.56:1.38),s*.77,s*(diesel?.6:1.03),[signed()*.4,signed()*.64,signed()*.47],
        colour*(diesel?.9:1.19),colour,colour*(diesel?1.1:.817),.053+rng()*.09)
    }
    const step=cloud.finish(plume),w=front?a.yaw:a.trailer
    const vx=-cos(w)*a.v*.088+signed()*.83,vz=sin(w)*a.v*.088+side*(.49+rng()*.58)
    const life=diesel?1.04:1.96+rng()*1.39
    const strength=diesel?.28:kick?.43:(.49+.6*ss(a.v,2.4,10))*a.demand
    starts.push(t=>{
      const age=t-birth
      plume.visible=age>=0&&age<life
      if(!plume.visible)return
      const k=age/life,growth=1-exp(-1.17*age),spread=.343+1.8*growth+.74*k
      plume.position.set(u+vx*growth-.51*k,(diesel?4.895:.095)+k*(diesel?1.18:.73),v+vz*growth+.21*k)
      plume.scale.set(spread,spread*(diesel?.64:.78),spread)
      plume.rotation.y=w+side*k*.49
      step(t,strength*ss(age,0,.113)*(1-ss(k,.081,1)))
    })
  }
  return a=>{
    const t=a.time
    marks(t)
    for(const fn of starts)fn(t)
    let count=0
    for(const {u,v,vx,vz,lift,birth,size} of pebbles){
      const age=t-birth
      if(age<0||age>2.41)continue
      let h=age,velocity=lift
      for(let i=0;i<3&&h>velocity/4.905;i++){h-=velocity/4.905;velocity*=.416}
      const y=max(0,h*(velocity-4.905*h))
      const m=.93*(1-exp(-age*1.26)),s=size*(1-ss(age,1.61,2.41))
      part.position.set(u+vx*m,y+.51*s,v+vz*m)
      part.rotation.set(m*13+u,age*8+v,m*6)
      part.scale.set(s*1.23,s*.67,s)
      part.updateMatrix()
      mesh.setMatrixAt(count++,part.matrix)
    }
    mesh.count=count;mesh.visible=count>0
    mesh.instanceMatrix.needsUpdate=true
  }
}
