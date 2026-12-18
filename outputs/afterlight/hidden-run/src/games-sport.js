import * as T from 'three'
import {node,kit,put,tw,cos,sin,flight,lighting,smooth,lerp,ring,noise,frame} from './games-core.js'
import {SplatBuilder,randomStream} from './gaussian.js'

import {courseBuilder,golfer,launchGantry} from './games-golf.js'
import {pinball} from './games-pinball.js'
import {stadium,giantBall} from './games-stadium.js'

import {feltPlanet} from './games-felt.js'
export function greenWorld(root){
  const update=feltPlanet(root)
  const track=[
    [27.385,-13,-13,1440,-5,-241,0,-.23,61],
    [27.613,-9,-11,1072,-2,-164,0,-.159,61],
    [27.78,-8,-10,765,-4,-89,0,-.066,57],
    [28,-11,-9,392,-15,-43,0,.013,50],
    [28.5,19,14,177,11,-1,0,-.05,51],
    [29,14,42,69,17,31,0,-.154,54],
    [29.19,12.4,47.4,39,13,44.1,0,-.197,56],
    [29.411,7.74,48.82,22.75,8,47.5,.5,-.25,57],
    [29.61,1.12,50.33,14.84,2.22,48.16,0,-.258,59],
    [29.83,-6.32,50.39,6.45,-6.79,45.77,-7,-.272,60],
    [30.07,-7.77,40.52,-9.47,-8.83,34,-26.47,-.22,61]
  ]
  return (camera,t,yaw,pitch,scene)=>{
    flight(camera,track,t,yaw,pitch)
    scene.fog=null;update(camera,t)
  }
}

