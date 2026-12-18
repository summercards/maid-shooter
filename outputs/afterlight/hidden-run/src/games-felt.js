import * as T from 'three'
import {put,node,kit,noise,pi,tw,V,sin,cos,smooth,frame} from './games-core.js'
import {SplatBuilder,randomStream} from './gaussian.js'

// The dark side of the planet is lit in world space. The seam, blades and
// embedded luminaire rails turn together beneath that stationary light field.
const seam=a=>.17*sin(4*a-.255)
const lighting=`
  vec3 fibreLight(vec3 n,float grain,float rim){
    float k=dot(n,normalize(vec3(-.19,.88,-.76)));
    float sunlight=pow(max(0.,k+.219),2.7);
    vec3 blue=vec3(.003,.012,.011)+vec3(.003,.039,.036)*max(0.,-n.x*.86+n.z*.18);
    vec3 c=blue+mix(vec3(.17,.31,.006),vec3(1.32,1.41,.21),smoothstep(.24,.85,k))*sunlight;
    c+=vec3(.159,.195,.022)*pow(max(0.,n.y),4.3);
    c+=vec3(1.22,.82,.237)*smoothstep(.15,.6,k)*pow(rim,3.);
    return c*grain;
  }
`
export function feltPlanet(root){
  const clock={value:0},body=node(root),rnd=randomStream(9427)
  const sky=put(root,new T.SphereGeometry(1600,44,24),new T.ShaderMaterial({
    uniforms:{clock},side:T.BackSide,depthWrite:false,
    vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',
    fragmentShader:noise+`
    varying vec3 p;uniform float clock;
    void main(){
      vec3 d=normalize(p);
      float t=clock-28.;
      float lift=smoothstep(.43,1.13,t);
      vec3 u=vec3(d.x,d.y+.29*lift,d.z);
      vec3 q=vec3(u*3.648+vec3(.087*t,3.48,2.21));
      float v=fbm(q+1.78*fbm(q*.853));
      float n=fbm(q*4.51+v*3.34);
      float f=v+.12*(n-.52);
      float edge=exp(-abs(f-.521)*44.)*(.47+n*.614);
      float mask=smoothstep(.013,.715,length(u.xy*vec2(1.,1.521)));
      float ray=2.23*exp(-length(u.xy-vec2(.218,.467))*3.96);
      float left=exp(-length(u.xy-vec2(-.508,-.326))*5.51);
      float side=exp(-length(u.xy-vec2(-.689,.214))*4.76);
      vec3 mist=mix(vec3(.108,.159,.146),vec3(.997,.756,.319),smoothstep(-.88,-.33,u.x));
      vec3 c=vec3(.0018,.003,.0039)+vec3(.062,.047,.024)*ray;
      c+=mist*mask*(.55*edge+.221*pow(smoothstep(.171,.71,f),3.))*(ray+side+left)*.684;
      c+=vec3(.07,.123,.043)*exp(-distance(u.xy,vec2(.72,.086))*5.2)*n;
      c+=vec3(.008,.047,.142)*exp(-distance(u.xy,vec2(-.71,-.424))*4.9);
      c*=mix(.85,.143,smoothstep(.72,1.16,t));
      c+=vec3(.012,.082,.284)*exp(-abs(d.x+.413)*17.-abs(d.y-.41)*4.)*(1.-lift);
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`}))
  sky.renderOrder=-1000
  const shell=new T.ShaderMaterial({uniforms:{clock},
    vertexShader:`
      varying vec3 local,world;
      void main(){
        vec3 p=normalize(position);local=p;
        float a=atan(p.y,p.z);
        float distanceToRim=abs(p.x-.17*sin(a*4.-.255));
        float cut=1.-smoothstep(.042,.075,distanceToRim);
        world=(modelMatrix*vec4(position-p*cut*.834,1.)).xyz;
        gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
      }
    `,fragmentShader:noise+lighting+`
      varying vec3 local,world; uniform float clock;
      void main(){
        vec3 p=normalize(local),n=normalize(world);
        float a=atan(p.y,p.z);
        float offset=p.x-.17*sin(a*4.-.255),seam=abs(offset);
        vec3 w=vec3(p.x*167.,p.y*382.,p.z*52.);
        float n0=noise3(w),n1=noise3(p*406.);
        float grain=.558+.317*n0+.313*n1+.241*noise3(p*1330.);
        float rim=1.-max(.0,dot(normalize(cameraPosition-world),n));
        vec3 c=fibreLight(n,grain,rim);
        if(seam<.069){
          float door=smoothstep(1.34,1.836,a)*smoothstep(29.15,29.592,clock);
          if(seam<.063*door)discard;
          float panel=fract(a*8.1),fit=smoothstep(.015,.033,panel);
          c=vec3(.004,.012,.023)+vec3(.009,.047,.071)*fit;
          c+=vec3(.018,.39,1.08)*exp(-abs(seam-.058)*342.);
          c+=vec3(.008,.26,.52)*exp(-seam*29.);
          c+=vec3(.031,.278,.547)*exp(-abs(seam-.048)*194.);
          c*=.604+.33*n1;
        }
        gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`})
  put(body,new T.SphereGeometry(50,272,180),shell)
  // A tetrahedral fibre with a forward lean. LOD concentrates the short
  // individual yarns on the cap that passes closest to the lens.
  const blade=new T.BufferGeometry()
  blade.setAttribute('position',new T.Float32BufferAttribute([-.034,0,-.014,.031,0,-.014,.009,0,.038,.092,.524,.042],3))
  blade.setIndex([0,1,3,1,2,3,2,0,3,0,2,1])
  const mesh=new T.InstancedMesh(blade,new T.ShaderMaterial({
    side:T.DoubleSide,vertexShader:lighting+`
      varying vec3 rgb;
      void main(){
        vec4 p=modelMatrix*instanceMatrix*vec4(position,1.);
        vec3 n=normalize(p.xyz);
        float rim=1.-max(0.,dot(n,normalize(cameraPosition-p.xyz)));
        rgb=fibreLight(n,.61+position.y*1.68,rim);
        gl_Position=projectionMatrix*viewMatrix*p;
      }`,fragmentShader:`
        varying vec3 rgb;
        void main(){
          gl_FragColor=vec4(rgb,1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`
  }),101000)
  const m=new T.Matrix4(),rot=new T.Quaternion(),dir=new V(),size=new V(),up=new V(0,1,0)
  let ct=0
  for(let i=0;i<mesh.count;i++){
    const core=i>51000,a=core?1.47+rnd()*.864:rnd()*tw-pi,x=(rnd()*2-1)*(core?.49:1)
    if(Math.abs(x-seam(a))<.067)continue
    const r=Math.sqrt(1-x*x),width=.45+.69*rnd()
    dir.set(x,r*sin(a),r*cos(a))
    rot.setFromUnitVectors(up,dir)
    m.compose(dir.multiplyScalar(49.956),rot,size.set(width,.261+.765*rnd(),width))
    mesh.setMatrixAt(ct++,m)
  }
  mesh.count=ct;body.add(mesh)
  const fixture=kit(body),glare=new SplatBuilder(),at=(a,dx,d)=>{
    const x=seam(a)+dx,r=Math.sqrt(1-x*x)
    return [x*d,r*d*sin(a),r*d*cos(a)]
  }
  for(let i=0;i<260;i++){
    const a=-pi+i*tw/260,v=a+tw/260
    for(const s of [-1,1]){
      const x=.064*s
      fixture.beam(0x233442,at(a,x,49.963),at(v,x,49.963),.259)
      fixture.rod(0x06b8ef,at(a,x,50.094),at(v,x,50.094),.059,.059,2.437)
      fixture.beam(0x2d4d6d,at(a,x*.846,49.83),at(v,x*.846,49.83),.211)
      if(i%3===0)fixture.beam(i%12===0?0xff774e:0x94e2ff,at(a,x*.87,49.989),at(a+.008,x*.87,49.989),.181,6.318)
      if(i%2===0){
        glare.add(...at(a,x*.91,50.23),.98,1.14,1.14,[0,0,0],.049,.45,1.34,.45)
        if(i%6===0)glare.add(...at(a,x*.91,50.74),3.74,.28,.47,[0,0,0],.21,.54,1.88,.39)
      }
      if(a>1.18&&a<2.23){
        // Deep casing and cross-joints pass directly under the eye.
        fixture.beam(0x263443,at(a,x*.702,49.75),at(v,x*.702,49.75),1.43,0,.42)
        fixture.beam(0x0b141c,at(a,x*.48,49.98),at(a,x*1.06,49.98),.086)
        fixture.beam(0x4983ab,at(a,x*.53,49.99),at(v,x*.53,49.99),.054,1.3)
      }
      if(a<1.34||a>2.14){
        fixture.beam(0x193146,at(a,.046*s,49.734),at(v,.046*s,49.734),.267)
        if(i%6<3)fixture.beam(0xf2fcff,at(a,.032*s,49.914),at(a+.018,.032*s,49.914),.326,5.21,.317)
      }
    }
  }
  fixture.finish()
  // Thin banks of blue and honey-coloured vapour at distinct depths.
  const cloud=new SplatBuilder()
  for(const [x,y,z,d] of [[-244,-53,-78,103],[-118,-120,-16,59],[152,83,-96,78],[278,54,-231,148],[-98,78,-86,69]]){
    for(let j=0;j<133;j++){
      const u=(rnd()-.5)*2,v=.27*cos(u*4.37)+.38*(rnd()-.48),w=(rnd()-.39)*.565,
        a0=d*(.047+rnd()*.128),br=1.58*Math.pow(Math.max(.01,v+.431),4)*(.21+rnd())
      cloud.add(x+d*u,y+d*v,z+d*w,a0*1.47,a0,a0,[0,.3,-.263],.009+br,.012+br*.781,.018+br*.39,.271)
    }
  }
  const haze=cloud.finish(root),rails=glare.finish(body)
  const keys=[[27.385,.06],[27.815,.08],[28.05,-.031],[28.298,-.593],[28.49,-.926],[28.68,-1.801],[28.92,-2.78],[29.18,-2.944],[29.39,-2.795],[29.61,-2.985],[29.83,-3.246],[30.07,-3.31]]
  return (camera,t)=>{
    body.rotation.y=frame(keys,t)[0];clock.value=t
    sky.position.copy(camera.position);haze(t,.071);rails(t,.9-.49*smooth(t,28.98,29.38))
  }
}
