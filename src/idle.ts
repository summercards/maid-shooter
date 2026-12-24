import type { AnimationClip } from 'three'
import rig from './chase.json' with {type:'json'}

// The idle export has 37 distinct samples, starting at 1/24 s. Add the
// wrap interval in memory so Three also interpolates the last -> first pose.
export const idleFrames=37
export function closeIdle(clip:AnimationClip){
  const end=(idleFrames+1)/24
  for(const track of clip.tracks){
    const size=track.getValueSize()
    track.times=new Float32Array([...track.times,end])
    track.values=new Float32Array([...track.values,...track.values.subarray(0,size)])
  }
  clip.duration=end
}

// In V109, frames 1–16 sample Idle_Left at MaterialFrame 0–36. From
// frame 17 the camera continues cruising but the source action is firing.
const curve=rig.frames.slice(0,16)
export function idleKnee(frame:number){
  const t=frame/2.4
  const i=Math.floor(t)
  const a=curve[i][31], b=curve[(i+1)%curve.length][31]
  return a+(b-a)*(frame>=36?frame-36:t-i)
}