import {hurricaneEye} from './fairway-vortex.js'
export function funnel(root,z,radius,length){
  const clock={value:0}
  const geo=new T.CylinderGeometry(radius*.21,radius,1,162,86,1)
  const p=geo.attributes.position
  for(let i=0;i<p.count;i++){
    let x=p.getX(i),y=p.getY(i),v=p.getZ(i)
    const a=Math.atan2(v,x),u=y+.5
    const r=radius*(1-.848*Math.pow(u,.586))*(1+.069*sin(a*6+u*8)+.035*sin(a*23-u*17))
    p.setXYZ(i,cos(a)*r,sin(a)*r,-u*length)
  }
  const m=new T.ShaderMaterial({side:T.DoubleSide,uniforms:{clock},
    vertexShader:`varying vec3 world;
    void main(){world=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`
    varying vec3 world;uniform float clock;
    `+noise+`
    void main(){
      float a=atan(world.y,world.x)-clock*.293;
      float d=-world.z/${length.toFixed(4)};
      vec3 q=vec3(cos(a+d*1.86)*3.8,sin(a+d*1.86)*3.8,d*17.+clock*.365);
      float f=fbm(q*1.412+1.076*fbm(q));
      float n=fbm(q*6.83+f);
      vec3 c=mix(vec3(.009,.019,.051),vec3(.421,.684,.85),smoothstep(.311,.846,f+.38*(n-.5)+.104*sin(a*4.+d*27.)));
      c*=.48+.21*sin(d*15.+2.);
      c+=vec3(.102,.21,.35)*pow(max(.0,1.-abs(d-.64)*3.4),2.);
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
  })
  put(root,geo,m,0,0,z)
  return t=>{clock.value=t}
}

import {glider} from './games-flight.js'
export {glider}
// During the handoff both worlds place the same pilots on exactly the same eye rays.
// Distances are in aircraft metres. Bank and pitch are measured relative to the chase rig.
const chase=[
  [35.26,-2.58,-4.32,19,-1.05],[35.57,.1,-2.56,16,-.77],
  [36,-.43,-2.39,15,-.24],[36.39,-1,-2.16,15.16,-.31],
  [36.7,.3,-1.91,15.4,-.24],[36.87,.75,-1.01,16,-.195],
  [37.16,.38,-.45,14,.18],[37.5,.02,-.51,10,1.23],[38,-5,0,7,1.25],[38.55,4,1,13,-1.025],
  [39,-3,-1,20,-.37],[39.55,-2,1,16,.28],[40,3,-1,6,-1.149],[40.5,5,0,14,.067],
  [41,-3,0,13,.118],[41.5,6,-.64,10,-.52],[42,3,0,19,.63],[42.6,0,4,11,-.124],[43,-6,9,5,1.22]
]
export function transferGliders(lead,second,camera,t){
  lead.userData.pose(t);second.userData.pose(t)
  const [x,y,d,a]=frame(chase,t)
  lead.visible=t<=43
  lead.position.set(x,y,-d).applyQuaternion(camera.quaternion).add(camera.position)
  const bank=smooth(t,35.26,35.95)*(1-smooth(t,37.14,37.72))
  lead.quaternion.copy(camera.quaternion);lead.rotateZ(a)
  lead.rotateX(lerp(-.392+.231*sin(t*3),-.756+.119*sin(3*t),bank))
  const t2=smooth(t,36.68,37.88)
  second.visible=t<37.88
  second.position.set(x-1.6+19*t2,y+4.2+27*t2,-d-14).applyQuaternion(camera.quaternion).add(camera.position)
  second.quaternion.copy(camera.quaternion);second.rotateZ(a+.25+1.59*t2);second.rotateX(-.46)
}

const course=[
  [29.34,44,7,259,3,3,97,-.48,58],
  [29.59,26,6,199,4,2,83,-.362,59],
  [29.83,8,3,152,0,4,43,-.27,60],
  [30,1,1,123,1,6,48,-.22,61],
  [30.5,-3,2,91,0,.3,48,-.046,62],
  [31,-1,2.69,64,-.46,2.27,44,-.076,58],
  [31.5,1,3.16,49,1,2.82,18,.04,56],
  [32,2,4,30,5,8,2,.086,60],
  [32.5,10,6.57,14,17,8,-10,-.084,58],
  [33,14,6.4,1,18,7.2,-9,-.148,57],
  [33.44,12.4,6.47,-7.65,9.5,7.2,-27,.038,58],
  [34,12,7.36,-23,18,8.24,-44,-.083,58],
  [34.5,10,7,-33,10,5.89,-51,.184,59],
  [35,6,3,-49,5,-2,-78,.244,62],
  [35.5,1,.26,-67,.6,-1,-97,.095,59],
  [36,0,-.65,-83,0,-1.28,-112,.27,59],
  [36.5,0,.42,-98,.77,-1,-119,.271,58],
  [36.84,0,.53,-108,.6,.52,-134,.17,59],
  [37.14,0,.53,-119,.6,.72,-147,-.071,59]
]

export function sportsWorld(root){
  const rd=randomStream(7711),b=kit(root)
  lighting(root,0xb4dfff,0x263b65,1.56,0xfff4e8,2.91,-6,9,2)
  const blueLight=new T.DirectionalLight(0x3175fb,1.28)
  blueLight.position.set(4,3,-8);root.add(blueLight)
  const mist=new SplatBuilder()
  const white=0xdcefff,blue=0x1391ff
  stadium(root,b,mist)
  const golfBall=giantBall(root)
  // Floating fairways are sculpted solids with grassy crowns, rough cliff strata and trees.
  const turf=courseBuilder(root,b)
  const ground=turf.island(0,-3.41,37,10,true)
  for(const island of [
    [-19,-9,72,13,true],[16,-11,68,16,true],[-2,-19,96,14,false],
    [-35,-16,36,12,false],[26,-11,38,9,true],[-12,-15,27,8,true],
    [24,-4,91,9,true],[-32,-6,91,11,false],[-15,-11,103,7,true]
  ])turf.island(...island)
  turf.finish()
  const swing=golfer(root,ground)
  const strike=pinball(root,ground)
  // The cantilevered launch tower.
  const tower=node(root,22,3,-42,0,-.465)
  const f=kit(tower)
  for(let j=0;j<10;j++)for(let s of [-1,1]){
    const y=1-j*4
    f.box(0x99a5b6,s*5,y,0,.224,4.18,.256)
    f.box(0xc7d2de,0,y+2,0,10,.168,.151)
    f.beam(0x99a5b6,[s*5,y-2,0],[-s*5,y+2,0],.131)
    f.beam(0x3d5c7c,[s*5,y+2,0],[s*5,y-2,-9],.148)
    f.box(0x7e8897,s*5,y,-9,.224,4.18,.217)
  }
  f.box(0x435465,0,3,0,18,.74,16)
  for(let i=0;i<12;i++)f.box(white,-8.25+1.5*i,3.12,8.1,.279,.181,.099,0,0,0,11)
  for(let i=0;i<6;i++){
    const y=4+i*1.77
    f.box(0x8dacca,0,y,-3,18,.112,.14)
    for(let k=0;k<5;k++)f.beam(0x7486a1,[-9+k*3.6,y,-3],[-5.4+k*3.6,y+1.77,-3],.104)
  }
  f.text('HURRICANE',0,11.838,-2.59,1.735,0xa4eaff,5.413,.216,.14)
  f.text('HANG GLIDING',0,9.027,-2.59,1.714,0xa4eaff,5.92,.257,.1)
  f.text('75',0,-.687,.21,2.314,blue,4.35)
  launchGantry(f)
  f.finish()
  mist.add(22,14,-40,8,3,1,[0,.6,0],.05,.41,1.42,.32)
  const tunnel=hurricaneEye(root,-51,42.5,102)
  const entry=node(root,0,0,-111,0,0,-.138),sign=kit(entry)
  for(let j=0;j<4;j++)ring(entry,0,0,j*4,12,.061,0x1280de,1.8)
  for(let j=0;j<32;j++){
    const a=j*tw/32
    sign.box(j%2?white:blue,cos(a)*12,sin(a)*12,0,.525,1.226,.31,0,0,a,7)
    for(let i=0;i<12;i++){
      const r=12+rd()*8
      mist.add(cos(a)*r,sin(a)*r,-111+rd()*19,2.19,2.78,2.621,[0,0,a],.275,.531,.871,.086)
    }
  }
  sign.text('HURRICANE',0,8,0,1.98,0x0082e2,1.31,.53,.55,0,-.118)
  sign.text('HANG',0,-5.7,0,1.74,0xfa2041,2,.467,.6,0,.108)
  sign.text('GLIDING',0,-7.9,0,1.73,0xf4114b,2,.55,.64,0,.117)
  sign.finish()
  for(let j=0;j<1280;j++){
    const a=rd()*tw,r=rd()*8+9,z=-112-rd()*37,n=.09+rd()*.31
    mist.add(r*cos(a),r*sin(a),z,2.35,2.12,2.43,[0,0,a],n*.52,n*.754,n,.032)
  }
  for(let j=0;j<470;j++){
    const a=rd()*tw,r=rd()*8+15,z=-98-rd()*23,n=.036+rd()*.087
    mist.add(r*cos(a),r*sin(a),z,2.33,3.52,5.53,[0,0,a],n*.51,n*.81,n*1.64,.1125)
  }

  for(let i=0;i<210;i++){
    const a=rd()*tw,r=2.75+rd()*13,z=-113-rd()*14
    mist.add(cos(a)*r,sin(a)*r,z,1.23,2.09,2.67,[0,0,a],.425,.654,.912,.086)
  }
  const updateFog=mist.finish(root),lead=glider(root,0),second=glider(root,2)
  b.finish()
  return (camera,t,yaw,pitch,scene)=>{
    flight(camera,course,t,0,0)
    golfBall.rotation.y=t*.167
    swing(t)
    strike(t)
    lead.visible=second.visible=t>33.177
    if(t<35.26){lead.userData.pose(t);second.userData.pose(t)}
    const [x,y,z,bank]=frame([[33.3,22,8.1,-40,0],[34,14,9,-38,-.18],[34.29,9.62,8.38,-39.05,-.456],[34.5,6.72,5.47,-44,-.76],[35,3,-4,-65,-.39],[35.5,0,-4,-84,-.37],[36,0,-3,-95,-.074],[36.5,.82,-1,-110,-.216],[37,2,-2,-131,.54]],t)
    lead.position.set(x,y,z);lead.rotation.set(-.32,0,bank)
    second.position.set(x-4,y+4,z-13);second.rotation.z=bank+.28
    if(t>=35.26){
      const p=lead.position.clone(),q=lead.quaternion.clone(),u=second.position.clone(),v=second.quaternion.clone()
      transferGliders(lead,second,camera,t)
      const blend=1-smooth(t,35.26,35.88)
      lead.position.lerp(p,blend);lead.quaternion.slerp(q,blend)
      second.position.lerp(u,blend);second.quaternion.slerp(v,blend)
    }
    camera.rotateY(yaw);camera.rotateX(pitch);camera.updateMatrixWorld()
    scene.fog=new T.FogExp2(new T.Color(0x193471).lerp(new T.Color(0x90a9d4),smooth(t,35.1,36.78)),.0081+smooth(t,35.84,36.9)*.014)
    tunnel(t);updateFog(t,1-smooth(t,35.91,36.44)*.87)
  }
}
