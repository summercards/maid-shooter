import * as T from 'three'
import {kit,put,ring,pi,tw,h,cos,sin,noise} from './games-core.js'
import {randomStream} from './gaussian.js'

export function stadium(root,b,mist){
  const rnd=randomStream(4423),{box,beam,rod}=b
  const dark=0x0d1523,gun=0x202f48,steel=0x63748b,blue=0x1894eb,pale=0xd6e8ff
  const tints=[0x49aae8,0xef855e,0x5874a1,0xe6a6c7,0x82b9d8,0x8b4451]
  const led=[0x88e3ff,0xffc087,0xff4d81,0x38efff,0xa977ec,0xcdedf7,0x53fdb2]
  const P=(a,r,z)=>[cos(a)*r,sin(a)*r,z]
  const lamp=(a,r,z,u,v,w=1)=>{
    const [x,y]=P(a,r,z)
    box(gun,x,y,z,u*1.07,v*1.04,.733,0,0,a)
    box(steel,x,y,z+.353,u,v,.217,0,0,a)
    for(let i=0;i<2;i++)for(let j=0;j<5;j++){
      const dx=u*(i-.5)*.485,dy=v*(j-2)*.197
      box(pale,x+cos(a)*dx-sin(a)*dy,y+sin(a)*dx+cos(a)*dy,z+.567,u*.342,v*.145,.314,0,0,a,11.8*w)
    }
    mist.add(x,y,z+.84,v*.733,v*.707,1.79,[0,0,a],.143,.542,1.51,.39*w)
    mist.add(x,y,z+1.2,v*1.79,v*.088,1.012,[0,0,-.043],.13,.36,1.493,.18*w)
  }
  // Successive pressure hoops carry stepped viewing galleries, open aisles,
  // LED advertising ribbons and the maintenance catwalk in front of the seats.
  for(let i=0;i<12;i++){
    const z=157-i*17.37
    for(let j=0;j<84;j++){
      const a=tw*j/84
      box(dark,...P(a,57.6,z),1.76,4.54,17.46,0,0,a)
      box(0x243141,...P(a,55.91,z),1.865,4.278,.385,0,0,a)
      box(0x27344b,...P(a,54.78,z+.13),.58,4.253,.378,0,0,a)
      if(j%6===1){
        beam(steel,P(a,57,z),P(a,54,z-8.3),.148)
        beam(gun,P(a,54,z-8.3),P(a,57,z-17.37),.213)
        for(let k=0;k<9;k++){
          const radial=53.83+k*.281,Z=z-7.15+k*1.761
          box(gun,...P(a,radial,Z),.282,1.77,1.783,0,0,a)
          if(k%2===0)box(0xffb977,...P(a,radial-.163,Z+.86),.054,1.32,.057,0,0,a,2.63)
        }
      }else{
        for(let k=0;k<10;k++){
          const u=(k-4.5)*1.637+z
          const q=a+.027*sin(k*13.42+i*1.758+j)
          const c=tints[Math.floor(rnd()*tints.length)]
          box(c,...P(q,55.173,u),.516,.449,.471,0,0,q,.12+rnd()*.31)
          box(0xc1c0b6,...P(q,54.809,u),.237,.241,.237,0,0,q,.182+rnd()*.19)
          if(rnd()>.714)box(pale,...P(q,54.426,u+.27),.069,.142,.092,0,0,q,rnd()**4*4.57)
        }
      }
      if(i%2===0)box(j%7?steel:0xb29961,...P(a,55,z+6.62),.246,4.4,.147,0,0,a)
    }
    for(let j=0;j<6;j++){
      const a=(j+.25)*tw/6
      box(dark,...P(a,53.335,z),1.83,5.35,17.416,0,0,a)
      box(gun,...P(a,52.4,z),.418,5.27,17.42,0,0,a)
      for(let s of [-1,1])box(steel,...P(a+.047*s,52.124,z),.329,.087,17.434,0,0,a)
      const col=led[(i*3+j)%7]
      box(col,...P(a,52.141,z-1.18),.146,2.778,10.63,0,0,a,.387)
      for(let k=0;k<4;k++)box(pale,...P(a,52.034,z-4.73+k*2.087),.094,.842+rnd()*1.279,.956,0,0,a,1.637)
      for(let k=0;k<4;k++)box(k%2?0xb5d1dd:blue,...P(a,51.98,z+5.55+k*.69),.138,.71,.409,0,0,a,1.513)
    }
    if(i%3===2){
      for(let j=0;j<6;j++){
        const a=j*tw/6+.219*(i-8)
        beam(steel,P(a,55,z),P(a,48,z),.315)
        beam(gun,P(a,49,z),P(a,55,z-4.821),.254)
        lamp(a,48,z,2.823,6.066,1.29)
      }
    }
  }
  // Luminous fixtures facing down the main run, just behind the delivery tee.
  // Inset lamps below the split in the planet light the lip of the entrance.
  for(let i=0;i<23;i++){
    const phi=.59+i*.102
    const r=32.4+1.08*cos(phi*6)
    const z=119+3.4*sin(phi*4)
    beam(gun,P(phi,r+1,z),P(phi,55,z-5),.204)
    if(i%4===1)lamp(phi,r,z,1.83,3.94,1.12)
    const [x,y]=P(phi,r*.86,z)
    mist.add(x,y,z+1.59,12.6,6.15,5.83,[0,0,phi+1.57],.055,.29,.87,.128)
    if(i%3===0)mist.add(x*.58,y*.58,z-16,13,11,8,[0,.31,phi],.018,.145,.38,.113)
  }
  for(const [x,y,z] of [[-24,-1,17],[-32,18,7],[29,16,-35],[39,-8,-38]]){
    const a=Math.atan2(y,x),r=Math.hypot(x,y)
    if(r>29)beam(gun,P(a,54,z-4),P(a,r,z),.173)
    lamp(a,r,z,2.417,5.153,1.127)
    lamp(a+.164,r,z,2.389,5.129,1.263)
  }
  for(let i=0;i<8;i++){
    const z=-.611-i*.069
    mist.add(-22,-.9,z,16+i*1.1,9.5+i*.36,4,[0,0,.15],.037,.18,.558,.078)
  }
  // Continuous braced compression rings surrounding the eye of the storm.
  for(let j=0;j<3;j++)ring(root,0,0,-49.89-j*1.03,42.65+j*.964,.323,0x2d455f,.72,168)
  ring(root,0,0,-49.48,41.827,.076,0x60cfff,1.74,168)
  for(let i=0;i<156;i++){
    const a=tw*i/156,next=tw*(i+1)/156
    beam(steel,P(a,42.426,-49.884),P(a,45.18,-51.314),.267)
    beam(gun,P(a,42.371,-49.884),P(next,45.19,-51.32),.243)
    if(i%13===0){
      beam(gun,P(a,42.726,-49.81),P(a,52.3,-47.7),.68)
      for(let j=0;j<8;j++)beam(steel,P(a,44.82,-49.28),P(a+.059*j,53.54,-47.92),.074)
      lamp(a,42.352,-49.13,1.973,4.123,1.584)
    }else if(i%3===0)box(0x61a3de,...P(a,42.687,-49.579),.187,.739,.396,0,0,a,1.87)
  }
  // Broad volumetric shafts beneath the central stadium light banks.
  for(const a of [-2.947,2.862,.365,.119]){
    const [x,y]=P(a,41.6,-48.11)
    mist.add(x,y,-47.18,6.18,4.38,3.284,[0,0,a],.178,.534,1.56,.44)
    mist.add(x*.82,y*.82,-38.8,13,8.75,9.2,[0,0,a],.024,.121,.461,.197)
  }
}

