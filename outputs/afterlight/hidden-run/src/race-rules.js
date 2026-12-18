import {MathUtils} from 'three'
import {createTrucks,moveTrucks} from './race-truck-motion.js'
const {clamp,smoothstep:ss}=MathUtils
export const balls=[[-4.1,2658,1],[4.9,2727,-1],[-3.2,2800,1],[5.4,2871,-1],[-5.5,2953,1]].map(([x,s,side],i)=>({x,s,side,id:i,length:24+i%3*2.6}))
export const jumps=[
  {s:1702,end:1747,span:0,rise:0},
  {s:3110,end:3145,span:26,rise:3.5},
  {s:4340,end:4375,span:22,rise:3.2},
  {s:5150,end:5201,span:27,rise:4.6}
]
export function rampProfile(j,s){
  return j.rise*clamp(1+(s-j.s)/j.span,0,1)**1.31
}
// All moving hazards are sampled with the same clock for rendering,
// opponent navigation and car contacts. No scenery is driven by video time.
export function traffic(g){
  g.trams=[
    {s:1108,x:-9,start:300,lo:345,hi:1460,v:23,level:1},
    {s:1470,x:-9,start:865,lo:345,hi:1460,v:29,level:1},
    {s:4620,x:-5.85,start:3920,lo:4050,hi:5320,v:29,level:0},
    {s:5240,x:-5.85,start:4460,lo:4050,hi:5320,v:26,level:0}
  ].map(q=>({...q,origin:q.s,active:false,at:-1}))
  g.trucks=createTrucks()
  g.balls=balls.map(q=>({...q,cx:q.x,y:20,at:-1,age:-1,low:false,hits:0}))
}
export function tickTraffic(g,dt,signal){
  const t=g.elapsed,s=g.player.s
  for(const a of g.trams){
    if(a.at<0&&s>a.start){a.at=t;if(a.level===g.player.level)signal('tram')}
    if(a.at<0)continue
    a.s=a.origin-((t-a.at)*a.v)%(a.origin-a.lo+160)
    a.active=a.s>=a.lo-90&&a.s<=a.hi
  }
  moveTrucks(g,signal)
  for(const b of g.balls){
    if(s>b.s-294&&b.at<0)b.at=t
    if(b.at<0)continue
    const u=t-b.at
    const theta=b.side*(.624+.02*b.id)*Math.cos((.96+.054*b.id)*u+b.id*.51)
    b.cx=b.x+b.length*Math.sin(theta)
    b.y=1.16+b.length*(1-Math.cos(theta))
    const low=b.y<1.218
    if(b.age>=0)b.age+=dt
    if(low&&!b.low){
      b.hits++;b.age=0
      if(Math.abs(s-b.s)<112){signal('stomp');g.shock=Math.max(g.shock,.43*(1-Math.abs(s-b.s)/132))}
    }
    b.low=low
  }
}
