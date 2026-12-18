import * as T from 'three'
import {kit,node} from './games-core.js'
import {randomStream,SplatBuilder} from './gaussian.js'
import {jumps,rampProfile} from './race-rules.js'

const {sin,cos,PI}=Math, tau=PI*2
const yellow=0xc28128,dark=0x252428,iron=0x514b47,edge=0x968a78
function crane(base,b,rand){
  const k=kit(base),u=b.side,foot=u*13.46,cap=b.length+1.16
  const a=b.x,z=0
  k.box(iron,foot,1,z,2.68,2,4.9)
  for(let j=0;j<8;j++){
    const y=j*4
    for(const sign of [-1,1]){
      const x=foot+sign*.93
      for(const d of [-1,1]){
        k.box(yellow,x,y+2,d*.93,.212,4,.212)
        k.beam(yellow,[x,y,d*.93],[x,y+4,-d*.93],.116)
        k.beam(yellow,[x,y,d*.93],[foot-sign*.93,y+4,d*.93],.116)
      }
      k.box(yellow,x,y,0,.174,.163,2.18)
    }
    for(let v=0;v<11;v++)k.box(edge,foot-.26,y+v*.36,.73,.55,.058,.087)
  }
  k.cyl(dark,foot,cap+.67,0,1.73,1.68)
  k.box(yellow,foot-u*1.52,cap+1.2,0,1.92,2.64,2.22)
  k.box(0x2f464d,foot-u*1.59,cap+1.45,0,1.93,1.31,2.31)
  const from=foot+u*3,to=a-u*4
  for(let j=0;j<15;j++){
    const x=from+(to-from)*j/15,d=(to-from)/15
    for(const side of [-.6,.6]){
      k.beam(yellow,[x,cap+.45,side],[x+d,cap+.45,side],.168)
      k.beam(yellow,[x,cap+1.86,side],[x+d,cap+1.86,side],.167)
      k.beam(yellow,[x,cap+.45,side],[x+d,cap+1.86,side],.123)
      k.beam(yellow,[x,cap+1.86,side],[x+d,cap+.45,side],.115)
    }
  }
  k.beam(iron,[foot,cap+6.6,0],[to,cap+1.81,0],.095)
  k.beam(iron,[foot,cap+6.6,0],[from,cap+1.81,0],.095)
  k.cyl(0xff4b1e,foot,cap+6.7,0,.15,.43,0,0,0,4)
  k.box(dark,a,cap+.21,0,1.7,.84,1.1)
  k.cyl(edge,a,cap,0,.48,1.26,PI/2)
  k.finish()
  const swing=node(base,a,cap,0),rig=kit(swing)
  const y=-b.length
  for(const q of [-.13,.13])rig.cyl(dark,0,y*.5,q,.072,-y)
  for(let j=0;j<22;j++){
    const v=y+2.94+j*.34
    rig.cyl(iron,0,v,0,.161,.06)
  }
  rig.cyl(dark,0,y+2.44,0,.47,1.3)
  rig.cyl(yellow,0,y+2.8,0,.522,.19)
  rig.cyl(iron,0,y+2.23,0,.61,.22)
  const geo=new T.SphereGeometry(2.51,60,43)
  const mat=new T.MeshStandardMaterial({color:0x544e48,metalness:.52,roughness:.55})
  mat.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 q=normalize(vNormal);
      float pit=fract(sin(dot(floor(q*134.),vec3(124.13,23.13,26.19)))*3516.8);
      diffuseColor.rgb*=.6+.55*pit;
    `)
  }
  const ball=new T.Mesh(geo,mat)
  ball.position.y=y;ball.castShadow=true;ball.receiveShadow=true;swing.add(ball)
  for(let j=-1;j<2;j++){
    const r=Math.sqrt(2.51**2-(j*1.22)**2)
    const band=new T.Mesh(new T.TorusGeometry(r,.065,7,56),new T.MeshStandardMaterial({color:0x837160,metalness:.48,roughness:.57}))
    band.rotation.x=PI/2;band.position.y=y+1.22*j;swing.add(band)
    for(let i=0;i<22;i++)rig.ball(iron,sin(i*tau/22)*r,y+1.22*j,cos(i*tau/22)*r,.082)
  }
  rig.finish()
  const hole=node(base,a),chip=kit(hole)
  // Three rings form a broken asphalt lip with an excavated, sloping bed.
  const verts=[],cols=[],tris=[],n=46
  for(let j=0;j<4;j++)for(let i=0;i<n;i++){
    const h=[-1.65,-.69,.12,.018][j]+(j===2?rand()*.33:0),r=[0,1.76,2.91,3.67][j]*(.96+.08*rand()),q=tau*i/n
    verts.push(sin(q)*r,h,cos(q)*r)
    const c=(.62+rand()*.52)*[.015,.049,.109,.043][j]
    cols.push(c,c*.91,c*.86)
    const v=j*n+i,w=j*n+(i+1)%n
    if(j)tris.push(v-n,v,w,w,w-n,v-n)
  }
  const geom=new T.BufferGeometry()
  geom.setAttribute('position',new T.Float32BufferAttribute(verts,3));geom.setAttribute('color',new T.Float32BufferAttribute(cols,3));geom.setIndex(tris);geom.computeVertexNormals()
  hole.add(new T.Mesh(geom,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide})))
  for(let i=0;i<102;i++){
    const q=i*2.39,r=2.88+rand()**2*2.25,w=.08+rand()**2*.42
    chip.rock(i%3?0x534d46:0x312d2d,sin(q)*r,.04,cos(q)*r,w,w*.47,w*.73,q,.18,q)
  }
  chip.finish()
  const debris=node(base,a),spray=new SplatBuilder(),rubble=kit(debris)
  for(let i=0;i<93;i++){
    const d=rand()*tau,r=rand()*1.96+.4,w=.17+rand()*.48
    spray.add(cos(d)*r,rand()*.81,sin(d)*r,w,.64*w,w,[0,d,.19],.27,.21,.14,.31)
    rubble.rock(iron,cos(d)*r,rand()*1.16,sin(d)*r,w*.11,w*.09,w*.17,d,0,d)
  }
  const dust=spray.finish(debris);rubble.finish()
  return state=>{
    swing.rotation.z=Math.asin((state.cx-state.x)/b.length)
    hole.visible=state.hits>0
    const t=state.age
    debris.visible=t>=0&&t<1.16
    if(debris.visible){
      debris.scale.set(1+t*3,1+3*t,1+t*3)
      debris.position.y=t*(4.7-9*t);dust(t,1-T.MathUtils.smoothstep(t,.04,1.07))
    }
  }
}
function worksiteRamp(track,root,j){
  const g=node(root),b=kit(g)
  const lo=-4.49,hi=4.49
  const v=(s,x,h=0)=>track.at(s,x,rampProfile(j,s)+h).toArray()
  // Extruded, curved steel plate with its running face on the driving profile.
  // Sample each segment at the same stations as the physical takeoff.
  const pts=[],idx=[],tints=[]
  const across=[lo,lo+.38,lo+.53,(lo+hi)/2,hi-.53,hi-.38,hi]
  for(let i=0;i<=j.span;i++){
    const s=j.s-j.span+i
    const profile=across.map(x=>[x,.012]).concat([[hi,-.29],[lo,-.29]])
    const n=profile.length
    for(let k=0;k<n;k++){
      const [x,y]=profile[k]
      pts.push(...v(s,x,y))
      const col=new T.Color(k>=7?dark:k===0||k===6?edge:0x615948)
      col.multiplyScalar(i%4===0?.68:1)
      tints.push(col.r,col.g,col.b)
      const a=i*n+k,m=i*n+(k+1)%n
      if(i)idx.push(a-n,m-n,a,m-n,m,a)
    }
    if(i===0||i===j.span){
      const o=i*n
      idx.push(o,o+7,o+6,o+6,o+7,o+8)
    }
    if(i===j.span)continue
    if(i%2===0){
      b.beam(iron,v(s,lo,-.32),v(s,hi,-.32),.26)
      b.beam(edge,v(s,lo,.02),v(s,hi,.02),.047)
    }
    for(const x of [lo+.18,hi-.18]){
      b.beam(i%2?yellow:dark,v(s,x,.04),v(s+1,x,.04),.22)
      if(i%3===0){
        b.beam(dark,track.at(s,x,-.44).toArray(),v(s,x),.18)
        b.beam(iron,track.at(s,x,-.19).toArray(),v(Math.min(j.s,s+3),x,-.19),.112)
      }
    }
    if(i%6===0)for(const sign of [-1,1]){
      const mid=(lo+hi)*.5
      b.beam(0xffaf42,v(s,mid+sign*2.3,.084),v(s+1.59,mid,.084),.214,2.34)
    }
  }
  const plate=new T.BufferGeometry()
  plate.setAttribute('position',new T.Float32BufferAttribute(pts,3))
  plate.setAttribute('color',new T.Float32BufferAttribute(tints,3))
  plate.setIndex(idx);plate.computeVertexNormals()
  g.add(new T.Mesh(plate,new T.MeshStandardMaterial({side:T.DoubleSide,vertexColors:true,metalness:.43,roughness:.59})))
  b.finish()
  return g
}
export function buildWorks(root,track,g,road){
  const rand=randomStream(5427),cranes=g.balls.map(b=>{
    const base=track.pose(node(root),b.s)
    return {base,update:crane(base,b,rand)}
  })
  // Project every dent into the procedural asphalt. The rim and depth are
  // real mesh geometry. Before contact the original road stays unbroken.
  const mat=road.material
  const dents=Array.from({length:5},()=>new T.Vector3())
  mat.uniforms.dents={value:dents}
  mat.fragmentShader='uniform vec3 dents[5];\n'+mat.fragmentShader.replace('gl_FragColor=vec4(c,1.);',`
    if(road.y>2645.&&road.y<2965.)for(int j=0;j<5;j++){
      float rr=length(road.xy-dents[j].xy);
      if(dents[j].z>.5&&rr<3.02)discard;
      if(dents[j].z>.5)c*=.68+.32*smoothstep(2.7,5.1,rr);
    }
    gl_FragColor=vec4(c,1.);
  `)
  const pit=node(root),site=kit(pit)
  for(const d of [-1,1])for(let i=0;i<35;i++){
    const s=3110+i
    const at=(ds,x,h)=>track.at(s+ds,d*x,h).toArray()
    site.beam(iron,at(0,4.53,-3.6),at(1,4.53,-3.6),.315,0,7.31)
    site.beam(dark,at(0,4.39,-7),at(1,4.39,-7),.55,0,9)
    if(i%3===0){
      site.beam(yellow,at(0,4.29,0),at(0,4.29,-7),.265)
      site.beam(0x954918,at(0,4.16,-1),at(0,3.66,-6),.19)
      for(let u=0;u<3;u++)site.beam(edge,at(0,4.01,-2-u),at(1,4.01,-2-u),.31)
    }
    if(i%4===0){
      const pt=at(0,4.87,.47)
      site.emit('cone',0xd85615,...pt,.263,.94,.263)
      site.cyl(0xfff4cf,...pt,.196,.151)
    }
  }
  // Dark spoil, piles and cross-bracing close the bottom and end walls.
  // All elements follow the bend and stay below the tyre surface.
  for(let s=3110;s<3145;s++){
    const at=(x,y)=>track.at(s+.5,x,y).toArray(),yaw=-track.angle(s+.5)
    site.box(0x2d211c,...at(0,-7.88),9.45,1.21,1.24,0,yaw)
    for(let j=0;j<9;j++){
      const w=.27+rand()*.67
      site.rock(j%2?0x584737:0x383639,...at(rand()*8-4,-7.23+rand()*.24),w,w*.54,w*.75,rand(),rand(),rand())
    }
    if(s%6===0){
      site.beam(0x743d24,at(-4.3,-2.35),at(4.3,-2.35),.34)
      site.beam(iron,at(-4.3,-2.36),at(0,-6.8),.14)
    }
    if(s===3110||s===3144){
      site.box(0x423830,...at(0,-3.93),9.16,7.61,.83,0,yaw)
      for(let x=-4;x<=4;x++)site.box(0x665749,...at(x,-4),.33,7.85,1.05,0,yaw)
    }
  }
  site.finish()
  const ramp=worksiteRamp(track,root,jumps.find(j=>j.s===3110))
  const arrows=[]
  for(let i=0;i<22;i++){
    const s=3277+i*8.3
    const sign=track.pose(node(root),s,11.57,3.73);sign.rotateY(-.69)
    const model=kit(sign)
    for(const dir of [-1,1]){
      model.beam(0x5dd3ff,[-1.64,0,0],[.92,dir*2.48,0],.63,2.33,.28)
      model.beam(0xbdfaff,[-1.64,0,.21],[.92,dir*2.48,.21],.125,5.7)
      model.beam(0x2184f8,[-2.15,0,0],[.41,dir*2.48,0],.098,2.65)
    }
    model.finish();arrows.push(sign)
  }
  return (s,t)=>{
    cranes.forEach(({base,update},i)=>{
      const a=g.balls[i];base.visible=a.s-s>-59&&a.s-s<550
      if(base.visible)update(a)
      dents[i].set(a.x,a.s,a.hits)
    })
    pit.visible=s>2620&&s<3210
    ramp.visible=s>2725&&s<3165
    arrows.forEach((m,i)=>{
      m.visible=s>2930&&s<3520
      m.scale.setScalar(.86+.19*Math.sin(t*7-i*.86))
    })
  }
}
