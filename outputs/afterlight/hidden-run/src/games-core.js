import * as T from 'three'
export const pi=Math.PI,h=pi/2,tw=pi*2,{sin,cos}=Math,V=T.Vector3
export const {lerp,smoothstep:smooth,clamp}=T.MathUtils
export function node(root,x=0,y=0,z=0,rx=0,ry=0,rz=0){
  const g=new T.Group()
  g.position.set(x,y,z);g.rotation.set(rx,ry,rz,'YXZ');root.add(g);return g
}
export function put(g,geo,mat,x=0,y=0,z=0,rx=0,ry=0,rz=0){
  const mesh=new T.Mesh(geo,mat);g.add(mesh);mesh.position.set(x,y,z)
  mesh.rotation.set(rx,ry,rz,'YXZ');return mesh
}
export const basic=(c,p=1)=>new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(p)})
export const matte=(c)=>new T.MeshLambertMaterial({color:c})
const baseGeometry={
  box:new T.BoxGeometry(),sphere:new T.SphereGeometry(1,14,9),cone:new T.ConeGeometry(1,1,12),
  cyl:new T.CylinderGeometry(1,1,1,16),rock:new T.DodecahedronGeometry(1,0),
  rod:new T.CylinderGeometry(1,1,1,8),
  limb:new T.LatheGeometry([[-.56,0],[-.52,.61],[-.46,.9],[-.28,1],[.08,.94],[.33,.81],[.489,.69],[.545,.43],[.56,0]].map(([y,x])=>new T.Vector2(x,y)),12)
}
const rows={
  A:'0e11111f111111',B:'1e11111e11111e',C:'0f10101010100f',D:'1e11111111111e',
  E:'1f10101e10101f',F:'1f10101e101010',G:'0f10101711110f',H:'1111111f111111',
  I:'1f04040404041f',J:'1f01010101110e',K:'11121418141211',L:'1010101010101f',
  M:'111b1515111111',N:'11191915131311',O:'0e11111111110e',P:'1e11111e101010',
  Q:'0e11111115120d',R:'1e11111e141211',S:'0f10100e01011e',T:'1f040404040404',
  U:'1111111111110e',V:'11111111110a04',W:'11111115151b11',X:'11110a040a1111',
  Y:'11110a04040404',Z:'1f01020408101f',0:'0e11131519110e',1:'040c140404041f',
  2:'1e01010e10101f',3:'1e01010e01011e',4:'1111111f010101',5:'1f10101e01011e',
  6:'0f10101e11110e',7:'1f010204080808',8:'0e11110e11110e',9:'0e11110f01011e'
}
const rot=new T.Euler(0,0,0,'YXZ'),quat=new T.Quaternion(),white=new T.Color(),axis=new V(0,1,0)
const pos=new V(),scale=new V(),matrix=new T.Matrix4()
export function kit(g,material=matte(0xffffff)){
  const bins=new Map()
  function emit(key,c,x,y,z,w,l,d,rx=0,ry=0,rz=0,power=0,q=null){
    const id=key+(power?'e':'')
    if(!bins.has(id))bins.set(id,{key,bright:!!power,values:[]})
    matrix.compose(pos.set(x,y,z),q||quat.setFromEuler(rot.set(rx,ry,rz)),scale.set(w,l,d))
    const data=bins.get(id).values
    white.set(c).multiplyScalar(power||1)
    data.push(...matrix.elements,white.r,white.g,white.b)
  }
  const box=(...args)=>emit('box',...args)
  const cyl=(c,x,y,z,r,l,rx=0,ry=0,rz=0,p=0)=>emit('cyl',c,x,y,z,r,l,r,rx,ry,rz,p)
  const ball=(c,x,y,z,r,b=r,d=r,p=0)=>emit('sphere',c,x,y,z,r,b,d,0,0,0,p)
  const rock=(...args)=>emit('rock',...args)
  const segment=key=>(c,a,b,r,d=r,p=0)=>{
    const v=new V(...b).sub(new V(...a))
    emit(key,c,(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,r,v.length(),d,0,0,0,p,quat.setFromUnitVectors(axis,v.normalize()))
  }
  const limb=segment('limb'),rod=segment('rod')
  const beam=(c,a,b,w,p=0,d=w)=>{
    const delta=new V(...b).sub(new V(...a))
    const l=delta.length()
    emit('box',c,(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,w,l,d,0,0,0,p,quat.setFromUnitVectors(axis,delta.normalize()))
  }
  function text(str,x,y,z,height,c,p=1,depth=height*.157,bold=.18,angle=0,curve=0){
    const s=height/7
    for(let i=0;i<str.length;i++){
      const glyph=rows[str[i]]
      if(!glyph)continue
      for(let j=0;j<7;j++){
        const bits=parseInt(glyph.slice(j*2,j*2+2),16)
        for(let u=0;u<5;u++){
          if(!(bits&(16>>u)))continue
          let n=1
          while((bits&(16>>(u+n)))&&u+n<5)n++
          const col=(6*(i-(str.length-1)*.5)+u+(n-1)*.5-2)*s,row=(3-j)*s
          const a=angle+curve*col
          const X=curve?(sin(a)-sin(angle))/curve:cos(a)*col
          const Y=curve?(cos(angle)-cos(a))/curve:sin(a)*col
          box(c,x+X-row*sin(a),y+Y+row*cos(a),z,s*(n+bold),s*(1+bold),depth,0,0,a,p)
          u+=n-1
        }
      }
    }
  }
  function finish(){
    for(const {key,values,bright} of bins.values()){
      const count=values.length/19
      const mesh=new T.InstancedMesh(baseGeometry[key],bright?basic(0xffffff):material,count)
      for(let i=0;i<count;i++){
        mesh.setMatrixAt(i,matrix.fromArray(values,i*19))
        mesh.setColorAt(i,white.fromArray(values,i*19+16))
      }
      g.add(mesh)
    }
    bins.clear()
    return g
  }
  return {box,cyl,ball,rock,beam,emit,text,finish,limb,rod}
}
export function ring(g,x,y,z,r,w,col,p=1,n=72,rx=0,ry=0){
  return put(g,new T.TorusGeometry(r,w,8,n),basic(col,p),x,y,z,rx,ry)
}
export function curve(g,pts,w,col,p=1,n=64,k=6){
  const path=new T.CatmullRomCurve3(pts.map(v=>new V(...v)))
  return put(g,new T.TubeGeometry(path,n,w,k),basic(col,p))
}
export function frame(keys,t){
  let i=0
  while(i<keys.length-2 && t>keys[i+1][0])i++
  const a=keys[i],b=keys[i+1],prev=keys[Math.max(0,i-1)],next=keys[Math.min(keys.length-1,i+2)]
  const dt=b[0]-a[0],f=clamp((t-a[0])/dt,0,1)
  const out=[]
  for(let k=1;k<a.length;k++){
    const l=(b[k]-prev[k])*dt/(b[0]-prev[0])
    const r=(next[k]-a[k])*dt/(next[0]-a[0])
    out.push(a[k]+(b[k]-a[k])*f*f*(3-2*f)+f*(1-f)*((1-f)*l-f*r))
  }
  return out
}
export function flight(camera,keys,t,yaw=0,pitch=0){
  const [x,y,z,tx,ty,tz,bank,fov]=frame(keys,t)
  camera.position.set(x,y,z);camera.fov=fov
  camera.up.set(0,1,0);camera.lookAt(tx,ty,tz)
  camera.rotateZ(bank);camera.rotateY(yaw);camera.rotateX(pitch)
  camera.updateProjectionMatrix();camera.updateMatrixWorld(true)
}
export function lighting(g,sky,ground,strength,sun,p,x,y,z){
  const hemi=new T.HemisphereLight(sky,ground,strength)
  const a=new T.DirectionalLight(sun,p);a.position.set(x,y,z)
  g.add(hemi,a);return {hemi,sun:a}
}
export const noise=`
float hash3(vec3 p){
 p=fract(p*.1031);p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);
}
float noise3(vec3 p){
 vec3 f=fract(p);p=floor(p);f=f*f*(3.-2.*f);
 vec2 d=vec2(0.,1.);
 return mix(mix(mix(hash3(p),hash3(p+d.yxx),f.x),mix(hash3(p+d.xyx),hash3(p+d.yyx),f.x),f.y),
 mix(mix(hash3(p+d.xxy),hash3(p+d.yxy),f.x),mix(hash3(p+d.xyy),hash3(p+d.yyy),f.x),f.y),f.z);
}
float fbm(vec3 p){
 float w=.5,n=0.;
 for(int i=0;i<6;i++){n+=noise3(p)*w;p=p.zxy*2.09+vec3(3.,-7.21,1.);w*=.5;}
 return n;
}`
export function atmosphere(root,mode){
  const clock={value:0},day={value:0}
  const mat=new T.ShaderMaterial({
    uniforms:{clock,day},side:T.BackSide,depthWrite:false,
    vertexShader:`
      varying vec3 p;
      void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}
    `,
    fragmentShader:`
      varying vec3 p;uniform float clock,day;
      `+noise+`
      void main(){
        vec3 d=normalize(p);
        vec3 q=vec3(d*3.28+vec3(.1*clock,1.,3.));
        float v=fbm(q+1.72*fbm(q*.73));
        float n=fbm(q*3.7+v*4.);
        vec3 c;
        #if SKY==0
          float a=smoothstep(.44,.81,v);
          c=vec3(.002,.004,.007)+mix(vec3(.01,.23,.135),vec3(.016,.32,.84),smoothstep(.33,.71,n))*a*a;
          c+=vec3(.58,.7,.99)*pow(hash3(floor(d*530.)),460.)*.2;
          c=mix(c,mix(vec3(.574,.749,1.09),vec3(.176,.416,.72),smoothstep(-.12,.79,d.y)),day);
        #elif SKY==1
          float l=distance(d,vec3(.16,.29,-.938));
          float glow=smoothstep(.415,.58,v)*(1.-smoothstep(.58,.74,v));
          c=vec3(.001,.003,.003)+mix(vec3(.02,.105,.064),vec3(1.25,.94,.42),smoothstep(.3,.78,n))*glow*glow*exp(-l*1.54);
          c*=.16+.436*smoothstep(.43,.88,n);
          c+=vec3(1.,.68,.31)*exp(-l*5.)*.103;
        #else
          c=mix(vec3(.026,.043,.083),vec3(.39,.5,.729),smoothstep(.32,.73,v+.126*(n-.5)));
          c*=.88+.14*sin(clock*1.7);
        #endif
        gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,defines:{SKY:mode}
  })
  const sky=put(root,new T.SphereGeometry(1800,36,18),mat)
  sky.renderOrder=-1000
  return (camera,t,d=0)=>{sky.position.copy(camera.position);clock.value=t;day.value=d}
}

