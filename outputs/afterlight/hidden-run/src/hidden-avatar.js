import * as T from 'three'
import {batch,curve,palm,node} from './hidden-wizard.js'

const {PI,sin,cos,max,min,sqrt,exp,abs,pow}=Math,turn=PI*2
const {smoothstep:ss,lerp:L}=T.MathUtils
const v=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
const down=v(0,-1,0)
function youngFace(head,skin,hair,m,rnd){
  const cheeks=batch(head,skin,'Cheeks and ears'),lashes=batch(head,hair,'Brow and lash line')
  const bangs=batch(head,hair,'Silver fringe and undercut')
  const eyes=node(head,'Eyes'),eye=batch(eyes,m,'Corneas'),lips=node(head,'Lips')
  const mouth=batch(lips,skin,'Mouth')
  const form=[[-115,6,-25,17],[-109,27,-21,32],[-92,44,-27,38],[-65,58,-34,48],[-46,66,-37,49],[-20,72,-42,54],[6,72,-45,55],[35,73,-45,58],[74,58,-55,56],[94,26,-55,27],[101,6,-55,8]]
  function front(x,y){
    const a=abs(x),f=(X,Y,U,V)=>exp(-(((a-X)/U)**2+((y-Y)/V)**2))
    const [w,q,d]=curve(form,y)
    const z=q+d*sqrt(max(.001,1-(x/w)**2))
      +13*f(0,-13,10,25)+14*f(0,-35,11,10)+6*f(9,-37,7,6)+3*f(0,-51,13,12)
      -5.7*f(31,2,23,11)+4.8*f(30,14,25,8)+5*f(39,-19,23,14)-4*f(47,-56,13,22)
      +3*f(10,-94,13,12)+1.1*f(0,-99,17,8)
    const k=1-.58*f(30,4,22,13)-.23*f(36,-8,15,7)-.47*f(8,-40,8,3)-.24*f(13,-58,18,7)-.38*f(0,-84,37,11)
    return [z,k]
  }
  cheeks.patch(104,84,(u,t)=>{
    const y=L(-115,99,t),x=curve(form,y)[0]*sin(PI*(u-.5))
    const [z,k]=front(x,y)
    return [x/1000,y/1000,z/1000,0xe0c5b6,k*(.96+.065*rnd())*(1-.83*ss(y,18,52))*(1-.32*ss(abs(x),51,72))]
  })
  cheeks.oval(0,-.004,-.054,.070,.091,.064,0x9d8378)
  mouth.oval(0,-.061,.014,.024,.0058,.0026,0x351817)
  for(const s of [-1,1]){
    cheeks.oval(.069*s,-.02,-.038,.011,.027,.016,0xca9d8d)
    cheeks.oval(.075*s,-.02,-.032,.006,.016,.013,0x936854)
    cheeks.oval(.009*s,-.0395,.025,.004,.00185,.002,0x4f2920)
    function aperture(u,t){
      const U=2*u-1,x=s*(30+16*U),r=pow(1-U*U,.74),y=(t*11.7-4.9)*r+1.68*U
      return [x,y,front(x,y)[0]+1.4+3.1*r*sin(t*PI)]
    }
    eye.patch(42,17,(u,t)=>{
      const [x,y,z]=aperture(u,t),r=sqrt((x-29.1*s)**2+(y-1.4)**2)
      const tint=r<2.4?0x111620:r<6.3?0x496770:r<6.9?0x202932:0xd7ccc3
      return [x/1e3,y/1e3,z/1e3,tint,(1-.7*t**3)*(.8+.3*rnd())]
    },s<0)
    const [x,y,z]=aperture(.5+.053*s,.66)
    eye.oval(x/1000,y/1000,z/1000+.00042,.00114,.00098,.00095,0xfcf8f2,2.8)
    lashes.strand(t=>v(...aperture(t,1)).multiplyScalar(.001),t=>.00049+sin(PI*t)*.00095,0x38201f,.84,20,5)
    for(let j=0;j<25;j++){
      const X=11+rnd()*33,Y=15+4*sin(.077*(X-14))+rnd()*3
      lashes.strand(t=>{
        const x=(X+9*t)*s,y=Y+1.41*sin(PI*t)
        return v(x,y,front(x,y)[0]+1).multiplyScalar(.001)
      },t=>.0011*(1.003-t),0x756565,.6+.57*rnd(),5,4)
    }
    mouth.strand(t=>v(.021*t*s,-.056+.002*sin(t*PI*1.39),.016-.006*t*t),t=>.0031*(1.01-t*t),0xae746a,.91,15,6)
    mouth.strand(t=>v(.021*t*s,-.066+.004*t,.016-.005*t*t),t=>.0038*(1.04-t*t),0xb07b74,.94,15,6)
  }
  // A shell under the parting carries the colour through the silhouette.
  bangs.oval(0,.017,-.058,.082,.101,.081,0x69696e,1,32,21)
  for(let side of [-1,1]){
    for(let j=0;j<47;j++){
      const f=j/46,phase=turn*rnd(),z0=.007-.126*f
      const x0=-.012+.014*f,y0=.096+.013*sin(PI*f)
      const length=.1+.038*rnd(),out=.08+.015*rnd()
      const strand=(t,dz=0,dx=0)=>{
        const a=t*PI*.55
        return v(x0*(1-t)+side*sin(a)*out+dx+.005*sin(t*7+phase),
          y0+.013*sin(t*PI)-length*t*t+.004*cos(t*9+phase),
          z0+.023*sin(PI*t)-.029*t*t+.004*cos(phase+2*t)+dz)
      }
      const tint=[0xe4dedd,0xada9ad,0xa7a4a6,0xcec8c2][j%4]
      bangs.strand(strand,t=>.0148*(1-t*t)*(.56+.44*sin(t*PI)),tint,t=>(.86-.52*t)*(.81+.19*cos(phase)),12,7)
      for(let q=0;q<4;q++){
        const dz=.008+.005*rnd(),dx=side*.012*rnd()
        bangs.strand(t=>strand(t,dz,dx),t=>.0014*(1-t),0xe9e5df,t=>.86-.4*t,13,3)
      }
    }
    for(let j=0;j<21;j++){
      const f=j/20,z=.012+.012*rnd(),h=.101-.046*f,l=.111-.026*f
      const row=(t,w=0)=>v(-.012+side*(.072*t+.027*sin(t*PI))*f+.008*t*t+.009*sin(4*t),
        h+.005*sin(PI*t)-l*t*t*(side<0?.74:1.03),z+.027*sin(t*PI)-.046*t*t*f+w)
      const layer=j%2?0xaca9ab:0xd9d6d1
      bangs.strand(row,t=>.0142*(1-t*t),layer,t=>.86-.39*t,13,8)
      bangs.strand(t=>row(t,.012*(1-t*t)),t=>.0011*(1-t),0xede7dc,.99,14,4)
    }
  }
  cheeks.bake();lashes.bake();bangs.bake();mouth.bake();eye.bake()
  return (t,kneel)=>{
    const blink=[-4.8,.56,5.17,10.23,16,23.86,26.44,31.52].reduce((e,a)=>e+exp(-168*(t-a)**2),0)
    eyes.scale.y=1-.955*blink
    lips.position.y=-.0012*kneel+.00058*sin(t*2.3)
  }
}

