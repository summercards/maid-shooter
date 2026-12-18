import * as T from 'three'
import {randomStream} from './gaussian.js'
import {makeBand} from './hidden-band.js'

const {sin,cos,abs,sqrt,PI}=Math,TAU=2*PI,{smoothstep:ss}=T.MathUtils
const V=(...p)=>new T.Vector3(...p),col=c=>new T.Color(c)
const choose=(rnd,a)=>a[(rnd()*a.length)|0]
const shade=(c,f)=>col(c).multiplyScalar(f)
const unitY=V(0,1,0)
const metal=(color,metalness=.3,roughness=.48)=>new T.MeshStandardMaterial({color,metalness,roughness})
function put(parent,geometry,material,x=0,y=0,z=0){
  const m=new T.Mesh(geometry,material)
  parent.add(m);m.position.set(x,y,z)
  m.receiveShadow=m.castShadow=true
  return m
}
const lathe=(p,n=64)=>new T.LatheGeometry(p.map(([x,y])=>new T.Vector2(x,y)),n)
function ring(parent,r0,r1,y,mat){
  const m=put(parent,new T.RingGeometry(r0,r1,144),mat,0,y,0)
  m.rotation.x=-PI/2;m.castShadow=false
  return m
}
function pack(parent){
  const shapes={},items={},mats={},object=new T.Object3D(),tmp=V()
  function add(key,c,x,y,z,w,h,d,rx=0,ry=0,rz=0){
    object.position.set(x,y,z);object.scale.set(w,h,d)
    if(rx?.isQuaternion)object.quaternion.copy(rx)
    else object.rotation.set(rx,ry,rz,'YXZ')
    object.updateMatrix()
    const group=items[key]??=[]
    group.push(object.matrix.clone(),col(c))
  }
  function rod(key,c,a,b,r){
    const len=tmp.subVectors(b,a).length()
    const q=new T.Quaternion().setFromUnitVectors(unitY,tmp.normalize())
    add(key,c,(a.x+b.x)*.5,(a.y+b.y)*.5,(a.z+b.z)*.5,r,len,r,q)
  }
  function finish(){
    for(const [key,arr] of Object.entries(items)){
      const m=new T.InstancedMesh(shapes[key],mats[key],arr.length/2)
      for(let i=0;i<arr.length;i+=2){m.setMatrixAt(i/2,arr[i]);m.setColorAt(i/2,arr[i+1])}
      m.name='Park / '+key;m.receiveShadow=true
      m.castShadow=!['bulb','floor','lining','sod','petal','motion','distant'].includes(key)
      if(mats[key].leafShadow)m.customDepthMaterial=mats[key].leafShadow
      parent.add(m)
    }
  }
  return {register:(key,g,m)=>{shapes[key]=g;mats[key]=m},add,rod,finish}
}

