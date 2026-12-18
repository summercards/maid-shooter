import * as T from 'three'
import {coach} from './race-coach.js'
import {mould} from './race-metalwork.js'

const {smoothstep:ss,clamp,lerp}=T.MathUtils,{sin,cos,PI}=Math
const V=(...xyz)=>new T.Vector3(...xyz)
const driverX=-.445
const black=0x090d14,carbon=0x131920,satin=0x222831,iron=0x485159,alloy=0xb8c0bf,amber=0xec6b21,
      blue=0x80deff,ivory=0xffe6b0,ruby=0xe82d16,leather=0x1c2026
export const entryDoor=t=>ss(t,.08,.88)*(1-ss(t,4.03,4.72))

// The left gullwing opens above the camera. The final pull-out first passes
// through the open roof, then clears the back of the lifted door below it.
const start=V(),finish=V(),pivot=V(),view=V(),local=V(),targetQ=new T.Quaternion(),inverse=new T.Quaternion()
const inside=new T.Quaternion(),tilt=new T.Euler()
const positions=[
 [0,start],[.42,V(-1.775,1.56,.374)],[.83,V(-1.429,1.277,.124)],
 [1.18,V(-1.013,1.107,.148)],[1.51,V(-.683,1.046,.226)],[1.83,V(-.486,1.089,.277)],
 [2.13,V(-.445,1.128,.303)],[2.58,V(-.439,1.121,.293)],[3.03,V(-.441,1.127,.287)],
 [3.53,V(-.445,1.137,.285)],[3.73,V(-.452,1.318,.294)],[3.902,V(-.464,1.512,.545)],
 [4.05,V(-.42,1.614,1.018)],[4.24,V(-.31,1.865,2.155)],
 [4.53,V(-.111,2.47,5.05)],[4.8,finish]
]
const curve=new T.CatmullRomCurve3(positions.map(k=>k[1]))
export function entryCamera(car,cam,startPos,startQuaternion,startFov,t){
  if(t>=4.8)return
  const endFov=cam.fov
  targetQ.copy(cam.quaternion)
  inverse.copy(car.quaternion).invert()
  start.copy(startPos).sub(car.position).applyQuaternion(inverse)
  finish.copy(cam.position).sub(car.position).applyQuaternion(inverse)
  const n=positions.length-1
  let j=1
  while(j<n&&t>positions[j][0])j++
  let f=clamp((t-positions[j-1][0])/(positions[j][0]-positions[j-1][0]),0,1)
  if(j===1)f=f*f*(2-f)
  if(j===n)f=f*(1+f-f*f)
  curve.getPoint((j-1+f)/n,local)
  cam.position.copy(local).applyQuaternion(car.quaternion).add(car.position)
  const turn=ss(t,1.02,1.967),settle=ss(t,2.21,3.31),out=ss(t,3.53,4.38)
  pivot.set(-.414,.769,-.242)
  pivot.applyQuaternion(car.quaternion).add(car.position)
  cam.lookAt(pivot)
  inside.setFromEuler(tilt.set(-.365+.137*settle,-.117+.1025*settle,-.022*(1-settle),'YXZ')).premultiply(car.quaternion)
  cam.quaternion.slerp(inside,turn)
  cam.rotateZ(.095*sin(PI*ss(t,.47,1.84))-.021*sin(PI*ss(t,1.64,2.3)))
  cam.quaternion.slerp(startQuaternion,1-ss(t,0,.72)).slerp(targetQ,out)
  cam.fov=lerp(lerp(startFov,75.3,ss(t,.09,1.15))-4.4*ss(t,1.36,2.36)+2.4*settle,endFov,ss(t,3.56,4.8))
}

