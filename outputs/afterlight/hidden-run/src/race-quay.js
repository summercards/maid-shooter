import {randomStream} from './gaussian.js'
const iron=0x3a3735,oxide=0x8f482e,steel=0x605955,zinc=0x938c7b,coal=0x202225,amber=0xffbd70

function cistern(b,x,y,z){
  const p=(i,h)=>[x+(i&1?1.42:-1.42),y+h,z+(i&2?1.42:-1.42)]
  for(let k=0;k<4;k++){
    const j=k^(k%3?2:1)
    b.beam(p(k,0),p(k,3.8),.21,iron)
    b.beam(p(k,.1),p(j,3.66),.12,iron)
  }
  b.pole(x,y+3.7,z,2.37,.24,iron)
  b.pole(x,y+6.3,z,2.09,5.12,0x735040)
  for(let i=0;i<6;i++)b.pole(x,y+4+i*.88,z,2.14,.133,iron)
  b.emit('tip',steel,x,y+9.54,z,2.49,1.64,2.49)
  b.pole(x+2.25,y+4.54,z,.134,9.32,steel)
}

function derrick(b,dir){
  // Portal, turntable, operator's cabin and tapering truss. The rope
  // chord and cross ties all terminate at the same crown and jib tip.
  const pair=[-1,1]
  for(const side of pair)for(const face of pair){
    b.beam([3.8*side,3,3*face],[side*2,12,1.7*face],1.1,iron)
    b.beam([3.7*side,3.88,3*face],[-2*side,11.82,1.7*face],.38,steel)
    b.cube(3.84*side,3.75,3*face,2.16,1.54,1.34,coal)
  }
  b.pole(0,12,0,3.96,1.2,steel)
  b.pole(0,13,0,2.71,1.19,coal)
  b.cube(-2.7*dir,14.83,0,12,2.64,5.24,oxide)
  b.cube(-7.7*dir,15.4,0,3.55,4.26,5.41,steel)
  b.cube(1.72*dir,17.82,2.54,3.5,3.64,2.68,oxide)
  for(let i=0;i<4;i++)b.cube((.55+i*.8)*dir,18.3,3.91,.68,1.76,.12,0x392f2c)
  b.cube(1.72*dir,19.7,2.54,4.1,.25,3.18,iron)
  for(const side of pair){
    const crown=[-3.62*dir,29,side*.86]
    b.beam([-8*dir,16,side*1.9],crown,.47,oxide)
    b.beam([1.7*dir,16,side*1.9],crown,.51,oxide)
    const p=(j,u)=>[(1+j*2.2)*dir,16+j*1.82+u*(1.43-.057*j),side*(1.63-.065*j)]
    for(let j=0;j<13;j++){
      for(const u of pair)b.beam(p(j,u),p(j+1,u),.251,oxide)
      const u=j%2?1:-1
      b.beam(p(j,u),p(j+1,-u),.137,steel)
      b.beam(p(j,1),p(j,-1),.124,oxide)
    }
    for(const j of [7,13])b.beam(crown,p(j,1),.101,coal)
    const top=p(13,0)
    b.beam(top,[top[0],16,side*.18],.073,coal)
    b.emit('orb',0xff4726,...top,.175,.193,.175,0,0,0,3.5)
  }
  b.cube(29.6*dir,15.81,0,1.46,1.59,.65,iron)
}

export function wharf(group,basis,office){
  // Wrap the exposed corner at the landing with the low, working side
  // of the port. Local +Z faces the channel, away from the expressway.
  const rng=randomStream(29082),b=group(1721,2),a=group(1721,0)
  for(let i=0;i<15;i++){
    const m=basis(1741,60+30*i)
    b.set(m);a.set(m)
    b.cube(0,0,-19,30.08,5.97,89,0x51433b)
    b.cube(0,2.82,25.38,30,.57,.86,zinc)
    b.cube(0,.61,25.63,30,1.64,.33,coal)
    for(let j=0;j<6;j++){
      const x=j*5-12
      b.pole(x,1.41,26,.328,5.58,iron)
      a.pole(x,3.69,26,.374,.356,steel)
      a.pole(x,4.03,26,.378,.116,zinc)
      if(j%2)a.lit(x,3.62,26.35,.25,.15,.13,amber,2.8)
    }
    const n=[5,3,8,5,7,12,4,5,6,8,4,10,7,13,6][i]
    const y=office(b,i+18,24+rng()*5,23+rng()*6,n,i%4===1?1:0,rng)
    if(i%3===0)cistern(b,-6.3,y,6.2)
    if(i===2||i===7||i===11){
      const h=y+9.5+i
      b.pole(6,h*.5,-9,1.44,h,0x80402e)
      for(const y0 of [h-4,h-.81,h])b.pole(6,y0,-9,1.56,.46,steel)
      for(let j=0;j<16;j++){
        const f=j/15,r=1.5+7*f
        b.mist(6+26*f*f,h+1.8+21*f,-9+3*f,r*1.61,r,r,.32,.329,.319,.102-.084*f)
      }
    }
    if(i===1||i===6||i===10){
      b.set(basis(1721,60+30*i))
      derrick(b,i===1?-1:1)
    }
    if(i>3){
      b.set(basis(1788,60+30*i))
      office(b,31+i,27.53,31.78,13+Math.floor(15*rng()),i%2?3:1,rng)
    }
  }
}
