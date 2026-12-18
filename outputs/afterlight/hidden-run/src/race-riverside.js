import * as T from 'three'
import {randomStream} from './gaussian.js'
import {lettering} from './race-canal.js'
const {PI,sin,cos,abs}=Math
const iron=0x282728,rust=0x534035,steel=0x61564b,rail=0x897265,wall=0x82786d
const slate=0x443f3c,dark=0x23242a,paint=0xd7c9a9,green=0x34594b
export const junctions=[2170,2394]
export const crossing=(s,w=9)=>junctions.some(a=>abs(s-a)<w)
// Every steel member sits below the corresponding drivable surface. During
// the ramps the outside lane is open to daylight and the beams stop on the
// centre girder. Width is a function of station, not the world z axis.
function roadway(group,basis,track){
  const margin=.91
  for(let s=1747;s<2580;s+=s===1747?3:5){
    const m=s+(s===1747?1.5:2.5),entry=m>1940&&m<2060,exit=m>2480,open=m>1940
    const h=track.height(m),slope=Math.atan2(track.height(s+5)-track.height(s),5)
    const w=track.width(m),width=open?w:w*2,x=open?-w*.5:0
    const b=group(s,0),a=group(s,1)
    const local=basis(m,x,h).multiply(new T.Matrix4().makeRotationX(slope))
    b.set(local);a.set(local)
    b.cube(0,-.31,0,width-.04,.56,5.12,slate)
    const n=open?4:8
    for(let i=0;i<=n;i++){
      const u=(i/n-.5)*(width-.52)
      b.cube(u,-.88,0,.145,.67,5.18,rust)
      b.cube(u,-1.226,0,.399,.133,5.18,i%2?steel:iron)
      if(s%10===0)a.cube(u,-1.105,0,.52,.437,.303,slate)
    }
    b.cube(0,-1.224,0,width+.09,.91,.374,0x48382f)
    b.cube(0,-1.657,0,width-.02,.133,.678,steel)
    for(const sign of [-1,1]){
      b.cube((width*.5-.31)*sign,-.69,0,.61,1.28,5.13,0x766257)
      b.cube((width*.5-.337)*sign,-1.434,0,.643,.314,5.07,iron)
      b.cube((width*.5-.036)*sign,-.532,0,.138,.118,5.09,0x947765)
      const u=sign*width*.244
      for(const d of [-1,1])a.beam([u+2.84*d,-1.297,-2.5],[u-2.84*d,-1.297,2.5],.116,steel)
      if(s%15===0){
        b.cube(u,-1.821,0,1.318,.287,.528,dark)
        b.lit(u,-1.96,.042,1.208,.14,.404,0xffd59e,3.87)
        a.mist(u,-2.06,0,1.55,.39,.77,1.35,.745,.39,.23)
      }
      if(s%5===0)a.cube((width*.5-.06)*sign,-.641,1.97,.186,1.36,.237,rust)
      // Vertical gusset return, paired service lines, bolted seams.
      const outer=sign*(width*.5+.119)
      for(const y of [-.49,-1.111]){
        b.beam([outer,y,-2.53],[outer,y,2.53],.089,sign===1?0x714436:steel,0,.089,'pole')
        a.beam([outer,y,1.819],[outer,y,2.061],.124,iron,0,.124,'pole')
      }
      b.cube(outer,-.784,1.926,.282,1.58,.097,steel)
      for(let k=0;k<5;k++)a.emit('pole',rail,outer+sign*.145,-.235-k*.296,1.926,.043,.085,.043,0,0,PI/2)
      for(let k=0;k<4;k++){
        const dx=sign*(width*.5-.94-k*.883)
        a.beam([dx,-1.67,.43],[dx+.158*sign,-1.67,.43],.084,0x584336,0,.084,'pole')
      }
    }
    if(s%20===10&&!crossing(m,10)){
      for(const sign of [-1,1]){
        const dx=sign*(w+margin),top=track.height(m)-1.67
        const base=entry&&sign===1
        if(base||open&&sign===1||top<3.43)continue
        const mat=basis(m,dx,0)
        b.set(mat);a.set(mat)
        b.cube(0,1.77,0,1.47,4.94,2.02,0x776b5e)
        b.cube(0,3.949,0,1.641,.463,2.19,slate)
        b.cube(0,top-.237,0,1.61,.554,1.85,steel)
        b.cube(-sign*.852,top-.09,0,3.661,.341,.952,rust)
        const y=(3.18+top)*.5,len=top-3
        b.cube(0,y,0,.73,len,1.21,0x392f2b)
        for(const u of [-1,1]){
          b.cube(u*.445,y,0,.183,len,1.367,steel)
          b.cube(0,y,u*.681,1.219,len,.172,0x45382f)
          for(let j=0;j<6;j++){
            const f=(j+.5)/6
            a.cube(0,3.1+len*f,u*.763,.61,.103,.119,rail)
          }
        }
        if(top>7&&open){
          // Keep the whole truck sweep and its steering envelope clear.
          // A deep tapered edge girder cantilevers from the riverside pier.
          const length=w+margin+.28
          for(const face of [-1,1]){
            b.beam([0,top-1.614,.46*face],[length,top-.388,.46*face],.22,steel,0,.42)
            b.beam([-.285,top-3.966,.46*face],[3.61,top-1.255,.46*face],.275,rust,0,.375)
            for(let j=0;j<7;j++){
              const t=(j+.5)/7,x=length*t,size=1.571-1.226*t
              b.cube(x,top-size*.5,.468*face,length/7,size,.106,rust)
              a.cube(x,top-size*.5,.576*face,.124,size,.188,steel)
              for(const y of [top-.189,top-size+.073])a.emit('pole',rail,x,y,.686*face,.057,.121,.057,PI/2)
            }
          }
          b.cube(length*.5,top-.08,0,length,.251,1.477,iron)
        }
        if(top>7&&!open){
          b.beam([0,top-2.82,0],[-sign*3.811,top+.04,0],.41,rust,0,.41)
          b.beam([0,top-3.321,0],[-sign*4.33,top+.06,0],.25,iron)
          for(let j=0;j<5;j++)a.cube(-sign*(.58+j*.695),top-2.84+.536*j,0,.179,.721,.315,rail)
        }
      }
    }
    // Shored island between the entrance divider and the slip road.
    if((entry||exit)&&h>3.5){
      const face=basis(m,-.75,0)
      b.set(face);a.set(face)
      const level=entry?12-8.9*(m-1940)/120:3.1
      const high=Math.max(.41,h-level)
      b.emit('slab',0x8d8072,.567,h-high*.5-.36,0,.289,high,5.12)
      b.cube(.547,h-.618,0,.399,.51,5.136,0x776960)
      if(high>1.65){
        // Vertical expansion joint, the return flanges and cable tray are
        // recessed behind the roadside stripe. Keep a continuous clear lane.
        const center=h-high*.5-.2
        a.cube(.718,center,2.25,.058,high-.38,.347,slate)
        a.cube(.748,center,2.25,.089,high-.46,.061,steel)
        a.cube(.765,h-1.662,0,.171,.163,5.14,iron)
        a.cube(.775,h-1.571,0,.189,.059,5.14,rail)
        for(const t of [-1.639,.554]){
          a.cube(.809,h-1.629,t,.139,.36,.124,rust)
          a.cube(.772,center,t,.119,high-.39,.093,steel)
          for(let y=h-2.66;y>level+.39;y-=1.58){
            a.cube(.803,y,t,.164,.158,.231,slate)
          }
        }
        if(s%15===0&&high>3.51){
          b.cube(.819,h-2.197,0,.192,.582,2.14,steel)
          b.lit(.942,h-2.18,0,.063,.132,1.679,0xffd297,3.1)
          b.mist(.971,h-2.29,0,.312,.658,1.28,1.12,.578,.221,.184)
        }
      }
    }
  }
}
function junction(group,basis,s,w){
  const b=group(s,0),a=group(s,1),ready=basis(s,0,3.1)
  b.set(ready);a.set(ready)
  for(const side of [-1,1]){
    const len=side>0?112:37
    b.cube(side*(len*.5+w-.44),-.231,0,len,.42,16.6,0x48413c)
    for(const edge of [-1,1]){
      b.cube(side*(len*.5+w+.08),.035,edge*8.65,len,.216,.56,wall)
      b.cube(side*(len*.5+w+.08),.017,edge*.177,len,.028,.115,0xb08533)
      const u=side*(w+2.4),z=edge*9.1
      b.pole(u,3.326,z,.128,6.766,iron)
      b.pole(u,.609,z,.224,1.231,slate)
      b.beam([u,6.118,z],[u-side*6.085,6.21,z],.155,steel)
      b.beam([u,5.387,z],[u-side*3.232,6.182,z],.09,steel)
      const x=u-side*5.73
      b.cube(x,5.22,z,.581,1.69,.401,0x8c601a)
      for(let j=0;j<3;j++){
        a.emit('pole',iron,x,5.76-j*.535,z+.233,.221,.17,.221,Math.PI*.5)
        a.emit('orb',j===0?0xff2606:0x351914,x,5.76-j*.535,z+.32,.166,.166,.071,0,0,0,j===0?3.97:1)
      }
      b.cube(u,3.047,z,.571,.883,.461,0xb48229)
      b.cube(u,3.047,z+.221,.504,.739,.162,dark)
      b.lit(u,3.047,z+.333,.274,.391,.083,0xff5027,1.97)
    }
    for(let i=-7;i<=7;i++)b.cube((w+5.25)*side,.018,i,2.23,.023,.436,paint)
    if(side===1){
      for(let i=1;i<7;i++)for(const d of [-1,1]){
        const x=w+14*i
        b.pole(x,2.4,d*8.81,.129,4.8,slate)
        b.lit(x,4.83,d*8.13,.38,.17,1.61,0xffd29c,2.51)
      }
    }
  }
  const sign=s===2170?'SOUTH ST':'FULTON ST'
  b.cube(w-1.69,5.785,9.391,3.832,.694,.164,green)
  lettering(a,sign,w-1.69,5.777,9.49,.388,0xfceac2,1.01)
}
// Mooring piles, floating terminals, link spans, trussed sheds and ventilation
// stacks. The land lies only to driver right. The left edge is open river.
function waterfront(group,basis,track){
  const rng=randomStream(30504)
  // Retaining wall along the outer hairpin. The staggered arches support
  // the brick walk-ups. Their ends follow the incoming road's true tangent.
  for(let s=1721;s<1925;s+=8){
    const back=28*(1-T.MathUtils.smoothstep(s,1710,1800))
    const b=group(s,0),a=group(s,1),base=basis(s,back)
    b.set(base);a.set(base)
    b.cube(27.215,.588,0,20,4.81,10.8,0x54483f)
    b.cube(88.25,.579,0,110,4.81,25.42,0x554539)
    b.cube(311.24,.565,0,354,4.81,59.27,0x453e32)
    b.cube(17.55,2.775,0,.83,.569,9.26,0x8c8170)
    b.cube(17.27,1.387,0,.24,3.287,8.91,0x544b43)
    b.cube(17.077,1.037,0,.181,2.377,5.786,0x252124)
    for(let k=0;k<13;k++){
      const p=q=>[16.766,.674+1.736*sin(q*PI/13),2.83*cos(q*PI/13)]
      a.beam(p(k),p(k+1),.366,k%2?steel:rail)
    }
    for(const q of [-1,1]){
      b.pole(16.564,1.313,q*3.48,.257,5.814,slate)
      b.pole(16.564,3.687,q*3.48,.296,.279,rust)
      a.emit('orb',0xff9b38,16.564,4.3,q*3.48,.142,.174,.142,0,0,0,2.81)
    }
  }
  const landing=group(1747,0),detail=group(1747,1)
  const front=basis(1747)
  landing.set(front);detail.set(front)
  landing.cube(0,1.072,5.326,46.81,4.13,1.27,0x61564c)
  landing.cube(-.16,2.857,5.704,47.17,.52,.632,0xa2907f)
  landing.cube(0,10.718,-.162,28.134,1.428,.473,0x66523c)
  for(let i=-11;i<=11;i++){
    const x=i*1.92
    landing.pole(x,1.812,6.276,.362,5.604,0x392f2b)
    landing.pole(x,3.8,6.276,.429,.289,iron)
    landing.pole(x,4.493,6.276,.41,.217,0x9b866a)
    landing.cube(x,3.452,6.241,1.92,.103,.141,iron)
    if(Math.abs(x)<13.97){
      landing.cube(x,10.718,.138,.9,1.533,.119,0x241e19,0,0,-.484)
      landing.lit(x+.597,10.79,.147,.563,.136,.147,0xffbb53,1.72)
      for(const q of [-1,1])detail.pole(x+.642*q,10.278,.171,.084,.117,rail)
    }
  }
  landing.cube(0,6.241,-4.04,28.19,6.514,3.98,0x4d463b)
  for(let i=-2;i<=2;i++){
    const x=i*5.38
    landing.cube(x,5.717,-1.995,4.971,5.126,.344,0x211e1b)
    for(let k=0;k<18;k++)detail.cube(x,3.494+k*.255,-1.788,4.67,.234,.159,k%2?steel:slate)
    landing.cube(x,8.393,-1.891,5.329,.462,.737,steel)
    landing.lit(x,8.52,-1.429,1.216,.185,.201,0xffbc67,3.96)
    landing.mist(x,8.51,-1.159,1.89,.445,.427,1.38,.685,.25,.214)
    for(const q of [-1,1])landing.cube(x+2.33*q,4.22,-.578,.265,2.148,.345,0xffac21)
  }
  // The opposite shore remains below the sunset. Static silhouettes here
  // give reference for the ship masts and the existing reflected water.
  for(let i=0;i<32;i++){
    const s=2010+19*i,x=-(473+rng()*72),b=group(s,2)
    b.set(basis(s,x))
    const w=16+rng()*31,h=15+rng()*39
    b.shell(0,h*.5,0,w,h,21.7,0x635e59,Math.max(3,Math.floor(w/3.32)),Math.floor(h/3.17),rng()<.5?0:2,rng())
    b.cube(0,.43,0,118,4.7,125,iron)
    b.cube(0,h+2,0,w*.61,4.27,15,0x655549)
    if(i%6===1){
      b.pole(0,h+10.31,0,.611,32.8,rust)
      b.lit(0,h+26.86,0,.731,.327,.732,0xff5826,3.56)
    }
  }
  for(let s=1925;s<2605;s+=10){
    const b=group(s,0),a=group(s,1)
    const w=track.width(s),x=w+8.43
    const mat=basis(s,0,0)
    b.set(mat);a.set(mat)
    b.cube(80-x,1.18,0,160,3.62,s<2011?18.66:11.68,0x4c4540)
    b.cube(302,1.094,0,339,3.62,s<2011?63.06:12.63,0x464139)
    b.cube(-x,1.37,0,.48,3.39,10.47,0x685f53)
    b.cube(-x,3.017,0,1.086,.364,10.48,0x9a8978)
    if(!crossing(s,11)){
      b.emit('slab',0x726960,-w-4.27,3.073,0,8.46,.371,10.58)
      b.cube(-x+.21,4.195,0,.111,.147,10.59,iron)
      b.cube(-x+.21,3.757,0,.061,.107,10.59,steel)
      for(let i=-2;i<=2;i++){
        b.pole(-x+.21,3.71,2*i,.078,1.16,iron)
        a.cube(-x-.349,1.127,2*i,.237,3.74,.283,iron)
      }
      b.pole(-x+1.51,6.49,0,.093,6.56,iron)
      b.pole(-x+1.51,3.81,0,.18,1.29,rust)
      b.beam([-x+1.51,9.76,0],[-x+2.867,10.67,0],.128,iron)
      b.emit('orb',0xffc082,-x+2.87,10.62,0,.339,.116,.137,0,0,0,3.05)
    }
    if(rng()<.247)b.mist(-w-5.61,3.87,0,3.5,1.27,8.12,.456,.412,.318,.08)
  }
  for(const s of [2015,2170,2284,2394,2498]){
    const b=group(s,0),a=group(s,1)
    const mat=basis(s,-46,0,-1)
    b.set(mat);a.set(mat)
    b.cube(0,1.134,-21,32.72,3.82,92.4,0x50483e)
    for(const d of [-1,1])for(let n=0;n<=13;n++){
      const z=22.59-n*6.72
      b.pole(16.34*d,1.25,z,.477,5.49,0x43392c)
      b.pole(16.34*d,4.08,z,.528,.27,wall)
      b.pole(16.34*d,3.41,z,.36,.691,iron)
    }
    if(crossing(s))continue
    // Paired gables with separate boarded sliding doors and raised track.
    for(const d of [-1,1]){
      const x=d*7.38,roof=0x40635b
      b.shell(x,6.85,-25,14.66,7.61,66.07,0xb0a18c,5,2,1,rng())
      for(const k of [-1,1]){
        b.cube(x+k*3.742,11.936,-25,8.281,.294,66.931,roof,0,0,-.331*k)
        b.beam([x+k*7.814,10.671,8.47],[x,13.413,8.47],.314,paint)
        for(let j=0;j<8;j++){
          const h=2.647-j*.321
          b.cube(x+k*(j+.51)*.927,10.56+h*.5,8.095,.937,h,.284,wall)
        }
        a.beam([x+k*5.664,9.176,8.47],[x+k*5.664,11.174,8.47],.136,steel)
      }
      b.cube(x,5.785,8.232,8.7,5.4,.36,0x353330)
      for(let k=0;k<11;k++)a.cube(x,3.52+k*.455,8.435,8.474,.395,.082,0x695f50)
      b.cube(x,9.11,8.683,10.34,1.22,.329,green)
      lettering(a,'PIER  '+Math.floor(1+s/100),x,9.16,8.903,.77,paint,1.1)
      for(let k=0;k<6;k++){
        b.cube(x,13.04,-52+k*10,3.13,1.184,2.417,slate)
        b.cube(x,13.74,-52+k*10,3.53,.141,2.796,steel)
      }
    }
  }
}
export function riverside(group,basis,track){
  roadway(group,basis,track)
  waterfront(group,basis,track)
  for(const s of junctions)junction(group,basis,s,track.width(s))
}
