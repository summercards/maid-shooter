import * as T from 'three';
import {randomStream} from './gaussian.js';
export const V=(...p)=>new T.Vector3(...p),TAU=2*Math.PI,ss=T.MathUtils.smoothstep,mix=T.MathUtils.lerp;
export const group=(o,...p)=>{let g=new T.Group();o.add(g);if(p.length)g.position.set(...p);return g};
export const color=(s,gain=1)=>new T.Color(s).multiplyScalar(gain);
export const lit=(s,gain=1)=>new T.MeshBasicMaterial({color:color(s,gain)});
export const pbr=(s,metalness=.32,roughness=.43)=>new T.MeshStandardMaterial({color:s,metalness,roughness});
const ball=new T.SphereGeometry(1,32,22),cube=new T.BoxGeometry(1,1,1);
export function add(o,geo,m,x=0,y=0,z=0,w=1,h=1,d=1){
  const a=new T.Mesh(geo,m);o.add(a);a.position.set(x,y,z);a.scale.set(w,h,d);return a
}
export const orb=(o,m,...p)=>add(o,ball,m,...p),box=(o,m,...p)=>add(o,cube,m,...p);
export const hoop=(o,m,r,w,x=0,y=0,z=0,arc=TAU)=>add(o,new T.TorusGeometry(r,w,8,124,arc),m,x,y,z);
export const wire=(o,m,r,p,n=36)=>add(o,new T.TubeGeometry(new T.CatmullRomCurve3(p.map(a=>V(...a))),n,r,6,false),m);
export function lights(o,amb=1.45,intensity=3.2,col=0xfce2c9){
  o.add(new T.HemisphereLight(0x8db5f4,0x483857,amb));
  const lamp=new T.DirectionalLight(col,intensity);lamp.position.set(5,8,6);o.add(lamp);return lamp
}
export function batch(parent,geo=cube,mat=lit(0xffffff)){
  const transforms=[],colors=[],tmp=new T.Object3D();
  function push(col,x,y,z,w,h,d,rz=0,ry=0,rx=0){
    tmp.position.set(x,y,z);tmp.rotation.set(rx,ry,rz,'ZXY');tmp.scale.set(w,h,d);
    tmp.updateMatrix();transforms.push(tmp.matrix.clone());colors.push(col.isColor?col:color(col));
  }
  push.done=()=>{
    let mesh=new T.InstancedMesh(geo,mat,transforms.length);
    transforms.forEach((tr,i)=>{mesh.setMatrixAt(i,tr);mesh.setColorAt(i,colors[i])});
    parent.add(mesh);return mesh;
  };return push;
}
// Continuous Hermite interpolation for dolly, focus point, roll and FOV.
export function track(t,keys){
  let i=0;while(i<keys.length-2&&keys[i+1][0]<t)i++;
  const a=keys[i],b=keys[i+1],before=keys[i-1]||a,after=keys[i+2]||b,D=b[0]-a[0];
  const u=T.MathUtils.clamp((t-a[0])/D,0,1),v=1-u;
  return a.slice(1).map((p,j)=>{
    j++;let q=b[j],l=(q-before[j])/(b[0]-before[0]),r=(after[j]-p)/(after[0]-a[0]);
    return p*(1+2*u)*v*v+q*(1+2*v)*u*u+D*(l*u*v*v-r*u*u*v);
  });
}
export function shoot(cam,[x,y,z,u,v,w,roll,fov],yaw,pitch,near=.04,far=5000){
  cam.position.set(x,y,z);cam.up.set(0,1,0);cam.lookAt(u,v,w);
  cam.rotateZ(roll);cam.rotateY(yaw);cam.rotateX(pitch);
  cam.fov=fov;cam.near=near;cam.far=far;cam.updateProjectionMatrix()
}
export const noise=`
  float hash(vec3 p){
    p=fract(p*.1031);p+=dot(p,p.zyx+33.33);
    return fract((p.x+p.y)*p.z);
  }
  float n3(vec3 p){
    vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    vec2 o=vec2(1,0);
    return mix(mix(mix(hash(i),hash(i+o.xyy),f.x),mix(hash(i+o.yxy),hash(i+o.xxy),f.x),f.y),
       mix(mix(hash(i+o.yyx),hash(i+o.xyx),f.x),mix(hash(i+o.yxx),hash(i+o.xxx),f.x),f.y),f.z);
  }
  float fbm(vec3 p){
    float n=0.,a=.53;
    for(int i=0;i<6;i++){n+=a*n3(p);a*=.49;p=p.zxy*2.04+8.2;}return n;
  }
`;
export function cosmos(o,shade=0x1545e7,seed=323){
  const rnd=randomStream(seed),sky=new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms:{tint:{value:color(shade)}},
    vertexShader:'varying vec3 p; void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:noise+`varying vec3 p;uniform vec3 tint;
    void main(){vec3 d=normalize(p);float k=fbm(d*4.1+vec3(3.,0.,6.));float n=fbm(d*8.5+k*4.);
    vec3 c=tint*(.014+max(0.,n-.22)*pow(k,2.5)*2.)+vec3(.001,.0008,.002);
    c+=tint*pow(n,6.)*.9;
    gl_FragColor=vec4(c,1.);}`
  });
  const s=orb(o,sky,0,0,0,2100,2100,2100);s.renderOrder=-50;
  const a=[],cs=[];
  for(let i=0;i<5200;i++){
    let v=V(rnd()-.5,rnd()-.5,rnd()-.5).normalize().multiplyScalar(850+rnd()*800);
    a.push(...v.toArray());cs.push(...color(i%3?0xc4defd:0xffbcbf,.05+rnd()**4*1.1).toArray());
  }
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(a,3));geo.setAttribute('color',new T.Float32BufferAttribute(cs,3));
  s.add(new T.Points(geo,new T.PointsMaterial({sizeAttenuation:false,size:1.13,vertexColors:true,transparent:true,depthWrite:false,blending:T.AdditiveBlending}))).children[0].scale.setScalar(1/2100);
  return s;
}
// Stroke lettering is assembled from volumetric neon rods, with joints at each bend.
const glyphs={
 A:'0602306266 0464',B:'06005061625303035364655606',C:'600011051666',D:'06004061654606',E:'60000666 0353',F:'060060 0353',G:'6000110516666333',H:'0006 6066 0363',I:'0060 3036 0666',J:'006065560605',K:'0006 600366',L:'000666',M:'0600336066',N:'06006660',O:'105061655616050110',P:'06005061625303',Q:'105061655616050110 4466',R:'06005061625303 3366',S:'60100102135364655606',T:'0060 3036',U:'000516566560',V:'003660',W:'0005336560',X:'0066 0660',Y:'003360 3336',Z:'00600666',0:'105061655616050110 0561',1:'123036 1656',2:'011050616253031466',3:'005061625323 5364655606',4:'000464 5056',5:'6000035364655606',6:'500005165665645303',7:'006026',8:'105061625313020110 1304051656656453',9:'63605111021353626066',':':'2223 2526','/':'0660','-':'0363'
};
export function lettering(parent,text,x,y,z,size,hex,brightness=2.8,thickness=.075){
  const sign=group(parent,x,y,z);
  const sticks=batch(sign),joint=batch(sign,new T.SphereGeometry(1,6,5)),ink=color(hex,brightness),w=size*thickness;
  [...text].forEach((char,i)=>{
    for(const line of (glyphs[char]||'').split(' ')){
      let prev;
      for(let j=0;j<line.length;j+=2){
        const px=(i-(text.length-1)*.5)*size*.92+(Number(line[j])-3)*size*.107,py=(3-Number(line[j+1]))*size/6;
        if(prev){
          const dx=px-prev.x,dy=py-prev.y;
          if(dx||dy)sticks(ink,px-dx/2,py-dy/2,0,Math.hypot(dx,dy),w,w,Math.atan2(dy,dx));
        }
        joint(ink,px,py,0,w*.58,w*.58,w*.58);prev={x:px,y:py};
      }
    }
  });sticks.done();joint.done();return sign
}