function pod(d,x,y,z,r,face,badge,side){
  const ax=(ink,a,b,w,coat=.28,emit=0,k=44)=>d.link(ink,[x,y,z+a],[x,y,z+b],w,coat,0,emit,k)
  ax(black,-.029,.001,r*1.135)
  ax(0x12181b,.001,.003,r)
  d.hoop(iron,x,y,z+.004,r*1.036,.0051,.72,0,'z',52)
  d.hoop(alloy,x,y,z+.007,r*1.004,.0014,.81,0,'z',52)
  d.hoop(carbon,x,y,z+.006,r*.929,.0028,.24,0,'z',52)
  const major=side===1?10:8
  for(let i=0;i<=major*5;i++){
    const u=i/(major*5),a=-2.395+u*4.79,mark=i%5===0
    const X=t=>x+sin(a)*t*r,Y=t=>y+cos(a)*t*r
    const col=side===-1&&u>.773?ruby:ivory
    d.link(col,[X(mark?.739:.804),Y(mark?.739:.804),z+.007],[X(.9),Y(.9),z+.007],
      mark?.00186:.00082,.18,.0015,mark?1.97:.876)
    if(mark){
      badge(d,String(side===1?i*6:i/5),X(.592),Y(.592),z+.006,.00138,col,1.454)
    }
  }
  for(let i=-1;i<=1;i++)d.box(face,x+i*.006,y-r*.502,z+.005,.0038,.0017,.001,0,0,0,.27,.84)
  ax(iron,.005,.009,r*.149,.71,0,16)
  ax(black,.009,.013,r*.094,.45,0,16)
}
function dashboard(d,badge){
  // Formed instrument cowl, rubber lip and an inset warm-lit dial cluster.
  mould(d,carbon,driverX,.807,-.556,.516,.216,.238,.044,.12,.025)
  mould(d,black,driverX,.803,-.443,.494,.189,.029,.032,.1,.011)
  const profile=[
    [-.286,.732],[-.277,.862],[-.248,.897],[-.188,.921],
    [-.086,.936],[.136,.932],[.224,.913],[.258,.875],[.269,.737]
  ]
  const edge=(dz,h)=>profile.map(([x,y])=>[x+driverX,y+h,-.414+dz])
  d.band(0x1a1d21,edge(-.303,0),edge(.02,0),.14)
  d.band(black,edge(.02,0),edge(.02,-.017),.18)
  d.band(carbon,edge(.02,-.017),edge(-.089,-.015),.075)
  d.tube(0x393c40,edge(.023,-.003),.0032,.22,0,44)
  d.tube(0x1a1511,edge(-.031,.003),.003,.07,0,44)
  mould(d,0x513424,driverX,.723,-.423,.498,.018,.039,.004,.38,.02)
  d.box(iron,driverX,.715,-.406,.48,.002,.008,0,0,0,.55)
  for(const s of [-1,1]){
    pod(d,driverX+s*.121,.817,-.425,.073,s>0?blue:amber,badge,s)
    for(let k=0;k<2;k++){
      const x=driverX+s*.219,y=.786+k*.059
      d.hoop(iron,x,y,-.424,.022,.0021,.64,0,'z',18)
      for(let i=0;i<=6;i++){
        const a=(i-3)*.489
        d.box(i>4?ruby:ivory,x+.017*sin(a),y+.017*cos(a),-.421,.0016,.004,.002,0,0,-a,.21,1.11)
      }
      d.link(amber,[x,y,-.419],[x+s*(.006-k*.004),y+.015,-.419],.001,.22,0,2.39)
    }
    for(let i=0;i<4;i++){
      const z=-.409+i*.026
      d.hoop(satin,driverX,.742+i*.005,z,.047,.0049,.19,0,'z',20)
    }
  }
  mould(d,iron,driverX,.829,-.42,.094,.073,.021,.006,.41)
  mould(d,black,driverX,.828,-.407,.09,.069,.012,.005,.08)
  badge(d,'000',driverX,.837,-.398,.0041,blue,2.53)
  for(let i=0;i<11;i++)d.box(i<5?0x2bbbd7:0x355363,driverX+(i-5)*.00666,.81,-.399,.0048,.006,.003,0,0,0,.14,i<5?1.49:.22)
  for(let i=0;i<5;i++){
    const x=driverX+(i-2)*.015
    d.box(black,x,.887,-.417,.014,.008,.009)
    d.box(i===1?0x33e897:i===3?ruby:amber,x,.887,-.41,.01,.0048,.007,0,0,0,.22,i===0?.17:1.91)
  }
  for(let i=0;i<38;i++){
    const x=-.792+i*.041
    d.box(black,x,.789,-.711,.023,.005,.057,0,.174,0,.149)
  }
  d.tube(iron,[[-.732,.715,-.372],[-.699,.703,-.341],[-.526,.741,-.322]],.007,.55)
  d.link(satin,[-.731,.716,-.375],[-.675,.726,-.359],.012,.4)
  for(let i=0;i<5;i++)d.hoop(black,-.723+i*.005,.718+i*.0008,-.373+i*.0015,.012,.001,.33,0,'x',12)
  for(const z of [-.84,-.824])d.link(black,[-.723,.803,z],[.716,.803,z],.004,.19)
}

