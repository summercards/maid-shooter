import * as T from 'three'
const {smoothstep:ss,clamp,lerp}=T.MathUtils
const {sin,cos,exp}=Math
export const END_OF_TRACK=5369
export const FINISH=END_OF_TRACK
// Station along the road is measured in metres. Integrate heading, not a
// time spline: both a stopped vehicle and one reversing stay in the same world.
const turns=[
 [1574,1680,-21],[1820,2008,-54],[2510,2650,16],[2710,2950,-9],[2990,3240,79],
 [3290,3460,-69],[3890,4130,67],[4180,4310,14],[4460,4680,36],
 [4730,4960,-48],[5010,5140,9],[5220,5360,-12]
]
const bearing=s=>turns.reduce((a,[start,end,swing])=>a+ss(s,start,end)*swing*Math.PI/180,0)
export function createTrack(){
  const X=new Float64Array(6102),Z=new Float64Array(6102),A=new Float64Array(6102)
  Z[0]=3
  for(let i=1;i<X.length;i++){
    const a=bearing(i-.5)
    X[i]=i<1290?-14*ss(i-3,58,647):X[i-1]+sin(a)
    Z[i]=Z[i-1]-cos(a)
    A[i]=i<1290?Math.atan(X[i]-X[i-1]):a
  }
  const sample=(arr,s)=>{const i=Math.floor(clamp(s,0,6100));return lerp(arr[i],arr[i+1],s-i)}
  const angle=s=>sample(A,s)
  // Absolute road bed. The flight interval is a void, interpolated only
  // for the camera and the longitudinal coordinates, never a collision floor.
  function height(s){
    if(s<1590)return 7+21*(1-exp(-Math.max(0,s-63)/303))*(1-ss(s,1330,1590))
    if(s<=1702)return 7
    if(s<1747)return 7+5*ss(s,1702,1747)
    return 12-8.9*ss(s,2480,2580)+32.9*ss(s,3890,4130)
      +14*ss(s,4370,4530)-14*ss(s,4890,5110)-32.9*ss(s,5420,5565)
  }
  const width=s=>14-2*ss(s,2030,2220)-1.7*ss(s,3310,3490)+1.45*ss(s,3920,4070)+2*ss(s,5270,5490)
  function at(s,x=0,h=0,out=new T.Vector3()){
    const a=angle(s)
    return out.set(sample(X,s)+cos(a)*x,height(s)+h,sample(Z,s)+sin(a)*x)
  }
  function pose(obj,s,x=0,h=0){
    at(s,x,h,obj.position);obj.rotation.set(0,-angle(s),0,'YXZ');return obj
  }
  // Only telemetry, AI look-ahead, visibility and events use this projection.
  // It never writes a vehicle pose or constrains the steering.
  function project(p,hint,out){
    let s=hint
    for(let i=0;i<3;i++){
      const a=angle(s),x=p.x-sample(X,s),z=p.z-sample(Z,s)
      const ds=x*sin(a)-z*cos(a)
      s=clamp(s+ds,-90,5850)
      if(Math.abs(ds)<.002)break
    }
    const a=angle(s)
    out.s=s;out.x=(p.x-sample(X,s))*cos(a)+(p.z-sample(Z,s))*sin(a)
    out.y=p.y-height(s)
    return out
  }
  // Legacy queries for non-driving scene tools.
  function span(s,open){
    return 0
  }
  const lower=s=>-8.9*(ss(s,145,330)*(1-ss(s,1470,1590))+ss(s,1924,1925)*(1-ss(s,2480,2580)))
  return {height,width,at,pose,project,angle,span,lower,length:FINISH}
}
