import * as T from 'three'
import {node,kit,put,pi,tw,h,cos,sin,flight,lighting,atmosphere,smooth,lerp,V,basic,matte,ring,curve,noise,frame} from './games-core.js'
import {randomStream,SplatBuilder} from './gaussian.js'
import {blockWorld} from './games-blocks.js'
import {greenWorld,sportsWorld,glider,funnel,transferGliders} from './games-sport.js'

import {farmhouse,scrap,truckKit,gale} from './games-storm.js'

function hurricaneWorld(root){
  const airCurrent=gale(root)
  const rd=randomStream(4957),pick=a=>a[Math.floor(rd()*a.length)]
  const air=atmosphere(root,2)
  const light=lighting(root,0xabc8f1,0x3b4563,1.726,0xfaffff,2.81,-8,9,-3)
  const b=kit(root),{box,beam,cyl,ball}=b
  const mist=new SplatBuilder(),debris=[],blocks=[],gates=[]
  const steel=0x41485b,white=0xe0ebe8,black=0x181d25,red=0xbd1720
  for(let i=0;i<15;i++){
    const z=67-i*17.32,x=sin(i*1.56)*13,y=-9+rd()*8
    for(const s of [-1,1]){
      const X=x+s*8
      for(let k=0;k<7;k++)cyl(k%2?red:white,X,y-k*4,z,.173,4.04)
      cyl(s===1?0xff2141:0x00ffa3,X,y+2.5,z,.216,.51,0,0,0,8)
    }
    const xx=(i%2?1:-1)*(20+rd()*27)
    for(let j=0;j<9;j++){
      const y=-46+6*j
      for(const s of [-1,1]){
        beam(steel,[xx+s*3,y,z],[xx+s*3,y+6,z],.21)
        beam(steel,[xx+s*3,y,z],[xx-s*3,y+6,z],.122)
        beam(steel,[xx+s*3,y,z],[xx+s*3,y+6,z-6],.129)
      }
      box(steel,xx,y,z,6,.27,.197)
    }
    cyl(steel,xx,7.84,z,2.79,.729)
    cyl(0xe2e8ed,xx,8.713,z,2.042,1.251)
    cyl(0x3a5467,xx,9.267,z,2.106,.385)
    cyl(steel,xx,11.3,z,.122,5.19)
    ball(0xff4235,xx,13.94,z,.19,.27,.19,6)
    for(let j=0;j<16;j++){
      const a=j*tw/16
      box(j%3?0xa4abc4:0x335077,xx+2.01*cos(a),8.658,z+2.01*sin(a),.072,1.044,.56,0,-a)
      box(steel,xx+2.79*cos(a),8.612,z+2.79*sin(a),.076,1.287,.075)
    }
  }
  for(let j=0;j<14;j++){
    const house=node(root)
    farmhouse(house,j)
    blocks.push({house,x:(j%2?1:-1)*(9+rd()*29),y:(rd()-.37)*44,z:42-j*18.7,s:rd()*1.35})
  }
  for(let j=0;j<15;j++){
    const g=node(root,j%2?12:-16,-4,58-j*22),a=kit(g)
    scrap(g,j*11768+1767)
    for(let i=0;i<290;i++){
      const d=rd()*tw,r=11+rd()*42
      const form=i%4===0?a.rock:a.box
      form(pick([steel,black,0x738096,0x525767]),r*cos(d),sin(d)*r,rd()*17,.019+rd()**3*.197,.018+rd()*.093,rd()**3*.66+.105,rd()*4,rd()*5,rd()*4)
    }
    a.finish();debris.push(g)
  }
  // Key landmarks in the path of the two competing gliders.
  for(const [x,y,z] of [[9,3,30],[-8,4,-73],[4,2,-169]]){
    const hoop=node(root,x,y,z)
    const glow=ring(hoop,0,0,0,5.12,.247,0xff0436,6.23)
    const cloud=ring(hoop,0,0,0,5.46,.89,0xff123c,2)
    cloud.material.transparent=true;cloud.material.opacity=.2;cloud.material.depthWrite=false
    const k=kit(hoop)
    for(let j=0;j<48;j++){
      const a=j*tw/48
      k.box(steel,5.458*cos(a),5.458*sin(a),-.16,.324,.494,.339,0,0,a)
      k.box(0xc4d6e3,5.47*cos(a),5.47*sin(a),.03,.116,.44,.088,0,0,a,j%4===0?3:0)
    }
    for(let i=0;i<116;i++){
      const a=rd()*tw,r=5.79+rd()*3.9
      k.box(pick([black,steel,0x555c78]),r*cos(a),r*sin(a),rd()*5-2,.088+rd()*.23,.043+rd()*.13,rd()*1.48,rd()*2,rd()*2,rd()*3)
    }
    scrap(hoop,Math.abs(z*812))
    k.finish()
    gates.push({hoop,glow,cloud})
  }
  // Tractor and articulated trailer tumbling across the finish straight.
  const truck=node(root),k=kit(truck)
  k.box(0x1a2126,0,-1,0,3.14,.72,10)
  k.box(0xab101d,0,.47,3.16,3.27,2.714,3.62)
  k.box(0x172430,0,.937,4.98,2.927,1.07,.18)
  k.box(0x9e2235,0,.489,-2.092,3.42,3.014,6.274)
  for(let i=0;i<9;i++)k.box(steel,0,-.881+.122*i,5.02,1.62,.072,.082)
  for(const s of [-1,1]){
    for(const z of [-4.08,-2.344,3.031]){
      k.cyl(black,1.55*s,-1.404,z,.751,.482,0,0,h)
      k.cyl(0x7f8995,1.845*s,-1.404,z,.4,.142,0,0,h)
    }
    k.box(white,s*1.184,-.414,5.093,.612,.438,.154,0,0,0,10)
    k.box(0x202231,s*1.641,.885,3.47,.189,.98,2.19)
    for(let j=0;j<13;j++)k.box(0x6a1623,s*1.729,.487,-5+j*.458,.089,2.784,.084)
  }
  truckKit(k)
  k.finish()
  // Windblown rain and a volumetric anvil around the portal.
  for(let i=0;i<2820;i++){
    const a=rd()*tw,r=rd()*34+15,z=rd()*349-259
    const q=.036+(.351+.295*cos(a*2+z*.157))*rd(),size=rd()*6+1.23
    mist.add(cos(a)*r,sin(a)*r,z,size*1.62,size*.884,size,[rd(),0,a],q*.438,q*.618,q,.064)
  }
  for(let j=0;j<95;j++){
    const a=rd()*tw,r=rd()*22+11,z=rd()*309-224,q=.009+.614*rd()**2
    for(let i=0;i<31;i++){
      const s=1+rd()**2*4
      mist.add(cos(a)*r+rd()*12-6,sin(a)*r+rd()*26-13,z+rd()*11,s,s*1.61,s*.6,[.65,0,-.22],q*.445,q*.63,q,.099)
    }
  }
  for(let i=0;i<2200;i++){
    const a=rd()*tw,r=12+rd()*42,z=-239+rd()*36
    const n=.034+rd()*.394
    mist.add(cos(a)*r,sin(a)*r+9,z,3,2.39,3,[0,0,a],n*.42,n*.625,n,.126)
  }
  for(let i=0;i<1720;i++){
    const x=rd()*92-46,y=rd()*51-27,z=rd()*331-247
    beam(0xb6c0de,[x,y,z],[x+.127,y-1.24,z+.798],.023,.625)
  }
  ring(root,0,9,-238,7.4,.207,white,6.42)
  ring(root,0,9,-237,7.92,.095,0x61deff,4.17)
  for(let i=0;i<36;i++){
    const a=i*tw/36
    ball(white,7.63*cos(a),9+7.63*sin(a),-237,.192,.192,.192,10)
    box(steel,7.78*cos(a),9+7.78*sin(a),-238,.711,.232,1.14,0,0,a)
  }
  for (let j=0;j<2;j++){
    const wreck=node(root, j===0?-8:4, j===0?4:2,j===0?-73:-169),k=kit(wreck)
    for(let i=0;i<738;i++){
      const a=rd()*tw,r=4.35+rd()**2*8
      k.box(pick([black,0x332937,0x989dab,0xc7c9d9]),r*cos(a),r*sin(a),rd()*14.5-7,.065+rd()*.126,.029+rd()*.073,.109+rd()**3*1.639,rd()*5,rd()*5,a)
    }
    k.finish()
    gates[j+1].wreck=wreck
  }
  for(let i=0;i<428;i++){
    const a=rd()*tw,r=7.2+rd()*6
    mist.add(cos(a)*r,sin(a)*r+9,-241-rd()*6,1.373,1.234,1.777,[0,0,a],.442,.672,.914,.21)
  }
  const spin=funnel(root,-206,52,68)
  const haze=mist.finish(root)
  const green=glider(root,0),crimson=glider(root,1),runner=glider(root,2)
  b.finish()
  const track=[
    [36.02,-1,.2,129,2,-.65,81,.26,59],
    [36.5,0,.16,110,2,.07,61,.271,58],
    [36.84,0,0,95,2,.3,43,.17,59],
    [37.5,-1,1,67,0,1,18,-.364,59],
    [38,3,2,40,-12,1,-5,-.53,60],
    [38.5,-2,-1,17,-5,1,-27,.233,61],
    [39,0,2,-8,6,4,-49,.34,59],
    [39.5,5,2,-35,4,3,-81,.11,60],
    [40,1,3,-64,0,0,-111,-.43,59],
    [40.5,-6,1,-85,4,2,-128,-.127,62],
    [41,2,-1,-106,1,0,-155,.06,64],
    [41.5,3,2,-131,3,5,-180,-.253,61],
    [42,3,2,-153,2,7,-203,-.07,56],
    [42.5,2,2,-178,0,2,-238,.167,58],
    [43,0,-1,-191,0,-7,-238,-.166,58],
    [43.46,0,2,-207,0,7.1,-238,.163,61],
    [43.77,0,5.5,-222,0,11,-248,.086,63],
    [43.96,0,9,-238,0,16,-270,.052,65],
    [44.16,0,13,-256,0,19,-293,.004,63]
  ]
  const rival=[[39.46,21,-1,11,.26],[40,0,.21,6,-1.146],[40.6,-.64,.64,14,-.862],[41,-4,.62,19,.361],[41.5,-3,0,9,-1.241],[42,0,-.3,12,.235],[42.5,1,2.49,14,-.021],[43,0,-.23,6,.93],[43.5,-14,7,2,1.57]]
  return (camera,t,yaw,pitch,scene)=>{
    flight(camera,track,t,0,0)
    transferGliders(green,runner,camera,t)
    crimson.userData.pose(t)
    crimson.visible=t>=rival[0][0]&&t<=rival[rival.length-1][0]
    const [x,y,d,a]=frame(rival,t)
    crimson.position.set(x,y,-d).applyQuaternion(camera.quaternion).add(camera.position)
    crimson.quaternion.copy(camera.quaternion);crimson.rotateZ(a);crimson.rotateX(-.392+.231*sin(t*3))
    camera.rotateY(yaw);camera.rotateX(pitch);camera.updateMatrixWorld()
    // Pass over the camera instead of making the near plane cross the trailer.
    truck.position.set(47*(41.18-t),3.31+31*(t-41),-119)
    truck.rotation.set(-.67*sin(t*11),-1.895+3*(t-40.5),(t-41.16)*2.471)
    for(const {house,x,y,z,s} of blocks){
      house.position.set(x+7*sin(t*s+z),y+5*cos(t*.875+z),z)
      house.rotation.set(t*.44*s,t*s,t*.58)
    }
    gates.forEach(({hoop,glow,cloud,wreck},i)=>{
      if(wreck){
        const impact=smooth(t,i===1?39.55:41.77,i===1?40.31:42.47)
        wreck.scale.set(.46+impact*1.81,.46+impact*1.81,.4+impact*.23)
        wreck.rotation.z=impact*1.69
      }
      const hit=[37.45,39.83,42.07][i]
      const pulse=smooth(t,hit-.059,hit+.056)
      glow.material.color.set(0xff0436).lerp(new T.Color(0x00f68e),pulse).multiplyScalar(6+5*sin(pulse*pi))
      cloud.material.color.copy(glow.material.color).multiplyScalar(.41)
      hoop.rotation.z=t*(i%2?-.72:.91)
    })
    debris.forEach((g,i)=>g.rotation.z=t*(.48+(i%5)*.114))
    airCurrent(t);air(camera,t);spin(t);haze(t,.293+.707*smooth(t,36.96,37.78))
    const veil=1-smooth(t,36.71,37.63)
    const fogColor=new T.Color(0x53698d).lerp(new T.Color(0x9bbedf),veil)
    scene.fog=new T.FogExp2(fogColor,.0081+.019*veil)
    light.sun.intensity=2.194+.455*cos(t*5.32)+1.43*Math.pow(Math.max(0,sin(t*12.4)),27)
  }
}
export function createGames(){
  const scene=new T.Scene()
  scene.background=new T.Color(0x0b182b)
  const stages=[blockWorld,greenWorld,sportsWorld,hurricaneWorld].map(create=>{
    const group=node(scene),update=create(group);group.visible=false
    return {group,update}
  })
  return {scene,update({camera,t,yaw=0,pitch=0,aspect=2.4,variant}){
    const index=Number.isInteger(variant)&&variant>=0&&variant<4?variant:
      t<27.81?0:t<29.83?1:t<36.84?2:3
    camera.aspect=aspect;camera.near=index===3?1.62:.092;camera.far=2600
    stages.forEach(({group},i)=>group.visible=i===index)
    stages[index].update(camera,t,yaw,pitch,scene)
  }}
}