// Height noise with mip maps is shared between the tarmac, stone and copper.
// Only the shallow depressions get a clear reflection of the park probe.
function grit(seed){
  const n=256,rng=randomStream(seed),data=new Uint8Array(n*n*4)
  const base=new Float32Array(n*n).map(()=>rng())
  function sample(x,y,step){
    const u=Math.floor(x/step),v=Math.floor(y/step)
    const x0=ss(x/step-u,0,1),y0=ss(y/step-v,0,1)
    function at(i,j){return base[(((v+j)*step)&255)*n+(((u+i)*step)&255)]}
    return (at(0,0)*(1-x0)+at(1,0)*x0)*(1-y0)+(at(0,1)*(1-x0)+at(1,1)*x0)*y0
  }
  for(let i=0;i<n*n;i++){
    const x=i%256,y=i>>8
    data[i*4]=base[i]*255
    data[i*4+1]=255*(.48*sample(x,y,32)+.28*sample(x,y,16)+.14*sample(x,y,8)+.1*sample(x,y,4))
    data[i*4+2]=255*(.61*sample(x,y,4)+.24*sample(x,y,2)+.15*base[i])
    data[i*4+3]=255
  }
  const t=new T.DataTexture(data,n,n)
  t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter
  t.minFilter=T.LinearMipMapLinearFilter;t.generateMipmaps=true;t.needsUpdate=true
  return t
}
function paving(tex,kind){
  const grass=kind===0,marble=kind===2
  const mat=metal([0x687538,0x4c4848,0x344541][kind],marble?.34:.032,1)
  mat.flatShading=false
  mat.customProgramCacheKey=()=> 'park-substrate-'+kind
  mat.onBeforeCompile=shader=>{
    shader.uniforms.subsoil={value:tex}
    shader.vertexShader='varying vec2 plan;\n'+shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nplan=(modelMatrix*vec4(position,1.)).xz;')
    shader.fragmentShader='uniform sampler2D subsoil;varying vec2 plan;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 micro=texture2D(subsoil,plan*.43).rgb;
      vec3 wave=texture2D(subsoil,plan*.068).rgb;
      vec3 tint=texture2D(subsoil,plan*.023).rgb;
      float wet=smoothstep(.577,.684,wave.g*.65+tint.g*.35+.12*(wave.b-.5)+.08*(micro.g-.5));
      ${grass?`
         vec3 thatch=texture2D(subsoil,plan*.167+vec2(.511,.081)).rgb;
         float dry=smoothstep(.37,.69,tint.g+.5*(wave.g-.5)+.29*(thatch.g-.5));
         vec3 grassCol=mix(vec3(.041,.061,.014),vec3(.222,.207,.056),dry);
         float litter=smoothstep(.58,.69,micro.b*.45+.27*wave.b+.28*thatch.g+.18*(micro.r-.5));
         float bank=length(plan)-22.3;
         float border=1.-smoothstep(.15,2.72,min(abs(bank),plan.y>0.?abs(abs(plan.x)-5.4):16.));
         diffuseColor.rgb=mix(grassCol,vec3(.268,.082,.012),litter*(.42+.55*border));
         diffuseColor.rgb*=(.31+micro.r*.62+wave.b*.41+thatch.g*.29)*(.72+.28*smoothstep(.0,1.6,abs(bank)));
      `:marble?`
         float vein=abs(micro.g*.16+wave.b*.45+wave.g*.52-.52);
         diffuseColor.rgb*=.48+.44*tint.g+.43*wave.g;
         diffuseColor.rgb+=vec3(.052,.043,.036)*pow(max(0.,1.-vein*21.),3.);
         wet=.73+.22*micro.g;
      `:`
         diffuseColor.rgb*=(.41+micro.r*.49+wave.b*.26+micro.g*.31)*(.56+.64*tint.g)*(1.-.61*wet);
         diffuseColor.rgb*=.76+.24*smoothstep(10.4,11.,length(plan));
      `}
    `).replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
      roughnessFactor=${grass?'0.91':'mix(.54+.22*micro.r,.08+.05*wave.b,wet)'};
    `).replace('#include <normal_fragment_begin>',`#include <normal_fragment_begin>
      vec2 bump=(micro.rb-.5)*${grass?'.22':'mix(.095,.008,wet)'}+.013*(wave.bg-.5);
      normal=normalize(normal+mat3(viewMatrix)*vec3(bump.x,0.,bump.y));
    `)
  }
  return mat
}
function floorHeight(x,z){
  const r=Math.hypot(x,z)
  if(r<22||abs(x)<5.4&&z>0)return 0
  return .018+ss(r,23,62)*(z>0?ss(abs(x),7,24):1)*(.56+.91*sin(x*.12)*sin(z*.14)+.52*cos(.19*z))
}
function plaza(parent,p,noise){
  const ground=new T.PlaneGeometry(292,292,100,100)
  ground.rotateX(-PI/2)
  const a=ground.attributes.position
  for(let i=0;i<a.count;i++){
    const u=a.getX(i),v=a.getZ(i)
    const x=abs(abs(u)-5.84)<.01?Math.sign(u)*6:u,z=abs(v-93.44)<.01?94:v
    a.setXYZ(i,x,floorHeight(x,z)-.095,z)
  }
  // Clip the earth itself at the ramp mouth, on the snapped grid edges.
  const keep=[],index=ground.index.array
  for(let k=0;k<index.length;k+=3){
    const i=index[k],j=index[k+1],l=index[k+2]
    if(a.getZ(i)+a.getZ(j)+a.getZ(l)>282&&abs(a.getX(i)+a.getX(j)+a.getX(l))<18)continue
    keep.push(i,j,l)
  }
  ground.setIndex(keep)
  ground.computeVertexNormals()
  const lawn=put(parent,ground,paving(noise,0));lawn.castShadow=false
  const road=paving(noise,1)
  ring(parent,2.7,22.3,-.001,road)
  const strip=put(parent,new T.PlaneGeometry(10.8,73.98),road,0,-.005,58.01)
  strip.rotation.x=-PI/2;strip.castShadow=false
  ring(parent,2.71,10.56,.039,paving(noise,2))
  const rose=metal(0x854838,.51,.33),verdigris=metal(0x392620,.48,.54)
  const bronze=metal(0xc39262,.73,.26)
  rose.side=T.DoubleSide
  const profiles=[[2.65,.04],[2.65,.114],[2.76,.14],[2.8,.136],[2.84,.086],[2.92,.08],[2.95,.13],[3.045,.097],[3.09,.037]]
  put(parent,lathe(profiles,104),rose)
  put(parent,lathe([[9,.029],[9,.07],[9.12,.086],[9.2,.081],[9.24,.069],[9.78,.069],[9.84,.06],[9.85,.051],[10.29,.051],[10.29,.079],[10.38,.085],[10.44,.076],[10.44,.028],[10.57,.028],[10.57,-.018]],120),rose)
  for(const r of [3.35,5.21,7.55,8.8,9.42,9.92,10.15])ring(parent,r,r+(r>9?.042:.028),r>9.9?.054:r>9?.073:.043,bronze)
  const rng=randomStream(17)
  for(let i=0;i<96;i++){
    const u=TAU*(i+.5)/96,s=sin(u),c=cos(u)
    p.add('lining',shade(0x9a604b,.68+.5*rng()),s*9.59,.076,c*9.59,.612,.013,.23,0,u)
    p.add('lining',0x40281b,s*10.16,.057,c*10.16,.012,.012,.425,0,u)
    p.add('bead',0xd9af70,s*9.595,.082,c*9.595,.042,.02,.042)
    if(i%4)continue
    const bay=(i%16)===0
    p.add('lining',bay?0x8c483c:0xc8aa8a,s*6.01,.043,c*6.01,bay?.575:.052,.009,5.975,0,u)
    if(bay)for(const d of [-1,1])p.add('lining',0xc18a61,s*6.01+c*d*.28,.051,c*6.01-s*d*.28,.026,.007,5.975,0,u)
    for(const r of [3.35,5.21,7.55,8.8])p.add('bead',0xbf9459,r*s,.051,r*c,.044,.015,.044)
  }
  const plate=put(parent,new T.CylinderGeometry(2.67,2.68,.145,96),verdigris,0,-.042,0)
  return plate
}

