import * as T from 'three';
import {randomStream, SplatBuilder} from './gaussian.js';

const {abs,cos,sin,min,max,pow,sqrt,exp}=Math;
const sat=x=>max(0,min(1,x));
const ramp=x=>sat(x)**2*(3-2*sat(x));
const bell=x=>exp(-x*x);

// The two local surface attributes store sky visibility and snow retention.
// Erosion and ambient occlusion stay locked to the actual geometry at any angle.
function alpineMaterial(uniforms,shared,out,worldVertex){
  return new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,vertexShader:worldVertex,
    fragmentShader:shared+`
      varying vec2 st;
      varying vec3 p,n;
      vec3 stoneNoise(vec3 q,vec3 w){
        return texture2D(grain,q.xy).rgb*w.z+texture2D(grain,q.zy).rgb*w.x+texture2D(grain,q.xz).rgb*w.y;
      }
      void main(){
        vec3 eye=normalize(cameraPosition-p);
        vec3 N=normalize(n)*sign(dot(n,eye));
        vec3 face=normalize(cross(dFdx(p),dFdy(p)));
        vec3 W=abs(N);W*=W*W;W/=max(.001,W.x+W.y+W.z);
        vec3 q=p+vec3(.11*p.y,.093*p.x-.227*p.z,.07*p.x);
        vec3 cliff=stoneNoise(q*vec3(.0047,.00291,.0047),W);
        vec3 strata=stoneNoise(q*vec3(.019,.044,.023)+cliff*.116,W);
        vec3 seam=stoneNoise(q*vec3(.137,.291,.138)+strata*.034,W);
        vec3 shard=texture2D(grain,q.xy*.71+q.zy*1.13).rgb;
        float fissure=texture2D(grain,vec2(q.y+.38*strata.x+.84*cliff.z,q.z+.3*q.x)*vec2(.156,.041)).b;
        float gully=texture2D(grain,vec2(q.z+.27*q.x+.113*q.y,q.y)*vec2(.016,.0029)+cliff.xy*.036).b;
        float iceLoad=.38*(cliff.r-.47)+.33*(strata.r-.49)+.51*(gully-.46)+.22*(seam.g-.47);
        float grade=mix(N.y,face.y,.27);
        float slip=.11*smoothstep(.19,.75,grade);
        float snow=smoothstep(.39,.611,grade*(1.-slip)+.24*(fissure-.5)+iceLoad*1.36+st.y);
        snow*=smoothstep(.011,.32,.44+st.y);
        float old=smoothstep(-.61,-.22,st.y);
        float band=.52*strata.r+.24*cliff.b+.24*seam.x;
        float fracture=smoothstep(.15,.51,fissure);
        float glitter=pow(max(0.,shard.b),11.);
        float ao=mix(.42,1.,st.x)*mix(.74,1.,fracture);
        vec3 cool=mix(vec3(.026,.035,.051),vec3(.156,.164,.183),band);
        vec3 warm=mix(vec3(.106,.044,.041),vec3(.57,.266,.137),band);
        vec3 rock=mix(warm,cool,old);
        rock*=.46+strata.g*.51+shard.x*.23+seam.z*.29;
        vec3 vein=vec3(.061,.12,.197)*smoothstep(.58,.81,cliff.b+.051*seam.b)*storm;
        vec3 frost=mix(vec3(.33,.504,.721),vec3(.836,.911,1.),.38+.62*fracture);
        frost*=.89+.24*shard.r+.21*glitter;
        vec3 albedo=mix(rock+vein,frost,snow);
        vec3 rough=(strata-.5)*.344+(seam-.5)*.327+(shard-.5)*.226;
        vec3 normal=normalize(mix(N,face,mix(.41,.09,snow))+rough*(1.-.79*snow));
        vec3 k=normalize(vec3(-.135,.64,-.77));
        float key=max(0.,dot(normal,k));
        float hemi=.54+.426*normal.y;
        float back=pow(max(0.,dot(eye,reflect(-k,normal))),24.);
        float rim=pow(1.-clamp(dot(normal,eye),0.,1.),3.);
        float skyAO=smoothstep(.1,.98,st.x);
        vec3 sky=vec3(.193,.294,.51)*(.44+.58*hemi);
        float crossLight=max(0.,dot(normal,normalize(vec3(-.53,.49,.78))));
        vec3 day=sky+vec3(1.87,1.51,1.36)*key*(.21+.79*skyAO);
        day+=mix(vec3(.66,.43,.36),vec3(.46,.49,.54),old)*crossLight*skyAO;
        vec3 night=vec3(.081,.111,.146)*(.44+.53*hemi+key*1.1);
        vec3 c=albedo*mix(day,night,storm)*ao;
        c+=mix(vec3(.29,.279,.262),vec3(.112,.186,.274),storm)*
           (back*.82+rim*.285)*ao*(.45+snow*.124+.34*fracture);
        c+=vec3(.032,.064,.093)*storm*max(0.,dot(normal,vec3(-.71,.42,.42)))*(.09+.39*skyAO);
        c+=vec3(.021,.052,.085)*snow*(1.-key)*skyAO;
        float dist=length(cameraPosition-p);
        float far=smoothstep(165.,537.,dist);
        vec3 haze=air(c,p);
        // Thin, clear air on the sunlit side. Warm, eroded ranges catch
        // the last rim of daylight behind the snow-filled basin.
        vec3 tint=mix(vec3(.069,.159,.327),vec3(.106,.263,.493),old);
        haze=mix(haze,c+tint*(.063+.394*far),(.259+.497*far)*(1.-storm)*smoothstep(53.7,54.46,clk));
        if(storm>0. && dist>59.)haze=mix(haze,skyRadiance(p-cameraPosition),storm*smoothstep(59.,171.,dist));
        gl_FragColor=vec4(haze,1.);
      `+out
  });
}

