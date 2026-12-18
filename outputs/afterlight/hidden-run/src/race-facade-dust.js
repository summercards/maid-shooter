import * as T from 'three'
import {SplatBuilder,randomStream} from './gaussian.js'

const {sin,cos,exp,max,min,sqrt,PI}=Math
const smooth=T.MathUtils.smoothstep
// Jagged fracture planes on a spalled chunk of reinforced concrete.
const masonry=new T.DodecahedronGeometry(1,0)
const pos=masonry.attributes.position
for(let i=0;i<pos.count;i++){
  const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i)
  const r=(.78+.21*sin(x*9+y*11+z*5))/max(Math.abs(x),Math.abs(y),Math.abs(z))
  pos.setXYZ(i,x*r,y*r,z*r)
}
masonry.computeVertexNormals()
// Solid shards with cut edges. Their highlights change as they tumble.
const prism=new T.CylinderGeometry(.88,1,1,3)
const section=new T.Shape()
section.moveTo(-.5,-.5)
for(const [x,y] of [[.5,-.5],[.5,-.37],[.063,-.37],[.063,.37],[.5,.37],[.5,.5],
  [-.5,.5],[-.5,.37],[-.063,.37],[-.063,-.37],[-.5,-.37]])section.lineTo(x,y)
section.closePath()
const girder=new T.ExtrudeGeometry(section,{depth:1,bevelEnabled:false}).translate(0,0,-.5).rotateX(PI/2)
const stone=new T.MeshLambertMaterial({flatShading:true})
const glass=new T.MeshPhongMaterial({specular:0xf6ebdf,shininess:49,flatShading:true})
const steel=new T.MeshPhongMaterial({specular:0x504948,shininess:9})
function dustBank(parent,rng,index,side){
  const cloud=new T.Group(),builder=new SplatBuilder()
  cloud.name='Spalled stone dust'
  parent.add(cloud)
  for(let i=0;i<112;i++){
    const angle=rng()*2*PI,r=2.3+5.6*rng(),y=(rng()-.5)*18
    const smoke=.48+rng()**2*2.32
    const warm=.157+rng()*.372+.119*sin(angle)
    builder.add(cos(angle)*r,y,sin(angle)*r,smoke*1.4,smoke*1.13,smoke,
      [angle,.62*rng(),sin(angle)],warm,warm*.772,warm*.586,.092+.349*rng())
  }
  const render=builder.finish(cloud)
  cloud.visible=false
  return age=>{
    const t=age-.058*index
    cloud.visible=t>=0&&t<4.37
    if(!cloud.visible)return
    const v=1-exp(-t*1.69)
    cloud.position.set(side*(8.76-index*6.19-v*6.81),10.58+index*2.75+2.44*t,-4.43+v*(8+index))
    cloud.scale.set(.35+v*.927+t*.17,.42+.56*v+.27*t,.37+v*1.127+.25*t)
    render(t,.86*smooth(t,0,.14)*(1-smooth(t,.25,4.37)))
  }
}

