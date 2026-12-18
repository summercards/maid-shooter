import * as T from 'three'
import {SplatBuilder,randomStream} from './gaussian.js'

const {smoothstep:ss,clamp,lerp}=T.MathUtils
const {sin,cos,abs,max,min,floor,fround:f}=Math
const V=()=>new T.Vector3(),fract=x=>x-floor(x)
const CLOUDS=216,FLAKES=384
// Match the coarse wetness field used by pavement(). Keep 32 bit rounding in
// the hash: even a different dot product precision gives different puddles.
function hash(x,y){
  let a=fract(f(x*f(.1031))),b=fract(f(y*f(.1031)))
  const h=f(f(f(a*f(b+f(33.33)))+f(b*f(a+f(33.33))))+f(a*f(a+f(33.33))))
  a=f(a+h);b=f(b+h)
  return fract(f(f(a+b)*a))
}
function noise(x,y){
  const a=floor(x),b=floor(y),u=ss(x-a,0,1),v=ss(y-b,0,1)
  return lerp(lerp(hash(a,b),hash(a+1,b),u),lerp(hash(a,b+1),hash(a+1,b+1),u),v)
}
function wetness(x,s){
  return ss(noise(x*.45,s*.118)+.29*(noise(x*4.2,s*4.2)-.5),.448,.64)
}

// One live Gaussian buffer for all cars. The existing covariance projection
// and depth-tested fragment kernel remain unchanged. Repack only live means,
// in camera order, as the anisotropic plumes drift and grow independently.
function spray(root,puffs){
  const source=new SplatBuilder()
  for(let i=0;i<puffs.length;i++)source.add(0,0,0,.1,.1,.2,[0,0,0],0,0,0,0)
  source.finish(root)
  const mesh=root.children[0],geo=mesh.geometry,buffer=geo.attributes.meanAlpha.data
  const a=buffer.array,sorted=[],screen=new T.Vector2(),mv=new T.Matrix4()
  mesh.name='Wet spray and shoulder dust'
  mesh.userData.prepareSplats=(renderer,cam)=>{
    renderer.getDrawingBufferSize(screen)
    mesh.material.uniforms.pixel.value=.75/screen.y
    const m=mv.multiplyMatrices(cam.matrixWorldInverse,mesh.matrixWorld).elements
    sorted.length=0
    for(const item of puffs){
      if(item.life<=0)continue
      const {x,y,z}=item.p
      item.depth=-(m[2]*x+m[6]*y+m[10]*z+m[14])
      if(item.depth>.32&&item.depth<160)sorted.push(item)
    }
    sorted.sort((a,b)=>b.depth-a.depth)
    let i=0
    for(const b of sorted){
      const t=1-b.life/b.duration,r=b.radius+t*b.growth
      const d=r*r,extra=d*b.stretch*(1-.79*t)
      const {x,y,z}=b.axis
      a[i++]=b.p.x;a[i++]=b.p.y;a[i++]=b.p.z
      a[i++]=b.alpha*(1-ss(t,.024,1))*ss(b.depth,.38,1.85)
      a[i++]=b.r;a[i++]=b.g;a[i++]=b.b
      a[i++]=d+extra*x*x;a[i++]=extra*x*y;a[i++]=extra*x*z
      a[i++]=d*.48+extra*y*y;a[i++]=extra*y*z;a[i++]=d+extra*z*z
    }
    geo.instanceCount=sorted.length
    if(i){
      buffer.clearUpdateRanges();buffer.addUpdateRange(0,i);buffer.needsUpdate=true
    }
  }
  return mesh
}