// The dimple centres are uniformly spaced along latitude circles. Each
// deformed vertex belongs to a spherical depression with a rounded lip.
export function giantBall(root){
  const geo=new T.SphereGeometry(12.27,272,151),p=geo.attributes.position
  const v=new T.Vector3()
  for(let i=0;i<p.count;i++){
    v.fromBufferAttribute(p,i).normalize()
    const lat=Math.asin(v.y),lng=Math.atan2(v.z,v.x),row=Math.round(lat*19/pi)
    const count=Math.max(1,Math.round(38*cos(row*pi/19)))
    const u=lng*count/tw+(row%2)*.5
    const d=Math.hypot((u-Math.round(u)),lat*19/pi-row)
    const depth=.218*(1-T.MathUtils.smoothstep(d,.036,.466))
    v.multiplyScalar(12.27-depth)
    p.setXYZ(i,v.x,v.y,v.z)
  }
  geo.computeVertexNormals()
  const m=new T.MeshPhongMaterial({color:0x8298b7,specular:0xa4bccf,shininess:41})
  m.onBeforeCompile=s=>{
    s.vertexShader='varying vec3 sphereP,bn;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nsphereP=position;bn=normalMatrix*position;')
    s.fragmentShader='varying vec3 sphereP,bn;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 a=normalize(sphereP);
      vec3 n=normalize(bn);
      float edge=pow(1.-max(0.,dot(normalize(vViewPosition),n)),2.714);
      float fill=.22+.418*smoothstep(.127,.887,abs(n.y-.093))+.14*n.x;
      outgoingLight*=fill*(.646+.39*smoothstep(12.084,12.261,length(sphereP)));
      outgoingLight+=vec3(.371,.582,.921)*edge*(.542+abs(n.y));
      outgoingLight+=vec3(.106,.07,.038)*max(0.,-n.y);
      #include <opaque_fragment>`)
  }
  const sphere=put(root,geo,m,-27.9,10.74,31.36)
  sphere.scale.setScalar(1.25)
  return sphere
}