export function fractureCloud(root,frame,seed,side,offset,foot){
  const fx=new T.Group()
  fx.name='Facade fracture'
  fx.matrixAutoUpdate=false;fx.matrix.copy(frame)
  root.add(fx)
  const streams=[],dust=[],pool=[]
  const matrix=new T.Matrix4(),q=new T.Quaternion(),angles=new T.Euler()
  const p=new T.Vector3(),size=new T.Vector3(),c=new T.Color()
  let at=-1,rng=randomStream(seed),dirty=false,lastCut=0
  const lip=new T.InstancedMesh(masonry,stone,630)
  const bar=new T.InstancedMesh(new T.CylinderGeometry(1,1,1,5),steel,420)
  const torn=new T.Group()
  torn.matrixAutoUpdate=false;torn.matrix.copy(frame)
  torn.add(lip,bar);root.add(torn)
  function reveal(cells,n,d){
    const r=randomStream(seed*737)
    lip.count=bar.count=0
    function piece(mesh,x,y,z,w,h,l,angle,color){
      if(mesh.count>=mesh.instanceMatrix.count)return
      q.setFromEuler(angles.set(angle,.25-r()*.5,.16-r()*.32))
      mesh.setMatrixAt(mesh.count,matrix.compose(p.set(x,y,z),q,size.set(w,h,l)))
      mesh.setColorAt(mesh.count++,c.set(color))
    }
    for(let i=n;i<cells.length;i++){
      const v=cells[i]
      if(v.broken||v.k===0||!cells[i-n].broken)continue
      const {x,y,z}=v.pos
      for(let j=-2;j<3;j++){
        piece(lip,x+j*.684,y+1.65,z+1.78,.48,.16+r()*.24,.42+r()*.73,r()*.48,0x837367)
        if(r()<.78)piece(bar,x+j*.68,y+1.37,z+2.59,.049,1.56+r()*2.42,.049,.46+r(),0x43302a)
      }
    }
    for(const mesh of [lip,bar]){
      mesh.instanceMatrix.needsUpdate=true
      if(mesh.count)mesh.instanceColor.needsUpdate=true
      mesh.computeBoundingSphere()
    }
    torn.visible=true;dirty=false
  }
  function stream(geo,material,count,name){
    const mesh=new T.InstancedMesh(geo,material,count)
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    mesh.count=0;mesh.name=name
    mesh.frustumCulled=false
    fx.add(mesh);streams.push(mesh)
  }
  stream(masonry,stone,960,'Detached masonry')
  stream(prism,glass,840,'Spinning glass')
  stream(girder,steel,384,'Joists and mullions')
  for(let i=0;i<4;i++)dust.push(dustBank(fx,rng,i,side))
  function reset(){
    at=-1;dirty=false;torn.visible=false
    pool.length=0
    rng=randomStream(seed*153)
    fx.visible=false
    for(const m of streams)m.count=0
    for(const f of dust)f(-1)
  }
  reset()
  function shatter(cell,t){
    if(at<0)at=t
    dirty=true;lastCut=t
    const {x,y,z}=cell.pos
    const strength=cell.outer?1:.68
    function spawn(kind,w,h,d,color){
      const vx=-side*(1+rng()*14)+(rng()-.5)*17
      const vy=(rng()-.34)*(kind===1?29:17)
      // Most of the momentum is parallel to the chase. Only the light
      // sheet glass and smaller fragments spray across the rolling stock.
      const heavy=kind===2||kind===0&&w>.37
      const vz=(cell.outer&&!heavy?2:0)+(rng()-.23)*(kind===1?23:heavy?6.2:12)
      // The rubble is ejected from the actual missing bays, leaving a
      // shower of glass ahead of the heavier wall and frame members.
      const piece={
        kind,w,h,d,color,vx,vy,vz,spin:(.24+rng())*(kind===1?11:4.4),phase:rng()*6.28,
        birth:t+rng()*.079,life:2.23+rng()*1.31,
        x:x+(rng()-.5)*3.26,y:y+(rng()-.5)*2.75,z:z+(rng()-.5)*3.28
      }
      pool.push(piece)
    }
    const chunk=.121+rng()**2*(cell.outer?.86:.451)
    spawn(0,chunk,chunk*(.44+rng()*.62),chunk*.763,rng()<.55?cell.col:0x756556)
    if(rng()<strength*.69){
      const r=.065+rng()*.31
      spawn(0,r,r*.655,r*.79,rng()<.5?0xe5c19e:0x4e4038)
    }
    if(cell.outer){
      for(let i=0;i<3;i++){
        const r=.084+.377*rng()**1.8
        spawn(1,r,.037,r*.58,rng()>.51?0x81bfcb:0xc9d6d3)
      }
    }
    if(rng()<.272||cell.outer&&rng()<.35){
      const beam=.076+rng()*.264
      spawn(2,beam,.95+2.58*rng(),beam*1.34,rng()>.5?0x332d2d:0x7a5446)
    }
  }
  function step(t,cells,n,d){
    if(dirty&&t>lastCut+.08)reveal(cells,n,d)
    const age=t-at
    fx.visible=at>=0&&age>=0&&age<5.7
    if(!fx.visible)return
    for(const f of dust)f(age)
    for(const mesh of streams)mesh.count=0
    for(const b of pool){
      const u=t-b.birth
      if(u<0||u>b.life)continue
      const mesh=streams[b.kind]
      if(mesh.count>=mesh.instanceMatrix.count)continue
      const drag=b.kind===1?.71:.34,move=(1-exp(-drag*u))/drag
      let x=b.x+b.vx*move,z=b.z+b.vz*move
      // Fragments bounce once, then come to rest. The road lies below
      // the terrace. Pieces beyond the far railing continue to fall.
      const floor=z<offset-14?.12:z<offset+12?-foot+.074:-61
      const gravity=b.kind===1?15.9:23
      const speed=sqrt(max(0,b.vy*b.vy+2*gravity*(b.y-floor)))
      const hit=(b.vy+speed)/gravity,bounce=max(0,u-hit)
      const spin=b.spin*(min(hit,u)+min(.38,bounce)*.47)
      let y=b.y+(b.vy-.5*gravity*u)*u
      if(bounce>0){
        y=floor+max(0,(speed*.222-.5*gravity*bounce)*bounce)
        const slide=(1-exp(-drag*hit))/drag+.14*min(.72,bounce)
        x=b.x+b.vx*slide;z=b.z+b.vz*slide
      }
      const fade=1-smooth(u,b.life-.69,b.life)
      size.set(b.w,b.h,b.d).multiplyScalar(fade)
      p.set(x,y,z)
      q.setFromEuler(angles.set(b.phase+spin,b.phase*.43+spin*.317,spin*1.26))
      mesh.setMatrixAt(mesh.count,matrix.compose(p,q,size))
      c.set(b.color)
      if(b.kind===1)c.multiplyScalar(.45+3.9*max(0,sin(b.phase+spin*1.45))**16)
      mesh.setColorAt(mesh.count++,c)
    }
    for(const m of streams)if(m.count){
      m.instanceMatrix.needsUpdate=true
      m.instanceColor.needsUpdate=true
    }
  }
  return {shatter,step,reset}
}