export function roadGrit(scene,track,g){
  const root=new T.Group()
  root.name='Rolling contact debris'
  scene.add(root)
  const point=()=>({p:V(),v:V(),life:0})
  const mist=Array.from({length:CLOUDS},()=>({...point(),axis:V()}))
  const chips=Array.from({length:FLAKES},()=>({...point(),color:new T.Color()}))
  const dust=spray(root,mist)
  const bits=new T.InstancedMesh(new T.OctahedronGeometry(1),new T.MeshBasicMaterial({fog:true}),FLAKES)
  bits.name='Ballistic grit, droplets and glowing iron'
  bits.instanceMatrix.setUsage(T.DynamicDrawUsage);bits.count=0
  bits.frustumCulled=false;bits.castShadow=false;bits.receiveShadow=false
  bits.setColorAt(0,new T.Color());bits.instanceColor.setUsage(T.DynamicDrawUsage)
  root.add(bits)
  const zAxis=V().set(0,0,1),spin=V(),origin=V(),scrape=V(),light=new T.Color(),tmp=new T.Object3D()
  const history=g.field.map(()=>({v:V(),land:0,seen:false,rail:0}))
  let last=0,cloudIndex=0,bitIndex=0,random=randomStream(9214)
  const signed=()=>2*random()-1
  function reset(){
    last=0;root.visible=false;bits.count=0;cloudIndex=bitIndex=0
    random=randomStream(9214)
    for(const p of mist)p.life=0
    for(const p of chips)p.life=0
    for(const h of history){h.seen=false;h.land=h.rail=0}
  }
  reset()
  function puff(car,p,dir,wet,shade,effort){
    const q=mist[cloudIndex++%CLOUDS]
    const water=random()<wet
    q.life=q.duration=(water?.3:.49)*(.72+.71*random())
    q.p.copy(p).addScaledVector(car.up,.087+random()*.08)
      .addScaledVector(car.across,dir*(.11+.12*random()))
    q.v.copy(car.velocity).multiplyScalar(.28+.42*random())
      .addScaledVector(car.up,.43+random()*(1.37+effort))
      .addScaledVector(car.across,dir*(.48+random()*2.12)+signed()*.76-car.slip*4)
    q.axis.copy(car.forward).addScaledVector(car.across,-dir*.36+signed()*.25)
      .addScaledVector(car.up,-.16*random()).normalize()
    q.stretch=1.7+random()*3.85
    q.radius=.086+random()*.138
    q.growth=(water?.29:.46)+.34*random()
    q.alpha=(.037+.063*random())*(.71+effort*.49)
    const sun=shade*(.72+.46*random())
    q.r=(water?.46:.41)*sun;q.g=(water?.483:.293)*sun;q.b=(water?.51:.184)*sun
  }
  function speck(car,p,dir,wet,shade,spark=false){
    const q=chips[bitIndex++%FLAKES]
    const drop=!spark&&random()<wet
    q.p.copy(p)
    if(!spark)q.p.addScaledVector(car.across,.1*signed())
    q.floor=car.position.y-.035
    q.spark=spark;q.water=drop;q.rebound=!drop
    q.radius=spark?.008+.009*random():drop?.005+.009*random():.011+.016*random()
    q.life=q.duration=.17+(.19+(drop?0:.175))*random()
    q.v.copy(car.velocity).multiplyScalar((spark?.11:.23)+random()*.49)
      .addScaledVector(car.across,dir*(.61+random()*(spark?6.33:3.17))+signed())
      .addScaledVector(car.up,.7+random()*(spark?3.17:2.31))
    const k=shade*(.41+.91*random())
    if(spark)q.color.setRGB(1.39+1.26*random(),.29+.44*random(),.046)
    else if(drop)q.color.setRGB(.49*k,.57*k,.65*k)
    else q.color.setRGB(.28*k,.205*k,.131*k)
    q.spin=random()*13-6.5
  }
  function emit(car,dt,phase){
    const h=history[car.id],gap=car.s-g.player.s
    const hero=car===g.player
    if(car.out||gap< -32||gap>139||!hero&&abs(car.position.y-g.player.position.y)>7.3){
      h.seen=false;return
    }
    const prev=h.seen,landed=prev&&!h.land&&car.contacts&&h.v.y< -1.4
    const decel=prev?h.v.dot(car.across)-car.velocity.dot(car.across):0
    h.v.copy(car.velocity);h.land=car.contacts;h.seen=true
    const speed=ss(car.speed,4.4,33)
    h.rail=max(0,h.rail-dt)
    if(!speed||!car.contacts||car.up.y<.56)return
    const density=(hero?1:.62*(1-ss(abs(gap),43,140)))*phase
    const brake=clamp(car.brake,0,1),slip=ss(abs(car.slip),.035,.46)
    const effort=clamp(.67*brake+.72*slip+.33*ss(abs(car.steer),.011,.12)+(landed?.71:0),0,1)
    const side=car.kind==='truck'?1.19:car.kind==='bike'?.29:.83
    const width=track.width(car.s)
    const under=car.level&&car.s>330&&car.s<1470||car.level&&car.s>2050&&car.s<2480&&car.x<2
    const shade=under?.42+.22*cos(car.s*.49)**2:.84+.16*sin(car.s*.193)
    const away=width-abs(car.x)-side
    // Only a rail contact or a measured lateral impulse right at a barrier
    // produces sparks. Mere proximity to the shoulder releases grit alone.
    const impact=abs(decel)
    if(h.rail<=0&&(car.contact==='rail'||away<.57&&impact>.93)){
      const sign=impact>.44?Math.sign(decel):Math.sign(car.x)||1
      scrape.copy(car.position).addScaledVector(car.across,sign*(side+.119))
        .addScaledVector(car.up,.31+.18*random()).addScaledVector(car.forward,signed()*1.48)
      const n=Math.ceil((4+min(16,impact*2.8))*density)
      for(let i=0;i<n;i++)speck(car,scrape,-sign,0,shade,true)
      puff(car,scrape,-sign,.04,shade,1)
      h.rail=.072+.063*random()
    }
    const brakingSurge=landed?1.73:.0
    for(let i=2;i<4;i++){
      const dir=i===2?-1:1
      if(!car.drive.wheelIsInContact(i))continue
      const x=car.x+dir*side,s=car.s-car.wheelBase*.5
      const wet=wetness(x,s),edge=ss(abs(x),width-3.15,width-.36)
      const grit=edge+.67*effort+ss(s,2510,2640)*.58
      const rate=speed*density
      // Independent stochastic arrivals break up the plume at both low and
      // high frame rates. Random sub-frame offsets keep bursts off one line.
      const n=floor(((1.37+9.2*wet+6.1*grit+4.2*effort)*dt+brakingSurge)*rate+random())
      if(!n)continue
      const contact=car.drive.wheelContactPoint(i)
      if(!contact||!Number.isFinite(contact.y))continue
      for(let j=0;j<n;j++){
        origin.copy(contact).addScaledVector(car.velocity,dt*(.61-random()))
          .addScaledVector(car.forward,-.08-random()*.17).addScaledVector(car.up,.055)
        puff(car,origin,dir,wet,shade,effort)
        const count=floor((1+wet*2.1+grit*4.91)*random()+random())
        for(let k=0;k<count;k++)speck(car,origin,dir,wet,shade)
      }
    }
  }
  return ()=>{
    const time=g.elapsed
    if(!g.go||time<last){if(last||root.visible)reset();return}
    if(time===last)return
    const dt=min(.122,time-last)
    last=time
    const phase=(1-ss(g.player.s,2660,3020))*(1-ss(g.blockAge||0,.12,.77))
    if(phase>0)for(const c of g.field)emit(c,dt,phase)
    let live=0
    for(const q of mist){
      if(q.life<=0)continue
      q.life-=dt
      if(q.life<=0)continue
      live++
      q.p.addScaledVector(q.v,dt)
      q.v.multiplyScalar(Math.exp(-3.07*dt))
      q.v.y+=dt*.58;q.v.x+=dt*.41
    }
    dust.visible=live>0
    let n=0
    for(const q of chips){
      if(q.life<=0)continue
      q.life-=dt
      if(q.life<=0)continue
      q.v.y-=9.81*dt
      q.p.addScaledVector(q.v,dt)
      if(q.p.y<q.floor){
        if(!q.rebound){q.life=0;continue}
        q.p.y=q.floor+.014
        q.v.multiplyScalar(.51);q.v.y=abs(q.v.y)*.77;q.rebound=false
      }
      const fade=ss(q.life/q.duration,0,.46)
      const r=q.radius*(.13+.87*fade)
      if(q.spark||q.water){
        spin.copy(q.v).normalize()
        tmp.quaternion.setFromUnitVectors(zAxis,spin)
        tmp.scale.set(r,r,r+min(q.spark?.174:.054,q.v.length()*(q.spark?.0056:.002))*fade)
      }else{
        tmp.rotation.set(q.spin*q.life,q.spin*(1-q.life),q.spin)
        tmp.scale.set(r,.53*r,r*1.41)
      }
      tmp.position.copy(q.p);tmp.updateMatrix()
      bits.setMatrixAt(n,tmp.matrix)
      const k=q.spark?.23+.77*fade:.77+.23*sin(q.spin*13+q.life*9)
      bits.setColorAt(n++,light.copy(q.color).multiplyScalar(k))
    }
    bits.visible=n>0;bits.count=n
    if(n){
      bits.instanceMatrix.needsUpdate=true
      bits.instanceColor.needsUpdate=true
    }
    root.visible=n>0||live>0
  }
}
