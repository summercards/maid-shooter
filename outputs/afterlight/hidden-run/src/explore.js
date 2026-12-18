import * as T from 'three';
const V=(...a)=>new T.Vector3(...a),$=id=>document.getElementById(id);
const clamp=T.MathUtils.clamp;
export function createExploration(city,sound){
  const pos=V(),velocity=V(),direction=V(),joy=new T.Vector2();
  let yaw,pitch,lift,vY,stride,travelling,lean,knee;
  const keys=new Set();
  const step=(dt,cam,t,active)=>{
    const pad=active?navigator.getGamepads?.()?.[0]:null
    const axis=i=>{const a=pad?.axes?.[i]??0;return Math.abs(a)<.16?0:Math.sign(a)*(Math.abs(a)-.16)/.84}
    yaw-=axis(2)*dt*2.87
    pitch=clamp(pitch-axis(3)*dt*2.18,-1.4,1.4)
    const low=keys.has('KeyC')
    knee=T.MathUtils.damp(knee,+low,13,dt)
    const speed=low?2.18:(keys.has('ShiftLeft')||keys.has('ShiftRight')||joy.length()>.9)?8.1:4.35;
    const vx=Number(keys.has('KeyD'))-Number(keys.has('KeyA'))+joy.x+axis(0);
    const vz=Number(keys.has('KeyS'))-Number(keys.has('KeyW'))+joy.y+axis(1);
    direction.set(vx*.88,0,vz>0?vz*.78:vz).clampLength(0,1).multiplyScalar(speed);
    direction.applyAxisAngle(V(0,1,0),yaw);
    velocity.lerp(direction,1-Math.exp(-dt*13));
    const x=pos.x,z=pos.z;
    pos.addScaledVector(velocity,dt);city.constrain(pos);
    if(Math.abs(pos.x-x)<.00001)velocity.x=0
    if(Math.abs(pos.z-z)<.00001)velocity.z=0
    const dist=Math.hypot(x-pos.x,z-pos.z),pace=dist/Math.max(.00001,dt);
    if(lift>0||vY>0){
      vY-=dt*16.5;lift+=dt*vY;
      if(lift<=0){vY=0;lift=0; sound.step(true);}
    }else{
      const last=Math.floor(stride/Math.PI);
      stride+=dist*(speed>6?1.55:2.02);
      if(active&&Math.floor(stride/Math.PI)!==last)sound.step();
    }
    travelling=T.MathUtils.damp(travelling,clamp(pace/6,0,1),8,dt);
    cam.position.copy(pos);
    lean=T.MathUtils.damp(lean,clamp(vx,-1,1),9,dt)
    cam.position.y+=lift-.56*knee+.031*travelling*Math.sin(stride*2)+.005*Math.sin(t*1.93);
    cam.rotation.set(pitch,yaw,-.013*lean+travelling*.008*Math.sin(stride),'YXZ');
    const wide=360/Math.PI*Math.atan(Math.tan(city.start.fov*Math.PI/360)*Math.max(1,2.4/cam.aspect));
    cam.fov=T.MathUtils.lerp(wide,68+3.6*travelling-2*knee,T.MathUtils.smoothstep(t,.42,2.81));cam.near=.08;cam.far=6600;
    $('walk').hidden=t>9;
    cam.updateProjectionMatrix();cam.updateMatrixWorld();
  };
  function reset(){
    keys.clear();joy.set(0,0);velocity.set(0,0,0);
    pos.copy(city.start);yaw=city.start.yaw;pitch=city.start.pitch;
    lift=0;vY=0;stride=0;travelling=0;lean=0;knee=0;

  }
  reset();
  return {reset,keys,joy,step,
    turn(x,y){yaw+=x;pitch=clamp(pitch+y,-1.34,1.45);},
    jump(){if(!lift&&!vY)vY=5.36;}
  };
}
