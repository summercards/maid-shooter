import * as T from 'three'
import type { Run } from './game.ts'
import left from './left.json' with {type:'json'}
import rig from './chase.json' with { type:'json' }
import { pingPong, portraitSide } from './rail.ts'

const gate=16/9
// Landscape gameplay uses the close crop. Keep the Blender projection
// available for checking the uncropped source in the browser.
const closeShot=new URLSearchParams(globalThis.location?.search).get('shot')!=='source'
function closeFrame(camera:T.PerspectiveCamera,pose:number[],origin:number,rotation:T.Quaternion){
  camera.updateMatrixWorld()
  const mount=new T.Vector3(origin+pose[17],pose[18],pose[19])
  const head=new T.Vector3(0,1.6*rig.scale,0).applyQuaternion(rotation).add(mount).project(camera)
  mount.project(camera)
  const height=Math.hypot((head.x-mount.x)*camera.aspect,head.y-mount.y)/2
  // Frame the whole assembly for the 946 x 468 reference. On narrower
  // screens allow extra road width for the next supply lane.
  const wide=T.MathUtils.smoothstep(camera.aspect,gate,946/468)
  const fit=Math.min(1,camera.aspect/gate)
  const zoom=fit*(.76+(.006+.046*wide)*T.MathUtils.smoothstep(Math.abs(camera.position.x-origin),0,2.65))/height
  const side=T.MathUtils.clamp((camera.position.x-origin-pose[17])/2.65,-1,1)
  const m=camera.projectionMatrix.elements
  m[0]*=zoom
  m[5]*=zoom
  m[8]=zoom*(head.x+m[8])+(.68-.054*wide)*side
  m[9]=zoom*(head.y+m[9])-(.36+.154*side*side)
}

const {lerp}=T.MathUtils
const qa=new T.Quaternion(), qb=new T.Quaternion()

// Position, orientation, focal length, lens shift, suspension and attachment
// always advance together. Quaternion interpolation keeps the axes orthogonal.
function interpolate(a:number[],b:number[],t:number){
  const row=a.map((x,i)=>lerp(x,b[i],t))
  for(const index of [3,13,20]){
    qa.fromArray(a,index).slerp(qb.fromArray(b,index),t).normalize().toArray(row,index)
  }
  return row
}
function sample(frame:number) {
  const i=Math.floor(frame)-1
  const a=rig.frames[i]
  return interpolate(a,rig.frames[i+1]??a,frame-1-i)
}

// MaterialFrame is Blender's action selector. Interpolate within a clip only.
// The last key of one turn and first key of the next share a back pose.
function turn(frame:number) {
  for(const [start,end,index,reverse] of [
    [46,54,6,0],[54,61,7,0],[132,140,7,1],[140,147,6,1],
    [208,216,6,0],[226,233,7,0],[289,297,7,1],[297,304,6,1],
  ]){
    if(frame<start||frame>end)continue
    const offset=index===6?147:202
    function key(f:number){
      if(f===start)return reverse?1:0
      if(f===end)return reverse?0:1
      return (rig.frames[f-1][25]-offset)/54
    }
    return {index,t:lerp(key(Math.floor(frame)),key(Math.ceil(frame)),frame%1)}
  }
}

// Dolly and shift a single camera. Preserve the Blender camera rotation,
// suspension, rider mount and contact corrections throughout the turn.
function portrait(camera:T.PerspectiveCamera, pose:number[], origin:number, frame:number) {
  const {aspect}=camera
  const amount=1-T.MathUtils.smoothstep(aspect,.75,1)
  const foot=new T.Vector3(origin+pose[17],pose[18],pose[19])
  const side=portraitSide(frame)
  const arch=side*side
  // The 1.6 m probe used in the Blender checks should cover 43% of a
  // phone in the middle and 48% on the sides. Solve for eye depth without
  // scaling the model. Keep some of the original vertical camera travel.
  const view=Math.min(aspect*1.38,.78)
  const height=lerp(.43,.48,arch)
  const lift=camera.position.y-lerp(3.1,2.6,arch)
  const above=lerp(2.68,2.56,arch)+.34*lift
  const depth=view*rig.scale*1.6/height
  // Project the eye offset onto the original optical axis. A wider tablet
  // can accommodate a larger sideways sweep before losing the next lane.
  const slope=.433*side*aspect/view
  const axis=new T.Vector3(0,0,1).applyQuaternion(camera.quaternion)
  const z=(depth-above*axis.y)/(slope*axis.x+axis.z)
  const eye=new T.Vector3(slope*z,above,z).add(foot)
  camera.position.lerp(eye,amount)
  camera.updateMatrixWorld()
  const focal=lerp(camera.projectionMatrix.elements[5]/2,view,amount)
  camera.fov=T.MathUtils.radToDeg(2*Math.atan(.5/focal))
  const matrix=camera.projectionMatrix.elements
  matrix[0]=2*focal/aspect
  matrix[5]=2*focal
  // Shift the full shot. The foot anchor is at 92% in the centre frame
  // and just below the lower edge (103%) for the two close views.
  const point=foot.project(camera)
  matrix[8]+=amount*(point.x+.44*side)
  matrix[9]+=amount*(point.y+.84+.22*arch)
}

export function applyFrame(camera:T.PerspectiveCamera,truck:T.Group,frame:number,
  x?:number,from=frame,mix=1,shot?:{time:number,travel:number}){
  let pose=sample(frame)
  if(mix<1)pose=interpolate(sample(from),pose,mix)
  if(shot && camera.aspect>=1 && shot.travel<0){
    const t=pingPong(48+shot.time*24,left.length-1)
    const i=Math.floor(t)
    const target=interpolate(left[i],left[i+1]??left[i],t-i)
    pose=interpolate(pose,target,T.MathUtils.smoothstep(-shot.travel,.1,1))
  }
  const origin=x??pose[24]
  const frameAspect=Math.min(gate,camera.aspect)
  camera.fov=T.MathUtils.radToDeg(2*Math.atan(18/pose[7]/frameAspect))
  camera.position.fromArray(pose)
  camera.position.x+=origin
  camera.quaternion.fromArray(pose,3)
  camera.updateProjectionMatrix()
  camera.projectionMatrix.elements[8]=2*pose[8]*frameAspect/camera.aspect
  camera.projectionMatrix.elements[9]=2*pose[9]*frameAspect
  const rotation=new T.Quaternion().fromArray(pose,20)
  if(camera.aspect<1)portrait(camera,pose,origin,frame)
  else if(shot && closeShot)closeFrame(camera,pose,origin,rotation)
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
  camera.updateMatrixWorld()
  truck.position.fromArray(pose,10)
  truck.position.x+=origin
  truck.quaternion.fromArray(pose,13)
  const motion=turn(frame)
  const view=frame<54||frame>140&&frame<216||frame>297 ? 0 :
    frame>54&&frame<140||frame>226&&frame<297 ? 2 : 1
  return {
    x:origin+pose[17],y:pose[18],z:pose[19],
    rotation,scale:rig.scale,
    contact:pose.slice(26),motion,view,angle:motion?(motion.index===6?1-motion.t:-motion.t):1-view,
  }
}

export function chase(camera:T.PerspectiveCamera,truck:T.Group,time:number,r?:Run){
  if(!r)return applyFrame(camera,truck,1+pingPong(time*24,37),undefined,undefined,1,{time,travel:-1})
  return applyFrame(camera,truck,r.rail.frame,r.x,r.rail.from,r.rail.mix,r)
}