const radius=.176
const rimPoint=(a,r=radius,z=0)=>[sin(a)*r,cos(a)*r*(cos(a)<-.66?1-.124*ss(-cos(a),.66,1):1),z]
function wheel(d,badge){
  const loop=(a,b,n,r=radius,z=0)=>Array.from({length:n+1},(_,i)=>rimPoint(lerp(a,b,i/n),r,z))
  const rim=loop(0,2*PI,108)
  const skin=new T.TubeGeometry(new T.CatmullRomCurve3(rim.slice(0,-1).map(q=>V(...q)),true),144,.0188,17,true)
  d.add(skin,0x14191e,0,0,0,1,1,1,0,0,0,.152)
  // Twin seams and diagonal stitches along the inside radius of the rim.
  for(const offset of [-.001,.001])d.tube(black,loop(0,2*PI,100,.161+offset,.011+offset),.00115,.25,0,144,5)
  for(let i=0;i<138;i++){
    const a=i*PI/69
    d.link(i%2?0x887464:0x8d4231,rimPoint(a,.1602,.0109),rimPoint(a+.022,.1638,.015),.00054,.12,0,0,4)
  }
  d.tube(amber,loop(-.038,.038,5),.0194,.33,.26,5,20)
  for(const s of [-1,1]){
    for(const a of [.825,1.942]){
      d.tube(black,loop(s*(a-.019),s*(a+.019),5),.0196,.135,0,5,20)
      d.tube(0x41251b,loop(s*(a-.009),s*(a+.003),4),.0199,.13,0,4,20)
    }
    // Flat forged spokes run from the steering boss to the hand grips.
    const a=[[s*.035,-.025,.015],[s*.079,-.029,.01],[s*.148,-.007,.004],[s*.17,.003,.003]]
    const b=[[s*.037,.022,.019],[s*.076,.014,.012],[s*.143,.015,.005],[s*.165,.032,.001]]
    d.band(iron,a,b,.69)
    for(const side of [a,b])d.band(carbon,side,side.map(([x,y,z])=>[x,y,z-.012]),.44)
    d.band(carbon,a.map(([x,y,z])=>[x,y,z-.012]),b.map(([x,y,z])=>[x,y,z-.012]),.44)
    for(let i=0;i<3;i++){
      const x=s*(.083+i*.023),y=-.006+i*.0028,z=.011-i*.0022
      d.link(carbon,[x,y,z-.004],[x,y,z+.002],.0089-i*.0013,.11,0,0,18)
      d.hoop(0x687378,x,y,z+.001,.0081-i*.0013,.001,.64,0,'z',16)
    }
    const path=[[s*.046,-.011,.026],[s*.03,-.069,.016],[s*.022,-.128,.008],[s*.026,-.151,.003]]
    d.band(iron,path,path.map(([x,y,z])=>[x-s*.014,y,z]),.59)
    d.tube(black,path,.0033,.21,0,14)
    d.tube(alloy,path.map(([x,y,z])=>[x-s*.003,y,z+.002]),.001,.71,0,13)
  }
  const rotor=(c,r,u,v,coat)=>d.link(c,[0,0,u],[0,0,v],r,coat,0,0,40)
  rotor(black,.056,-.042,.024,.24)
  rotor(iron,.054,.021,.025,.64)
  rotor(carbon,.039,.024,.032,.36)
  d.hoop(alloy,0,0,.025,.052,.002,.61,0,'z',48)
  d.hoop(black,0,0,.031,.036,.003,.2,0,'z',48)
  d.egg(0x1c2228,0,0,.03,.035,.035,.007,.44,0,0,0,22)
  for(let i=0;i<6;i++){
    const a=(i+.5)*PI/3,x=.046*sin(a),y=.046*cos(a)
    d.link(alloy,[x,y,.024],[x,y,.028],.0036,.83,0,0,8)
    d.link(black,[x,y,.028],[x,y,.029],.00198,.37,0,0,6)
  }
  badge(d,'A L',0,0,.038,.00277,alloy,.85)
}

