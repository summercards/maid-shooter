import * as T from 'three'
import {node,kit,put,frame,smooth,cos,sin,V} from './games-core.js'

// One trajectory controls the wrists and club. The elbow and knee positions
// are solved between their endpoints, so neither hand separates from the grip.
export function golfer(root,ground){
  const size=1.43,yaw=-.61,reach=1.163
  const feet=node(root,2.284-sin(yaw)*reach*size,ground,43.707-cos(yaw)*reach*size,0,yaw)
  feet.scale.setScalar(size)
  const hips=node(feet),chest=node(feet),head=node(feet),club=node(feet)
  const uniform=kit(chest),pants=kit(hips),face=kit(head),stick=kit(club)
  const linen=0xe8e6d9,white=0xfffcf1,red=0xc52b37,navy=0x17253c,skin=0xbf7a54
  pants.ball(linen,0,0,0,.251,.147,.166)
  pants.ball(red,0,.079,0,.244,.056,.169)
  pants.box(0xfadd92,0,.074,.163,.079,.065,.019)
  for(let s of [-1,1]){
    pants.box(white,s*.146,.079,.13,.023,.085,.017,0,.65*s)
    pants.box(0xceccc4,s*.102,-.02,-.149,.122,.077,.022,0,-s*.371)
  }
  uniform.limb(linen,[0,.256,0],[0,-.276,0],.253,.158)
  uniform.ball(linen,0,.153,.015,.285,.159,.181)
  uniform.limb(skin,[0,.204,.009],[0,.372,.067],.092)
  uniform.cyl(white,0,.295,.026,.124,.065,.25)
  for(let s of [-1,1])uniform.box(white,s*.069,.221,.147,.094,.127,.047,.4,.23*s,-.49*s)
  for(let j=0;j<3;j++)uniform.ball(0xb9aa8a,0,.122+.038*j,.201,.009)
  uniform.box(red,-.128,.137,.18,.063,.028,.012)
  face.ball(skin,0,0,0,.144,.176,.153)
  face.ball(0x422a24,0,.039,-.053,.154,.156,.144)
  face.ball(red,0,.114,.018,.178,.108,.191)
  face.ball(0xce2437,0,.081,.18,.157,.024,.135)
  face.ball(white,0,.142,.183,.036,.026,.016)
  face.ball(skin,0,-.006,.153,.031,.039,.036)
  face.ball(0x604341,0,-.075,.139,.038,.009,.009)
  for(const s of [-1,1]){
    face.ball(skin,s*.138,.004,-.002,.033,.051,.037)
    face.ball(navy,s*.067,.036,.133,.068,.041,.039)
    face.box(0xabb2af,s*.132,.042,.071,.015,.016,.155)
  }
  stick.rod(navy,[0,.155,0],[0,-.17,.045],.026)
  stick.rod(0xc3d0e2,[0,-.16,.043],[.11,-.997,.335],.014,.014,2.14)
  stick.ball(0x1a1f2e,.11,-1.026,.423,.069,.054,.132)
  stick.box(0xb8c1cc,.059,-1.026,.423,.025,.084,.156)
  for(const s of [-1,1]){
    stick.ball(white,.023*s,.059*s,-.016*s,.073,.069,.074)
    for(let j=-1;j<3;j++)stick.ball(0xefece5,-.021*s,s*.058+j*.019,.037-.015*s,.044,.014,.029)
  }
  for(const g of [uniform,face,stick,pants])g.finish()
  const tee=node(feet,0,0,reach),base=kit(tee)
  base.cyl(0xe2b767,0,.017,0,.009,.069)
  base.finish()
  const ball=put(tee,new T.SphereGeometry(.048,22,15),new T.MeshPhongMaterial({color:0xffffff,shininess:63}),0,.093/size,0)
  const up=new V(0,1,0),direction=new V()
  function bone(color,radius,trim,sleeve=false){
    const part=node(feet),k=kit(part)
    k.limb(color,[0,0,0],[0,1,0],radius,radius*.89)
    k.ball(color,0,.043,0,radius*.953,radius*1.75,radius*.95)
    if(trim){
      k.cyl(trim,0,.733,0,radius*.934,.089)
      if(sleeve)k.cyl(linen,0,.786,0,radius*.954,.048)
    }
    k.finish()
    return (start,end)=>{
      direction.subVectors(end,start)
      part.position.copy(start)
      part.scale.y=direction.length()
      part.quaternion.setFromUnitVectors(up,direction.normalize())
    }
  }
  const limbs=[-1,1].map(s=>{
    const shoe=node(feet),k=kit(shoe)
    k.ball(navy,0,.034,.087,.112,.042,.204)
    k.ball(white,0,.083,.099,.109,.069,.19)
    k.ball(white,0,.118,-.016,.101,.079,.124)
    for(let j=0;j<4;j++)k.box(navy,0,.166-.006*j,.045+.029*j,.104,.009,.012)
    k.box(red,.096*s,.103,.104,.018,.021,.117)
    k.finish()
    const thigh=bone(linen,.126),calf=bone(linen,.103,0xe6e5e0)
    const arm=bone(white,.095,red,true),forearm=bone(skin,.073,0xe3ebec)
    const A=new V(),B=new V(),C=new V()
    return (release,coil)=>{
      const heel=s>0?release*.149:0
      shoe.position.set(.349*s,heel-.013,0);shoe.rotation.set(heel*4.15,s*.25,0)
      A.set(.133*s,0,0).applyQuaternion(hips.quaternion).add(hips.position)
      C.set(.349*s,.124+heel,.004)
      B.lerpVectors(A,C,.52);B.x+=.043*s-.108*release;B.z+=.154+.026*s*coil
      thigh(A,B);calf(B,C)
      A.set(.224*s,.163,.027).applyQuaternion(chest.quaternion).add(chest.position)
      C.set(.023*s,.058*s,-.016*s).applyQuaternion(club.quaternion).add(club.position)
      B.lerpVectors(A,C,.5)
      const bend=Math.sqrt(Math.max(.0025,.188-.25*A.distanceToSquared(C)))
      B.x+=s*.68*bend;B.y-=.71*bend;B.z-=.34*bend
      arm(A,B);forearm(B,C)
    }
  })
  // Clock-relative phases include the wind-up, contact, weight transfer and finish.
  const keys=[[-1,0],[-.64,.07],[-.343,2.31],[-.211,2.63],[-.111,1.98],[0,0],[.121,-1.93],[.31,-3.48],[.53,-3.97],[.92,-3.74]]
  return t=>{
    const dt=t-31.054,[angle]=frame(keys,dt)
    const release=smooth(dt,-.136,.228),coil=Math.max(-1,angle/2.64)
    const shift=.054*coil-.122*release
    hips.position.set(shift,1.003+.064*coil*coil,0)
    hips.rotation.y=.47*coil
    chest.position.set(shift,hips.position.y+.299,.081)
    chest.rotation.set(.336-.14*release,coil*.89,.06*coil,'YXZ')
    head.position.set(0,.478,.06).applyQuaternion(chest.quaternion).add(chest.position)
    head.rotation.set(.369-.253*release,-.066-.749*release,0,'YXZ')
    const wrist=Math.max(-2.16,.83*angle)
    club.position.set(.718*sin(wrist),1.091+.638*(1-cos(wrist)),.74-.27*(1-cos(wrist)))
    club.rotation.set(0,.575*coil,angle,'YXZ')
    for(const step of limbs)step(release,coil)
    ball.visible=dt<0
  }
}