function tube(g,height,shape,color,fold=0,twist=0){
  g.patch(24,27,(u,t)=>{
    const a=u*turn,[rx,rz,z]=curve(shape,t)
    const pleat=fold*(.65*sin(t*48+sin(a*3))+.46*cos(t*21+a*2)+.56*sin(a*5+t*3))
    return [sin(a)*(rx+pleat),-height*t,z+cos(a)*(rz+pleat),color,1+pleat*31+twist*sin(a)]
  },true)
}
function wardrobe(bust,mat,trim){
  const shell=batch(bust,mat,'Racing leathers'),seam=batch(bust,trim,'Studs, zipper and buckle')
  const chest=[[0,.151,.093,0],[.09,.164,.103,0],[.38,.145,.102,0],[.72,.184,.121,.012],[.89,.208,.106,.004],[.95,.184,.083,.001],[1,.054,.06,0]]
  const point=(a,t,d=0)=>{
    const [x,z,l]=curve(chest,t)
    const fold=.0044*sin(a*13+4*t)+.0027*sin(a*17-4*t)+.0038*sin(a*5+t*38)*ss(t,.52,.89)
    return v((x+fold+d)*sin(a),.556*t,(z+fold+d)*cos(a)+l)
  }
  shell.patch(83,49,(u,t)=>{
    const a=(u-.5)*turn,p=point(a,t)
    return [...p.toArray(),abs(a)<.32?0x141418:0x25262b,.8+.14*cos(a*8)]
  })
  for(let s of [-1,1]){
    shell.patch(9,28,(u,t)=>{
      const a=s*(.254+.17*t+u*.7)
      return [...point(a,t,.007).toArray(),0x353436,.89+.16*sin(a*4)]
    },s<0)
    seam.strand(t=>point(s*(.254+.17*t),t,.009),.0035,0x61554a,.95,33,5)
    shell.strand(t=>point(s*(.92+.17*t),t,.007),.0037,0x141419,.92,26,5)
    for(let i=0;i<11;i++){
      const p=point(s*.305,.25+i*.045,.014)
      seam.oval(p.x,p.y,p.z,.002,.003,.0035,0xb7a387)
    }
    shell.patch(16,4,(u,t)=>[...point(s*(.431+.5*u),.695+t*.052,.014).toArray(),0x454343,1],s<0)
    shell.oval(s*.176,.025,.026,.038,.071,.059,0x272527)
  }
  shell.patch(44,5,(u,t)=>{
    const a=(u-.5)*turn
    return [.105*sin(a),.495+.078*t+.015*cos(a),.091*cos(a),0x25252a,.84]
  })
  seam.patch(44,6,(u,t)=>[...point(u*turn,.122+.079*t,.013).toArray(),0x362d29,1])
  seam.oval(0,.089,.132,.043,.026,.007,0x99724a)
  seam.oval(0,.089,.137,.036,.018,.005,0x3b3023)
  shell.bake();seam.bake()
}