function fountain(parent,plate){
  const pedestal=new T.Group();parent.add(pedestal)
  pedestal.name='Bethesda / descending lift'
  const zinc=metal(0x384238,.56,.45),bronze=metal(0x405447,.61,.4),lip=metal(0x9c7759,.72,.29)
  bronze.side=zinc.side=lip.side=T.DoubleSide
  put(pedestal,lathe([[2.56,-.5],[2.53,.18],[2.36,.19],[2.36,.26],[1.99,.26],[1.99,.45],[1.63,.46],[1.35,.7],[1.19,.73],[1.19,.85],[1.07,.9],[.88,1.23],[.85,1.65],[1.05,1.72],[1.04,1.86],[1.75,2.2],[2.29,2.36],[2.42,2.44],[2.42,2.54],[2.32,2.54],[2.28,2.46],[1.16,2.4],[.52,2.4],[.57,2.51],[.57,2.63],[.4,2.88],[.37,3.49],[.54,3.55],[.54,3.65],[.94,3.89],[1.36,4.02],[1.37,4.09],[1.29,4.09],[1.23,4.03],[.35,4.01],[.46,4.21],[.39,4.32],[.42,4.49],[.001,4.49]],72),zinc)
  for(const [r,h] of [[2.415,2.48],[1.357,4.05],[2.36,.21],[1.17,.8]]){
    const edge=put(pedestal,new T.TorusGeometry(r,.036,6,72),lip,0,h,0)
    edge.rotation.x=PI/2
  }
  const statue=pack(pedestal)
  statue.register('carving',new T.SphereGeometry(1,9,6),bronze)
  statue.register('vine',new T.CylinderGeometry(.58,1,1,8),bronze)
  for(let i=0;i<10;i++){
    const a=i/10*TAU,d=sin(a),f=cos(a)
    statue.add('carving',0xaaa993,d*1.07,1.44,1.07*f,.178,.44,.168,-.2,a)
    statue.add('carving',0xc1bca9,d*1.1,1.79,1.1*f,.14,.18,.15,0,a)
    for(const u of [-1,1])statue.rod('vine',0xb6aa96,V(d*1.07,1.53,1.07*f),V(sin(a+u*.215)*1.39,2.07,cos(a+u*.215)*1.39),.125)
  }
  const white=0xffffff
  put(pedestal,lathe([[.46,4.45],[.33,4.68],[.27,4.98],[.22,5.27],[.183,5.44],[.244,5.64],[.23,5.76],[.12,5.8],[.08,5.95]],18),bronze)
  statue.add('carving',white,0,5.98,.033,.145,.194,.168,.12)
  statue.add('carving',0xb6c5b0,0,6.09,-.012,.158,.152,.163,-.06)
  for(const k of [-1,1]){
    const joint=V(k*.53,5.78-k*.13,.05),wrist=V(k*.88,5.75-k*.26,.064)
    statue.rod('vine',white,V(.16*k,5.71,0),joint,.123)
    statue.rod('vine',white,joint,wrist,.08)
    statue.add('carving',white,wrist.x,wrist.y,wrist.z,.105,.052,.065)
    for(let i=0;i<17;i++){
      const f=i/16
      statue.add('carving',shade(white,.62+.38*f),k*(.35+.64*f),5.69+f*.57,-.193-f*.29,.122,.37+.118*sin(f*PI),.054,.18,0,-k*(.32+f*.96))
    }
  }
  for(let i=0;i<18;i++){
    const a=i/18*TAU,r=.357
    statue.rod('vine',0xcabdb2,V(sin(a)*r,4.5,cos(a)*r),V(sin(a+.35)*.177,5.46,cos(a+.35)*.177),.063)
  }
  statue.finish()
  const aqua=metal(0x68807d,.24,.12)
  const pool1=ring(pedestal,.4,2.4,2.529,aqua),pool2=ring(pedestal,.28,1.34,4.085,aqua)
  const flow=pack(pedestal),stream=metal(0xb9d2c8,.24,.1)
  stream.transparent=true;stream.opacity=.49;stream.depthWrite=false
  const rand=randomStream(62)
  for(let b=0;b<2;b++){
    const count=b?25:48,r=b?1.31:2.38,h=b?4.08:2.53,rise=b?1.57:2.29
    const points=[]
    for(let k=0;k<10;k++){
      const t=k/9
      points.push(V(0,h-rise*t*t,r+(b?.646:.235)*t))
    }
    flow.register('jet'+b,new T.TubeGeometry(new T.CatmullRomCurve3(points),9,.016,4),stream)
    for(let j=0;j<count;j++){
      const a=j*TAU/count
      flow.add('jet'+b,white,0,0,0,.6+rand()*1.65,1,.97+rand()*.04,0,a)
    }
  }
  flow.finish()
  const drops=new T.InstancedMesh(new T.IcosahedronGeometry(.021,0),new T.MeshBasicMaterial({color:0xe8ffff,transparent:true,opacity:.58,depthWrite:false}),318)
  const m=new T.Matrix4()
  drops.frustumCulled=false
  pedestal.add(drops)
  return t=>{
    const progress=ss(t,69.4,76.43)
    pedestal.visible=progress<1
    pedestal.position.y=-progress*6.78
    plate.position.y=-.029-(1-ss(t,76.4,79.03))*6.9
    if(!pedestal.visible)return
    const volume=1-ss(t,69.6,72.06)
    stream.opacity=volume*.48
    pool1.visible=pool2.visible=drops.visible=volume>.02
    for(let i=0;i<drops.count&&drops.visible;i++){
      const a=i*2.4,b=i%3===1,y=(i*.317+t*1.79)%1
      const r=(b?1.34:2.39)+y*(b?.71:.21)+sin(i*1.39)*.15
      m.makeScale(1,1+3*y,1).setPosition(r*sin(a),(b?4.1:2.55)-y*y*(b?1.54:2.45),r*cos(a))
      drops.setMatrixAt(i,m)
    }
    drops.instanceMatrix.needsUpdate=true
  }
}