// Indexed cross sections. Measure how much of the local hemisphere is blocked
// at three different radii. This darkens the roots of ribs and deep ice gullies.
function patch(root,material,label,sx,sy,point){
  const pitch=sy+1,count=pitch*(sx+1);
  const p=new Float32Array(count*3),attr=new Float32Array(count*2);
  const idx=new (count>65535?Uint32Array:Uint16Array)(sx*sy*6);
  let k=0;
  for(let i=0;i<=sx;i++)for(let j=0;j<=sy;j++){
    const h=pitch*i+j;
    const [x,y,z,hold]=point(i/sx,j/sy);
    p[3*h]=x;p[3*h+1]=y;p[3*h+2]=z;attr[2*h+1]=hold;
    if(i*j){
      idx[k++]=h;idx[k++]=h-pitch;idx[k++]=h-1;
      idx[k++]=h-pitch;idx[k++]=h-pitch-1;idx[k++]=h-1;
    }
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.BufferAttribute(p,3));
  g.setIndex(new T.BufferAttribute(idx,1));
  g.computeVertexNormals();
  const normals=g.attributes.normal.array;
  const offsets=[-pitch,pitch,-1,1,-4*pitch,4*pitch,-4,4,-12*pitch,12*pitch,-12,12];
  for(let i=0;i<count;i++){
    const j=3*i;
    let out=0;
    for(const offset of offsets){
      const b=j+3*offset;
      if(b<0||b>=p.length||(abs(offset)<pitch&&Math.floor(i/pitch)!==Math.floor((i+offset)/pitch)))continue;
      const x=p[b]-p[j],y=p[b+1]-p[j+1],z=p[b+2]-p[j+2];
      out+=max(0,(x*normals[j]+y*normals[j+1]+z*normals[j+2])/sqrt(x*x+y*y+z*z+.001));
    }
    attr[i*2]=sat(1.07-.216*out);
  }
  g.setAttribute('uv',new T.BufferAttribute(attr,2));
  const body=new T.Mesh(g,material);
  body.name='Alpine · '+label;
  root.add(body);
}