function leg(root,mat,metal,s){
  const thigh=node(root,'Thigh'),shin=node(root,'Calf'),shoe=node(root,'Boot')
  const a=batch(thigh,mat,'Seamed trousers'),b=batch(shin,mat,'Lower leg'),c=batch(shoe,mat,'Boot and sole')
  tube(a,.444,[[0,.083,.086,0],[.13,.105,.096,.01],[.44,.092,.087,.009],[.84,.071,.074,.002],[1,.058,.059,.01]],0x202127,.0044)
  a.oval(0,0,-.01,.083,.079,.098,0x202026)
  a.strand(t=>v(.093*s,-.33*t-.02,-.022),.0037,0x463a39,1)
  if(s<0){
    for(let y of [.183,.246])a.patch(23,4,(u,t)=>[.101*sin(turn*u),-y-.026*t,.095*cos(turn*u),0x513928,1],true)
    a.oval(s*.108,-.195,-.003,.038,.111,.056,0x302722)
  }
  tube(b,.429,[[0,.054,.064,0],[.28,.067,.067,-.015],[.65,.06,.063,-.013],[.86,.055,.053,-.002],[1,.048,.043,0]],0x232328,.0031)
  b.oval(0,0,.003,.067,.069,.071,0x27272b)
  b.oval(0,-.008,.043,.048,.048,.035,0x33323a)
  b.patch(21,4,(u,t)=>[.063*sin(turn*u),-.331-.032*t,.066*cos(turn*u),0x2c2725,1])
  c.oval(0,-.018,0,.062,.075,.071,0x221e1e)
  c.oval(0,-.05,.075,.066,.047,.138,0x322b29)
  c.oval(0,-.086,.067,.071,.017,.147,0x131416)
  for(let j=0;j<5;j++)c.strand(t=>v((t-.5)*.072,-.004-.002*j,.018+.018*j),.0038,0x50443b,1,6,4)
  a.bake();b.bake();c.bake()
  return (t,hip,walk,sit,kneel,recover)=>{
    const step=t*9.34+(s<0?PI:0)
    const x=s*(.103+.038*kneel)
    const bend=ss(kneel,0,.99),lift=walk*max(0,sin(step))*.154
    const foot=v(x,.105+lift,-.009+.264*walk*cos(step))
    foot.lerp(v(x,.107,.423),sit)
    foot.lerp(v(x+.04*s,.202,-.34),bend)
    if(s>0)foot.lerp(v(x,.108,.418),recover)
    const knee=v(x,L(.535+lift*.48,.093,bend),.024+walk*(.098+.171*cos(step)))
    knee.lerp(v(x,.54,.386),sit)
    knee.z=L(knee.z,.085,bend)
    if(s>0)knee.lerp(v(x,.506,.343),recover)
    const h=hip.clone().add(v(s*.083,0,0))
    orient(thigh,h,knee,.444)
    orient(shin,knee,foot,.429)
    shoe.position.copy(foot)
    shoe.rotation.set((bend*(s>0?1-recover:1))*1.43-.27*walk*cos(step),s*.099,0)
  }
}
function orient(object,start,end,length){
  const vec=end.clone().sub(start)
  object.position.copy(start)
  object.scale.y=vec.length()/length
  object.quaternion.setFromUnitVectors(down,vec.normalize())
}
function limb(root,bust,s,mat,skin,metal){
  const arm=node(root,'Upper arm'),fore=node(root,'Lower arm'),hand=node(root,s===1?'Receiving hand':'Chrome glove')
  const a=batch(arm,mat,'Sleeve'),b=batch(arm,s>0?skin:metal,'Deltoid'),c=batch(fore,s>0?skin:metal,'Forearm')
  a.oval(0,-.011,-.004,.079,.081,.079,0x29282b)
  tube(a,.142,[[0,.079,.081,0],[.56,.078,.074,0],[1,.064,.068,0]],0x232226,.003)
  a.patch(25,3,(u,t)=>[sin(turn*u)*.071,-.13-.008*t,cos(turn*u)*.071,0x3c3c41,.86],true)
  const tone=s>0?0xceab9c:0x273546
  tube(b,.313,[[0,.053,.052,0],[.41,.059,.067,.003],[.64,.058,.058,.004],[1,.04,.043,0]],tone)
  c.oval(0,0,0,.044,.043,.046,tone)
  tube(c,.266,[[0,.042,.042,0],[.29,.054,.055,.002],[.86,.031,.029,0],[1,.033,.025,0]],tone,.0007)
  if(s<0)for(let j=0;j<5;j++){
    c.strand(t=>{
      const a=1.17*j-.72*t,r=.048-.016*t
      return v(sin(a)*r,-.02-.208*t,cos(a)*r)
    },.006,j===3?0xad3645:0x719197,.83,18,5)
  }
  a.bake();b.bake();c.bake()
  const movement=palm(hand,-s,{hand:s>0?skin:metal})
  if(s<0)hand.traverse(o=>{
    if(!o.geometry)return
    const color=o.geometry.attributes.color
    for(let k=0;k<color.count;k++)color.setXYZ(k,.051,.073,.099)
  })
  hand.scale.setScalar(.808)
  function update(t,walk,k,offer,receive,wonder){
    const shoulder=v(.201*s,.47,0).applyQuaternion(bust.quaternion).add(bust.position)
    const target=shoulder.clone().add(v(s*(.08+.051*k),-.598+.058*k,.035+.231*walk*sin(t*9.34+s*1.571)+.052*k))
    const marvel=wonder+ss(t,12.44,13.06)*(1-ss(t,13.37,14.27))*.62
    target.x+=s*.128*marvel;target.y+=.291*marvel;target.z+=.193*marvel
    if(s>0){
      target.lerp(v(.16,1.66,.55),offer)
      target.lerp(v(.079,1.109,.311),receive)
    }
    hand.position.copy(target)
    const gesture=s>0?offer:0,hold=s>0?receive:0
    hand.rotation.set(L(1.35,-.68,gesture)-1.49*hold-.74*marvel,-s*(.13+.14*gesture+.46*hold),s*(1.47*(1-gesture)-.84*hold-.99*marvel),'YXZ')
    movement(t,.065+.8*gesture+.4*marvel+.222*hold)
    const wrist=v(0,0,-.061).applyQuaternion(hand.quaternion).add(target)
    const d=wrist.clone().sub(shoulder),l=d.length()
    d.normalize()
    const pole=v(s*(.032+.09*gesture),-.41,-.24+.29*gesture)
    pole.addScaledVector(d,-pole.dot(d)).normalize()
    const h=(l*l+.313**2-.266**2)/(2*l)
    const elbow=shoulder.clone().addScaledVector(d,h).addScaledVector(pole,sqrt(max(.00003,.313**2-h*h)))
    orient(arm,shoulder,elbow,.313)
    orient(fore,elbow,wrist,.266)
  }
  return {hand,update}
}