// Leaves and twigs are small folded solids, generated as clumps around each
// terminal shoot. Their normals include the branch-scale envelope so that
// backlit sprays stay legible when the individual leaves are sub-pixel.
const pallet=[0xd78a24,0xc64919,0x9d240e,0x8c280f,0xeb9725,0xb3500a,0xa93610,0xa26419,0xd4470c]
function triangles(xyz,rgb){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
  if(rgb)g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
  g.computeVertexNormals()
  return g
}
// The outer leaves are folded on a midrib. Farther in, each branch carries a
// lobed, porous volume with its own occluded underside and transmitted light.
function spray(rng,n,scale){
  const xyz=[],rgb=[]
  for(let i=0;i<n;i++){
    const v=rng()*2-1,u=(i*2.39996)+.29*rng(),w=sqrt(1-v*v)
    const d=V(sin(u)*w,v,cos(u)*w),o=d.clone().multiplyScalar(.69+.33*rng())
    const a=rng()*TAU,r=scale*(.61+.55*rng())
    const tip=V(cos(a),rng()*1.36-.87,sin(a)).multiplyScalar(r)
    const cross=V(sin(a),.91*rng()-.34,-cos(a)).multiplyScalar(r*.63)
    const mid=o.clone().addScaledVector(tip,-.22)
    const left=mid.clone().add(cross),right=mid.clone().sub(cross)
    mid.y+=r*.39
    const end=o.clone().add(tip),base=o.clone().addScaledVector(tip,-.78)
    const light=(.66+.76*rng())*(.88+v*.24),yellow=rng()>.72
    for(const p of [left,mid,end,left,base,mid,right,end,mid,right,mid,base]){
      const k=light*(p===end?1.48:p===base?.42:.94)
      xyz.push(p.x,p.y,p.z);rgb.push(k,k*(yellow?1.58:1.08),k*.87)
    }
  }
  const g=triangles(xyz,rgb),norm=g.attributes.normal
  for(let i=0;i<norm.count;i++){
    const n=V(xyz[i*3],xyz[i*3+1],xyz[i*3+2])
    n.add(V().fromBufferAttribute(norm,i).multiplyScalar(.37)).normalize()
    norm.setXYZ(i,n.x,n.y,n.z)
  }
  return g
}
function groves(p,time,grain){
  const rng=randomStream(6946)
  const wood=new T.MeshLambertMaterial({color:0xffffff})
  wood.onBeforeCompile=shader=>{
    shader.uniforms.grain={value:grain}
    shader.vertexShader='varying vec2 barkUV;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      barkUV=uv*vec2(2.08,1.3)+instanceMatrix[3].xz*.49;
    `)
    shader.fragmentShader='uniform sampler2D grain;varying vec2 barkUV;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 cracks=texture2D(grain,barkUV*vec2(.81,.31)).rgb;
      float curl=texture2D(grain,vec2(barkUV.x+.09*cracks.g,barkUV.y*.19)).b;
      diffuseColor.rgb*=(.66+cracks.r*.44+.36*cracks.g)*(.33+.95*smoothstep(.24,.54,curl));
      diffuseColor.rgb+=vec3(.033,.031,.018)*smoothstep(.59,.76,cracks.g);
    `)
  }
  p.register('limb',new T.CylinderGeometry(.57,1,1,6,1,true),wood)
  const trunk=new T.CylinderGeometry(.62,1,1,11,4,true),xyz=trunk.attributes.position
  for(let i=0;i<xyz.count;i++){
    const x=xyz.getX(i),y=xyz.getY(i),z=xyz.getZ(i),a=Math.atan2(x,z)
    const r=1+.108*sin(a*6+y*1.6)+.051*cos(3*a)+.44*ss(-y,.18,.53)
    xyz.setXYZ(i,x*r+.12*cos(y*7),y,z*r+.04*sin(y*6))
  }
  trunk.computeVertexNormals();p.register('trunk',trunk,wood)
  function autumn(mass){
    const mat=new T.MeshLambertMaterial({vertexColors:true,side:mass?T.FrontSide:T.DoubleSide})
    mat.customProgramCacheKey=()=>mass?'park-cluster':'park-flower'
    mat.onBeforeCompile=shader=>{
      shader.uniforms.tLeaf=time;shader.uniforms.leafFields={value:grain}
      shader.vertexShader='uniform float tLeaf;varying vec3 autumnPoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
        #include <begin_vertex>
        autumnPoint=(instanceMatrix*vec4(position,1.)).xyz;
        float wind=sin(tLeaf*1.46+dot(autumnPoint,vec3(.25,.13,.47)));
        transformed.x+=wind*(.69+position.y*.4)*.036;
        transformed.y+=.016*cos(2.13*tLeaf+.81*instanceMatrix[3].x+position.z);
      `)
      shader.fragmentShader='uniform sampler2D leafFields;varying vec3 autumnPoint;\n'+shader.fragmentShader
        .replace('#include <color_fragment>',`
        #include <color_fragment>
        vec3 dcross=cross(dFdx(autumnPoint),dFdy(autumnPoint));
        vec3 normW=abs(dcross)/(length(dcross)+.0000001);
        vec3 w=normW*normW;
        vec3 b=texture2D(leafFields,autumnPoint.xy*.082).rgb*w.z+
               texture2D(leafFields,autumnPoint.zy*.083).rgb*w.x+
               texture2D(leafFields,autumnPoint.xz*.079).rgb*w.y;
        vec3 f=texture2D(leafFields,(autumnPoint.xy+autumnPoint.z*vec2(-.32,.57))*.156).rgb;
        float lite=.52+1.3*(b.r-.44)+.41*f.b;
        float freckle=smoothstep(.26,.78,.42*f.b+.47*b.b+.18*f.g);
        float gap=dot(b,vec3(.391,.132,.24))+.237*f.b;
        `+(mass?`
        if(gap<.481)discard;
        diffuseColor.rgb*=mix(.35,1.14,freckle)*max(.15,lite);
        `:`
        diffuseColor.rgb*=.52+.65*freckle+.41*b.r;
        `)+`
        diffuseColor.g*=.79+.63*b.b+.21*f.g;
      `).replace('#include <opaque_fragment>',`
        vec3 transmit=normalize(mat3(viewMatrix)*vec3(.13,.46,1.));
        float scatter=pow(max(0.,-dot(normalize(vViewPosition),transmit)),4.);
        vec3 fiber=diffuseColor.rgb*vec3(1.0,.95,.61);
        outgoingLight+=fiber*(.29+scatter*.76)*(.39+.78*freckle);
        outgoingLight+=vec3(1.,.58,.16)*.45*scatter*smoothstep(.62,.768,gap);
        #include <opaque_fragment>
      `)
    }
    return mat
  }
  const leaves=autumn(false),core=autumn(true)
  // Open gaps in the shadow caster too, so light dapples the ring road.
  const shadow=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking})
  shadow.onBeforeCompile=shader=>{
    shader.uniforms.leafFields={value:grain}
    shader.vertexShader='varying vec3 pointOnTree;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      pointOnTree=(instanceMatrix*vec4(position,1.)).xyz;
    `)
    shader.fragmentShader='uniform sampler2D leafFields;varying vec3 pointOnTree;\n'+shader.fragmentShader.replace('#include <alphatest_fragment>',`
      #include <alphatest_fragment>
      vec3 fleck=texture2D(leafFields,(pointOnTree.xy+pointOnTree.z*vec2(.13,.41))*.055).rgb;
      if(dot(fleck,vec3(.36,.22,.42))<.566)discard;
    `)
  }
  core.leafShadow=shadow
  const sprays=[[38,.078],[17,.104],[7,.148]]
  for(let i=0;i<3;i++)p.register(['blaze','birch','distant'][i],spray(rng,...sprays[i]),leaves)
  function lobe(detail){
    const g=new T.IcosahedronGeometry(1,detail),a=g.attributes.position,n=g.attributes.normal
    const pigment=[]
    for(let i=0;i<a.count;i++){
      const x=a.getX(i),y=a.getY(i),z=a.getZ(i)
      const k=.761+.129*sin(8*x+1.5*y)*cos(5*z-.3*x)+.11*sin(10*z+8*y)+.103*cos(9*y-7*x+3*z)
      const c=(.68+y*.37)*(.93+.38*cos(21*x+14*y+31*z))
      a.setXYZ(i,x*k,y*k,z*k)
      pigment.push(c,c*.96,c*.85)
      const normal=V(x+.24*sin(y*14),y+.17*cos(z*21),z+.23*sin(x*21)).normalize()
      n.setXYZ(i,normal.x,normal.y,normal.z)
    }
    g.setAttribute('color',new T.Float32BufferAttribute(pigment,3))
    return g
  }
  p.register('heart',lobe(1),core);p.register('hedge',lobe(0),core)
  function tree(x,z,lod,size){
    // Leave an open sight line to the fountain as the crane drops past the brass section.
    if(x> -4&&x<24&&z< -21&&z> -46&&abs(z+30+.35*x)<10.1)return
    if(z>91&&abs(x)<10.1)return
    if(x>0&&x<24&&z< -12&&z> -25){
      const move=ss(-z,12,22)
      x+=2.1+6.9*move;z+=2.3+2.5*move;size*=.84
    }
    const y=floorHeight(x,z)-.26
    const top=V(x+(rng()-.5)*size*1.5,y+size*(3.1+rng()*.95),z+(rng()-.5)*size)
    const trunk=V(x,y,z),bend=V(x+.27-rng()*.55,y+1.87*size,z+.4-rng()*.8)
    const bark=shade(0x574033,.58+rng()*.71),base=choose(rng,pallet)
    p.rod(lod?'limb':'trunk',bark,trunk,bend,.291*size)
    p.rod(lod?'limb':'trunk',bark,bend.clone().lerp(trunk,.075),top,.211*size)
    if(lod===0)for(let j=0;j<6;j++){
      const a=j*PI/3
      p.rod('limb',bark,V(x+.16*cos(a),y+.81*size,z+.16*sin(a)),V(x+cos(a)*.91*size,y+.11,z+sin(a)*.91*size),.129*size)
    }
    const n=[11,9,7][lod]
    for(let j=0;j<n;j++){
      const a=j*2.4+x*.98,h=j/n,foot=top.clone().lerp(bend,.69*(1-h)*rng())
      const radius=size*(2.1+1.34*rng())*(1-h*h*.82)
      const end=V(x+sin(a)*radius,top.y+size*(1.57+4.08*h+.98*rng()),z+cos(a)*radius)
      const joint=end.clone().lerp(foot,.51)
      joint.x+=sin(a+.22)*.56*size;joint.z+=cos(a+.22)*.56*size
      p.rod('limb',bark,foot,joint,(.105+.047*(1-h))*size)
      p.rod('limb',bark,joint,end,size*.074)
      const dy=[3,2,1][lod]
      for(let l=0;l<dy;l++){
        const A=l*TAU/dy+a+.65+rng()*.22
        const ax=end.x+.951*size*sin(A),ay=end.y+size*(rng()-.5)*1.47,az=end.z+.91*size*cos(A)
        if(lod===0){
          const tip=V(ax,ay,az),knee=joint.clone().lerp(tip,.48)
          knee.x+=.27*cos(A);knee.z-=.18*sin(A)
          p.rod('limb',bark,joint,knee,size*.054)
          p.rod('limb',bark,knee,tip,size*.033)
          p.rod('limb',bark,knee,V(ax+.68*sin(A+.52),ay-.37,az+.68*cos(A+.52)),size*.023)
        }
        const rad=(1.34+.5*rng())*size*[1,1.14,1.54][lod]
        const k=(.61+1.08*h)*(.75+.54*rng())
        const c=shade(base,k)
        p.add(lod===2?'hedge':'heart',shade(c,.9),ax,ay,az,rad*1.06,rad*.97,rad*1.13,.15,A)
        p.add(['blaze','birch','distant'][lod],c,ax,ay,az,rad,rad*.96,rad*1.04,.15*rng(),A,rng()*.33)
      }
    }
  }
  for(let j=0;j<21;j++){
    const a=j*TAU/21+.06*rng(),r=25.9+5*rng()
    const x=r*sin(a),z=r*cos(a)
    if((z>0&&abs(x)<8.6)||(z<0&&abs(x)<11.3))continue
    tree(x,z,0,.91+.38*rng())
  }
  for(const d of [-1,1])for(let j=0;j<9;j++){
    tree(d*(9.11+rng()*3.08),26+j*7.8+rng()*3.51,0,.86+.33*rng())
  }
  for(let i=0;i<3;i++){
    const n=[29,34,43][i]
    for(let j=0;j<n;j++){
      const a=(j+.6*rng())*TAU/n,r=34.4+i*15+10*rng()
      const x=r*sin(a),z=r*cos(a)
      if(z>0&&abs(x)<14)continue
      tree(x,z,i===0&&abs(x)<18?0:i<2?1:2,.91+.82*rng()+i*.16)
    }
  }
}
const iron=0x1d2623,gilt=0xac7c44,cool=0x494840
function lantern(p,x,y,z,mast){
  if(mast){
    p.add('post',iron,x,y*.5,z,.044,y,.044)
    p.add('collar',iron,x,.295,z,.114,.59,.114)
    p.add('collar',cool,x,.057,z,.176,.11,.176)
    p.add('bead',cool,x,.572,z,.124,.194,.124)
    p.add('bead',iron,x,y-.097,z,.1,.18,.1)
  }
  p.add('bead',iron,x,y,z,.105,.057,.105)
  p.add('bulb',0xffceb2,x,y+.196,z,.148,.395,.148)
  p.add('collar',iron,x,y+.4,z,.202,.047,.202)
  p.add('cap',iron,x,y+.495,z,.206,.17,.206)
  p.add('bead',gilt,x,y+.604,z,.056,.094,.056)
  for(let i=0;i<6;i++){
    const v=V(cos(i*PI/3),0,sin(i*PI/3))
    p.rod('post',iron,V(x,y,z).addScaledVector(v,.078),V(x,y+.4,z).addScaledVector(v,.172),.009)
  }
}
function gate(parent,p){
  const gateZ=54,hr=4.75,w=3.65,h=3.14
  const stone=[0x827867,0x9e8a77,0x544f43,0x666153,0x958674,0x766d5c]
  const rand=randomStream(556)
  const arch=(a,u,z=.013)=>V((w+u*1.18)*sin(a),hr+(h+u*1.04)*cos(a),gateZ+z)
  for(let k=0;k<2;k++)for(let i=0;i<72;i++){
    const u=(i-36)*PI/72
    p.rod('post',iron,arch(u,k),arch(u+PI/72,k),.047)
    if(!(i%4))p.add('bead',gilt,...arch(u,k,.067).toArray(),.041,.041,.041)
  }
  const alphabet={
    F:['000888','0464','0020','0070'],I:['0888','4840','0080'],
    N:['00088088','2040','5888','0060','0868'],S:['77680806053573536250100001','8705'],
    H:['0008','0484','8088','0828','0020','6888','6080'],
    L:['08008082','0828'],E:['88080080','0464','8688','8082']
  }
  alphabet.F=['000888','0464','0020','8886']
  alphabet.S=['777868280705145465737160200103','7788']
  alphabet.N=['00088088','0030','5888','0828','6080']
  const letters='FINISH LINE'
  for(let i=0;i<letters.length;i++){
    const paths=alphabet[letters[i]]
    if(!paths)continue
    const a=(i-5)*.219
    for(const path of paths){
      const P=k=>arch(a+(+path[k]-4)*.018,+path[k+1]*.089+.146,.017)
      for(let j=2;j<path.length;j+=2)p.rod('post',iron,P(j-2),P(j),.038)
    }
  }
  for(const d of [-1,1]){
    for(let i=0;i<7;i++){
      const x=d*(3.65+i*.196)
      p.add('post',iron,x,hr/2,gateZ,i%6?.019:.054,hr,.043)
      p.add('cap',iron,x,hr+.16,gateZ,.052,.32,.052)
      p.add('bead',gilt,x,hr+.026,gateZ,.041,.043,.041)
      const r=.25-.021*i
      for(let j=0;j<12;j++){
        const u=j*PI/6,X=.211+.48*i
        const at=a=>arch(d*(X+r*sin(a))/4.83,(r+r*cos(a))*.84+1.028)
        p.rod('post',iron,at(u),at(u+PI/6),.012)
      }
    }
    p.rod('post',iron,V(-d*.83,8.92,gateZ),V(d*.684,10.94,gateZ),.029)
    for(let y=0;y<5;y++)for(let j=0;j<7;j++){
      const x=d*(.78+.175*j-.124*y),v=10.87-.112*j-.177*y
      p.add('lining',(y+j)%2?0x272928:0xe6def3,x,v,gateZ+sin(.88*j)*.106,.211,.222,.038,0,-d*.36*cos(.88*j),-d*.573)
    }
    for(const y of [.43,1.8,3.24,4.68])p.add('bar',iron,4.23*d,y,gateZ,1.2,.051,.07)
    for(let i=1;i<10;i++){
      const x=(5.28+i*2.16)*d,h=i===1?3.45:2.35
      for(let k=0;k<5;k++){
        p.add('stone',choose(rand,stone),x,(k+.5)*h/5,gateZ+.03*rand(),2.148,h/5-.016,1.03)
      }
      p.add('stone',0x4b5442,x,h+.14,gateZ,2.153,.203,1.27)
    }
    const x=6.11*d
    for(let k=0;k<11;k++){
      const w=k===0?2.66:k===9?2.49:k===10?2.73:2.31
      const n=k===10?1:2+k%2
      for(let j=0;j<n;j++)p.add('stone',choose(rand,stone),x+(j-.5*n+.5)*w/n,(k+.5)*.455,gateZ+rand()*.043,w/n-.012,.442,1.68+(w-2.31)*.94)
    }
    p.add('bar',0x58612f,x,5.04,gateZ,2.59,.11,1.92)
    lantern(p,x,5.09,gateZ,false)
    for(let i=0;i<280;i++){
      const h=rand()**.68*4.98,u=rand()-.5
      const hue=shade(0x495628,.37+1.05*rand())
      const r=.112+.149*rand()
      if(abs(u)>.27&&rand()>.41||h>4.2)p.add('heart',hue,x+u*2.57,h+.15,gateZ+.973,r*1.51,r*1.78,r)
    }
  }
  p.add('post',iron,0,9.37,gateZ,.046,.84,.046)
  p.add('cap',iron,0,9.82,gateZ,.123,.34,.123)
}
function rails(p){
  for(let i=0;i<76;i++){
    const a=TAU*i/76,u=a+TAU/76
    if(i<3||i>=73)continue
    const at=(theta,y)=>V(sin(theta)*22.21,y,cos(theta)*22.21)
    const point=at(a,.38)
    p.add('post',iron,point.x,.40,point.z,.035,.8,.035)
    p.add('bead',gilt,point.x,.832,point.z,.048,.057,.048)
    for(const y of [.26,.718])p.rod('post',iron,at(a,y),at(u,y),.017)
    p.rod('lining',0x655d55,at(a,-.033),at(u,-.033),.12)
    if((i-4)%6===0)lantern(p,22.47*sin(a),3.21,22.47*cos(a),true)
    if(i%6===2||i%6===0){
      const loc=(x,z,h)=>V(cos(a)*x+sin(a)*z,h,cos(a)*z-sin(a)*x)
      for(let j=0;j<10;j++){
        const b=j<6?loc(0,20.87+j*.085,.484):loc(0,21.347+(j-6)*.023,.603+(j-6)*.096)
        p.add('bar',j%2?0x284439:0x344438,...b.toArray(),1.98,.049,j<6?.076:.083,j<6?0:-1.321,a)
      }
      for(const side of [-.82,.82]){
        for(const station of [20.9,21.264]){
          p.rod('post',iron,loc(side,station,.04),loc(side,station,.673),.038)
          p.add('collar',iron,...loc(side,station,.036).toArray(),.075,.072,.075)
        }
        p.rod('post',iron,loc(side,20.84,.67),loc(side,21.39,.67),.034)
        p.rod('post',iron,loc(side,21.28,.45),loc(side,21.41,.91),.023)
      }
    }
  }
  for(const d of [-1,1])for(let i=0;i<29;i++){
    const x=d*5.47,z=21.54+i*2.56
    p.add('post',iron,x,.463,z,.035,.926,.035)
    p.add('bead',gilt,x,.94,z,.047,.062,.047)
    for(const y of [.248,.53,.858])p.add('bar',iron,x,y,z+1.28,.038,.039,2.56)
    p.add('stone',0x807568,x,.024,z+1.28,.25,.095,2.548)
    if(i%5===0&&abs(z-54)>5)lantern(p,x+d*.32,3.25,z,true)
  }
}

