import {randomStream} from './gaussian.js'
import {lettering} from './race-canal.js'
const green=0x354844,dark=0x292d28,rust=0x66564b
const piers=[[-1,4328,4385],[1,5139,5211],[0,5356,5432]]
const gap=(s,side)=>piers.some(([d,a,e])=>s>a&&s<e&&(!d||d===side))
export function elevatedTrain(group,basis,track){
  const random=randomStream(3851)
  const signs=['RAILWAY','SILVER','GRAND','WEST SIDE','ASTOR']
  for(let s=3978;s<5420;s+=18){
    const b=group(s,0),a=group(s,1),h=track.height(s),w=track.width(s)-1.62
    const m=basis(s)
    b.set(m);a.set(m)
    if(gap(s,1)&&gap(s,-1))continue
    for(const d of [-1,1]){
      if(gap(s,d))continue
      const x=w*d
      b.cube(x,2.16,0,2.57,4.31,2.81,0x65584e)
      b.cube(x,4.295,0,2.16,.26,2.42,rust)
      b.cube(x,h*.5+1,0,.976,h-4.14,1.5,green)
      for(const side of [-1,1]){
        b.cube(x+side*.562,h*.5+1,0,.195,h-4.08,1.72,dark)
        b.cube(x,h*.5+1,side*.819,1.498,h-4.08,.149,rust)
        b.beam([x,h-8.36,0],[x+d*side*4.14,h-1.49,0],.578,green)
      }
      b.cube(x,h-2.26,0,4.92,.68,1.68,green)
      b.cube(x*.51,h-2.04,0,w+.72,1.12,1.241,dark)
      for(let i=0;i<6;i++){
        b.cube(x,4.1+(h-6)*i/6,0,1.762,.24,1.81,rust)
        a.cube(x,4.44+(h-6)*i/6,.91,.664,.325,.08,0x9c8469)
      }
      if(gap(s+18,d))continue
      for(const q of [-1,1]){
        const pt=(at,dx,dy)=>track.at(at,dx,dy).toArray()
        const from=pt(s,x+.77*q,-3.46)
        const to=pt(s+18,(track.width(s+18)-1.62)*d+.77*q,-3.46)
        const hi=pt(s,x+.77*q,-1.66)
        const top=pt(s+18,(track.width(s+18)-1.62)*d+.77*q,-1.66)
        const ctr=pt(s+9,(track.width(s+9)-1.62)*d+.77*q,-5.77)
        b.set(basis(0,0,0))
        for(const p of [from,to,hi,top,ctr])p[2]-=3
        b.beam(from,to,.399,green);b.beam(hi,top,.647,green)
        b.beam(from,ctr,.219,rust);b.beam(to,ctr,.219,rust)
        b.set(m)
      }
    }
    if(s<4150||s>5110||random()>.4)continue
    const side=random()<.5?-1:1
    const tower=basis(s,side*(w+33),h-4)
    b.set(tower);a.set(tower)
    b.cube(0,0,0,26,1.15,15,0x574642)
    b.cube(0,-h*.5,0,24,h,14,0x6b4d3f)
    b.cube(0,4.871,1.19,21.3,3.67,.241,dark)
    b.cube(0,6.767,1.21,21.51,.166,.596,green)
    for(const x of [-8,-2.73,2.73,8]){
      a.cube(x,3,0,.254,6,1.491,green)
      a.beam([x,.2,-3.2],[x,5.93,1.14],.217,rust)
    }
    lettering(b,signs[Math.floor(random()*signs.length)],0,4.8,1.41,2.227,0xe2562b,1.49)
  }
}