export function makeAvatar(parent){
  let seed=2028
  const rnd=()=>((seed=(seed*1664525+1013904223)>>>0)/4294967296)
  const root=node(parent,'Player'),head=node(root,'Player eye line'),bust=node(root,'Vest and hips')
  const material=(specular,shininess)=>new T.MeshPhongMaterial({vertexColors:true,side:T.DoubleSide,specular,shininess})
  const jacket=material(0x262727,29),metal=material(0x8a909a,48),skin=material(0x392423,23),hair=material(0x393a41,33),eye=material(0x71685b,76)
  const expression=youngFace(head,skin,hair,eye,rnd)
  wardrobe(bust,jacket,metal)
  const upper=batch(bust,skin,'Neck')
  upper.oval(0,.562,-.009,.064,.113,.061,0xa78b81)
  upper.bake()
  const legs=[leg(root,jacket,metal,-1),leg(root,jacket,metal,1)]
  const right=limb(root,bust,1,jacket,skin,metal),left=limb(root,bust,-1,jacket,skin,metal)
  const hand=right.hand
  function update(t){
    const sit=1-ss(t,-12.93,-10.61)
    const walk=ss(t,-10.88,-9.91)*(1-ss(t,-3.55,-2.63))+ss(t,3.07,3.94)*(1-ss(t,5.12,6.08))
    const astonish=ss(t,4.19,5.41)*(1-ss(t,6.06,7.15))
    const k=ss(t,5.26,6.82)*(1-ss(t,22.18,24.54))
    const recover=ss(t,21.72,22.43)*(1-ss(t,23.44,24.62))
    const offer=ss(t,17.76,20.65)*(1-ss(t,22.51,24.7)),receive=ss(t,22.58,24.97)
    const sway=walk*sin(t*9.34)
    const h=.971-.414*k-.392*sit+.022*walk*cos(t*18.68)+.027*offer
    const hip=v(.016*sway,h,-.041*k)
    bust.position.copy(hip)
    bust.rotation.set(.31*sit+.092*walk-.137*astonish-.08*k+.241*offer+.044*receive+.006*sin(1.42*t),-.089*sway,.028*sway-.034*offer,'YXZ')
    head.position.set(0,.69,.056).applyQuaternion(bust.quaternion).add(hip)
    const glance=ss(t,-2.24,.11)*(1-ss(t,3.23,4.55))
    const sky=ss(t,33.12,34.56)
    head.rotation.set(.03+.27*sit-.14*glance-.39*k-.143*astonish+.28*ss(t,24,24.9)*(1-ss(t,25.5,26.41))-.19*receive-.71*sky+.037*sin(t*1.86),
      .05*sin(t*.95)+.33*glance-.11*offer+.105*sky,.019*cos(1.42*t)-.064*k,'YXZ')
    expression(t,k)
    for(const f of legs)f(t,hip,walk,sit,k,recover)
    left.update(t,walk,k,offer,receive,astonish)
    right.update(t,walk,k,offer,receive,astonish)
  }
  update(-13)
  return {root,head,hand,update}
}

