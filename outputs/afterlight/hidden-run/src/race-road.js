import * as T from 'three'
import {sample} from './sample.js'
import {kit,node} from './games-core.js'
import {randomStream} from './gaussian.js'
import {approachGuards,riverGuide,gates,deckHeight,railBends,bendShape,railLift} from './race-decks.js'
import {parapets} from './race-parapet.js'
import {spanStructure,movingLeaves,articulate} from './race-span.js'

// The openings below are both physical deck sections and vehicle collision zones.
export const breaks=[
 {s:876,side:1,lead:126,end:914,label:'东桥面崩塌'},
 {s:1252,side:-1,lead:131,end:1285,label:'桁架坠落'},
 {s:3110,side:0,lead:128,end:3145,label:'工地深坑'},
 {s:4340,side:-1,lead:53,end:4375,label:'巨猩砸桥'},
 {s:5150,side:1,lead:56,end:5201,label:'铁路断裂'}
]
export const split=(s)=>s>=145&&s<=1590||s>=1940&&s<=2580

// Project the upper deck onto a cosine-weighted hemisphere at the road
// sample. The left half already runs beside the ramp. The right half starts
// at the portal. Its solid angle grows smoothly even on a stopped camera.
const deckLighting=`
  float skyCorner(float x,float z,float h){
    float u=length(vec2(x,h)),v=length(vec2(z,h));
    return (x/u*atan(z/u)+z/v*atan(x/v))*(.5*RECIPROCAL_PI);
  }
  float skyCoverage(float x,float s,float depth){
    if(depth<.05)return 0.;
    float h=max(1.,8.9*depth-.89);
    float l=-14.-x,c=-x,r=14.-x;
    vec3 widths=vec3(l,c,r);
    vec3 projected=widths*inversesqrt(widths*widths+h*h);
    float left=.5*(projected.y-projected.x);
    float right=.25*(projected.z-projected.y)
      -skyCorner(r,330.-s,h)+skyCorner(c,330.-s,h);
    // The moving leaf itself is open to the sky. Its actual mesh
    // continues to occlude direct light on the fixed floor below.
    float leaf=step(435.,s)*step(s,527.)*step(4.5,x);
    return clamp(left+right,0.,1.)*smoothstep(.05,.27,depth)*(1.-leaf);
  }

  // Scalar GGX/Smith response for the dielectric aggregate and water.
  // A finite roughness floor integrates the sun over the pixel footprint.
  float roadHighlight(vec3 N,vec3 L,vec3 V,float roughness,float f0){
    vec3 H=normalize(L+V);
    float nl=saturate(dot(N,L)),nv=max(.015,dot(N,V));
    float nh=saturate(dot(N,H)),vh=saturate(dot(V,H));
    float a2=pow2(pow2(roughness));
    float D=RECIPROCAL_PI*a2/pow2(nh*nh*(a2-1.)+1.);
    float g=nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2);
    float F=f0+(1.-f0)*pow(1.-vh,5.);
    return nl*D*F*.5/max(.001,g);
  }

  vec4 coatRoad(vec3 base,vec3 N,vec3 V,float sx,float aa,float lane,
                float chips,float salt,float wear,float paintMask,float expansion,float vis){
    float s=road.y,x=road.x;
    float cover=skyCoverage(x,s,roof);
    // Shallow depressions follow a worn pair of wheel tracks. The
    // crown drains towards the shoulder. Seams and paint sit proud.
    float ebb=noise(road*vec2(.231,.097)+vec2(18.,39.));
    float rutX=abs(mod(x+.17*(ebb-.5),lane)-lane*.5)-.82;
    float rut=exp2(-pow2(rutX/.315));
    float aggregate=mix(chips,.5,smoothstep(.08,.36,aa));
    float bed=noise(road*vec2(.679,.273)+.61*ebb);
    float side=smoothstep(11.8,13.6,abs(x));
    float depth=.56*bed+.44*ebb+.118*rut+.104*side-.068*cover
               +.158*(aggregate-.5)+.066*(salt-.5)-.095*paintMask;
    float moisture=smoothstep(.32,.72,depth);
    float filterWidth=min(.105,.016+aa*.171);
    float pool=smoothstep(.711-filterWidth,.741+filterWidth,depth)
             *(1.-expansion)*(1.-smoothstep(.34,1.55,aa));
    float detail=1.-smoothstep(.086,.41,aa);
    vec3 grain=vec3(wear-.5,0.,aggregate-.5);
    N=normalize(N+grain*mix(.126,.014,pool)*detail);
    float rough=mix(mix(.786,.468,moisture),.221,pool);
    rough=clamp(rough+.074*(salt-.5)*detail+.096*(1.-detail),.2,.91);
    float f0=mix(.041,.021,moisture);
    float grazing=pow(1.-saturate(dot(N,V)),5.);
    vec3 L=vec3(0.,1.,0.),sunlight=vec3(0.),sky=ambientLightColor;
    #if NUM_DIR_LIGHTS > 0
      L=inverseTransformDirection(directionalLights[0].direction,viewMatrix);
      sunlight=directionalLights[0].color;
    #endif
    #if NUM_HEMI_LIGHTS > 0
      sky+=getHemisphereLightIrradiance(hemisphereLights[0],mat3(viewMatrix)*N);
    #endif
    // Near-field shadows come from the sun's actual visibility map.
    // Fade to a ray/soffit intersection only outside the shadow volume.
    #if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
      vec3 q=vDirectionalShadowCoord[0].xyz/vDirectionalShadowCoord[0].w;
      vec3 border=abs(2.*q-1.);
      float fade=smoothstep(.86,.995,max(border.x,max(border.y,border.z)));
      float run=max(0.,8.9*roof-.89)/max(.03,L.y);
      vec2 top=road+run*vec2(L.x,-L.z);
      float blocker=(1.-smoothstep(13.65,14.35,abs(top.x)))
                   *max(1.-smoothstep(-.3,.3,top.x),smoothstep(329.5,330.5,top.y))
                   *smoothstep(.05,.27,roof);
      vis=mix(vis,1.-blocker,fade);
    #endif
    vec3 body=base*(1.36-.38*moisture-.205*pool);
    float rim=1.-.37*smoothstep(13.07,14.,abs(x));
    float edgeDrain=smoothstep(.947,1.,side)*(.23+.77*sx);
    body*=rim*(1.-.51*edgeDrain);
    vec3 incident=sky*(1.-cover)+cover*vec3(.228,.203,.174);
    vec3 indirect=body*incident*RECIPROCAL_PI;
    indirect+=incident*(.007+.044*moisture+.041*pool)*(.077+.923*grazing);
    vec3 direct=body*(RECIPROCAL_PI*saturate(dot(N,L)));
    float spec=roadHighlight(N,L,V,rough,f0);
    direct+=spec/(1.+spec*.69);
    vec3 color=indirect+sunlight*vis*direct;
    // Ground spill follows the two physical lens centres, including
    // pitch and roll. The reflected image itself comes from the SSR pass.
    vec3 lamps=vec3(0.);
    for(int i=0;i<2;i++){
      vec3 v=rear[i].xyz-worldP;
      float d2=max(.09,dot(v,v));
      float incidence=saturate(dot(N,v)*inversesqrt(d2));
      lamps+=vec3(1.,.027,.009)*rear[i].w*(1.-smoothstep(3.,12.,d2))*incidence/(d2+.28);
    }
    color+=body*lamps*RECIPROCAL_PI;
    // Only smooth standing water can return a resolved image. The
    // coarse damp and dry surfaces keep the broad BRDF response above.
    float reflection=pool*(.52+.48*grazing);
    return vec4(color,.48+.34*(1.-reflection));
  }
`