function tailored(d,color,line,radius,coat=.16,n=23,k=13){
  const shape=new T.TubeGeometry(new T.CatmullRomCurve3(line.map(a=>V(...a))),n,1,k,false)
  const {position,normal,uv}=shape.attributes,r=V(),p=V()
  for(let j=0;j<position.count;j++){
    const f=uv.getX(j),a=uv.getY(j)*PI*2
    p.fromBufferAttribute(position,j).addScaledVector(r.fromBufferAttribute(normal,j),radius(f,a)-1)
    position.setXYZ(j,p.x,p.y,p.z)
  }
  shape.computeVertexNormals()
  d.add(shape,color,0,0,0,1,1,1,0,0,0,coat)
}
// The opening movement is articulated at the knuckles, not a scaled hand.
// Long fingers curl around the far side while the thumb opposes from near side.
function buildHand(d,fingers,s){
  const H=(x,y,z)=>[x*s,y,z],suede=0x20292f,seal=0x12191e,pad=0x252f37,thread=0x77675b
  d.egg(seal,...H(.039,-.006,.029),.033,.058,.035,.14,.24,-.36*s,0,20)
  d.egg(suede,...H(.02,-.018,.044),.042,.053,.027,.14,.15,.012*s,.142*s,17)
  d.egg(carbon,...H(.036,-.034,.065),.046,.045,.036,.13,.168,.21*s,0,16)
  d.egg(seal,...H(.038,-.059,.082),.045,.044,.033,.18,.292,0,.21*s,15)
  // Individual padded fingers with inset ribs, extended tips and nail guards.
  for(let i=0;i<4;i++){
    const y=.0385-i*.0252,r=[.013,.0133,.0126,.0114][i],bend=[.001,.005,.004,.002][i]
    const x=.027-y*y/.349
    const p=[H(x+.007,y-.008,.021),H(x+.002,y,.003),H(x-.003,y+.003,-.016),
      H(.003,y+.006,-.028-bend),H(-.015,y+.007,-.022-bend),H(-.024,y+.006,-.013)]
    tailored(fingers,i===0?suede:pad,p,(t,a)=>r*(.92+.15*sin(t*PI)-.121*t*t+.025*sin(2*a+1.6*t)),.24,20,11)
    fingers.egg(black,...p.at(-1),r*.89,r*.92,r*.91,.18,-.041,s*.126,0,12)
    fingers.egg(black,...p[1],r*1.07,r*1.07,r*1.16,.22,0,0,0,11)
    fingers.egg(pad,...H(x+.007,y,.009),r*.96,r*.911,r*.83,.23,-.121,.26*s,0,12)
    for(let j=0;j<3;j++)fingers.hoop(j===1?iron:carbon,(x+.002-j*.0007)*s,y,.005-j*.004,.0122-i*.00035,.00114,.19,0,'z',12)
    fingers.tube(i?0x675b4e:thread,p.map(([x,y,z])=>[x,y+r*.881,z]),.00079,.14,0,18,5)
    d.egg(0x191e23,...H(x+.02,y-.008,.035),.018,r*1.15,.024,.41,0,-.266*s,0,14)
    d.egg(0x363f45,...H(x+.021,y-.007,.041),.016,r*.82,.018,.32,.172,.51*s,0,12)
    d.tube(black,[H(x+.032,y-.01,.038),H(x+.029,y-.014,.05),H(x+.023,y-.021,.067)],.00249,.26,0,8)
  }
  const thumb=[H(.014,-.049,.05),H(.001,-.019,.041),H(-.012,-.002,.036),H(-.021,.024,.027),H(-.027,.043,.017)]
  tailored(d,suede,thumb,t=>.0161+.0041*(1-t)-.0012*t*t,.187,27,18)
  d.egg(suede,...thumb.at(-1),.015,.019,.015,.214,-.319,s*.047,-.14*s,19)
  d.egg(carbon,...H(-.027,.041,.026),.014,.018,.01,.196,-.306,0,0,15)
  d.egg(pad,...H(-.027,.041,.029),.012,.015,.008,.144,-.285,0,0,14)
  for(let j=0;j<4;j++){
    const y=.016-j*.0036,z=.048+j*.0013
    d.tube(j===1?iron:seal,[H(-.033+j*.001,y,z-.009),H(-.018+j*.001,y,z),H(-.003+j*.001,y,z-.005)],.0015,.2,0,9)
  }
  d.tube(thread,[H(-.038,.023,.031),H(-.041,.041,.026),H(-.032,.054,.024),H(-.019,.056,.023),H(-.012,.042,.03),H(-.006,.022,.037)],.00089,.119,0,23)
  d.tube(thread,[H(-.026,.002,.046),H(-.018,-.016,.051),H(.007,-.025,.068),H(.027,-.02,.075)],.00104,.16)
  d.tube(0xc24b1b,[H(.038,.032,.043),H(.057,.008,.053),H(.064,-.023,.068),H(.062,-.049,.091)],.00238,.235)
  d.tube(black,[H(.044,.03,.046),H(.058,.011,.055),H(.061,-.022,.071),H(.053,-.054,.091)],.0032,.135)
  for(let k=0;k<5;k++){
    const x=.006+k*.006
    d.link(0x434a50,H(x,-.034,.083),H(x+.007,-.024,.077),.00088,.25)
  }
}