export function buildAlpine({scene,uniforms,shared,out,worldVertex,noise,batch,tick}){
  const rock=alpineMaterial(uniforms,shared,out,worldVertex);
  const rnd=randomStream(38563);
  const N=(a,b)=>noise(a,b)-.5;
  const ridge=(x,y)=>.24-abs(N(x,y));
  const crest=z=>{
    const d=z+580;
    const lip=3.61*N(z*.192,91)+1.19*N(z*.521,46);
    const tooth=4.29*ridge(z*.089,41)+8.37*ridge(z*.047,71);
    const rise=max(0,d);
    return 255.31-rise*(.68+.0059*rise)-abs(d)*.061+lip+tooth-5.48*bell((z+564)/6);
  };
  function wall(y,z){
    const local=ramp(abs(z+610)/6.2+abs(y-213)/10.4);
    const level=y-.162*z+2.84*N(z*.032,y*.024);
    const run=z+.103*y+3.59*N(z*.043,y*.036);
    const strata=1.36*ridge(level*.69,run*.099)+2.13*ridge(level*.27,run*.105);
    const flakes=1.09*ridge(z*1.21,y*.67)+.49*N(z*3.21,y*2.144);
    const spurs=12.1*ridge(run*.047,y*.015)+5.7*ridge(run*.154,y*.043)+2.01*ridge(run*.394,y*.081);
    const rib=28*ridge(run*.031+level*.004,level*.013)+7.1*ridge(run*.312,level*.14);
    const outcrop=10.9*N(level*.038,run*.038)+spurs+rib*.67;
    // Projecting buttress below the crest, with an ice chute on its right.
    const skirt=ramp((z+614)/37)*ramp((-z-523)/32);
    const toe=skirt*min(53,max(0,215-y)*(.82+.249*N(run*.061,level*.049)));
    const step=2.47-(y-213)*.305+max(0,y-224)*.906;
    const bevel=max(0,z+580)*.561+min(36,max(0,-z-610)*1.61)+max(0,-z-646)*.22;
    const lip=3.12*bell((y-218)/3.83)*bell((z+572)/26);
    const raw=step+bevel-toe-outcrop*local-lip-(strata+flakes)*(.41+.64*local);
    // Narrow climbing saddle. Keep the inner wall continuous by the ropes.
    const clear=ramp((y-190)/21)*ramp((z+633)/18)*ramp((-z-509)/31);
    const rockFace=-1.29-.28*strata-.35*flakes-.62*ridge(run*.53,level*.146);
    const w=raw-rockFace;
    return raw+clear*.5*(sqrt(w*w+2.4)-w);
  }

  patch(scene,rock,'summit, ice chute and climbing saddle',564,259,(u,v)=>{
    const z=-747+341*u,peak=crest(z);
    const f=sat((v-.768)/.232),q=pow(f,1.43);
    let y=peak-pow(max(0,.768-v),1.586)*348;
    const x=wall(y,z)+q*196;
    const span=ramp(f*7);
    const cleft=(z+.43*x+559);
    const folds=39*ridge(x*.046,z*.011)+41*ridge(.014*x,.024*z)+16*ridge(.179*x,.118*z);
    y+=span*(folds-7.4*bell(cleft/7.7))-161*q-21*sqrt(q);
    const flume=bell((z+.2*y+525+N(x*.072,y*.067)*5.8)/2.1)*ramp((234-y)/13);
    const shelf=ramp((175-y)/41)*ramp((z+621)/101);
    const exposed=ramp((226-y)/7)*ramp((y-170)/15);
    const powder=flume*.127+shelf*.091-span*.123+N(x*.137+z*.124,y*.117)*.324-exposed*.245;
    return [x,y,z,powder];
  });

  // Offset ranges with steep inner faces and long glacial tails. Each crest
  // has independent erosion frequencies, and narrows into an arête at its top.
  const ranges=[
    [-121,-469,102,152,117,-.139,.29],
    [-241,-527,141,142,143,-.164,.25],
    [-223,-713,166,209,174,-.69,-.18],
    [-118,-808,139,149,114,-.63,.291],
    [-391,-831,171,233,177,-.68,.036],
    [-518,-745,194,234,257,-.69,-.05],
    [-58,-816,94,84,111,-.49,.32],
    [219,-551,158,182,146,-.38,.12],
    [173,-761,125,206,175,-.49,.31]
  ];
  for(let i=0;i<ranges.length;i++){
    const [x,z,w,h,d,hold,skew]=ranges[i],local=i===0;
    patch(scene,rock,'glacial ridge '+(i+1),local?247:143,local?161:95,(u,v)=>{
      const a=2*u-1,b=2*v-1;
      let Z=z+a*d,X=x+b*w+skew*d*a;
      const m=.067*X+.035*Z;
      const t=Z+10*N(X*.023,m*.14)+3.9*N(Z*.064,m*.417);
      const r=b+.097*N(m*.181,t*.022)+.037*N(t*.056,b*11);
      const round=1.02-.81*pow(abs(a),1.29)-.89*pow(abs(r),1.18);
      const rib=79*ridge(t*.023+X*.011,-.004*Z+X*.009)+37*ridge(t*.071,X*.015);
      const chip=18.47*ridge(m*2.27,t*.199)+8.07*ridge(t*.68,X*.487);
      const breakage=.76*pow(abs(a),4)+.69*pow(abs(b),3);
      const Y=h*(round-breakage)+rib+chip+N(m*.11,t*.014)*24;
      X+=9*ridge(m*.51,t*.058)+2.41*ridge(m*1.69,t*.113);
      return [X,Y,Z,hold+.161*N(X*.012,Z*.034)];
    });
  }
  // A glacial moraine wraps from the edge of the lagoon up to the first
  // piste. The low end sits below the sea and the high end laps the stairs.
  const pisteZ=(x,z)=>-sin(.637)*x+cos(.637)*(z+356);
  const shore=(x,z)=>{
    const depth=ramp((-z-194+7*N(x*.072,z*.032))/56);
    const spine=exp(-(((x+84+.136*(z+211))/81)**2));
    const slope=9+14*spine+16*ridge(x*.048,z*.024)+8*ridge(x*.13,z*.151);
    const clear=ramp((pisteZ(x,z)-101)/21);
    return depth*slope*(.31+.69*clear)-4.8+3.7*ridge(x*.392,z*.301);
  };
  patch(scene,rock,'littoral moraine',162,113,(u,v)=>{
    const z=-323+141*u,x=-246+316*v;
    const w=ramp(14*u)*ramp(7*v)*ramp((1-v)*7);
    return [x,shore(x,z)-23*(1-w),z,-.194+.31*N(x*.079,z*.029)];
  });
  const b=batch(scene);
  const trees=randomStream(1559);
  for(let j=0;j<466;j++){
    const x=-179+195*trees(),z=-284+66*trees();
    const y=shore(x,z),h=1.24+4.17*trees();
    if(y<3||pisteZ(x,z)<114)continue;
    b.add('fir',x,y+.34*h,z,.24*h,h,.24*h,0x1b282e);
    b.add('fir',x,y+.48*h,z,.211*h,.842*h,.211*h,0xdce5ec);
  }
  // Fragmented schist. Angular detached slabs deliberately follow the dip
  // of the bedrock rather than scattering independent rounded boulders.
  const plates=[],tri=[],uv=[];
  function slab(x,y,z,d,h,w,lean,twist){
    const start=plates.length/3;
    for(let v=0;v<3;v++){
      for(let j=0;j<6;j++){
        const angle=(j+.34*rnd())*Math.PI/3+twist;
        const du=cos(angle)*(.789+.361*rnd())*(v===2?.83:1);
        const dv=sin(angle)*(.792+.246*rnd());
        const yy=y+(v===0?-.83:v===1?.448:.769)*h*(.64+.592*rnd())+dv*w*lean+du*d*twist;
        const zz=z+dv*w+(v-1)*h*.124;
        const anchor=wall(yy,zz);
        plates.push((.113*x+.887*anchor)+du*d*(v===2?.583:.91)+d*(v===2?.39:.03),yy,zz);
        uv.push(v===0?.58:v===1?.74:1,v===2?.143:-.02);
        if(v){
          const a=start+6*v+j,c=start+6*v+(j+1)%6;
          tri.push(a-6,a,c,c,c-6,a-6);
        }
      }
    }
    for(let k=1;k<5;k++)tri.push(start+12,start+13+k,start+12+k,start,start+k,start+k+1);
  }
  for(let i=0;i<3986;i++){
    const close=i<1970,z=close?-623+56*rnd():-691+rnd()*247;
    const y=close?195+42*rnd():crest(z)-rnd()**1.13*104;
    const r=.03+pow(rnd(),3)*(close?.671:1.64);
    if(y>crest(z)+.14||abs(z+610)<1.92&&y<216&&y>209)continue;
    const x=wall(y,z);
    slab(x+.19*r,y,z,r*.702,r*(.231+rnd()*.738),r*(.61+rnd()*.774),.16+.379*N(z*.06,y*.05),-.031+.74*N(z*.13,y*.096));
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(plates,3));
  g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  g.setIndex(tri);g.computeVertexNormals();
  const talus=new T.Mesh(g,rock);
  talus.name='Alpine · broken schist and ice shelves';
  scene.add(talus);
  for(let i=0;i<1304;i++){
    const z=-496+rnd()*78;
    const f=rnd()*.256+.092,q=pow(f,1.43);
    const x=wall(crest(z),z)+q*196;
    const y=crest(z)-161*q-21*sqrt(q)-1.39+
      ramp(f*7)*(39*ridge(x*.046,z*.011)+41*ridge(.014*x,.024*z)+16*ridge(.179*x,.118*z)-7.4*bell((z+.43*x+559)/7.7));
    const h=.97+3.26*rnd();
    b.add('fir',x,y+h*.36,z,h*.27,h,h*.27,0x172635);
    b.add('fir',x,y+h*.479,z,h*.215,h*.897,h*.215,0xc8d5df);
  }
  b.finish();
  const mist=new SplatBuilder();
  for(let i=0;i<1325;i++){
    const x=rnd(),size=1.1+13.61*rnd()**1.97;
    const w=201+61*N(x*6,42);
    mist.add(-31-x*351,w+12*N(11*x,7)+22*rnd()-37,
      -586-rnd()*154,size*2.56,size*.41,size,[-.1,.1,.078],.621,.743,.955,.052*rnd());
  }
  const haze=mist.finish(scene);
  tick.push(t=>haze(t,ramp((t-54)/1.72)*(1-ramp((t-58.19)/.841))));
  return {wall};
}
