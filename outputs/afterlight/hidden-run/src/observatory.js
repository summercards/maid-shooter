import * as T from 'three';
import {V,TAU,group,color,lit,pbr,orb,box,hoop,wire,batch,ss,lettering,add} from './studio.js';
import {randomStream} from './gaussian.js';
import {press} from './metalwork.js';

// Recessed scanner collimators mounted inside the visor casing. Each illuminated
// element has its own depth: the lenses slide past the measuring bars on entry.
export function scanner(g,gate,opening){
  const rd=randomStream(642),steel=pbr(0x45485b,.48),rubber=pbr(0x101428,.15),
    blue=lit(0x35dcff,1.7),dark=lit(0x1494c7,.64),signal=lit(0x75ffcd,1.87);
  const housing=group(gate),slats=batch(opening,undefined,pbr(0xffffff,.4));
  const meters=group(g,0,0,-2.7);
  for(const s of [-1,1]){
    for(const side of [-1,1]){
      for(let j=0;j<24;j++){
        const x=(.24+j*.24)*side;
        slats(j%5===0?0x463535:0x182433,x,1.38*s,.84,.209,.4,.269,side*s*.19);
        slats(0x6c848f,x,1.61*s,.971,.155,.053,.093);
      }
      const h=group(housing,side*4.78,s*1.42,.55);
      for(let i=0;i<4;i++)hoop(h,[steel,blue,rubber,steel][i],.334-i*.067,.029,0,0,i*.041);
      orb(h,signal,0,0,.095,.088,.088,.025);
      for(let j=0;j<9;j++)box(housing,j%3===0?signal:dark,side*(1.52+.23*j),s*.938,.354,.144,.023+j*.008,.03);
      wire(housing,steel,.047,[[side*.142,s*1.47,.557],[side*3.41,s*1.47,.56],[side*4.07,s*1.12,.57],[side*4.55,s*.42,.55]],23);
    }
    for(let i=0;i<22;i++){
      box(meters,i%3?dark:blue,s*4.71,1.38-.13*i,.08,.054+rd()*.271,.026,.027);
      box(meters,i%4?signal:dark,s*4.33,1.38-.13*i,.08,.039,.067,.027);
    }
    wire(meters,blue,.012,[[s*.068,-.87,.001],[s*1.36,-.87,.001],[s*1.61,-.912,.001],[s*2.72,-.912,.001]],12);
    for(let i=0;i<22;i++)box(meters,i%3?dark:signal,(.25+.084*i)*s,-1.144,.05,.021,.047+.138*rd(),.026);
    box(meters,blue,s*.096,0,0,.082,.009,.012);
    box(meters,blue,0,s*.096,0,.009,.082,.012);
  }
  hoop(meters,signal,.188,.009,0,0,0);
  lettering(meters,'LINK',-3.36,.97,.082,.237,0x66eeff,1.53,.099);
  lettering(meters,'SYNC',3.36,.97,.082,.237,0x66eeff,1.53,.099);
  press(meters);press(housing);slats.done();
  const rail=batch(g,undefined,pbr(0xffffff,.56)),ribs=batch(g);
  for(let i=0;i<73;i++){
    const z=-i*3.18-4;
    for(let k=0;k<6;k++){
      const col=k%3===0?0xff2343:k%3===1?0x27eeed:0x3b5bef;
      const y=k*.51-1.24;
      for(const side of [-1,1])ribs(color(col,(i+k)%5===0?1.65:.23),5.16*side,y,z,.074,.035+(k%2)*.13,2.59);
      if(i%2===0)for(const side of [-1,1])ribs(color(i%3===0?0x26ffff:0xff1725,.64),.43*(k-2.5),side*2.181,z,.27,.027,3.03);
    }
    for(const side of [-1,1]){
      rail(0x283447,side*5.51,0,z,.42,4.17,2.96);
      rail(0x425068,0,side*2.43,z,10.87,.21,3.08);
      for(const q of [-1,1]){
        rail(0x47586c,q*4.62,side*1.89,z,1.77,.239,2.92,-.61*q*side);
        ribs(color(i%4===0?0x1eaaff:0x136aaf,.76),q*4.64,side*1.719,z,.31,.045,2.82,-.62*q*side);
        ribs(color(0xff354c,.81),q*2.55,side*2.12,z,.029,.023,2.82);
      }
    }
  }
  rail.done();ribs.done();
  return t=>{
    const amount=ss(t,11.13,11.78)*(1-ss(t,12.33,12.68));
    meters.visible=amount>.002;meters.scale.set(1,.13+.87*amount,1);
    meters.position.z=-2.1-12*ss(t,12.04,12.73);
    blue.color.set(0xfe0f23).lerp(color(0x05deff),ss(t,11.59,11.91)).multiplyScalar(1.98*amount);
  };
}

export function celestial(space){
  const rd=randomStream(185),dust=group(space),orbits=group(space);
  const lights=batch(dust,new T.IcosahedronGeometry(1,0));
  const metal=batch(dust,new T.DodecahedronGeometry(1,0),pbr(0xffffff,.35,.69));
  for(let j=0;j<2150;j++){
    const a=rd()*TAU,d=39+29*rd(),h=.019+rd()**6*.51;
    const x=d*Math.cos(a),y=5*Math.sin(a*3)+3.9*(rd()-.5),z=d*Math.sin(a)-15;
    metal(j%2?0x363a53:0x58647a,x,y,z,h,.56*h,.91*h,a,rd()*6);
    if(j%5===0)lights(color(0x66c8ff,.42+rd()*2),x,y+.32,z,.047,.053,.16);
  }
  dust.rotation.z=.433;lights.done();metal.done();
  const paths=[],head=new T.Object3D(),nodes=batch(orbits);
  const blue=lit(0x287bf8,.43),bronze=lit(0xb06a33,.72);
  for(let j=0;j<11;j++){
    const angle=TAU*j/11,dir=V(Math.cos(angle),Math.sin(angle),.3*Math.cos(angle*3)),v=dir.clone().multiplyScalar(39+j*4.76);
    const curve=new T.CatmullRomCurve3([V(1,0,0),V(v.x*.34-v.y*.097,v.y*.24+v.x*.135,9),V(v.x*.71,v.y*.8,v.z*.8),v]);
    paths.push(curve);
    add(orbits,new T.TubeGeometry(curve,66,.016,5,false),j%3?blue:bronze);
    for(let i=0;i<32;i++)nodes(color(i%3?0xacaeff:0xffcf99,rd()**2*3),0,0,0,.034,.056,.28);
  }
  const train=nodes.done();train.frustumCulled=false;
  const tmp=V(),vec=V(),forward=V(0,0,1);
  return (t,hot)=>{
    dust.rotation.y=t*.031;orbits.rotation.z=t*.037;
    train.material.color.setScalar(hot?1.3:.6);
    for(let j=0;j<paths.length;j++){
      const path=paths[j];
      for(let i=0;i<32;i++){
        const k=(t*(.106+.024*(j%4))+j*.087+Math.floor(i/8)*.25+i*.0048)%1;
        path.getPoint(k,tmp);path.getTangent(k,vec);
        head.position.copy(tmp);head.quaternion.setFromUnitVectors(forward,vec);
        const f=ss(k,0,.07)*(1-ss(k,.91,1));
        head.scale.set(.043*f,.043*f,.19*f);
        head.updateMatrix();train.setMatrixAt(j*32+i,head.matrix);
      }
    }
    train.instanceMatrix.needsUpdate=true;
  };
}