function sleeve(d,s){
  // Local +Z points from metacarpals to elbow. Loosened fabric wrinkles as
  // the driver extends their arm, while the cuff stays sewn to the wrist.
  const cuff=0x15191e,orange=0xc93b16
  d.link(cuff,[0,0,-.016],[0,0,.077],.048,.13,0,0,24)
  for(let i=0;i<10;i++)d.hoop(i===3?orange:i===4?0x692f1b:cuff,0,0,-.008+i*.009,
    .043+.00148*i,.00599,i===3?.48:.21,0,'z',31)
  const fabric=(f,a)=>.053+.016*ss(f,0,.21)+.013*ss(f,.37,.84)+
    .003*(sin(f*57+sin(a*3.7+f*5))+sin(f*119+sin(2*a-5*f)*1.98)*.63+cos(a*6-f*7))
  tailored(d,0x25414b,[[0,0,.071],[.004*s,0,.151],[0,-.011,.272],[-.011*s,.003,.36]],fabric,.125,52,24)
  const seam=Array.from({length:31},(_,i)=>[s*(.016-.019*i/30),fabric(i/30,.91)-.007*i/30,.077+.272*i/30])
  d.tube(black,seam,.0029,.16,0,31)
  for(let i=0;i<30;i+=2)d.link(0x928472,seam[i],seam[i+1],.0031,.18,0,0,6)
  d.hoop(black,0,0,.087,.06,.005,.19,0,'z',28)
  mould(d,black,0,.05,.043,.058,.022,.053,.008,.34)
  mould(d,iron,0,.062,.043,.05,.009,.041,.004,.72)
  d.box(black,0,.068,.043,.043,.005,.032,0,0,0,.29)
  d.box(orange,0,.072,.043,.034,.003,.016,0,0,0,.36,.888)
  if(s<0)d.box(blue,0,.074,.043,.028,.002,.009,0,0,0,.31,2.37)
  d.egg(0x253a43,-.012*s,0,.359,.078,.078,.078,.13,0,0,0,16)
}