function pavement(){
  return new T.ShaderMaterial({
    defines:sample?{BRIDGE_LAB:1}:{},
    side:T.DoubleSide,fog:true,lights:true,uniforms:T.UniformsUtils.merge([T.UniformsLib.fog,T.UniformsLib.lights,{
      rear:{value:[new T.Vector4(0,0,0,0),new T.Vector4(0,0,0,0)]},
      tails:{value:Array.from({length:6},()=>new T.Vector4(0,-10000,0,0))}
    }]),
    vertexShader:`
      varying vec2 road;
      varying vec3 worldP;
      attribute float deckDepth;
      varying float roof;
      #include <common>
      #include <shadowmap_pars_vertex>
      #include <fog_pars_vertex>
      void main(){
        road=uv;roof=deckDepth;
        vec4 worldPosition=modelMatrix*vec4(position,1.);
        worldP=worldPosition.xyz;
        vec3 transformedNormal=normalMatrix*vec3(0.,1.,0.);
        #include <shadowmap_vertex>
        vec4 mvPosition=modelViewMatrix*vec4(position,1.);
        gl_Position=projectionMatrix*mvPosition;
        #include <fog_vertex>
      }`,
    fragmentShader:`
    #include <common>
    #include <packing>
    #include <shadowmap_pars_fragment>
    #ifdef BRIDGE_LAB
      #include <lights_pars_begin>
    #else
      uniform bool receiveShadow;
    #endif
    uniform vec4 tails[6],rear[2];
    #include <shadowmask_pars_fragment>
    #include <fog_pars_fragment>
    varying vec2 road;
    varying vec3 worldP;
    varying float roof;
    float hash(vec2 a){
      vec3 p=fract(a.xyx*.1031);p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);
    }
    float noise(vec2 p){
      vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
      return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
    }
    float bar(float x,float w){
      float aa=clamp(fwidth(x)*.62,.002,w*3.);
      return 1.-smoothstep(w-aa,w+aa,abs(x));
    }
    ${sample?deckLighting:''}
    void main(){
      float s=road.y,x=road.x,r=abs(x);
      float rail=smoothstep(3940.,3960.,s)*(1.-smoothstep(5330.,5340.,s));
      float bridge=1.-smoothstep(2040.,2110.,s);
      float fold=smoothstep(1560.,1610.,s)*(1.-smoothstep(1702.,1747.,s));
      float lane=mix(3.55-.44*smoothstep(2040.,2220.,s)+.37*rail,7.,fold);
      vec2 p=road;
      float salt=mix(noise(p*vec2(27.,14.)),.49,smoothstep(.11,.45,length(fwidth(p))));
      float chips=noise(p*4.2),patchNoise=noise(p*.75);
      float mottled=.68*patchNoise+.32*chips;
      float wear=noise(p*vec2(7.,.043));
      float aa=length(fwidth(p));
      float grit=mix(noise(p*116.),.5,smoothstep(.012,.07,aa));
      float fines=mix(hash(floor(p*56.)),.5,smoothstep(.017,.078,aa));
      float treads=bar(abs(mod(x,lane)-lane*.5)-.819,.166);
      float dusk=1.-smoothstep(3340.,3500.,s)*(1.-smoothstep(3930.,3990.,s));
      float roadlight=.76+.34*sin(s*.028)+.18*sin(s*.049);
      float steel=rail+bridge*.29;
      vec3 stone=mix(vec3(.052,.056,.06),vec3(.052,.064,.084),steel);
      vec3 c=stone*(.14+.44*wear+.33*mottled+.76*salt+.23*chips);
      float line=bar(mod(x+lane*.5,lane)-lane*.5,.072);
      float center=bar(r-.113,.047)*(1.-fold);
      float dashed=step(6.35,mod(s,10.))*(1.-fold)*(1.-rail)*line*step(.3,r);
      float edge=bar(r-(14.-2.*smoothstep(2030.,2220.,s)-1.7*smoothstep(3310.,3490.,s)+1.45*smoothstep(3920.,4070.,s)+2.*smoothstep(5270.,5490.,s))+.58,.106);
      float joints=bar(mod(s+.035*noise(p),12.)-6.,.032);
      float crack=bar(mod(x+.13*noise(p*.65)+.03*chips+1.4,6.72)-3.36,.012);
      c*=1.-.29*treads-.63*joints-.33*crack;
      float stain=smoothstep(.19,.64,mottled*.423+chips*.19+salt*.428);
      c+=mix(vec3(.68,.72,.71)*max(edge,dashed),vec3(.839,.461,.076),center)*(.28+.57*stain);
      float slit=bar(mod(x+.085,.17)-.085,.029);
      float tie=bar(mod(s+.193,.386)-.193,.037);
      c=mix(c,c*(.28+.58*slit+.46*tie)+vec3(.038,.024,.014),rail);
      float wet=smoothstep(.448,.64,noise(p*vec2(.45,.118))+.29*(chips-.5)+.064*(grit-.5));
      float bond=bar(mod(s+.09,32.)-2.,.112)*bridge;
      float tooth=step(.5,fract(x*7.8))*.069;
      float jointLine=bar(mod(s+.09+tooth,32.)-2.03,.023)*bridge;
      float studs=bar(mod(x,.316)-.158,.017)*bar(abs(mod(s+.09,32.)-2.)-.076,.017);
      float repair=bar(mod(x+.071*noise(p*3.1)+.14*chips,5.11)-2.47,.84)*
          bar(mod(s+.36*noise(p*1.4)+.34*chips,26.37)-8.,2.74);
      c*=.98-.183*repair+.24*(grit-.5)+.28*(fines-.5);
      c=mix(c,vec3(.093,.098,.102)*(.74+.51*salt),bond);
      c+=vec3(.189,.153,.085)*studs*bridge;
      c*=1.-.8*jointLine;
      #ifdef BRIDGE_LAB
        float coat=smoothstep(58.35,91.,s)*(1.-smoothstep(550.,600.,s));
        float grating=bar(mod(s,.29)-.145,.049);
        vec3 faceN=normalize(cross(dFdx(worldP),dFdy(worldP)));
        vec4 coated=vec4(c,.82);
        if(coat>0.){
          coated=coatRoad(c,faceN,normalize(cameraPosition-worldP),grating,aa,lane,
                          chips,salt,wear,max(center,max(edge,dashed)),bond,getShadowMask());
          if(coat>=1.){
            gl_FragColor=coated;
            #include <fog_fragment>
            return;
          }
        }
      #endif
      c+=vec3(.032,.038,.046)*wet*(.59+wear)*(.42+1.26*bar(x-3.,2.4));
      c*=.65+.39*dusk;
      c+=vec3(.31,.041,.018)*(1.-dusk)*wet*(.31+.61*sin(x*1.7)*sin(x*1.7));
      // Trestle occlusion falls off across a structural span. Metallic
      // reflection is computed against the same sun vector as the skyline.
      vec3 viewDir=normalize(worldP-cameraPosition);
      vec3 normal=normalize(cross(dFdx(worldP),dFdy(worldP)));
      normal=normalize(normal+vec3(wear-.5,0.,chips-.5)*(.051+.035*salt));
      vec3 R=reflect(viewDir,normal),sun=normalize(vec3(.34,.22,-1.));
      float spec=clamp(dot(R,sun),0.,1.);
      float fres=pow(clamp(1.+dot(viewDir,normal),0.,1.),3.);
      float girders=smoothstep(324.,337.,s)*(1.-smoothstep(1463.,1470.,s));
      // The river viaduct occupies only the left half. The curb lane and
      // truck approaches on the right are open to the setting sun.
      float riverStreet=roof*smoothstep(2056.,2066.,s)*(1.-smoothstep(2460.,2480.,s));
      float under=max(roof*girders,riverStreet*(1.-smoothstep(-2.1,2.7,x)));
      float beamShade=bar(mod(s+3.53*x,26.)-13.,.64);
      float catenary=bar(mod(s-.34*x,10.68)-5.34,.097);
      float lamp=smoothstep(.27,.93,cos((s-1.15)*.49+sin(x*.18)));
      float bleed=mix(.21,.93,bar(mod(s+x*.71,9.6)-4.8,1.08));
      float roadside=1.-.46*smoothstep(.76,1.,r/mix(14.,11.75,smoothstep(2060.,2280.,s)));
      float shade=(1.-.56*under)*(1.-bridge*(.15*catenary+.37*beamShade)*girders);
      c*=shade*(.78+.25*roadlight)*roadside;
      c+=vec3(.088,.102,.121)*fres*(.48+.35*wet)*(.22+.71*shade);
      c+=vec3(.83,.415,.194)*(.35*pow(spec,29.)+1.71*pow(spec,164.))*wet*fres*
        (1.-.89*under)*(.37+.64*salt);
      c+=vec3(.56,.256,.093)*under*bleed*(.16+.18*wet)*smoothstep(-14.,11.,x);
      c+=vec3(.121,.19,.238)*lamp*under*wet*(.37+fres);
      if(riverStreet>0.){
        float junction=min(abs(s-2170.),abs(s-2394.));
        float cobble=bar(abs(mod(x+.27,1.31)-.655)-.21,.159)*bar(junction-11.36,1.65);
        float crossing=bar(junction-14.71,.23)*step(.15,x);
        float fade=.29+.43*salt+.27*wear;
        c+=riverStreet*fade*(cobble+crossing)*vec3(.53,.465,.348);
        float rut=bar(x-4.8+.17*noise(p*.54),2.1);
        float patchWet=smoothstep(.49,.72,.67*noise(p*vec2(.48,.72))+.27*salt+.11*rut);
        float roadSky=(.28+.72*max(0.,sin(s*.34+x*.58)))*smoothstep(-4.,1.9,x);
        c+=riverStreet*patchWet*vec3(.26,.27,.26)*roadSky*(.34+fres);
      }
      // Forged drainage slots at the outer curb and worn plate seams.
      float gutter=bar(mod(s,.29)-.145,.049)*bar(r-13.28,.155)*bridge;
      c*=1.-gutter*.68;
      c+=vec3(.36,.233,.094)*bar(abs(mod(x+3.5,7.)-3.5)-.35,.091)*fold*(.32+.52*stain);
      float vis=getShadowMask();
      float distanceToEye=length(worldP-cameraPosition);
      float localFade=1.-smoothstep(28.,56.,distanceToEye);
      c*=mix(1.,.5+.5*vis,localFade*(1.-.51*under));
      // A damp road elongates the twin tail lights toward the viewer. Depth
      // falloff separates silhouettes above and below the deck.
      if(distanceToEye<95.){
        float trail=0.;
        for(int j=0;j<6;j++){
          vec4 lamp=tails[j];
          float dz=lamp.y-s;
          float dx=abs(x-lamp.x+.085*(salt-.5));
          float d=abs(dx-.686);
          float h=abs(lamp.z-worldP.y);
          float w=.106+.097*abs(dz);
          trail+=lamp.w*exp(-d*d/(w*w)-abs(dz)*.51-h*1.62)*smoothstep(-.6,.5,dz);
        }
        c+=vec3(1.39,.045,.012)*trail*(.16+.84*wet)*(.32+.79*salt);
      }
      gl_FragColor=vec4(c,1.);
      #ifdef BRIDGE_LAB
        if(coat>0.){
          gl_FragColor.rgb=mix(c,coated.rgb,coat);
          gl_FragColor.a=mix(.82,coated.a,coat);
        }
      #endif
      #include <fog_fragment>
    }`
  })
}

