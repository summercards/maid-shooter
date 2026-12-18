import * as T from 'three'
import {sample} from './sample.js'
import {bodyMaterial,brushFrame,coefficients} from './race-physical.js'
import {crush} from './race-crash.js'

// All components of one car share a draw buffer. Wheel spin, steering and the
// gullwing transform remain local to each part and can be scrubbed or replayed.
const {cos,sin,PI}=Math
const V=T.Vector3
const refs=new Map(),unit=(name,f)=>{if(!refs.has(name))refs.set(name,f());return refs.get(name)}
const boxGeometry=new T.BoxGeometry(),skin=new T.Color(),up=new V(0,1,0)
const m=new T.Matrix4(),nmat=new T.Matrix3(),v=new V(),a=new V(),scale=new V(),q=new T.Quaternion()
const identity=new T.Quaternion(),e=new T.Euler()
const code=`
attribute vec4 joint;
attribute vec2 finish;
uniform vec4 control;
uniform vec4 travel,turns;
int indexOfWheel(){return (joint.z<0.?0:2)+(joint.x<0.?0:1);}
vec3 ride(vec3 p){
  if(joint.w>0.)p.y+=travel[indexOfWheel()];
  return p;
}
varying vec2 lacquer;
varying vec3 posCar,absoluteP;
vec2 turn2(vec2 x,float a){
  float c=cos(a),s=sin(a);return vec2(x.x*c-x.y*s,x.x*s+x.y*c);
}
vec3 articulated(vec3 p){
  if(joint.w>0.){
    p.yz=turn2(p.yz,turns[indexOfWheel()]);
    if(joint.z<0.)p.xz=turn2(p.xz,control.y);
  }else if(joint.w<-.5){
    p.xy=turn2(p.xy,control.w*-1.62);
  }
  return p;
}
`
const paint=`
varying vec2 lacquer;
varying vec3 posCar,absoluteP;
uniform vec4 control;
uniform vec2 burn;
uniform float cabSurface;
float mineral(vec2 p){
 vec3 v=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));v+=dot(v,v.yxz+33.33);return fract((v.x+v.y)*v.z);
}
// Reflected horizon evaluated in world space. Narrow highlights are filtered
// with the projected pixel footprint to avoid strobing on polished trim.
vec3 reflection(vec3 ray,vec3 world,float gloss){
  vec2 projected=ray.xz/(.143+abs(ray.y));
  float f=world.x*.071+world.z*.037+projected.x*1.94+projected.y*.723;
  float key=floor(f);
  float edge=min(.49,.16*(1.-gloss)+fwidth(f)*.55+.0025);
  float roof=.042+.48*mineral(vec2(key,17.));
  float section=fract(f);
  float gap=smoothstep(.03,.04+edge,min(section,1.-section));
  float tower=gap*(1.-smoothstep(roof-edge*.31,roof+.034+edge*.39,ray.y));
  float up=smoothstep(-.11,.18,ray.y);
  vec3 sky=mix(vec3(.16,.18,.23),vec3(.49,.658,.82),up);
  vec3 sunlight=normalize(vec3(.34,.22,-1.));
  float lum=max(dot(ray,sunlight),.0);
  sky+=vec3(.94,.686,.419)*(.91*pow(lum,13.)+3.*pow(lum,145.));
  float glazing=smoothstep(.25,.41,fract(ray.y*43.+world.y*.69))*(1.-edge*1.9);
  sky=mix(sky,vec3(.042,.057,.081)+vec3(.19,.18,.15)*glazing*mineral(vec2(key,2.)),tower*.88);
  return mix(vec3(.014,.016,.021),sky,smoothstep(-.5,.012,ray.y));
}
`
function enamel(glass,control,burn,damage,state){
  const material=new T.MeshPhongMaterial({
    vertexColors:true,specular:0x9eacbb,shininess:73,side:T.DoubleSide,
    transparent:glass,depthWrite:!glass,opacity:glass?.54:1
  })
  material.forceSinglePass=true
  material.customProgramCacheKey=()=>(glass?'windscreen2026':'alloy2026')+(damage?'-hero':'')
  material.onBeforeCompile=s=>{
    state.vapor??={value:0}
    s.uniforms.breakup=state.vapor
    s.uniforms.travel={value:state.struts}
    s.uniforms.turns={value:state.turns}
    s.uniforms.control={value:control}
    s.uniforms.burn={value:burn}
    s.uniforms.cabSurface={value:state.cabSurface?1:0}
    if(damage)s.uniforms.crashAge=damage
    s.vertexShader=(glass?'varying float vCab;\n':'')+code+(damage?crush:'')+s.vertexShader
      .replace('#include <beginnormal_vertex>','vec3 objectNormal=articulated(normal);')
      .replace('#include <begin_vertex>',`
        vec3 transformed=ride(articulated(position-joint.xyz)+joint.xyz);
        ${damage?'transformed=crushed(transformed);':''}
        lacquer=finish;
        posCar=position;
        ${glass?`
        vec3 eyeLocal=(cameraPosition-modelMatrix[3].xyz)*mat3(modelMatrix);
        vec3 inCab=1.-smoothstep(vec3(.742,1.245,.46),vec3(.93,1.42,.73),abs(eyeLocal));
        vCab=inCab.x*inCab.y*inCab.z;
        `:''}
        absoluteP=(modelMatrix*vec4(transformed,1.)).xyz;
      `)
    s.fragmentShader='uniform float breakup;\n'+(glass?'varying float vCab;\n':'')+paint+s.fragmentShader.replace('#include <opaque_fragment>',`
      float coat=lacquer.x;
      float lamp=lacquer.y;
      float patina=mineral(floor(posCar.xz*vec2(996.,147.)+posCar.y*923.));
      vec3 N=inverseTransformDirection(normal,viewMatrix);
      vec3 eye=normalize(cameraPosition-absoluteP);
      vec3 mirrored=reflect(-eye,N);
      float fres=pow(1.-clamp(abs(dot(eye,N)),0.,1.),3.5);
      float ao=mix(.34+.66*smoothstep(.075,.56,posCar.y),1.,cabSurface);
      float flecks=smoothstep(.61,1.,patina)*.067;
      vec3 lighting=(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse)*(.89+flecks);
      vec3 sky=reflection(mirrored,absoluteP,coat);
      float bright=dot(diffuseColor.rgb,vec3(.21,.7,.09));
      outgoingLight=lighting+diffuseColor.rgb*vec3(.054,.075,.112)+
         reflectedLight.directSpecular*(.063+coat*1.37);
      outgoingLight+=sky*(.006+.29*coat*coat+.63*fres*coat)*(.21+.79*sqrt(bright)+fres*.45);
      // Metallic flecks, directional brushing, rain beads and a clearcoat lobe.
      vec2 panel=vec2(posCar.x+posCar.z*.78,posCar.y+.146*posCar.z);
      float brush=mineral(floor(panel*vec2(32.,1450.)));
      float footprint=length(fwidth(panel));
      float flake=(.7*brush+.3*patina-.5)*(1.-smoothstep(.002,.026,footprint));
      vec2 bead=panel*101.;
      vec2 center=fract(bead)-vec2(.23+.54*mineral(floor(bead)),.43);
      float water=step(.9,mineral(floor(bead)+80.))*(1.-smoothstep(.137,.224,length(center)));
      float varnish=smoothstep(.39,.86,coat)*smoothstep(.18,.47,bright);
      float halfLight=max(dot(N,normalize(eye+normalize(vec3(.34,.22,-1.)))),.0);
      float edgeGlint=pow(max(dot(mirrored,normalize(vec3(-.57,.31,.81))),0.),41.);
      outgoingLight+=varnish*(vec3(.21,.27,.33)*edgeGlint+
        vec3(1.,.76,.48)*pow(halfLight,253.)*1.62+sky*(.15+.33*fres)*(.72+.32*flake));
      outgoingLight*=ao*(1.+.22*flake);
      // Dome light on wheel-local surfaces, with a much cooler reflection
      // from the illuminated instrument binnacle just below the windshield.
      float rim=max(0.,dot(N,normalize(vec3(-.52,.79,.31))));
      float scan=max(0.,dot(N,normalize(vec3(.18,-.06,-1.))));
      outgoingLight+=cabSurface*(diffuseColor.rgb*vec3(1.,.71,.46)*(.08+rim*1.44)+
        vec3(.008,.021,.025)*(.11+scan*scan)+vec3(.049,.032,.017)*pow(rim,8.)*coat);
      outgoingLight+=water*coat*sky*.29*(1.-smoothstep(.003,.012,footprint));
      `+(glass?`
        outgoingLight=sky*.461+diffuseColor.rgb*.41+reflectedLight.directSpecular*.71;
        diffuseColor.a=mix(clamp(.476+fres*.494,.48,.96),.054+.19*fres+.105*water,vCab);
        outgoingLight=mix(outgoingLight,sky*.225+vec3(.087,.097,.114),vCab);
      `:'')+`
      if(lamp>0.)outgoingLight=diffuseColor.rgb*lamp;
      if(lamp<-.5)outgoingLight=diffuseColor.rgb*(1.015+5.91*control.z);
      if(lamp<-1.5)outgoingLight=diffuseColor.rgb*(.072+burn.x*(6.+1.9*sin(49.*burn.y)));
      if(lamp<-2.5)outgoingLight=diffuseColor.rgb*(.105+3.18*smoothstep(.0,.21,control.w));
      if(breakup>0.){
        float shard=mineral(floor(posCar.xz*16.)+floor(posCar.y*19.)*37.);
        float edge=shard-breakup;
        if(edge<0.)discard;
        outgoingLight+=vec3(3.5,1.33,.12)*(1.-smoothstep(0.,.12,edge));
      }
      #include <opaque_fragment>
    `)
  }
  return material
}