const plusZ=V(0,0,1)
export function drivingControls(root,d,control,burn,badge){
  dashboard(d,badge)
  const hub=V(driverX,.758,-.217)
  const part=(parent,label)=>{
    const g=new T.Group()
    g.name=label;g.userData.cabSurface=true;parent.add(g)
    return g
  }
  const axis=part(root,'Column rake')
  axis.position.copy(hub)
  axis.rotation.x=-.347
  const steering=part(axis,'Leather rim and steering boss'),w=coach(steering,control,burn)
  wheel(w,badge);w.finish()
  const spindle=V(0,0,-.234).applyQuaternion(axis.quaternion).add(hub)
  d.link(black,spindle.toArray(),hub.toArray(),.038,.19,0,0,24)
  for(let j=0;j<7;j++){
    const A=V(0,0,-.111+j*.011).applyQuaternion(axis.quaternion).add(hub)
    const B=V(0,0,-.105+j*.011).applyQuaternion(axis.quaternion).add(hub)
    d.link(j===0?iron:satin,A.toArray(),B.toArray(),.042,.32,0,0,22)
  }
  const needles=[]
  for(const s of [-1,1]){
    const pointer=part(root,s<0?'Tachometer':'Speedometer')
    pointer.position.set(driverX+s*.121,.817,-.412)
    const needle=coach(pointer,control,burn)
    needle.box(0xae2417,0,.026,0,.0039,.081,.0026,0,0,0,.176,1.14)
    needle.box(0xff5521,0,.028,.002,.00222,.07,.002,0,0,0,.211,2.38)
    needle.link(iron,[0,0,-.005],[0,0,.007],.008,.66,0,0,16)
    needle.finish()
    needles.push(pointer)
  }
  const arms=[]
  for(const s of [-1,1]){
    const hand=part(steering,s<0?'Left driving glove':'Right driving glove'),fingers=part(hand,'Finger flexion')
    const arm=part(root,'Flight jacket sleeve')
    const glove=coach(hand,control,burn),tips=coach(fingers,control,burn)
    buildHand(glove,tips,s);glove.finish();tips.finish()
    const fabric=coach(arm,control,burn);sleeve(fabric,s);fabric.finish()
    const wrist=V(.04*s,-.05,.09),elbow=V(driverX+s*.252,.646,.244)
    arms.push({s,hand,fingers,arm,wrist,elbow})
  }
  return (steer,time,t,speed,rpm)=>{
    const ready=ss(t,2.63,3.04)*(1-ss(t,3.36,3.69))
    steering.rotation.z=clamp(-steer*7,-1.11,1.11)+.043*ready
    const keyOn=ss(t,1.792,2.06)-ss(t,2.078,2.54)
    needles[0].rotation.z=2.395-4.79*(keyOn*.72+Math.min(.985,(rpm||910)/8000)+.0042*sin(time*19))
    needles[1].rotation.z=2.395-4.79*(keyOn*.81+Math.min(.999,(speed||0)*3.6/300))
    for(const {s,hand,fingers,arm,wrist,elbow} of arms){
      const q=ss(t,s<0?1.825:2.067,s<0?2.501:2.767)
      arm.visible=hand.visible=q>.001&&root.userData.damage?.value<.12
      if(!hand.visible)continue
      const a=.456*s
      hand.position.set(s*radius*cos(a),s*radius*sin(a),0)
      hand.position.x+=s*(.072*(1-q)+.022*sin(q*PI))
      hand.position.y-=.304*(1-q)
      hand.position.z+=.326*(1-q)
      hand.rotation.set((1-q)*.49,-s*(1-q)*.159,a+s*(1-q)*.33)
      fingers.rotation.y=s*(1-ss(q,.745,1))*.772
      arm.position.copy(wrist).applyQuaternion(hand.quaternion).add(hand.position)
        .applyQuaternion(steering.quaternion).applyQuaternion(axis.quaternion).add(hub)
      view.copy(elbow).sub(arm.position)
      arm.scale.z=view.length()/.36
      arm.quaternion.setFromUnitVectors(plusZ,view.normalize())
    }
  }
}