export function makeRoad(parent,track){
  const mat=pavement(),root=node(parent),regions=[]
  const rd=randomStream(337),{at,angle,width,pose}=track
  const steel=0x586169,shadow=0x262c34,chalk=0xc6c7bd,yellow=0xf7a326,ice=0x83e6ff
  const tiles=Array.from({length:42},(_,j)=>{
    const g=node(root),b=kit(g)
    regions.push([j*144+72,g])
    // Keep upper slabs in their own small instanced batches so the
    // large hardware batches cannot disable their casting by count.
    const slab=sample&&j<6?kit(g):null
    return {g,b,slab}
  })
  const area=s=>tiles[Math.floor(s/144)]
  const V=(s,x,h)=>at(s,x,h).toArray()
  const barrier=parapets(track,area)
  // Each strip shares the exact track edges used by wheel contact. The
  // winding on curved strips follows the centre line, including both forks.
  const wrecks=breaks.map(b=>{
    const group=pose(node(root),b.s)
    group.updateMatrixWorld()
    return {...b,group,age:-1}
  })
  const strips=new Map()
  function face(s,z,x1,x2,r1,r2,parent,lo=0,hi=0){
    let g=strips.get(parent)
    if(!g){g={points:[],uv:[],indices:[],roof:[]};strips.set(parent,g)}
    const base=g.points.length/3
    for(const [d,x,y] of [[s,x1,lo],[s,x2,lo],[z,r1,hi],[z,r2,hi]]){
      const v=at(d,x,y)
      if(parent.userData.local)parent.worldToLocal(v)
      g.points.push(v.x,v.y,v.z);g.uv.push(x,d);g.roof.push(Math.max(0,Math.min(1,-y/8.9)))
    }
    g.indices.push(base,base+1,base+2,base+2,base+1,base+3)
  }
  for(const w of wrecks)w.group.userData.local=true
  function finishStrip(parent){
    const {points,indices,uv,roof}=strips.get(parent)
    strips.delete(parent)
    const geo=new T.BufferGeometry()
    geo.setIndex(indices)
    geo.setAttribute('position',new T.Float32BufferAttribute(points,3))
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
    geo.setAttribute('deckDepth',new T.Float32BufferAttribute(roof,1))
    const lane=new T.Mesh(geo,mat)
    lane.receiveShadow=true
    parent.add(lane)
  }
  const cuts=[...railBends.map(p=>p.from),58.35,145,330,1470,1590,1702,1747,1940,2060,2480,2580,5369,5420,5960,
    2162,2178,2386,2402,...gates.flatMap(g=>[g.s,g.end]),...breaks.flatMap(w=>[w.s,w.end])]
  for(let s=60;s<5960;s+=3)cuts.push(s)
  const marks=[...new Set(cuts)].sort((a,b)=>a-b)
  function edge(b,s,e,left,right,y,u,sign,low,divider=false,point=V,heading=angle){
    const wall=(h,size,c,power=0)=>b.beam(c,point(s,left,y+h),point(e,right,u+h),size,power)
    const mid=(s+e)/2,x=(left+right)/2,h=(u+y)/2
    const tall=mid<2580||mid>3940&&mid<5420
    if(!divider&&low&&[2170,2394].some(v=>Math.abs(mid-v)<8))return
    if(mid<2580&&point===V)return barrier.section(b,s,e,left,right,y,u,sign,low,divider)
    wall(.326,divider?.535:.622,tall?0x575658:0x837867)
    wall(.661,.137,0x95938a)
    if(tall&&!divider){
      wall(1.041,.127,0xad9f8a)
      if(s%6===0)b.box(steel,...point(s,left,y+.62),.182,1.11,.202,0,-heading(s))
      if(s%6===0&&!low&&mid>2580){
        b.beam(steel,point(s,left,y-1.58),point(e,right,u+.33),.171)
      }
    }
    if(e-s>2.2&&s%6===0){
      const ink=(s%12===0)!==divider?0xb53f25:0xd8d2bf
      b.box(ink,...point(mid,x-sign*.315,h+.385),.081,.24,1.61,0,-heading(mid))
      b.box(divider?yellow:0xffc878,...point(mid,x-sign*.364,h+.548),.079,.065,.661,0,-heading(mid),0,1.69)
    }
    if(s%36===0&&!low&&!divider&&!(mid>3930&&mid<5420)){
      const p=(dx,h)=>point(s,left+sign*dx,y+h)
      b.cyl(steel,...p(0,4.9),.086,9.8)
      b.cyl(shadow,...p(0,1.38),.143,2.76)
      b.beam(steel,p(0,9.75),p(-1.8,10.34),.124)
      b.beam(steel,p(0,9.19),p(-1.17,10.11),.064)
      b.box(0x45464a,...p(-2.31,10.41),1.42,.22,.487,0,-heading(s))
      b.box(0xffe6b4,...p(-2.34,10.276),1.21,.067,.376,0,-heading(s),0,5.3)
    }
  }
  function permanent(s,e,l,r,ll,rr,level=0,guardL=1,guardR=1,panel=null){
    const m=(s+e)*.5,{b,g,slab}=panel||area(m)
    const lo=panel?panel.raise(s):deckHeight(s,level),hi=panel?panel.raise(e):deckHeight(e,level)
    face(s,e,l,r,ll,rr,g,lo,hi)
    const w=(r+rr-l-ll)*.5
    const slope=(track.height(e)+hi-track.height(s)-lo)/(e-s)
    const x=(l+r+ll+rr)*.25,arc=angle(e)-angle(s)
    const bed=(!level&&slab)||b
    bed.box(level?0x332e2e:0x3d3838,...V(m,x,(lo+hi)*.5-.493),
      w+.05,.81,(e-s-.5*arc*(r+l)+.5*Math.abs(arc)*w+.098)*Math.hypot(1,slope),
      Math.atan(slope),-angle(m))
    if(guardL)edge(b,s,e,l,ll,lo,hi,-1,level,guardL===2)
    if(guardR)edge(b,s,e,r,rr,lo,hi,1,level,guardR===2)
  }
  for(let i=0;i<marks.length-1;i++){
    const s=marks[i],e=marks[i+1],m=(s+e)*.5
    const w=width(s),d=width(e),{g,b}=area(m)
    if(m>=1590&&m<1747||m>=5369&&m<5420)continue
    const hit=wrecks.find(a=>m>=a.s&&m<a.end)
    const ramp=gates.find(a=>m>=a.s&&m<a.end)
    if(ramp){
      permanent(s,e,-w,ramp.x,-d,ramp.x,0,1,2)
      if(ramp.x>0)permanent(s,e,-w,ramp.x,-d,ramp.x,1,1,2)
      continue
    }
    if(m>=145&&m<330||m>=1470&&m<1590||m>=2480&&m<2580){
      permanent(s,e,-w,0,-d,0,0,1,2)
      permanent(s,e,0,w,0,d,1,2,1)
      continue
    }
    if(m>=330&&m<1470||m>=2060&&m<2480)permanent(s,e,-w,w,-d,d,1)
    if(m>=2060&&m<2480){
      permanent(s,e,-w,0,-d,0,0,1,1)
      continue
    }
    const hinge=m>4200&&railBends.find(p=>m>=p.from&&m<p.s)
    if(hinge){
      // Only the unaffected half is stationary. The missing half, including
      // its concrete bed and outer railing, is built as a single leaf below.
      if(hinge.side<0)permanent(s,e,0,w,0,d,0,0,1)
      else permanent(s,e,-w,0,-d,0,0,1,0)
      continue
    }
    if(hit){
      const low=hit.side===1?0:hit.side===-1?-w:-4.5,high=hit.side===1?w:hit.side===-1?0:4.5
      if(low>-w)permanent(s,e,-w,low,-d,low,0,1,0)
      if(high<w)permanent(s,e,high,w,high,d,0,0,1)
      if(hit.s!==3110)face(s,e,low,high,low,high,hit.group)
    }else permanent(s,e,-w,w,-d,d)
  }
  // A double corrugated guard closes the unused mouth of each moving leaf.
  // The right-hand lane on the other level remains open to the transfer.
  for(const {start,end,level,edge:x} of approachGuards){
    for(let s=start;s<end;s+=2){
      const e=Math.min(end,s+2),b=area(s).b
      const P=(a,y,d=0)=>V(a,x(a)+d,deckHeight(a,level)+y)
      b.beam(steel,P(s,.39),P(s,.81),.173)
      b.beam(0x544e49,P(s,.025),P(s,.456),.204)
      b.beam(0x353537,P(s,.145),P(e,.145),.3)
      for(const [h,d,c,w] of [[.337,-.11,0x595455,.172],[.43,-.186,0xa49b8b,.124],
        [.533,-.124,0x6f6963,.138],[.62,-.19,0xb0aba2,.126],[.718,-.113,0x908980,.117]]){
        b.beam(c,P(s,h,d),P(e,h,d),w)
      }
      b.cyl(0xddddcb,...P(s,.54,-.22),.041,.073,0,0,Math.PI/2)
      const a=-angle(s)-Math.atan2(x(e)-x(s),e-s)
      if((end-s)%6===0){
        b.box(0x29292c,...P(s,.91),.282,.638,.116,0,a)
        b.box(0xe87921,...P(s,1.111),.213,.137,.128,0,a,0,1.87)
        b.box(0xffebc4,...P(s,.913),.213,.113,.128,0,a,0,1.18)
      }
    }
  }
  barrier.finish()
  for(const parent of strips.keys())finishStrip(parent)
  for(const w of wrecks){
    if(w.s===3110)continue
    const b=kit(w.group),span=w.end-w.s,wd=width(w.s)
    const pt=(s,x,y)=>w.group.worldToLocal(at(s,x,y)).toArray()
    for(let k=0;k<8;k++){
      const x=(k+.5)/8*wd*w.side
      // Beam depth is the local Z scale before the kit aligns its Y axis
      // with the road. Keep the soffit below the unbroken asphalt.
      b.beam(steel,pt(w.s,x,-.48),pt(w.end,x,-.48),wd/8+.01,0,.72)
      b.beam(0x353539,pt(w.s,x,-1.05),pt(w.end,x,-1.05),.43)
      for(let j=0;j<9;j++){
        const u=w.s+j*span/9
        b.beam(0x634934,pt(u,x,-.93),pt(u+3,x+.53,-1.43),.18)
      }
    }
    for(let i=0;i<39;i++){
      const x=(i+.37)*wd*w.side/39
      const side=i%2?w.s:w.end,sign=i%2?1:-1
      b.rod(0x875336,pt(side,x,-.66),pt(side-sign*(.34+2*rd()),x+rd()*.63,-.45-rd()*.81),.044)
    }
    if(w.s>4000){
      // Even the falling sections carry their original steelwork. No hole
      // in the running rails gives away an impact before the event begins.
      for(let s=w.s;s<w.end;){
        const e=Math.min(w.end,(Math.floor(s/3)+1)*3)
        const yaw=u=>angle(u)-angle(w.s)
        edge(b,s,e,w.side*width(s),w.side*width(e),0,0,w.side,0,false,pt,yaw)
        rail(b,s,e,w.side,false,pt,yaw)
        s=e
      }
    }
    b.finish()
  }
  // Each cut is a shared station for the railheads, ties, cables and
  // concrete bed. Local transforms are used for the sections that break off.
  function rail(b,s,z,side,low,point=V,heading=angle,grade=0){
    const center=low?-9:5.85*side,depth=low?-8.9:0
    const line=(dx,h,w,c,p=0)=>b.beam(c,point(s,center+dx,depth+h),point(z,center+dx,depth+h),w,p)
    for(const j of [-1,1]){
      line(j*.843,.056,.152,0x433832)
      line(j*.843,.139,.069,0xbcafa2,.764)
      line(j*1.19,.047,.069,0x3c3028)
    }
    for(let u=s+.27;u<z;u+=1){
      b.box(0x65503d,...point(u,center,depth+.013),3.42,.071,.213,grade,-heading(u))
      for(const j of [-1,1])b.box(steel,...point(u,center+j*.84,depth+.09),.489,.112,.265,grade,-heading(u))
    }
    if(low)return
    const x=width(s)*side
    if(s%18===0){
      for(const h of [4.44,5.49])b.box(shadow,...point(s,x,h),1.86,.132,.203,0,-heading(s))
      b.box(0x5e4941,...point(s,x,2.91),.28,5.94,.28,0,-heading(s))
      b.beam(0x453d3b,point(s,x,3.78),point(s,x-side*.94,4.42),.09)
    }
    for(const k of [-.59,.66])b.beam(0x242328,point(s,x+k,5.55),point(z,side*width(z)+k,5.55),.036)
  }
  for(let i=0;i<marks.length-1;i++){
    const s=marks[i],z=marks[i+1],m=(s+z)*.5,low=s<1470
    if(s<330||!low&&s<3942||s>=5369)continue
    const {b}=area(s)
    if(low){rail(b,s,z,-1,true);continue}
    const gap=wrecks.find(w=>m>=w.s&&m<w.end)||railBends.find(p=>m>=p.from&&m<p.s)
    for(const side of [-1,1])if(gap?.side!==side)rail(b,s,z,side,false)
  }
  const bendingRails=railBends.map(part=>{
    const side=part.side,w=wrecks.find(q=>q.s===part.s)
    const lift=articulate(root,(g,phase)=>{
      const b=kit(g),raise=s=>phase*bendShape(part,s),panel={b,g,raise}
      const P=(s,x,h)=>V(s,x,h+raise(s))
      for(let s=part.from;s<part.s;s++){
        const z=s+1
        if(side<0)permanent(s,z,-width(s),0,-width(z),0,0,1,0,panel)
        else permanent(s,z,0,width(s),0,width(z),0,0,1,panel)
        rail(b,s,z,side,false,P,angle,Math.atan(raise(z)-raise(s)))
        // Exposed side of the lifting bed: return flange, rail web and
        // sole plates at the sleepers. This edge tears away from x=0.
        b.beam(0x694431,P(s,side*.23,-.63),P(z,side*.23,-.63),.281)
        b.beam(steel,P(s,side*.23,-.87),P(z,side*.23,-.87),.095)
        if(s%3===0)b.beam(0x403b39,P(s,side*.21,-.81),P(s,side*(width(s)-.18),-.81),.286)
      }
      b.finish()
      finishStrip(g)
    })
    return (s,game)=>{
      const age=game?.events?.find(e=>e.s===part.s)?.age??w.age
      lift(s>part.s-1000&&s<part.s+138,railLift(age))
    }
  })
  const bridge=spanStructure(root,track,area,wrecks)
  const moving=movingLeaves(root,track,mat)
  // Portal signs face the local road axis. Letters are individually extruded.
  function portal(s,text,ink,dir=0){
    const p=pose(node(area(s).g),s),b=kit(p),w=width(s)
    for(const k of [-1,1]){
      for(const dx of [0,.57])b.box(steel,(w+.71)*k,5.33,dx,.207,10.74,.193)
      b.box(shadow,0,10+k*1.52,0,2*w+2,.26,.55)
      for(let j=0;j<12;j++)b.beam(steel,[(j/6-1)*w,8.6,.03],[(j/6-1)*w+k*w/12,11.49,.03],.114)
    }
    b.box(0x101f25,0,10,.366,20,3.37,.3)
    b.text(text,0,10,.56,1.39,ink,2.04,.091,.034)
    if(dir!==0)for(const side of [-1,1])for(let j=0;j<2;j++)for(const k of [-1,1]){
      b.box(ink,side*7.81+j*1.04-dir*.36,10+k*.53,.633,1.617,.244,.148,0,0,-k*dir*.699,3.2)
    }
    b.finish()
  }
  for(const [s,text,c,dir] of [[742,'EAST RIVER',ice],[1107,'MANHATTAN',ice],
    [2900,'CANAL ST',yellow],[3340,'CHINATOWN',ice],[3677,'MOTT ST',ice],[4034,'UPTOWN',ice],[4215,'7 AVE',ice],[5017,'CENTRAL PARK',ice]])portal(s,text,c,dir)
  function guide(s,signs,depth=0,col=0x164936){
    const g=pose(node(area(s).g),s,0,depth),b=kit(g)
    for(const sign of [-1,1]){
      const x=(width(s)+.82)*sign
      for(const y of [5.43])b.cyl(steel,x,y,0,.17,10.89)
      for(const v of [7.29,10.7])b.beam(steel,[x,v,0],[-x,v,0],.237)
      for(let i=0;i<6;i++)b.beam(steel,[i*2.43*sign,7.31,0],[(i+1)*2.43*sign,10.72,0],.109)
    }
    for(const [idx,text] of signs.entries()){
      const dir=idx===0?-1:1,x=dir*6.58
      b.box(0xcfd6c9,x,8.94,.214,11.24,3.99,.38)
      b.box(col,x,8.94,.437,10.99,3.79,.115)
      b.text(text,x,9.56,.539,1.03,0xe2ede2,1.14,.069,.026)
      for(const j of [-1,1])b.beam(0xe2ede2,[x+dir*1.72,8.66,.54],[x+dir*1.28+j*.62,7.941+j*dir*.317,.54],.143,1.56)
      b.beam(0xe2ede2,[x+dir*.38,7.49,.54],[x+dir*1.72,8.66,.54],.143,1.41)
      b.box(0xf3b646,x-2.2*dir,7.95,.54,2.62,.72,.12)
      b.text('EXIT',x-2.2*dir,7.95,.63,.448,shadow,.8,.06,.015)
      for(let j=-1;j<=1;j++){
        b.box(steel,x+j*3.18,6.97,1.08,.19,.19,1.86)
        b.box(0xffd090,x+j*3.18,7.11,1.9,1.86,.12,.408,-.31,0,0,2.18)
      }
    }
    b.finish()
  }
  guide(111,['UPPER','LOWER'])
  guide(1519,['CENTRAL','FDR DRIVE'])
  guide(riverGuide,['UPPER','RIVER RD'])
  for(const {b,slab,g} of tiles){
    b.finish()
    if(slab){
      // Cast from the underside of solid concrete, not the double-sided
      // asphalt skin that receives it. This prevents coplanar acne.
      const start=g.children.length
      slab.finish()
      for(let i=start;i<g.children.length;i++){
        const mesh=g.children[i]
        mesh.castShadow=true
        mesh.material.shadowSide=T.BackSide
      }
    }
  }
  return {wrecks,material:mat,align(){},update(s,t=0,game){
    for(const [start,g] of regions)g.visible=start>=s-239&&start<s+1020
    if(game){
      if(sample){
        const car=game.player
        mat.uniforms.rear.value.forEach((point,j)=>{
          point.set(j?.64:-.64,.71,2.385,1)
          const q=new T.Vector3(point.x,point.y,point.z).applyQuaternion(car.rotation).add(car.position)
          point.set(q.x,q.y,q.z,game.blockAge?0:.53+car.brake*3.9)
        })
      }
      const lights=mat.uniforms.tails.value
      let i=0
      for(const c of game.field)if(!c.out&&c.s>s-9&&c.s<s+87){
        lights[i++].set(c.x,c.s-2.19,c.position.y,.21+.82*c.brake)
        if(i>=lights.length)break
      }
      while(i<lights.length)lights[i++].w=0
    }
    bridge(s,t)
    moving(s,game)
    for(const lift of bendingRails)lift(s,game)
    for(const w of wrecks){
      const age=Math.max(0,w.age)
      w.group.visible=w.s!==3110&&age<3.2&&w.s>s-171&&w.s<s+998
      w.group.rotation.x=-Math.min(1.49,age*age*1.98)
      w.group.rotation.z=w.side*Math.min(.49,age*.44)
      w.group.position.y=track.height(w.s)-Math.min(55,age*age*6)
    }
  }}
}