// Geometry small enough to batch without per-part scene nodes. Each piece is
// transformed to chassis coordinates once. Individual normals are retained.
export function coach(root,control,burn,glass=false){
  const pos=[],nor=[],color=[],finish=[],joint=[],tri=[]
  const physical=sample&&!!root.userData.damage,params=[],tangents=[]
  let mode='auto'
  function surface(name){mode=name}
  let hinge=[0,0,0,0]
  function add(g,c,x=0,y=0,z=0,w=1,h=1,d=1,rx=0,ry=0,rz=0,coat=.23,emit=0,quat=null){
    const p=g.attributes.position,n=g.attributes.normal,base=pos.length/3
    m.compose(a.set(x,y,z),quat||(rx||ry||rz?q.setFromEuler(e.set(rx,ry,rz,'YXZ')):identity),scale.set(w,h,d))
    nmat.getNormalMatrix(m)
    skin.set(c)
    const values=physical?coefficients(glass?'glass':mode,c,coat,emit,hinge[3]>0):null
    for(let i=0;i<p.count;i++){
      v.fromBufferAttribute(p,i).applyMatrix4(m);pos.push(v.x,v.y,v.z)
      v.fromBufferAttribute(n,i).applyNormalMatrix(nmat);nor.push(v.x,v.y,v.z)
      if(physical){brushFrame(tangents,v);params.push(...values)}
      color.push(skin.r,skin.g,skin.b);finish.push(coat,emit)
      joint.push(hinge[0],hinge[1],hinge[2],hinge[3])
    }
    if(g.index){for(const i of g.index.array)tri.push(base+i)}
    else for(let i=0;i<p.count;i++)tri.push(base+i)
  }
  function box(c,...args){add(boxGeometry,c,...args)}
  function egg(c,x,y,z,w,h,d,coat=.19,rx=0,ry=0,rz=0,k=10,emit=0){
    add(unit('sphere'+k,()=>new T.SphereGeometry(1,k,Math.ceil(k*.67))),c,x,y,z,w,h,d,rx,ry,rz,coat,emit)
  }
  function link(c,A,B,r,coat=.3,depth=0,emit=0,segments=9){
    const length=v.set(...B).sub(a.set(...A)).length()
    if(length<1e-5)return
    const g=depth?boxGeometry:unit('cylinder'+segments,()=>new T.CylinderGeometry(1,1,1,segments))
    const rot=q.setFromUnitVectors(up,v.normalize())
    add(g,c,(A[0]+B[0])*.5,(A[1]+B[1])*.5,(A[2]+B[2])*.5,r,length,depth||r,0,0,0,coat,emit,rot)
  }
  function line(c,path,r,coat=.3,depth=0,emit=0){
    for(let i=1;i<path.length;i++)link(c,path[i-1],path[i],r,coat,depth,emit)
  }
  function tube(c,path,r,coat=.3,emit=0,segments=16,k=6){
    const curve=new T.CatmullRomCurve3(path.map(p=>new V(...p)))
    add(new T.TubeGeometry(curve,segments,r,k,false),c,0,0,0,1,1,1,0,0,0,coat,emit)
  }
  function band(c,A,B,coat=.43,emit=0){
    const g=new T.BufferGeometry(),p=[],id=[]
    for(let i=0;i<A.length;i++){
      p.push(...A[i],...B[i])
      const j=i*2
      if(j)id.push(j-2,j-1,j,j,j-1,j+1)
    }
    g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(id)
    g.computeVertexNormals();add(g,c,0,0,0,1,1,1,0,0,0,coat,emit)
  }
  const quad=(c,A,B,C,D,metal=.53,emit=0)=>band(c,[A,B],[D,C],metal,emit)
  function hoop(c,x,y,z,r,w,coat=.45,emit=0,axis='x',k=32){
    const g=unit('ring'+k+'/'+w/r,()=>new T.TorusGeometry(1,w/r,6,k))
    add(g,c,x,y,z,r,r,r,axis==='y'?PI/2:0,axis==='x'?PI/2:0,0,coat,emit)
  }
  function finishMesh(){
    if(!pos.length)return
    const g=new T.BufferGeometry()
    for(const [name,data,size] of [['position',pos,3],['normal',nor,3],['color',color,3],['finish',finish,2],['joint',joint,4]])
      g.setAttribute(name,new T.Float32BufferAttribute(data,size))
    if(physical){
      g.setAttribute('surfaceParams',new T.Float32BufferAttribute(params,4))
      g.setAttribute('tangent',new T.Float32BufferAttribute(tangents,4))
    }
    g.setIndex(tri);g.computeBoundingSphere();g.boundingSphere.radius+=1
    const damage=root.userData.damage
    const state=root.userData
    state.struts??=new T.Vector4(0,0,0,0)
    state.turns??=new T.Vector4(0,0,0,0)
    const mesh=new T.Mesh(g,physical?bodyMaterial(glass,control,burn,state,code):enamel(glass,control,burn,damage,state))
    if(damage){
      g.boundingSphere.radius+=3.4
      const depth=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking})
      depth.onBeforeCompile=s=>{
        s.uniforms.control={value:control};s.uniforms.crashAge=damage;s.uniforms.travel={value:state.struts};s.uniforms.turns={value:state.turns}
        s.vertexShader=code+crush+s.vertexShader.replace('#include <begin_vertex>',
          'vec3 transformed=crushed(ride(articulated(position-joint.xyz)+joint.xyz));')
      }
      mesh.customDepthMaterial=depth
    }
    mesh.name=glass?'Laminated glass':'Articulated chassis'
    root.add(mesh)
  }
  return {surface,add,box,egg,link,line,tube,band,quad,hoop,finish:finishMesh,joint:(...data)=>{hinge=data.length?data:[0,0,0,0]}}
}

// Ellipsoidal tire contact and body occlusion, tangent to the road surface.
export function shadows(root,footprint){
  const g=new T.SphereGeometry(1,22,9)
  const m=new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    vertexShader:`varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 p;void main(){float d=dot(p.xz,p.xz);gl_FragColor=vec4(.0012,.0012,.002,.86*(1.-smoothstep(.016,1.,d)));}`
  })
  const s=new T.InstancedMesh(g,m,footprint.length)
  footprint.forEach(([x,z,w,h],i)=>s.setMatrixAt(i,new T.Matrix4().makeScale(w,.012,h).setPosition(x,.031,z)))
  s.name='Tire contact patches';root.add(s)
}
