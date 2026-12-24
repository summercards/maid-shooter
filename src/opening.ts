import * as T from 'three'
import { applyFrame } from './chase.ts'
import { spacing } from './game.ts'

// The opening has its own clock. The last sample is the first frame of
// play, including the suspension, rider anchor, focal length and lens shift.
export const introSeconds=3.6
const {lerp,smoothstep}=T.MathUtils
const startX=-spacing
const position=new T.Vector3(), rotation=new T.Quaternion()
const projection=new T.Matrix4()

export function cabCamera(cam:T.PerspectiveCamera) {
  // Driver's eye beyond the opaque windscreen, looking down the left lane.
  cam.position.set(startX-.4,1.51,-2.65)
  cam.rotation.set(-.02,-.07,-.03)
  cam.fov=cam.aspect<1?53:39
  cam.updateProjectionMatrix()
  cam.updateMatrixWorld()
}

// Low tracking shot -> pull away around the tailgate -> rise and bank
// through the Blender back-to-left turn -> settle into the close framing.
export function launchCamera(cam:T.PerspectiveCamera,truck:T.Group,t:number) {
  const s=(a:number,b:number)=>smoothstep(t,a,b)
  const orbit=s(1.04,3.04)
  const travel=1-2*orbit
  const time=t-introSeconds
  const settle=s(2.48,introSeconds)
  const rig=applyFrame(cam,truck,124+32*orbit,startX,1,1-settle,{travel,time})
  if(settle===1)return rig
  position.copy(cam.position)
  rotation.copy(cam.quaternion)
  projection.copy(cam.projectionMatrix)

  const pull=s(.1,1.47), lift=s(.54,1.93)
  const arc=Math.sin(orbit*Math.PI)
  const offset=cam.aspect<1?1.6:0
  cam.position.set(
    lerp(startX-1.65,position.x-.42,pull)+.68*orbit,
    lerp(.42,position.y+.2,lift)+.83*arc,
    lerp(1.94,position.z+1.1+offset,pull)+1.15*arc
  )
  cam.lookAt(startX-1.02*(1-pull),lerp(.45,1.44,lift),lerp(.96,.02,pull))
  cam.rotateZ(.105-.18*pull+.20*orbit)
  cam.position.lerp(position,settle)
  cam.quaternion.slerp(rotation,settle)
  cam.fov=lerp(45-12*pull+9*arc+offset*7,cam.fov,settle)
  cam.updateProjectionMatrix()
  const m=cam.projectionMatrix.elements
  for (const i of [0,5,8,9]) m[i]=lerp(m[i],projection.elements[i],settle)
  cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert()
  cam.updateMatrixWorld()
  return rig
}
