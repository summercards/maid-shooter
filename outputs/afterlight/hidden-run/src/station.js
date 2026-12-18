import * as T from 'three';
import {V,TAU,group,color,lit,pbr,orb,hoop,wire,batch,lettering,add} from './studio.js';
import {randomStream} from './gaussian.js';
import {spar,press} from './metalwork.js';

export function station(spin,wheel,club,motel,red,green){
  const rng=randomStream(5784);
  const metal=pbr(0x9e7856,.56,.33),iron=pbr(0x393445,.48),glass=pbr(0x3f5872,.4,.22),
    rose=lit(0xff4b73,1.68),gold=lit(0xffca83,2.71),ice=lit(0x6dcaff,1.3);
  const trim=batch(spin,undefined,pbr(0xffffff,.53,.44)),led=batch(spin);
  // The pockets share the rotational frame of their numbers. Separators,
  // concentric inset channels and a polished rolling ball stay above the deck.
  for(let j=0;j<37;j++){
    const a=(j+.5)*TAU/37,c=Math.cos(a),s=Math.sin(a);
    trim(0xbc9566,70*c,70*s,25.38,16.37,.233,.74,a);
    trim(0x272634,71*c,71*s,25.69,13.24,.112,.24,a);
    for(const r of [62.18,78.69]){
      trim(0xc9a973,r*c,r*s,25.57,.59,.62,.86,a);
      led(color(0xffc375,2.63),r*c,r*s,26.1,.29,.29,.16,a);
    }
    for(let k=0;k<9;k++){
      const f=a+(k+.5)*TAU/333;
      led(color(k%4?0xf13552:0xffc582,2.87),Math.cos(f)*80,Math.sin(f)*80,26.41,.32,.36,.11,f);
    }
  }
  for(const r of [62.4,63.05,77.91,78.8,79.31]){
    hoop(spin,metal,r,.148,0,0,25.41);
    hoop(spin,r===79.31?gold:rose,r,.044,0,0,25.61);
  }
  const ball=orb(wheel,pbr(0xf2d8aa,.21,.15),0,0,27,1.4,1.4,1.4);
  const hotel=group(club);
  for(let i=0;i<24;i++){
    const a=i*TAU/24,c=Math.cos(a),s=Math.sin(a);
    spar(hotel,metal,[12.41*c,1,12.41*s-11],[10.62*c,1.2,10.62*s-11],.063);
    spar(hotel,iron,[12.41*c,1,12.41*s-11],[12.41*c,2.21,12.41*s-11],.099);
    orb(hotel,i%3?rose:gold,12.41*c,2.29,12.41*s-11,.105,.105,.105);
    if(i%2===0)spar(hotel,iron,[9.4*c,1,9.4*s-11],[4.4*c,4.3,4.4*s-11],.22);
  }
  add(hotel,new T.CylinderGeometry(4.35,9.7,3.43,48,1,false),glass,0,2.57,-11);
  for(const [r,y] of [[12.41,2.05],[4.36,4.36],[9.71,.91]])hoop(hotel,r===4.36?gold:metal,r,.12,0,y,-11).rotation.x=1.57;
  for(const s of [-1,1]){
    spar(hotel,iron,[s*9,1,-7],[s*12,6,-1.96],.301);
    spar(hotel,gold,[s*15.86,.82,.06],[s*15.86,6.77,.06],.055);
  }
  press(hotel);
  // Narrow multi-floor suites with recessed glass, gold spandrels, ribbed
  // parapets and staggered roofs. Leave the travel corridor unobstructed.
  for(let j=0;j<183;j++){
    const a=j*TAU/183;
    const c=Math.cos(a),s=Math.sin(a);
    for(const r of [41.54,49.9,57.2]){
      const floors=3+Math.floor(rng()*8),z=26+rng()*1.79,w=2.83+rng()*2,d=r*.0247;
      const slot=(m,col,dx,dy,dz,sx,sy,sz)=>m(col,c*(r+dx)-s*dy,s*(r+dx)+c*dy,z+dz,sx,sy,sz,a);
      slot(trim,0x302532,0,0,.31*floors,w,d,.66*floors);
      slot(trim,0x463440,0,0,.65*floors,w+.43,d+.23,.19);
      slot(trim,0x1f202a,.37,0,.65*floors+.17,w*.5,d*.72,.32);
      for(const side of [-1,1]){
        slot(led,color(j%4?0xec264a:0xffca9c,.18+(j%9)*.129),0,d*.43*side,.65*floors+.13,w*.79,.067,.093);
        slot(trim,0x181923,-w*.32,side*.17*d,.65*floors+.2,w*.164,d*.23,.26);
        for(let k=0;k<4;k++)slot(led,color(0xfa9231,.64),w*.14+k*w*.071,side*.195*d,.65*floors+.34,.069,d*.17,.053);
      }
      if(j%6===0){
        slot(trim,0xbe9a7e,0,0,.65*floors+1,.076,.076,2.27);
        slot(led,color(0xff103f,2.6),0,0,.65*floors+2.17,.15,.15,.17);
      }
      const tint=[0xff2854,0xffbd95,0xb54155,0xeba6cd,0xfc7147][j%5];
      for(let k=0;k<floors;k++){
        const z0=k*.615;
        slot(trim,0x72424c,0,0,z0,w+.22,d+.23,.073);
        if(rng()>.29)slot(led,color(tint,.31+rng()*2.63),0,d*.5+.03,z0+.29,w*.78,.099,.19);
        if(rng()>.28)slot(led,color(tint,.17+rng()**2*1.14),-w*.5,0,z0+.19,.11,d*.81,.18);
      }
    }
  }
  trim.done();led.done();
  // Neon marquee: socket rails, safety chains, deep return channels and chasers.
  const bulbs=batch(motel,new T.SphereGeometry(1,7,5)),truss=group(motel);
  for(const side of [-1,1]){
    const y=side*6.91;
    spar(truss,metal,[-27,y,-.31],[27,y,-.31],.28);
    spar(truss,rose,[-27,y,.14],[27,y,.14],.096);
    for(let j=0;j<83;j++)bulbs(color(j%7?0xffcf93:0xff1862,2.6),-26.82+.652*j,y,.44,.169,.169,.179);
    for(let j=0;j<6;j++){
      const x=(j-2.5)*10.42;
      spar(truss,iron,[x,y,-2],[x+side*3,0,-5.69],.28);
      spar(truss,metal,[x,y,-2],[x,side*10.43,-2.7],.132);
      for(let k=0;k<8;k++)bulbs(color(0xf14a8a,1.53),x+.24*k,y-.47*side,-.32,.066,.069,.061);
    }
    const sx=side*26.9;
    spar(truss,rose,[sx,-6.91,.14],[sx,6.91,.14],.097);
    for(let i=0;i<20;i++)bulbs(color(0xffc998,2.6),sx,-6.22+i*.66,.46,.17,.17,.18);
    for(let j=0;j<3;j++){
      const p=group(truss,sx+side*(9+j*3),6+j*7,-4);
      p.rotation.z=side*(.32+j*.43);
      for(let k=0;k<4;k++)spar(p,k%2?rose:gold,[Math.sin(k*Math.PI/2)*3.11,Math.cos(k*Math.PI/2)*3.11,0],[Math.sin((k+1)*Math.PI/2)*3.11,Math.cos((k+1)*Math.PI/2)*3.11,0],.098);
      orb(p,gold,0,0,0,.58,.58,.58);
    }
  }
  const chase=bulbs.done();
  press(truss);
  const crown=group(motel,0,16,-8);crown.rotation.z=.072;
  lettering(crown,'STAR',0,.42,.13,4.31,0xffcf83,2.4,.123);
  for(let i=0;i<2;i++)wire(crown,i?rose:gold,.136,[[-16,-3.3-i,0],[-5,-3.91-i,0],[5,-3.76-i,0],[16,-3.3-i,0]]);
  // Two streams of shuttle cars peel off toward the hotels.
  const convoy=[];
  for(let s of [-1,1]){
    const cars=group(red),hulls=batch(cars,undefined,pbr(0xffffff,.37)),lamps=batch(cars);
    for(let j=0;j<64;j++){
      const z=-118+j*1.84,y=-2.58+Math.sin(z*.05)*5.4,x=s*(23.5+Math.sin(z*.057)*5.2);
      const f=(b,col,i,h,k,w,d,l)=>b(col,x+i,y+h,z+k,w,d,l,.06,0,0);
      f(hulls,j%3?0x414259:0xa9b8c4,0,0,0,1.06,.24,1.34);
      f(hulls,0x171627,0,.187,.02,.77,.22,.67);
      for(const q of [-1,1]){
        f(hulls,0x9aa9be,q*.48,.075,.171,.17,.264,.89);
        f(lamps,color(s>0?0xff364a:0x67bbff,2.4),q*.44,.062,.681,.19,.112,.13);
      }
    }
    hulls.done();lamps.done();convoy.push(cars);
  }
  return t=>{
    const a=1.038*(t-65);
    ball.position.set(77.2*Math.cos(a),77.2*Math.sin(a),27.15);
    chase.material.color.setScalar(.84+.32*Math.sin(t*12.4));
    convoy.forEach((o,j)=>o.position.z=(j?1:-1)*(t-70)*10.12);
  };
}
