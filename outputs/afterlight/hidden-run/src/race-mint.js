import * as T from 'three'
import R from '@dimforge/rapier3d-compat'
import {randomStream} from './gaussian.js'
import {roadMask} from './race-colliders.js'

const {clamp,smoothstep:ss}=T.MathUtils
const V=()=>new T.Vector3(),down={x:0,y:-1,z:0}
const capacity=960,life=24

// Pieces inherit momentum and rebound against the current deck, including
// split levels. Fixed-step pickup tests do not depend on visibility or FPS.
export function mint(g,signal){
  const tokens=[],probe=new R.Ray(V(),down),target=V()
  let bell=0
  function reset(){
    tokens.length=0;bell=0;g.gold=0;g.goldPulse=0;g.minted=0
  }
  function scatter(c){
    const random=randomStream(37541+421*c.id),r=()=>2*random()-1
    const count=c.kind==='truck'?44:c.kind==='bike'?19:c.id?32:56
    const v=c.velocity.clone().clampLength(0,37)
    for(let i=0;i<count&&tokens.length<capacity;i++){
      const a=r()*Math.PI,spin=r()*22
      const p=c.position.clone().addScaledVector(c.up,.28+random()*.93)
        .addScaledVector(c.across,r()*.9).addScaledVector(c.forward,r()*1.98)
      const u=v.clone().multiplyScalar(.22+random()*.53)
      const speed=random()*9+1
      u.x+=speed*Math.sin(a);u.y=2.6+7*random();u.z+=speed*Math.cos(a)
      tokens.push({p,u,age:-.024-random()*.24,spin,owner:c.id,theta:a,angle:random()*5,radius:.094+random()*.072,
        mag:0,bounces:0,rest:0,home:V(),prev:V()})
      g.minted++
    }
  }
  function advance(dt){
    const c=g.player
    target.copy(c.position).addScaledVector(c.up,.81).addScaledVector(c.forward,-.24)
    bell=Math.max(0,bell-dt);g.goldPulse*=Math.exp(-dt*5.4)
    for(let i=tokens.length-1;i>=0;i--){
      const q=tokens[i],p=q.p,v=q.u
      q.age+=dt
      if(q.age<0)continue
      if(q.age>life||p.y< -15){tokens.splice(i,1);continue}
      const canCollect=q.owner!==0&&g.stage==='race'
      if(q.mag>0&&canCollect){
        q.mag=Math.min(1,q.mag+dt*4.87)
        p.lerpVectors(q.home,target,ss(q.mag,0,1))
        p.y+=Math.sin(Math.PI*q.mag)*1.23
        q.angle+=dt*21
        if(q.mag===1){
          g.gold++;g.goldPulse=1;tokens.splice(i,1)
          if(!bell){signal('coin',g.gold);bell=.065}
        }
        continue
      }
      // No pickups through the upper deck, even under a large pile-up.
      if(canCollect&&Math.abs(p.y-target.y)<3.25&&p.distanceToSquared(target)<9.2**2){
        q.mag=.001;q.home.copy(p);continue
      }
      if(q.rest>0){
        q.rest-=dt
        if(q.rest>0)continue
      }
      q.prev.copy(p)
      v.multiplyScalar(Math.exp(-dt*.81));v.y-=dt*15.6
      p.addScaledVector(v,dt);q.angle+=dt*q.spin
      if(v.y<0){
        probe.origin.set(p.x,q.prev.y+.075,p.z)
        const gap=.075+q.prev.y-p.y
        const hit=g.engine.world.castRay(probe,gap+q.radius*.89,true,0,roadMask)
        if(hit){
          p.y=probe.origin.y-hit.timeOfImpact+q.radius*.87
          v.y=-v.y*.377;v.x*=.71;v.z*=.71
          q.bounces++;q.spin*=.68
          if(v.y<.62||q.bounces>4){
            q.angle=.22*Math.sin(q.theta);q.spin=0;v.set(0,0,0);q.rest=.32
          }
        }
      }
    }
  }
  reset()
  return {tokens,scatter,advance,reset}
}

function medallion(){
  // A rolled rim, a raised central diamond and a grooved edge. The profiles
  // form a closed solid, including both stamped faces.
  const rings=[[0,.135],[.27,.135],[.48,.135],[.69,.12],[.72,.158],[.79,.158],[.84,.128],[.913,.199],[.981,.18],[1,.115]]
  const pos=[],colors=[],index=[],N=36
  const profile=rings.concat(rings.slice().reverse().map(([x,y])=>[x,-y]))
  for(let row=0;row<profile.length;row++){
    const [r,h]=profile[row]
    for(let i=0;i<N;i++){
      const a=i/N*Math.PI*2,j=row*N+i,k=row*N+(i+1)%N
      const sign=Math.sign(h),ridge=Math.pow(Math.abs(Math.cos(2*a)),2)
      const relief=r===.48||r===.27?.068*ridge:0
      const R=r===1&&i%2?.98:r
      pos.push(R*Math.cos(a),R*Math.sin(a),h+sign*relief)
      const value=r===.84||r===.69?.43:r>.88?1.42:.91+relief*7
      colors.push(value,value*.52,value*.092)
      if(row)index.push(j-N,j,k,k,k-N,j-N)
    }
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(index)
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.computeVertexNormals()
  return geo
}
export function coinVisuals(scene,g){
  const metal=new T.MeshPhongMaterial({vertexColors:true,specular:0xffdc72,shininess:46,emissive:0x552804})
  metal.onBeforeCompile=s=>{
    s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 gaze=reflect(-normalize(vViewPosition),normal);
      float glint=pow(max(.0,dot(gaze,normalize(vec3(-.28,.45,1.)))),32.);
      outgoingLight+=vec3(1.,.58,.17)*(.23+.34*smoothstep(.33,.47,gaze.y)+glint*5.2);
      #include <opaque_fragment>`)
  }
  const mesh=new T.InstancedMesh(medallion(),metal,capacity)
  mesh.name='Milled coins';mesh.frustumCulled=false
  mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);scene.add(mesh)
  const o=new T.Object3D()
  return ()=>{
    let i=0
    for(const q of g.mint.tokens){
      if(q.age<0||q.p.distanceToSquared(g.player.position)>200**2)continue
      o.position.copy(q.p)
      o.rotation.set(q.angle,q.theta+q.age*(q.bounces<4?4.1:1.43),q.theta+q.mag*11)
      o.scale.setScalar(q.radius*ss(q.age,0,.072)*(1-ss(q.age,life-2,life))*(1-.82*ss(q.mag,.65,1)))
      o.updateMatrix();mesh.setMatrixAt(i++,o.matrix)
    }
    mesh.visible=!!i;mesh.count=i
    if(i)mesh.instanceMatrix.needsUpdate=true
  }
}
