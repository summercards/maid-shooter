import * as T from 'three'
import {randomStream} from './gaussian.js'

// Inflating closed lobes carry the turbulence through world space. Each
// fragment samples the same 3-D combustion field, independent of view angle.
const flameVertex=`
  attribute vec4 plume;
  attribute vec4 flow;
  uniform float age;
  varying vec3 objectP,worldN,eye;
  varying vec4 profile;
  void main(){
    float dt=max(0.,age-plume.w);
    float tag=flow.w;
    float expand=1.-exp(-6.7*dt);
    float lift=dt*(3.2+abs(flow.y)*.89);
    float life=1.-smoothstep(2.35+tag*.8,5.4+tag*.5,dt);
    vec3 center=plume.xyz+vec3(flow.x*expand+dt*.57,flow.y*expand+lift,flow.z*expand);
    float r=expand*(1.25+1.82*tag+.59*dt)*life;
    vec3 d=position;
    float swirl=dot(sin(d.yzx*6.3+d.zxy*2.8+tag*31.+dt*2.6),cos(d.zxy*3.9+dt*1.27));
    float fine=dot(cos(d.xyz*12.7+dt*4.),sin(d.zxy*11.22-dt*1.8));
    d*=1.+swirl*.118+fine*.053;
    d.x+=.22*sin(d.y*3.6+dt*2.7+tag*5.);
    vec3 p=center+d*vec3(1.,1.12+.17*tag,1.21)*r;
    objectP=p;
    vec4 wp=modelMatrix*vec4(p,1.);
    worldN=mat3(modelMatrix)*position;
    eye=cameraPosition-wp.xyz;
    profile=vec4(dt,tag,swirl,life);
    gl_Position=projectionMatrix*viewMatrix*wp;
  }`
const flameFragment=`
  varying vec3 objectP,worldN,eye;
  varying vec4 profile;
  uniform float age;
  float hash(vec3 q){
    q=fract(q*.1031);q+=dot(q,q.zyx+31.19);
    return fract((q.x+q.y)*q.z);
  }
  float noise3(vec3 p){
    vec3 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    vec3 n=vec3(1.,0.,0.);
    return mix(mix(mix(hash(i),hash(i+n.xyy),f.x),
                   mix(hash(i+n.yxy),hash(i+n.xxy),f.x),f.y),
               mix(mix(hash(i+n.yyx),hash(i+n.xyx),f.x),
                   mix(hash(i+n.yxx),hash(i+n.xxx),f.x),f.y),f.z);
  }
  void main(){
    float dt=profile.x,tag=profile.y;
    vec3 p=objectP*vec3(.72,.46,.74)-vec3(.5,2.63,.41)*age;
    p.xz+=.41*sin(p.zy+age*2.4);
    float n=noise3(p)*.49+noise3(p.yzx*2.18+13.71)*.29
           +noise3(p.zxy*5.12+age)*.151+noise3(p*10.27)*.069;
    vec3 N=normalize(worldN);
    float facing=clamp(dot(N,normalize(eye)),0.,1.);
    float roll=clamp(.47+.45*dot(N,normalize(vec3(.4,.9,-1.)))+.17*profile.z,0.,1.);
    float heat=.91+.18*tag-.43*dt+1.44*(n-.5)+.039*profile.z;
    heat-=.092*(1.-facing)+.019*max(0.,objectP.y-6.);
    vec3 soot=mix(vec3(.006,.005,.006),vec3(.102,.073,.059),roll*(.51+.72*n));
    vec3 c=mix(soot,vec3(.49,.046,.006),smoothstep(.14,.48,heat));
    c=mix(c,vec3(2.7,.31,.017),smoothstep(.43,.68,heat));
    c=mix(c,vec3(5.8,1.64,.114),smoothstep(.66,.86,heat));
    c=mix(c,vec3(8.4,5.11,1.45),smoothstep(.84,1.11,heat));
    float a=smoothstep(0.,.053,dt)*profile.w*(.68+.32*facing);
    a*=smoothstep(.13,.48,n+.28*facing);
    gl_FragColor=vec4(c,a);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`
export function bridgeFire(parent,track,event){
  const seed=randomStream(437+event.s),r=()=>seed()*2-1
  const root=track.pose(new T.Group(),event.s+2,event.side*7.9,.38)
  parent.add(root)
  const uniforms={age:{value:0}}
  const geo=new T.InstancedBufferGeometry().copy(new T.IcosahedronGeometry(1,4))
  const plume=[],flow=[]
  for(let i=0;i<45;i++){
    const j=i%3,angle=i*2.39996
    plume.push(r()*1.68,.14+seed()*1.31,-j*11+r()*3,j*.226+seed()*.255)
    flow.push(Math.cos(angle)*(1.8+2.65*seed())+.68*event.side,
      seed()**2*6.65,Math.sin(angle)*(2+3*seed()),seed())
  }
  geo.instanceCount=plume.length/4
  geo.setAttribute('plume',new T.InstancedBufferAttribute(new Float32Array(plume),4))
  geo.setAttribute('flow',new T.InstancedBufferAttribute(new Float32Array(flow),4))
  const flame=new T.Mesh(geo,new T.ShaderMaterial({
    vertexShader:flameVertex,fragmentShader:flameFragment,uniforms,
    transparent:true,depthWrite:false,side:T.FrontSide
  }))
  flame.frustumCulled=false;flame.renderOrder=4;root.add(flame)
  // Independent flanges, beams and sheets. Separate rigid velocities let
  // the larger sections continue tumbling while the sparks have faded.
  const n=74,poses=[],obj=new T.Object3D()
  const fragments=new T.InstancedMesh(new T.BoxGeometry(),
    new T.MeshStandardMaterial({metalness:.54,roughness:.49}),n)
  fragments.frustumCulled=false;root.add(fragments)
  for(let i=0;i<n;i++){
    const j=i%3
    poses.push([j*.221+seed()*.24,r()*3.68,-j*11+r()*4.5,r()*11.9+2.45*event.side,
      6+seed()*19,r()*15,r()*8,r()*9,.54+seed()**2*4.58,.21+seed()*.71])
    fragments.setColorAt(i,new T.Color([0x833f23,0x656064,0x473733,0xc4b094,0x393435][i%5]))
  }
  return ()=>{
    const t=event.age
    root.visible=t>=0&&t<6.64
    if(!root.visible)return
    uniforms.age.value=t
    fragments.visible=t<3.24
    if(!fragments.visible)return
    for(let i=0;i<n;i++){
      const [delay,x,z,vx,vy,vz,rx,ry,size,w]=poses[i],u=Math.max(t-delay,0)
      obj.position.set(x+vx*u,.47+u*(vy-10.46*u),z+vz*u)
      obj.rotation.set(i+rx*u,ry*u*.76,u*4+i)
      obj.scale.set(i%5===0?.14:w,.057,i%6===0?size*1.31:size*.64)
      if(!u)obj.scale.setScalar(0)
      obj.updateMatrix();fragments.setMatrixAt(i,obj.matrix)
    }
    fragments.instanceMatrix.needsUpdate=true
  }
}