// Single folded lobed species with a cupped central ridge. The windswept
// carpet, free-falling leaves and the column around the lift are independent.
function leaves(parent,p,t){
  const rng=randomStream(6754)
  const vertices=[],colors=[]
  const pts=[[-.13,.62],[-.98,.02],[-.65,-.03],[-.89,-.59],[-.27,-.43],[0,-1],[.24,-.51],[.87,-.67],[.55,-.08],[.89,.071],[.13,.58],[0,.91]]
  for(let i=0;i<pts.length;i++){
    const [x,z]=pts[i],[s,w]=pts[(i+1)%pts.length]
    vertices.push(x,.037+abs(x)*.143,z,s,.037+abs(s)*.143,w,0,.14,0)
    colors.push(.75,.61,.62,1.,.86,.87,1.13,1.19,1.12)
  }
  const card=triangles(vertices,colors)
  const mat=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide})
  const air=mat.clone()
  air.onBeforeCompile=shader=>{
    shader.uniforms.tLeaf=t
    shader.vertexShader='uniform float tLeaf;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      float id=float(gl_InstanceID);
      float spin=tLeaf*(2.01+1.7*sin(id*.87))+id*5.12;
      transformed.xy=mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*transformed.xy;
    `).replace('#include <project_vertex>',`
      vec4 mvPosition=instanceMatrix*vec4(transformed,1.);
      if(id<260.){
        vec3 wind=instanceMatrix[3].xyz;
        float phase=fract((wind.y-tLeaf*(.91+.49*cos(id)))/7.0);
        mvPosition.y+=7.*phase+.08-wind.y;
        mvPosition.x+=sin(tLeaf*1.044+id*.436)*1.45+5.73*(.5-phase);
        mvPosition.z+=.792*cos(tLeaf*.63+id*.831);
      } else {
        float u=clamp((tLeaf-81.-3.*fract(id*.72))/4.,0.,1.);
        float v=clamp((tLeaf-87.-3.*fract(id*.68))/4.,0.,1.);
        float radius=mix(6.3,.34+1.5*fract(id*.113),smoothstep(.0,.84,u))+8.8*v;
        float a=id*7.8+u*2.+tLeaf*(.82+fract(id*.71));
        float height=(.07+2.6*fract(id*.713))*(1.-v)*u;
        mvPosition.xz+=vec2(cos(a),sin(a))*radius;
        mvPosition.y+=height-.38+.47*smoothstep(.0,.19,u)*(1.-smoothstep(.58,.99,v));
      }
      mvPosition=modelViewMatrix*mvPosition;
      gl_Position=projectionMatrix*mvPosition;
    `)
  }
  p.register('petal',card,mat);p.register('motion',card,air)
  const hues=[...pallet,0xffb333,0xc54a17,0xbb863a,0xeea24d,0x882c0e,0xc6772f]
  const leaf=()=>shade(choose(rng,hues),.47+.92*rng())
  for(let i=0;i<7800;i++){
    const a=rng()*TAU
    const r=i<1350?2.88+6.92*rng():i<4910?10.35+11.78*rng():i<6490?10.55+1.11*abs(sin(a*7.81))*rng()**2:22.07-1.5*rng()**2
    const x=r*sin(a),z=r*cos(a),w=.025+.049*rng()
    p.add('petal',leaf(),x,(r<=10.54?.066:.002)+rng()*.014,z,w,w*.88,w*1.14,.066*rng(),rng()*TAU)
  }
  for(let i=0;i<1200;i++){
    const r=.027+.042*rng()
    p.add('petal',leaf(),(rng()<.5?-1:1)*(5.29-5.2*rng()**3),.003+rng()*.012,21.17+rng()*66,r,r,r,0,rng()*TAU)
  }
  for(let i=0;i<650;i++){
    const w=.026+.047*rng()
    const xy=i<260?[(rng()-.5)*40,rng()*7,(rng()-.5)*34]:[0,0,-5.75]
    p.add('motion',leaf(),...xy,w,w,w,rng()*PI*.5,rng()*TAU,rng()*1.61)
  }
}
function blades(p){
  const rng=randomStream(6619),xyz=[]
  for(let i=0;i<10;i++){
    const a=rng()*TAU,x=.12*cos(a),z=.12*sin(a)
    xyz.push(x-.016,0,z,x+.016,0,z+.01,.141*cos(a+.68),.12+rng()*.11,.177*sin(a+.24))
  }
  const m=new T.MeshLambertMaterial({side:T.DoubleSide})
  p.register('sod',triangles(xyz),m)
  for(let i=0;i<4200;i++){
    const u=rng()*TAU,r=22.1+rng()*10.8
    const x=i<2400?(rng()-.5)*34:sin(u)*r,z=i<2400?-22.1-rng()*8.12:r*cos(u)
    if(z>0&&abs(x)<5.69)continue
    const k=.65+.86*rng()
    p.add('sod',shade(0x7d8031,.43+rng()*.84),x,floorHeight(x,z)-.117,z,k,k,k,0,TAU*rng())
  }
}

export function makePark(parent){
  const p=pack(parent),time={value:0}
  const hardware=metal(0xffffff,.54,.41),stone=metal(0xffffff,.04,.79)
  const noise=grit(87653)
  const box=new T.BoxGeometry(1,1,1)
  p.register('bar',box,hardware)
  p.register('lining',box,hardware)
  p.register('stone',box,stone)
  p.register('post',new T.CylinderGeometry(1,1,1,6,1,true),hardware)
  p.register('collar',new T.CylinderGeometry(1,1,1,8),hardware)
  p.register('cap',new T.ConeGeometry(1,1,7),hardware)
  p.register('bead',new T.IcosahedronGeometry(1,0),hardware)
  p.register('bulb',new T.CylinderGeometry(.95,.48,1,6),new T.MeshBasicMaterial({color:col(0xffeac2).multiplyScalar(2.16)}))
  const plate=plaza(parent,p,noise)
  const lift=fountain(parent,plate)
  groves(p,time,noise)
  gate(parent,p)
  rails(p)
  leaves(parent,p,time)
  blades(p)
  p.finish()
  const band=makeBand(parent)
  return {update(t){
    time.value=t
    lift(t)
    band.update(t)
  }}
}
