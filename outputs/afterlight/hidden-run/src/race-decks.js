import {MathUtils} from 'three'

const {smoothstep:ss,clamp,lerp}=MathUtils
// Heights are offsets from the upper road at this station. Both the player
// and the procedurally tessellated surface use this same metric.
export const gates=[
  {s:435,end:527,from:0,to:1,x:4.5},
  {s:666,end:758,from:1,to:0,x:4.5},
  {s:970,end:1062,from:0,to:1,x:4.5},
  {s:1320,end:1412,from:1,to:0,x:4.5},
  {s:1940,end:2060,from:0,to:1,x:0}
]
// A tapered guard closes only the deck that cannot enter each transfer.
// Shared coordinates include both the flashing delineators and steel rail.
export const approachGuards=gates.filter(q=>q.x>0).map(q=>({
  start:q.s-66,end:q.s,level:q.to,edge:s=>lerp(14,q.x,ss(s,q.s-66,q.s))
}))
export const riverGuide=1870
export const barriers=[
  {s:593,x:7.4,w:7},
  {s:838,x:-.3,w:5},
  {s:1162,x:8.4,w:7.4},
  {s:1452,x:-4.32,w:4.35}
]
export function deckHeight(s,level){
  if(level!==1)return 0
  return -8.9*(s<1925?ss(s,145,330)*(1-ss(s,1470,1590)):1-ss(s,2480,2580))
}
// A leaf unlocks on approach. It never retracts on a driver who stopped on it.
export function gateLift(gate,playerS){
  return ss(playerS,gate.s-168,gate.s-56)*(1-ss(playerS,gate.end+22,gate.end+116))
}
export function rampHeight(gate,s,lift=1){
  const u=clamp((s-gate.s)/(gate.end-gate.s),0,1)
  return lerp(0,-8.9,(gate.from?1-u:u)*lift)
}

// A moving surface has one longitudinal profile and a single hinge state.
// These are shared by the tyre sampler and the actual moving steelwork.
export const bridgeBend={from:1590,s:1702,end:1747,rise:12.65,power:2.18}
export const railBends=[
  {from:4318,s:4340,side:-1,rise:3.2,power:22*.19/3.2},
  {from:5123,s:5150,side:1,rise:4.6,power:27*.213/4.6}
]
export function bendShape(part,s){
  return part.rise*clamp((s-part.from)/(part.s-part.from),0,1)**part.power
}
// A lane's material coordinate never moves. Its last 57 m roll over the
// previous crossbeam before the torn strip springs back into a launch ramp.
// Pose values 0, 1 and 2 are the intact, released and folded states.
const springs=[
  [.015,.566,.952,1.82,.243],
  [.135,.653,.966,2.66,.228],
  [.272,.748,.983,1.97,.256],
  [.056,.592,.914,2.23,.241]
]
export function bridgeLift(i,open){
  const [start,peak,settle]=springs[i]
  return 2*ss(open,start,peak)-ss(open,peak,settle)
}
export const openAt=s=>ss(s,1458,1680)
const foldData=springs.map(([,,,angle,slope])=>{
  const points=[[0,0,0]]
  for(let i=1;i<=57;i++){
    const z=(i-.5)/57,a=angle*z*z*(2-z)+Math.atan(slope*((54.5+i)/112)**1.18)
    const [s,y]=points.at(-1)
    points.push([s+Math.cos(a),y+Math.sin(a),angle*(i/57)**2*(2-i/57)])
  }
  return points
})
// Identical samples drive the visible road, exposed beams and Rapier mesh.
export function bridgePoint(track,s,x,h,j,lift,out){
  const u=clamp((s-1590)/112,0,1),slope=springs[j][4]
  const y=slope*112/2.18*u**2.18
  const tilt=Math.atan(slope*u**1.18)
  let station=s,up=y,angle=tilt
  if(lift<=1){up=y*lift;angle=tilt*lift}
  else{
    const a=clamp(s-1645,0,57),n=Math.min(56,Math.floor(a)),k=a-n
    const A=foldData[j][n],B=foldData[j][n+1]
    const w=lift-1
    station+=w*(lerp(A[0],B[0],k)-a)
    if(a>0)up=lerp(y,slope*112/2.18*(55/112)**2.18+lerp(A[1],B[1],k),w)
    angle=tilt+lerp(A[2],B[2],k)*w
  }
  return track.at(station-h*Math.sin(angle),x,up+h*Math.cos(angle),out)
}
export const railLift=age=>ss(age,0,.30)
export function brokenRise(s,x,g){
  if(s>=bridgeBend.from&&s<=bridgeBend.s){
    const slot=clamp(Math.floor((x+14)/7),0,3)
    return springs[slot][4]*112/2.18*((s-1590)/112)**2.18*Math.min(1,bridgeLift(slot,g?.open??0))
  }
  if(s<railBends[0].from||s>railBends[1].s)return 0
  for(const p of railBends){
    if(s<p.from||s>p.s||p.side*x<=0)continue
    const age=g?.events?.find(e=>e.s===p.s)?.age??-1
    return bendShape(p,s)*railLift(age)
  }
  return 0
}
