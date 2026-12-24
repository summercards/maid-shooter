// One-based source frames. The first two passes are the opening out-and-back.
// Each subsequent pass starts and finishes in the 35 mm cruising sequence.
// The last four frames of each 36-frame sweep continue into the hold.
// This keeps the opening camera at 24 fps with 16-frame steering inputs.
const passes = [[38,54,70],[124,140,156],[200,219,248],[281,297,313]]
const holds = [[1,38],[70,124],[156,200],[248,281],[313,335]]
export const pingPong=(t:number,length:number)=>length-Math.abs(t%(2*length)-length)

export class Rail {
  frame=1
  from=1
  mix=1
  private stop=0
  private side=-1
  private held=0

  step(previous:number,travel:number,dt:number){
    if(previous===travel){
      if(Math.abs(travel)===1){
        const [start,end]=holds[this.stop]
        this.held+=dt*24
        this.frame=start+pingPong(this.held,end-start)
      }
      return
    }
    if(Math.abs(previous)===1){
      this.from=this.frame
      this.side=previous
    }
    // Reversals retrace the same evaluated poses, including reversals in
    // the centre lane. The same-side lead-in also unwinds on an early cancel.
    const pass=this.stop===4?2:this.stop
    const [start,middle,end]=passes[pass]
    const distance=1-this.side*travel
    this.frame=distance<=1 ? start+(middle-start)*distance : middle+(end-middle)*(distance-1)
    const u=Math.min(1,distance*2)
    this.mix=Math.abs(this.from-start)<.5 ? 1 : u*u*(3-2*u)
    if(Math.abs(travel)===1){
      if(travel===this.side)this.frame=this.from
      else{
        this.stop=pass+1
        this.held=0
      }
      this.mix=1
    }
  }
}

// Spread the vertical crop across the entire lane change. The authored
// camera and rider still play the quicker turning action inside this pass.
export function portraitSide(frame:number){
  for(let i=0;i<passes.length;i++){
    const [start,center,end]=passes[i]
    const sign=i%2===0?1:-1
    if(frame<=start)return sign
    if(frame>=end)continue
    const t=(frame-center)/(frame<center?center-start:end-center)
    return -sign*t*Math.abs(t)*(3-2*Math.abs(t))
  }
  return 1
}
