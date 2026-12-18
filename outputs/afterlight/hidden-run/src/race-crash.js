import * as T from 'three'
import {randomStream,SplatBuilder} from './gaussian.js'

// Applied to the existing metal and glass meshes, including the shadow pass.
// The joint attribute separates the wheels and door from the crumple zones.
export const crush=`
uniform float crashAge;
vec3 crushed(vec3 v){
  if(crashAge<=0.)return v;
  float t=crashAge;
  float c=smoothstep(0.,.23,t);
  if(joint.w>0. && joint.x>0. && joint.z>0.){
    // Sheared rear hub. Two ballistic bounces and a final tip onto the rim.
    float u=min(1.,t*.96);
    float f=smoothstep(.0,1.,u);
    vec3 a=v-joint.xyz;
    a.yz=turn2(a.yz,14.*u);
    a.xy=turn2(a.xy,-1.62*f);
    float y=max(0.,t*(7.7-10.9*t))+max(0.,(t-.706)*(2.83-10.9*(t-.706)));
    return joint.xyz+a+vec3(2.24*f,y-.835*f,-1.26*f);
  }
  if(joint.w<-.5){
    v.xy=turn2(v.xy-joint.xy,-.9*c+.22*sin(t*21.)*exp(-2.8*t))+joint.xy;
    v.z+=.21*c;
  }else if(joint.w<=0.){
    float front=smoothstep(.46,2.34,-v.z);
    float back=smoothstep(.6,2.33,v.z);
    float fold=sin(v.z*14.+v.x*1.54)*.16+.09*sin(11.32*v.x);
    v.z+=c*(.99*front-.33*back);
    v.y+=c*(front*(.32+fold)+back*(.13+fold)-.24*max(0.,v.y-.73));
    v.x+=c*(front*(.276+.089*sin(v.z*18.))-back*.23);
  }
  return v;
}
`

export function carImpact(scene,track,g){
  const root=new T.Group(),rng=randomStream(4679),rnd=()=>2*rng()-1
  scene.add(root);root.visible=false
  const spray=new T.InstancedMesh(new T.OctahedronGeometry(),new T.MeshBasicMaterial(),227)
  const chips=new T.InstancedMesh(new T.TetrahedronGeometry(),new T.MeshStandardMaterial({roughness:.26,metalness:.67}),122)
  const tmp=new T.Object3D(),vec=new T.Vector3(),up=new T.Vector3(0,1,0)
  const packs=[spray,chips].map((mesh,k)=>{
    root.add(mesh);mesh.frustumCulled=false
    const bits=Array.from({length:mesh.count},(_,i)=>{
      mesh.setColorAt(i,k?new T.Color([0x282b2c,0x97a5ad,0x405260,0xb5dde4,0x8c120f][i%5]):
                          new T.Color(6+5*rng(),.41+3.2*rng(),.079+.19*rng()))
      return [rnd()*.93,rng()*.62,.14*rng(),rnd()*(k?8:14),1+rng()*10,1+rng()*(k?6:11),
              k?.042+.19*rng()**4:.009+.015*rng()]
    })
    return {mesh,bits,k}
  })
  const stacks=[]
  for(let j=0;j<5;j++){
    const fog=new SplatBuilder(),puff=new T.Group()
    root.add(puff)
    for(let i=0;i<61;i++){
      const r=.12+.31*rng(),v=rng(),l=.065+.15*rng()
      fog.add(rnd()*.86,v*.77,rnd()*.56,r,.87*r,.82*r,[rnd(),rnd(),rnd()],l,l*.94,l*.9,.14+.21*rng())
    }
    stacks.push({puff,step:fog.finish(puff)})
  }
  return ()=>{
    root.visible=g.stage==='eliminated'
    if(!root.visible)return
    const t=g.blockAge
    root.position.copy(g.impactPosition);root.position.y+=.31
    root.quaternion.copy(g.impactRotation)
    for(const {mesh,bits,k} of packs){
      mesh.visible=t<2.21
      if(!mesh.visible)continue
      bits.forEach(([x,y,delay,vx,vy,vz,w],i)=>{
        const u=Math.max(0,t-delay),h=y+u*(vy-10*u),a=1-T.MathUtils.smoothstep(u,.57,1.89)
        tmp.position.set(x+vx*u,h,u*vz)
        if(k){
          tmp.rotation.set(i+u*15,vx+u*7,u*vy);tmp.scale.set(w,.16*w,1.54*w)
        }else{
          tmp.quaternion.setFromUnitVectors(up,vec.set(vx,vy-u*20,vz).normalize())
          tmp.scale.set(w,.021*Math.hypot(vx,vy-u*20,vz),w)
        }
        tmp.scale.multiplyScalar(u>0&&h>-.32?a:0)
        tmp.updateMatrix();mesh.setMatrixAt(i,tmp.matrix)
      })
      mesh.instanceMatrix.needsUpdate=true
    }
    stacks.forEach(({puff,step},j)=>{
      const age=t-j*.39
      puff.visible=age>=0
      if(!puff.visible)return
      const u=age%2.93
      puff.position.set(-.37+u*.86+.27*Math.sin(t*4+j),.34+u*1.62,-1.34-u*.65)
      puff.rotation.y=t*.87+j*1.7
      puff.scale.setScalar(.54+.67*u)
      step(t,T.MathUtils.smoothstep(u,0,.25)*(1-T.MathUtils.smoothstep(u,.64,2.93))*(.39+.6*Math.exp(-t*1.2)))
    })
  }
}
