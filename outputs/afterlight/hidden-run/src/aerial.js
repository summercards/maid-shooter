import * as T from 'three';
import {randomStream,SplatBuilder} from './gaussian.js';
import {buildAlpine} from './alpine-relief.js';
import { createSpindrift } from './ocean-spray.js';

// The vacation planet. All geometry in metres, t in absolute edit seconds.
const TAU = Math.PI*2, {sin,cos,min,max,pow,sqrt,abs,floor,exp} = Math;
const vec = (...p)=>new T.Vector3(...p);
const clamp = n=>min(1,max(0,n));
const smooth = n=>clamp(n)**2 * (3-2*clamp(n));
const lerp = (a,b,t)=>a+(b-a)*t;

function field(random){
  const cells=Float32Array.from({length:65536},()=>random());
  const at=(x,y)=>cells[(x&255)+(y&255)*256];
  function noise(x,y){
    const i=floor(x),j=floor(y),u=smooth(x-i),v=smooth(y-j);
    return lerp(lerp(at(i,j),at(i+1,j),u),lerp(at(i,j+1),at(i+1,j+1),u),v);
  }
  function periodic(x,y,w,h){
    const u=x*w/256,v=y*h/256;
    const i=floor(u),j=floor(v),k=(i+1)%w,l=(j+1)%h;
    const cell=(a,b)=>at(a+87,b+29);
    return lerp(lerp(cell(i,j),cell(k,j),smooth(u-i)),lerp(cell(i,l),cell(k,l),smooth(u-i)),smooth(v-j));
  }
  const data=new Uint8Array(65536*4);
  for(let i=0;i<65536;i++){
    const x=i%256, y=i>>8;
    let a=0, b=0, c=0;
    for(let k=0;k<6;k++){
      const s=2**k;
      const f=periodic(x,y,s*8,s*8)-.5;
      a+=f*pow(.57,k); b+=(.25-abs(f))*pow(.68,k); c+=(periodic(x,y,min(s*64,256),s*8)-.5)*pow(.62,k);
    }
    data.set([255*clamp(.5+a*.72),255*clamp(.44+b*1.08),255*clamp(.5+c*.67),cells[i]*255],4*i);
  }
  const tex=new T.DataTexture(data,256,256);
  tex.wrapS=tex.wrapT=T.RepeatWrapping;
  tex.magFilter=T.LinearFilter;
  tex.minFilter=T.LinearMipmapLinearFilter;
  tex.generateMipmaps=tex.needsUpdate=true;
  return {noise,tex};
}



const shared=`
uniform sampler2D grain;
uniform float clk;
uniform vec3 sun;
uniform float storm;
    float fb(vec2 uv){
      vec2 u=uv*.28;
      float sum=0.;
      mat2 r=mat2(.81,.586,-.586,.81);
      for(int i=0;i<5;i++){
        sum+=texture2D(grain,u).r/(1.+pow(float(i),1.78)*1.4);
        u=r*u*2.47;
      }
      return sum*.553;
    }
    vec3 skyRadiance(vec3 dir){
      vec3 r=normalize(dir);
      float u=clamp(r.y,0.,1.), s=clamp(dot(r,sun),0.,1.);
      vec2 a=r.xy/(.4+abs(r.z))+.5;
      vec2 q=r.xz/(u+.21);
      float n=fb(q*.51+clk*.001);
      float cloud=fb(a*1.29+vec2(clk*.008,.07));
      vec3 sky=mix(vec3(.036,.252,.57),vec3(.43,.66,1.01),pow(1.-u,5.));
      float cover=smoothstep(.49,.78,.51*n+.65*cloud);
      float l=clamp(1.1-n*.72+cloud*.46,0.,1.);
      sky=mix(sky,mix(vec3(.25,.363,.559),vec3(1.16,1.28,1.49),l),cover*.81);
      sky+=(pow(s,22.)*vec3(1.24,.98,.82)+pow(s,350.)*vec3(3.,2.9,3.))*mix(.075,1.,smoothstep(55.,56.,clk));
      sky+=smoothstep(.9984,.99978,s)*vec3(21.,19.,15.)*smoothstep(55.,56.,clk)*(1.-smoothstep(58.46,58.83,clk));
      float exitStorm=smoothstep(61.65,63.55,clk);
      vec2 g=(a-.5)*(1.42-.68*exitStorm)+vec2(.5+clk*.027,.5+clk*.002);
      float front=fb(g)*.68+.49*fb(g*.49+vec2(.32,.31));
      float rim=fb(g+vec2(.021,.019));
      float band=clamp(.88-front,0.,1.);
      vec3 rain=vec3(.004,.009,.015)+vec3(.102,.13,.157)*pow(band*1.62,1.69);
      float sunshaft=pow(s,15.)*(1.-smoothstep(58.91,59.55,clk));
      vec2 rad=r.xy-sun.xy;
      float shafts=fb(vec2(atan(rad.y,rad.x)*2.,clk*.009));
      rain+=sunshaft*vec3(.97,1.07,1.22)*pow(clamp(1.09-front+rim*.15,0.,1.),3.)*(.28+shafts);
      float parting=smoothstep(.34,.66,rim-front+.36);
      rain+=vec3(.14,.19,.22)*parting*pow(s,2.);
      rain+=vec3(.023,.029,.038)*smoothstep(59.,60.47,clk)*(1.-smoothstep(61.26,62.23,clk))*
        smoothstep(-.29,.73,a.y)*pow(s,4.);
      rain+=vec3(.038,.06,.086)*max(.0,rim-cloud);
      float cloudWall=smoothstep(.17,.84,storm+(r.x+.11)*.36+front*.25);
      sky=mix(sky,rain,max(storm*.8,cloudWall*storm));
      sky*=mix(1.,.61,exitStorm);
      return sky;
    }
vec3 air(vec3 c,vec3 p){
  vec3 v=p-cameraPosition;
  float d=length(v);
  float s=max(0.,dot(normalize(v),sun));
  vec3 blue=mix(vec3(.51,.73,1.22),vec3(.018,.029,.043),storm);
  float haze=mix(.00087,.0047,storm);
  float a=1.-exp(-d*haze*smoothstep(0.,190.,d));
  c=mix(c,blue,a);
  c+=pow(s,11.)*vec3(.45,.29,.33)*(a+.05)*(1.-storm);
  float alpine=smoothstep(56.52,57.5,clk)*(1.-smoothstep(58.35,59.,clk));
  c+=alpine*pow(s,16.)*vec3(.9,.144,.071)*.6;
  // Sea fog screens the snowfields until the camera crests the surf.
  float bank=smoothstep(154.,213.,-p.z)*(1.-smoothstep(53.46,54.41,clk));
  if(bank>.001)c=mix(c,skyRadiance(v),bank*smoothstep(36.,95.,d));
  c+=vec3(.79,.44,.32)*exp(-pow(abs(clk-53.86)*4.5,2.))*pow(s,3.)*.37;
  return c;
}
`;
const out=`
#include <tonemapping_fragment>
#include <colorspace_fragment>
}
`;
function geometry(pts,ids,uv){
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(pts,3));
  if(uv)g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  g.setIndex(ids);
  g.computeVertexNormals();
  return g;
}
function grid(n,m,fn){
  const pts=[],ids=[],uv=[];
  for(let i=0;i<=n;i++)for(let j=0;j<=m;j++){
    const a=fn(i/n,j/m,i,j),k=i*(m+1)+j;
    pts.push(a[0],a[1],a[2]);
    uv.push(a[3]??i/n,a[4]??j/m);
    if(i&&j)ids.push(k,k-1,k-m-1,k-1,k-m-2,k-m-1);
  }
  return geometry(pts,ids,uv);
}
function mesh(parent,geo,mat){
  const m=new T.Mesh(geo,mat);parent.add(m);return m;
}
const worldVertex=`
varying vec3 p,n;
varying vec2 st;
void main(){
  p=(modelMatrix*vec4(position,1.)).xyz;
  n=mat3(modelMatrix)*normal;st=uv;
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}
`;

function clouds(scene,uniforms){
  // Procedural cumulus and the backlit storm front on the mountain's far side.
  const sky=mesh(scene,new T.SphereGeometry(2000,42,26),new T.ShaderMaterial({
    uniforms,side:T.BackSide,depthWrite:false,
    vertexShader:`varying vec3 dir;
    void main(){dir=position;
      gl_Position=projectionMatrix*viewMatrix*vec4(cameraPosition+position,1.);
      gl_Position.z=gl_Position.w;
    }`,
    fragmentShader:shared+`
    varying vec3 dir;
    void main(){
      vec3 sky=skyRadiance(dir);
      gl_FragColor=vec4(sky,1.);
    `+out
  }));
  sky.frustumCulled=false;sky.renderOrder=-100;
}

// Independent near/far layers let the camera run through the mist, keeping
// relative motion against the islands and the receding lee of the cliff.
function weather(scene,tick){
  const rng=randomStream(23193),sign=()=>rng()*2-1;
  const mist=new SplatBuilder(),front=new SplatBuilder();
  for(let i=0;i<89;i++){
    const base=i>41;
    const x=sign()*(base?515:225);
    const z=base?14+sign()*161:394+sign()*94;
    const y=base?-66+sign()*26:121+sign()*37;
    const size=base?37+49*rng():14+25*rng();
    for(let j=0;j<31;j++){
      const a=sign(),b=sign(),f=rng(),h=(1-a*a)*(1-b*b)*f;
      const w=size*(.11+.42*rng()**2);
      const light=(base?.51:.84)+.47*h+.22*f;
      mist.add(x+a*size*1.34,y+(h-.1)*size,z+b*size,w*1.59,w*.66,w,
        [sign()*.24,sign()*.49,sign()*.09],light,light*1.12,light*1.37,base?.23:.159);
    }
  }
  for(let i=0;i<132;i++){
    const close=i<67;
    const x=close?-32-rng()*53:sign()*72;
    const z=close?-575-rng()*57:-704-rng()*154;
    const y=close?214+sign()*39:206+sign()*34;
    const extent=close?7+rng()*21:8+rng()*27;
    for(let j=0;j<26;j++){
      const a=sign(),b=sign(),h=sign(),r=extent*(.092+rng()**2*.42);
      const light=(.006+.034*rng()*(1+h))*(close?1.2:.74);
      front.add(x+a*extent,y+h*extent*.63,z+b*extent,r*1.48,r*.88,r,
        [sign()*.37,sign(),sign()*.46],light,light*1.39,light*1.66,close?.021:.026);
    }
  }
  const sunCloud=mist.finish(scene),stormCloud=front.finish(scene);
  tick.push(t=>{
    sunCloud(t,(1-.87*smooth((t-50.24)/.45))*(1-smooth((t-51.36)/1.26)));
    stormCloud(t,smooth((t-58.59)/.69));
  });
}

function ocean(scene,uniforms,noise,tick){
  const water=new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:`
      varying vec3 p,n;
      varying vec2 st;
      uniform float clk;
      // A finite fetch wave spectrum with the deep-water gravity dispersion
      // relation. The displaced tangents drive the sea's smooth normals.
      void swell(vec2 d,float k,float A,float phase,inout vec3 tx,inout vec3 tz){
        float a=dot(position.xz,d)*k-sqrt(9.81*k)*(clk-52.)+phase;
        vec2 xy=vec2(cos(a),sin(a))*A;
        p.xz+=d*xy.x*.64;p.y+=xy.y;
        vec3 grad=vec3(-d.x*xy.y*.64,xy.x,-d.y*xy.y*.64)*k;
        tx+=d.x*grad;tz+=d.y*grad;
      }
      void main(){
        p=position;n=normal;st=uv;
        if(st.y<-.5){
          vec3 tx=vec3(1.,0.,0.),tz=vec3(0.,0.,1.);
          swell(vec2(.945,.327),.31,.28,.8,tx,tz);
          swell(vec2(.55,.835),.52,.129,1.7,tx,tz);
          swell(vec2(.86,-.51),.769,.101,.4,tx,tz);
          swell(vec2(.036,.999),1.13,.047,.64,tx,tz);
          n=normalize(cross(tz,tx));
        }
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
      }`,
    fragmentShader:shared+`
      varying vec3 p,n;
      varying vec2 st;
      void main(){
        vec3 v=cameraPosition-p;
        float d=length(v);v/=d;
        float t=clk-52.;
        float wall=clamp(st.y,0.,1.);
        float s=st.x;
        // Advection in a continuous surface coordinate across both sides of
        // the barrel. The underside runs up the face into the pitching lip.
        float flow=sin(s*3.14159)*sin((s-.55)*4.8);
        vec2 waveUV=vec2(s*5.82+t*flow*.174, p.z*.019-t*.031);
        waveUV.x+=.047*sin(p.z*.126-t*1.38+s*8.3)+.021*sin(t*1.72+p.z*.235+s*17.);
        vec2 seaUV=p.xz*.041-vec2(t*.075,t*.023);
        vec2 u=mix(seaUV,waveUV,wall);
        vec3 g=texture2D(grain,u*vec2(.29,.67)+t*.009).rgb;
        vec3 m=texture2D(grain,u*vec2(.88,1.41)+g.rb*.083+t*.018).rgb;
        vec3 w=texture2D(grain,u*vec2(2.87,4.57)+m.rb*.076-t*.037).rgb;
        vec3 h=texture2D(grain,u*vec2(9.43,13.1)+w.gr*.026+t*.061).rgb;
        vec3 N=normalize(n+vec3(.0,.000001,.0))*sign(dot(n,v));
        float chop=mix(1.14,.41,wall)+.19*smoothstep(.35,.7,g.r);
        vec3 normal=normalize(N+((m-.5)*.21+(w-.5)*.32+(h-.5)*.243)*chop);
        vec3 refl=reflect(-v,normal);
        float fresnel=.023+.977*pow(1.-clamp(dot(v,normal),0.,1.),4.7);
        float sunDot=max(0.,dot(refl,sun));
        // Broaden the sun lobe over a pixel's spectrum of wave normals.
        // A sharp point highlight flickers on subpixel ripples during the dive.
        vec3 nx=dFdx(normal),ny=dFdy(normal);
        float specFilter=1./(1.+min(3.5,21.*(dot(nx,nx)+dot(ny,ny))));
        float fire=pow(sunDot,566.*specFilter)*(8.8*specFilter)+pow(sunDot,52.)*.26+pow(sunDot,19.)*.09;
        float sunpath=pow(clamp(1.-abs(v.x+.03),0.,1.),19.);
        float lagoon=smoothstep(12.,65.,abs(p.x))*(.68+.32*sin(p.z*.025)+.32*(g.r-.4));
        // Shoaling, reflected island silhouettes and moving white wash.
        vec2 q=(p.xz-vec2(56.,-39.))+vec2((w.r-.5)*6.,(m.g-.5)*5.);
        float reef=length(q*vec2(1.,.61));
        float lee=length((q-vec2(1.,32.))*vec2(1.,.42));
        float shadow=(1.-smoothstep(14.,23.,lee))*smoothstep(-19.,5.,q.y);
        float wet=(1.-smoothstep(21.,57.,reef));
        float beach=length((p.xz-vec2(135.,-51.))*vec2(1.,1.29));
        float shore=max(1.-smoothstep(17.,26.,reef),1.-smoothstep(43.,58.,beach));
        vec3 bottom=mix(vec3(.001,.034,.083),vec3(.002,.31,.328),lagoon);
        bottom+=vec3(.004,.179,.144)*(wet+.95*shore);
        bottom*=.74+g.b*.39+m.r*.24;
        vec3 sky=mix(vec3(.008,.12,.172),vec3(.21,.31,.54),smoothstep(-.07,.58,refl.y));
        vec3 col=mix(bottom,sky,fresnel*.37);
        col*=1.-shadow*.75;
        col+=vec3(1.6,1.3,1.27)*(fire+.16*sunpath)*(1.-shadow*.94);
        float filaments=smoothstep(.42,.7,m.g*.42+w.b*.24+h.r*.18+g.r*.16);
        float lace=smoothstep(.22,.71,w.g*.62+h.b*.38);
        float bubbles=smoothstep(.41,.67,lace*.46+filaments*.54);
        float hit=8.6+6.9*tanh(t*.46)+sin(p.z*.27-t*1.98)*1.4;
        float wash=max(0.,1.-abs(p.x-hit-2.3)/8.4)*smoothstep(-125.,-91.,p.z)*
            (1.-smoothstep(-14.+t*11.,2.+t*11.,p.z));
        float runup=smoothstep(.04,.71,sin(reef*1.38+2.36*t+3.2*m.r))*.76;
        float white=smoothstep(.44,.77,g.r*.31+filaments*.26+lace*.17+.51*max(shore*runup,wash));
        col=mix(col,vec3(.82,1.13,1.25),white*mix(.09,.85,max(shore,wash)));

        // Light attenuates with water thickness, with scattering and total
        // internal reflection evident under the roof and near the crest.
        float y=smoothstep(-1.,14.3,p.y+m.r*1.3);
        float sheet=smoothstep(.26,.423,s)*(1.-smoothstep(.55,.728,s));
        float thru=clamp(.21+y*.64+sheet*.32+.28*(g.r-.55)+.18*(m.r-.5),.02,1.);
        float inside=smoothstep(.48,.675,s);
        float thickness=inside*(.62+.38*(1.-smoothstep(3.,15.,p.y)));
        vec3 volume=mix(vec3(.0008,.015,.052),vec3(.001,.191,.302),thru*thru);
        volume+=vec3(.004,.079,.106)*pow(thru,5.);
        volume*=.69+.3*m.r+.38*w.r+.19*g.b;
        volume+=vec3(.057,.17,.234)*fresnel*(.27+g.g);
        volume+=vec3(.16,.31,.43)*(.05*fire+.081*filaments+.034*lace);
        volume+=vec3(.013,.129,.166)*y*max(.0,dot(-normal,sun));
        volume*=exp(-vec3(1.09,.73,.51)*thickness);
        float backlight=max(0.,dot(-v,sun));
        volume+=vec3(.002,.047,.059)*thru*pow(backlight,9.)*smoothstep(.32,.61,g.r);
        float aeration=sheet*.82+smoothstep(12.,21.,p.y)*.19;
        float sheets=smoothstep(.536,.911,g.r*.14+m.b*.21+w.g*.17+h.r*.18+aeration*.379);
        float threads=texture2D(grain,vec2(s*2.23+t*.145,p.z*.006)+.021*m.gb).b;
        float foamVein=smoothstep(.47,.71,threads*.65+filaments*.16+g.b*.19);
        float innerFoam=.054*foamVein*foamVein*(.17+.83*y);
        float suds=max(sheets*(1.-inside*.58),innerFoam)*min(.99,.58+bubbles*.83);
        float windward=smoothstep(.124,.237,s)*(1.-smoothstep(.35,.49,s));
        suds=max(suds,windward*smoothstep(.5,.79,filaments*.39+g.g*.42+w.r*.19)*.68);
        volume=mix(volume,vec3(.53,.87,1.08)*(.72+.52*y+.18*w.r),suds);
        float shade=smoothstep(-14.,-2.,p.z-11.*t)*.13+.18;
        float umbra=1.-smoothstep(2.,12.,abs(p.x-2.-3.*t));
        float surge=smoothstep(-112.,-78.,p.z)*(1.-smoothstep(7.,28.,p.z));
        col*=1.-surge*umbra*(.31+.22*shadow);
        float blend=wall*smoothstep(-.24,1.43,p.y+g.r*.37);
        col=mix(col,volume,blend);
        col+=vec3(.054,.122,.152)*surge*umbra*shade*filaments;
        gl_FragColor=vec4(air(col,p),1.);
      `+out
  });

  const lip=x=>73+10*sin(x*.045)+5*sin(x*.093);
  const sea=grid(316,204,(x,z)=>{
    const q=x*2-1, px=q*(93+393*q*q);
    return [px,0,lip(px)-z*(250+101*z*z),0,-1];
  });
  mesh(scene,sea,water);
  // A parametric breaker with two distinct surfaces. Each cross-section
  // advances, curls, and plunges in sequence as the break travels upshore.
  const section=new T.CatmullRomCurve3([
    [-54,-.9],[-35,1.3],[-25,6],[-15.5,14.3],[-6,18.7],[2,19.4],
    [8.4,16.6],[12.2,11],[13.1,5.4],[13.3,-.23],[10.9,-.38],[10.2,4.2],
    [8,9.7],[4.3,13.8],[-1,15.4],[-6.4,13.7],[-10,8.9],[-9,4.5],[-6.6,1.7],[-3,.21],[2,-.79]
  ].map(([x,y])=>vec(x,y,0)));
  const slices=430,segments=147;
  const shape=s=>{
    const a=section.getPoint(s);
    const positive=x=>.5*(x+sqrt(x*x+13));
    return {x:a.x,y:a.y,lee:positive(-a.x),reach:positive(a.x+3),roof:smooth((s-.247)/.157)*smooth((.699-s)/.158),
      lip:smooth((s-.273)/.126)*smooth((.66-s)/.119),s};
  };
  const profile=Array.from({length:segments+1},(_,i)=>shape(i/segments));
  const sectionAt=(z,t)=>{
    const a=t-52.19,travel=6.9*Math.tanh(a*.46);
    const u=z-a*10.8;
    const lift=smooth((u+13.6+.68*sin(u*.26))/22.4);
    const offset=-1.6-26*smooth((z+1)/46)+.77*sin(z*.073-a*.97)+travel;
    const height=smooth((57-z)/23)*(.95+.072*sin(z*.142-a*1.7)+.065*sin(z*.069+a*1.91));
    // Peel the ends of the roof outwards as they lose support. The camera
    // passes the thin, spray-covered lip instead of meeting a cut cylinder.
    const open=smooth((-z-87)/26);
    const width=1+.052*sin(z*.115-a*1.46)+.074*cos(z*.049+a*1.21)+open*.38;
    const twist=sin(z*.27-a*2.11)+.39*sin(z*.77-a*3.63);
    const cast=1.36*sin(lift*3.14159)-2.86*lift*lift+.58*twist;
    return {offset:offset-open*2.17,height,width,lift,z,twist,cast,age:a,open,exit:smooth((-z-50)/61)};
  };
  const setPoint=(a,q,out,k)=>{
    const {s,lip,roof}=a;
    const rip=noise(s*7.7-q.age*.83,q.z*.21-q.age*.68)-.5;
    const wav=noise(s*22+q.age*.93,q.z*.56+q.age*.79)-.5;
    const rough=(.49*rip+.123*wav)*(.71+1.67*lip);
    const curl=q.lift*roof;
    const cast=roof*q.cast;
    const roll=q.open*q.open*(1.05+.44*(a.waveTilt??sin(s*14-q.age*2)));
    // The closing end peels obliquely. The unsupported edge sags slightly
    // while the roof lifts behind it, breaking up the circular silhouette.
    const peel=q.exit*q.exit*roof;
    const edge=rip+.53*wav;
    out[k]=q.offset+a.x*q.width+q.height*(rough+cast)+q.twist*.26-roll*a.lee*.48+
      peel*(1.19*edge+.94-.42*q.twist);
    out[k+1]=q.height*(a.y+max(0,15.3-a.y)*.793*curl+rough*.79+lip*q.twist*.67)-.074+
      q.open*max(0,a.y-5)*.15+peel*(1.42*edge-.26*a.x);
    out[k+2]=q.z+q.exit*(a.reach*1.24+1.72*rough+1.33*(a.waveRim??sin(s*31+q.age*3)))+roll*1.66;
  };
  const pt=(s,z,t=uniforms.clk.value)=>{
    const out=[];setPoint(shape(s),sectionAt(z,t),out,0);return out;
  };
  const tube=grid(slices,segments,(u,s)=>[0,0,0,s,smooth(s*13)*smooth((1-s)*17)]);
  const swell=mesh(scene,tube,water);swell.frustumCulled=false;swell.name='Traveling plunging breaker';
  tube.attributes.position.setUsage(T.DynamicDrawUsage);
  tube.attributes.normal.setUsage(T.DynamicDrawUsage);
  const spray=createSpindrift(scene,slices+1);
  const span=3*(segments+1);
  let last=-1;
  tick.push(t=>{
    if(t===last||t>56.65)return;
    last=t;
    const pos=tube.attributes.position;
    for(const a of profile){
      a.waveTilt=sin(a.s*14-(t-52.19)*2);
      a.waveRim=sin(a.s*31+(t-52.19)*3);
    }
    let index=0;
    for(let i=0;i<=slices;i++){
      const q=sectionAt(57-170*i/slices,t);
      const row=index;
      for(let j=0;j<=segments;j++){setPoint(profile[j],q,pos.array,index);index+=3;}
      spray.anchor(i,pos.array,row,segments,q.height,q.lift);
    }
    pos.needsUpdate=true;
    // A regular water grid has two known tangents. Sample them symmetrically
    // once per vertex, so the diagonal of each quad cannot bias the normal.
    const positions=pos.array, normals=tube.attributes.normal.array;
    for(let i=0,k=0;i<=slices;i++){
      const prev=i?span:0,next=i<slices?span:0;
      for(let j=0;j<=segments;j++,k+=3){
        const left=j?k-3:k,right=j<segments?k+3:k;
        const px=positions[right]-positions[left],py=positions[right+1]-positions[left+1],
          pz=positions[right+2]-positions[left+2];
        const qx=positions[k+next]-positions[k-prev],qy=positions[k+next+1]-positions[k-prev+1],
          qz=positions[k+next+2]-positions[k-prev+2];
        const nx=py*qz-pz*qy,ny=pz*qx-px*qz,nz=px*qy-py*qx;
        const f=1/sqrt(nx*nx+ny*ny+nz*nz+1e-18);
        normals[k]=nx*f;normals[k+1]=ny*f;normals[k+2]=nz*f;
      }
    }
    tube.attributes.normal.needsUpdate=true;
    // Keep the spray alive through the complete break, even in a stationary
    // inspection or when looking back. Retire it with the rest of the sea.
    spray.advance(t,1-smooth((t-56.18)/.45));
  });
  // The near rim turns downward into a hanging slab of turquoise sea.
  const rim=grid(316,33,(u,v)=>{
    const q=u*2-1,x=q*(93+393*q*q);
    return [x,.68-v*v*(32+16*cos(x*.032)),lip(x)+sin(v*2.62)*4.7-9*v-.56]
  });
  mesh(scene,rim,new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,vertexShader:worldVertex,
    fragmentShader:shared+`
      varying vec3 p,n; varying vec2 st;
      void main(){
        vec3 c=mix(vec3(.002,.103,.166),vec3(.002,.029,.063),st.y);
        c+=texture2D(grain,p.xy*.009).r*vec3(.009,.14,.103);
        c=mix(c,vec3(.56,.34,.19),smoothstep(.938,.991,st.y));
        gl_FragColor=vec4(air(c,p),1.);
      `+out
  }));
  const drops=randomStream(9013);
  const plume=new SplatBuilder();
  for(let i=0;i<3920;i++){
    const f=drops(),s=.16+drops()*.742;
    const [x,y,z]=pt(s,-113+f*19,53.56);
    const r=.068+drops()**2*.74;
    plume.add(x+(drops()-.5)*3,y+(drops()-.5)*4,z-r*5,
      r,r,r*2.45,[0,.14,.31],1.61,1.38,1.39,(s>.68?.052:.129)*(1-f));
  }
  const fog=plume.finish(scene);
  tick.push(t=>fog(t,1-smooth((t-53.72)/.28)));
  return {pt,wake:spray.wake};
}


function rockMaterial(uniforms,arctic=false){
  return new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,vertexShader:worldVertex,
    fragmentShader:shared+`
      varying vec3 p,n;
      varying vec2 st;
      void main(){
        vec3 v=cameraPosition-p;
        vec3 face=normalize(cross(dFdx(p),dFdy(p)));
        vec3 N=normalize(n)*sign(dot(n,v));
        N=normalize(mix(N,face,.59));
        vec3 w=abs(N);
        w*=w*w;
        w/=w.x+w.y+w.z;
        vec3 q=p*vec3(.014,.011,.014);
        vec3 a=texture2D(grain,q.xy).rgb*w.z+texture2D(grain,q.zy).rgb*w.x+texture2D(grain,q.xz).rgb*w.y;
        q*=6.3;
        vec3 b=texture2D(grain,q.xy).rgb*w.z+texture2D(grain,q.zy).rgb*w.x+texture2D(grain,q.xz).rgb*w.y;
        vec3 c=texture2D(grain,q.xy*4.+q.zy*4.7).rgb;
        vec3 d=texture2D(grain,q.xz*15.+q.zy*17.3).rgb;
        float f=a.r*.23+a.b*.27+b.r*.19+b.g*.17+c.b*.14;
        float diffuse=smoothstep(.21,.78,f);
        vec3 rock=mix(vec3(.032,.025,.024),vec3(.349,.267,.172),diffuse);
        float cover=smoothstep(.31,.69,N.y+(a.r-.5)*.81+(c.g-.5)*.56);
        vec3 base=mix(rock,mix(vec3(.009,.033,.008),vec3(.124,.197,.029),diffuse),cover*st.x);
        if(${arctic?'true':'false'}){
          float snow=smoothstep(.22,.41,N.y+(a.r-.44)*1.21+(b.g-.5)*.53+(c.g-.5)*.32);
          snow*=1.-storm*.27;
          base=mix(rock*.19+vec3(.004,.007,.013),vec3(.86,.88,.92),snow);
          base=mix(base,vec3(.044,.089,.151),storm*(1.-snow)*smoothstep(.46,.74,a.g+.19*c.b));
        }
        N=normalize(N+(a-.5)*.37+(b-.5)*.69+(c-.5)*.58+(d-.5)*.33);
        float key=max(.0,dot(N,normalize(vec3(-.69,.58,-.3))));
        vec3 warm=(vec3(.239,.292,.403)*(.76+.47*N.y)+vec3(2.3,1.95,1.66)*key);
        vec3 cold=vec3(.055,.10,.19)*(.36+.88*key);
        float ao=clamp(.28+diffuse*.62+N.y*.17+c.g*.24,.25,1.25);
        vec3 color=base*mix(warm,cold,storm)*ao*(.46+c.r*.57+d.g*.48);
        color+=storm*vec3(.053,.083,.118)*pow(1.-abs(dot(normalize(v),N)),3.);
        gl_FragColor=vec4(air(color,p),1.);
      `+out
  });
}

function bankFactory(uniforms){
  const shrub=()=>{
    const positions=[],ids=[],random=randomStream(3341);
    for(let j=0;j<30;j++){
      const t=j*2.39996, b=(j+.48)/30*2-1, r=sqrt(1-b*b);
      const axis=vec(r*cos(t),b,r*sin(t));
      const tangent=vec(-sin(t),0,cos(t));
      const k=positions.length/3,tip=.87+random()*.57;
      for(const [rad,side,drop] of [[.12,0,-.17],[.68,-.31,-.19],[.87,0,.11],[.68,.31,-.18],[tip,0,-.27]]){
        const v=axis.clone().multiplyScalar(rad).addScaledVector(tangent,side);
        positions.push(v.x,v.y+drop,v.z);
      }
      ids.push(k,k+1,k+2,k,k+2,k+3,k+1,k+4,k+2,k+2,k+4,k+3);
    }
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    g.setIndex(ids);g.computeVertexNormals();return g;
  };

  const geometry={
    box:new T.BoxGeometry(1,1,1),
    sphere:new T.SphereGeometry(1,13,9),
    leaf:shrub(),
    // A folded, serrated palm blade, a flared yacht hull and pocketed jib.
    frond:grid(17,4,(u,v,i)=>{
      const edge=(v-.5)*2, spread=sin(u*3.14)**.51*(i%2?.64:1.);
      return [u*2-1,.83*sin(u*3.3)-.82*u+.19*abs(edge),edge*spread];
    }),
    hull:grid(23,14,(u,v)=>{
      const r=pow(sin(u*3.14159),.67)*(.87+.28*u);
      return [u*2-1,.92-1.73*sin(v*3.14159)+.28*(u-.5)**2,cos(v*3.14159)*r];
    }),
    sail:grid(11,19,(u,v)=>[(u-.5)*(1-v),v-.5,(.18+sin(u*3.14))*(1-v)*(.65+.35*sin(v*3.14))]),
    surfboard:grid(26,18,(u,v)=>{
      const edge=cos(v*TAU),beam=sin(u*3.14)**.41;
      return [(u-.5)*2,beam*sin(v*TAU)+pow(abs(2*u-1),5)*2.01,edge*beam];
    }),
    pine:new T.ConeGeometry(1,1,7),
    fir:grid(10,15,(u,v,i,j)=>{
      const a=u*TAU, width=(1-v)*(.94+.16*sin(17*i+3*j))*(j%3===1?.56:1.25);
      return [cos(a)*width,v-.5+.04*sin(i*17+j*3),sin(a)*width];
    }),
    mast:new T.CylinderGeometry(1,1,1,7),
    limb:new T.SphereGeometry(1,9,7),
    rock:new T.DodecahedronGeometry(1)
  };
  const mat=new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:`
      varying vec3 p,n,c;
      void main(){
        mat4 basis=modelMatrix*instanceMatrix;
        mat3 b=mat3(basis);
        n=normalize(b*(normal/vec3(dot(b[0],b[0]),dot(b[1],b[1]),dot(b[2],b[2]))));
        p=(basis*vec4(position,1.)).xyz;c=instanceColor;
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
      }`,
    fragmentShader:shared+`
      varying vec3 p,n,c;
      void main(){
        vec3 N=normalize(n),v=normalize(cameraPosition-p);
        if(!gl_FrontFacing)N=-N;
        float key=max(.0,dot(N,normalize(vec3(-.67,.72,-.28))));
        vec3 sunlit=vec3(.33,.42,.61)*(.7+.61*N.y)+vec3(2.34,2.07,1.79)*key;
        vec3 low=vec3(.062,.131,.22)*(.58+key*1.37);
        vec3 color=c*mix(sunlit,low,storm);
        vec3 textureN=texture2D(grain,p.xy*.51+p.yz*.34).rgb;
        color*=.74+.32*textureN.r+.18*textureN.g;
        color+=vec3(1.,.84,.67)*pow(max(0.,dot(reflect(-v,N),sun)),48.)*.31*(1.-storm);
        float rim=pow(1.-abs(dot(v,N)),2.);
        color+=storm*vec3(.031,.05,.071)*rim*smoothstep(.01,.29,c.r+c.g+c.b);
        color+=pow(1.-abs(dot(v,N)),4.)*mix(vec3(.087,.117,.109),vec3(.016,.028,.05),storm);
        if(c.r>1.3)color=c;
        gl_FragColor=vec4(air(color,p),1.);
      `+out
  });
  return parent=>{
    const entries=new Map(),obj=new T.Object3D();
    const save=(type,col)=>{
      if(!entries.has(type))entries.set(type,[]);
      obj.updateMatrix();entries.get(type).push(obj.matrix.clone(),col);
    };
    const add=(type,x,y,z,w,h,d,color,rx=0,ry=0,rz=0)=>{
      obj.position.set(x,y,z);obj.scale.set(w,h,d);
      obj.rotation.set(rx,ry,rz,'YXZ');save(type,color);
    };
    const line=(a,b,r,col,round=false)=>{
      a=vec(...a);b=vec(...b);
      const l=a.distanceTo(b);
      obj.position.copy(a).lerp(b,.5);
      obj.quaternion.setFromUnitVectors(vec(0,1,0),b.sub(a).normalize());
      obj.scale.set(r,round?l*.5+r*.42:l,r);
      save(round?'limb':'mast',col);
    };
    const finish=(motion=0)=>{
      for(const [type,items] of entries){
        let material=mat;
        if((motion&&type!=='surfboard')||type==='leaf'||type==='frond'){
          material=mat.clone();material.uniforms=uniforms;
          const deformation=type==='leaf'||type==='frond'?
            'body.x+=.132*sin(clk*3.7+body.z*.73+body.x*.54)*length(position);':
            motion===1?`
              float t=clk*4.7+modelMatrix[3].z*.047;
              float high=smoothstep(.15,1.32,body.y);
              body.y-=high*(.123+.11*sin(t));
              body.z+=high*.163*cos(t*.68);
              body.x+=high*.092*sin(t);
              body.y+=smoothstep(.37,.93,abs(body.x))*sign(body.x)*.19*cos(t);
            `:`
              float t=clk*3.17;
              body.z+=.13*cos(t+body.x)*max(0.,1.-body.y);
              body.x+=.076*sin(t)*max(0.,1.64-body.y);
            `;
          material.vertexShader='uniform float clk;\n'+mat.vertexShader.replace('p=(basis*vec4(position,1.)).xyz;',
            'vec3 body=(instanceMatrix*vec4(position,1.)).xyz;'+deformation+'p=(modelMatrix*vec4(body,1.)).xyz;');
        }
        const instance=new T.InstancedMesh(geometry[type],material,items.length/2);
        const c=new T.Color();
        for(let i=0;i<items.length;i+=2){
          instance.setMatrixAt(i/2,items[i]);instance.setColorAt(i/2,c.set(items[i+1]));
        }
        parent.add(instance);
      }
    };
    return {add,line,finish};
  };
}

function islands(scene,uniforms,rng,noise,batch,tick){
  const rock=rockMaterial(uniforms);
  const {add,line,finish}=batch(scene);
  function palm(x,y,z,s){
    const dx=(rng()-.5)*s*.42,dz=(rng()-.5)*s*.36;
    const top=[x+dx,y+s,z+dz];
    line([x,y-.3*s,z],top,s*.038,0x7b542e);
    for(let i=0;i<9;i++){
      const a=i/9*TAU,b=rng()*.55-.25;
      add('frond',x+dx+cos(a)*s*.245,y+s*(1+b*.27),z+dz+sin(a)*s*.245,
        .321*s,.128*s,.099*s,i%3===0?0x719419:0x487613,0,-a,b);
    }
  }
  const stacks=[
    [-126,1,73,28,60],[-126,-59,54,26,66],[-81,-84,38,15,52],
    [55,-45,61,18,58],[171,-54,96,49,90],[129,-95,46,31,46],
    [-74,55,31,13,26],[85,78,47,18,41],[17,-169,16,11,18],
    [-43,-156,38,25,39],[-117,-154,57,35,69],[161,-162,57,42,40],
    [-215,97,39,36,52],[59,95,24,10,36]
  ];
  for(const [x,z,h,r,d] of stacks){
    const seed=rng()*64;
    const g=grid(85,59,(u,v)=>{
      const a=u*TAU,c=cos(a),s=sin(a),b=clamp((v-.18)/.698);
      const cap=clamp((v-.878)/.122);
      const fold=noise(c*3.1+seed,s*3.1+b*1.36)-.5;
      const chip=noise(c*11+seed,s*11+b*5)-.5;
      const grain=noise(c*26+seed,b*30+s*12)-.5;
      const width=(1-cap)*(.96-.3*b+.44*fold+.165*chip+.09*grain+.09*sin(22*v+2*fold));
      const px=x+width*c*r+b*.193*r,pz=z+width*s*d*.5;
      const py=(v-.18)*h/.698-cap*h*.182+min(r,h)*(.21*fold+.052*grain)*(1-cap);
      if(b>.04&&rng()<.127&&(cap>.12||fold>.12)){
        const rad=(.39+rng()*1.71)*(cap>.1?1:.62);
        add('leaf',px,py+rad*.34,pz,rad,rad*(.7+rng()),rad,[0x1f491a,0x31641f,0x6d8024,0x5e942f][floor(rng()*4)]);
        if(rng()<.165)palm(px,py,pz,1.74+2.86*rng());
      }
      return [px,py,pz,smooth((b-.04)*3),v];
    });
    mesh(scene,g,rock);
  }
  for(const [x,z,w,d] of [[134,-51,67,52],[41,-96,14,11],[-141,24,69,51],[-46,-163,44,24],[163,-141,48,35]]){
    add('sphere',x,-2.21,z,w,4.05,d,0xe0c48b);
    add('sphere',x,-1.2,z,w*.781,5.1,d*.75,0x4d731e);
    for(let i=0;i<66;i++){
      const a=rng()*TAU,f=sqrt(rng())*.84;
      const px=x+cos(a)*f*w,pz=z+sin(a)*f*d;
      palm(px,1.08,pz,2.14+rng()*6.4);
      if(i%6===0){
        add('box',px,2.41,pz,4.1,3.9,3.38,0xcb945d);
        add('pine',px,5.48,pz,3.78,3.6,3.78,0x963d1f);
        add('box',px,4.08,pz,4.65,.37,3.94,0x532917);
        for(const e of [-1,1]){
          add('box',px+1.12*e,3.18,pz+1.704,1.34,1.03,.08,0x132426);
          add('mast',px+2.09*e,2.21,pz+1.91,.1,3.8,.1,0x663a15);
        }
        add('box',px,2.08,pz+2.21,5.23,.19,1.38,0xc6905e);
      }
    }
  }
  // A reef-side sailing regatta with convex sails, keel, mast and boom.
  for(const [x,z,size] of [[37,23,.79],[32,-7,.66],[23,-66,.92],[86,-29,1.4],[46,-120,1.2],[119,7,1.4],[-44,-93,.95]]){
    const yacht=new T.Group();scene.add(yacht);
    const kit=batch(yacht);
    yacht.scale.setScalar(size);
    kit.add('hull',0,.02,0,3.16,.64,1.02,0xf2ecdb);
    kit.add('limb',0,.58,0,3.01,.093,.79,0xad824d);
    kit.add('box',.37,.72,0,2.21,.47,1.06,0x3c4d5c);
    kit.add('box',.37,.98,0,2.33,.09,1.19,0xf3edd9);
    kit.line([0,.36,0],[0,8.29,0],.058,0xb29f86);
    for(const e of [-1,1]){
      kit.line([0,8.18,0],[e*3.02,.66,0],.017,0x473832);
      kit.line([0,1.48,0],[e*2.68,1.48,0],.034,0xa99278);
      kit.add('sail',e*1.23,4.56,0,2.47,6.79,.52,e>0?0xfff9ea:0xc6e6f2,0,0,e*.35);
      kit.add('sail',e*1.21,4.21,.012,2.46,.33,.55,0x224588,0,0,e*.35);
      for(let k=0;k<5;k++)kit.add('limb',k*.49-.92,.38,.84*e,.138,.081,.09,0x1a2e3d);
    }
    kit.finish();
    tick.push(t=>{
      const a=t-51.9;
      yacht.position.set(x-.87*a,.21*sin(2.33*a+x)+.158*cos(a*1.75-z),z+.13*a);
      yacht.rotation.set(.168*cos(1.68*a+z),sin(x)*.51+.095*sin(1.84*a),.082*sin(2.7*a+x));
    });
  }
  for(let j=0;j<11;j++){
    const x=23+rng()*89,z=76-rng()*176;
    const racer=new T.Group();scene.add(racer);
    const speed=batch(racer);
    speed.add('hull',0,.12,0,2.53,.58,.94,0xbd1d13,0,.5*Math.PI);
    speed.add('limb',0,.64,0,.83,.12,2.3,0xf7f4f2);
    speed.add('box',0,.74,.48,1.39,.23,1.53,0x553733);
    speed.add('box',0,1,.05,1.51,.53,.08,0x203240,-.54);
    speed.add('mast',0,.62,-2.24,.285,.88,.29,0x0e1b1e);
    for(const side of [-1,1]){
      speed.add('limb',side*.29,1.,.47,.17,.29,.14,0xef6121);
      speed.add('limb',side*.29,1.36,.47,.132,.15,.12,0x603216);
    }
    speed.finish();
    const wake=new SplatBuilder();
    const random=randomStream(772+j);
    for(let k=0;k<118;k++){
      const a=random(),b=random(),w=.04+.18*a+.09*b;
      wake.add((k%2?1:-1)*(.38+a*1.54+.57*b),random()*.39,-1.61-7.93*a,
        w,.88*w,w*2.4,[0,k%2?-.261:.261,.03],1.2,1.3,1.39,.61*(1-a));
    }
    const spray=wake.finish(racer);
    tick.push(t=>{
      const a=t-51.44;
      racer.position.set(x+1.14*a,.24+.19*sin(z+4.16*a),z+5.4*a);
      racer.rotation.set(.062*sin(z+4.16*a),.19,.064*sin(6*a+x));spray(t);
    });
  }
  // Patchwork parasail above the outer bay.
  const balloon=new T.Group();balloon.position.set(71,10,-27);scene.add(balloon);
  const b=batch(balloon);
  for(let i=0;i<10;i++){
    const a=i/10*TAU;
    b.add('sphere',cos(a)*1.83,sin(a)*1.83,0,2.14,1.04,1.35,[0xf0d720,0xca2021,0x078bca,0xf6ede1][i%4],0,0,a);
  }
  b.add('sphere',0,0,0,1.16,1.16,1.56,0xe83531);
  for(let i=0;i<10;i++){
    const a=i/10*TAU;
    b.line([cos(a)*3.51,sin(a)*3.51,0],[0,-6.97,.84],.026,0x574a44);
  }
  athlete(b,[0,-8.58,.75],1,'hang',0xfc571b);
  b.finish();
  tick.push(t=>{balloon.rotation.z=.23*sin(t*1.49);balloon.position.set(71+(t-52)*3,16+2*sin(t*1.78),-27+3.4*(t-52));});
  finish();
}


const trajectory=[
  // time, position, yaw, pitch, roll, vertical lens
  [49, 9,406,1100,.013,-.347,-.26,58],
  [49.5,4,275,758,.011,-.309,-.211,55],
  [50, 0,165,461,  0,-.26,-.147,52],
  [50.5,0,76,249, .03,-.226,-.135,54],
  [51,0,36,138, .008,-.216,-.093,55],
  [51.5,2,14,65, -.017,-.129,-.097,56],
  [52,10.1,3.35,21, .061,-.045,-.021,59],
  [52.19,6.1,3.56,6, .182,.058,-.064,60],
  [52.48,.1,4.36,-17, .027,.092,-.12,57],
  [53,-.63,5.1,-56,-.039,.091,-.091,55],
  [53.5,-2.17,4.8,-90, -.196,.262,.165,57],
  [54,-3,8.7,-134, .028,.52,.38,61],
  [54.5,33,42,-174, .151,.382,.66,63],
  [55,43,69,-213, .372,.17,.94,65],
  [55.5,7,78,-282, .285,.014,1.19,63],
  [55.79,-.5,82,-315,.043,.119,1.32,63],
  [56,.5,94,-338, .029,.176,1.31,62],
  [56.5,-7,123,-392, -.011,.411,.989,63],
  [57,-12,146,-448, -.034,.329,.539,57],
  [57.5,-10,181,-495, -.028,.411,.125,56],
  [58,-7,199,-527, -.083,.374,-.026,54],
  [58.5,-6,207,-545, -.04,.146,-.078,51],
  [59,-8,212,-558, -.019,.021,-.086,50],
  [59.5,-7,212,-572,-.081,.01,-.133,49],
  [60,-6,212,-582, -.168,.008,-.117,48],
  [60.5,-5,212,-589, -.229,.022,-.092,48],
  [61,-4.5,212,-595, -.31,.011,-.062,48],
  [61.5,-5.1,212,-603, -.532,.01,-.057,48],
  [62,-.25,211,-624, -.418,-.012,.06,52],
  [62.5,-3,209,-679,-.17,-.042,.054,55],
  [63,-10,207,-749,-.092,-.057,.061,57],
  [63.5,-16,200,-832,-.06,-.073,.092,59],
  [64,-21,194,-919,-.03,-.097,.112,60]
];

function shot(t){
  let i=0;
  while(i<trajectory.length-2&&trajectory[i+1][0]<t)i++;
  const a=trajectory[max(i-1,0)],b=trajectory[i],c=trajectory[i+1],d=trajectory[min(trajectory.length-1,i+2)];
  const s=clamp((t-b[0])/(c[0]-b[0]));
  const dt=c[0]-b[0];
  return b.map((v,j)=>lerp(v,c[j],smooth(s))+dt*s*(1-s)*
    ((1-s)*(c[j]-a[j])/(c[0]-a[0])-s*(d[j]-v)/(d[0]-b[0])));
}

export function createAerial(){
  // Keep the composition independent from the spray and wave sampling rates.
  const {tex,noise}=field(randomStream(579369));
  const rng=randomStream(901826417);
  const uniforms={grain:{value:tex},clk:{value:50},sun:{value:vec(0,.31,-1).normalize()},storm:{value:0}};
  const scene=new T.Scene(),sea=new T.Group(),mountain=new T.Group(),slope=new T.Group();
  scene.add(sea,mountain,slope);
  const batch=bankFactory(uniforms),tick=[];
  clouds(scene,uniforms);
  weather(scene,tick);
  const wave=ocean(sea,uniforms,noise,tick);
  islands(sea,uniforms,rng,noise,batch,tick);
  playground(sea,slope,batch,rng,wave,tick);
  winter(slope,uniforms,rng,noise,batch,tick);
  alpine(mountain,uniforms,rng,noise,batch,tick);
  squall(mountain,uniforms,rng);
  return {scene,update({camera,t,yaw=0,pitch=0,aspect=2.4}){
    const [,x,y,z,pan,tilt,roll,fov]=shot(t);
    camera.position.set(x,y,z);
    camera.rotation.set(tilt+pitch,pan+yaw,roll,'YXZ');
    camera.near=.07;camera.far=2600;
    camera.aspect=aspect;camera.fov=fov;
    camera.updateProjectionMatrix();
    sea.visible=t<56.65;
    slope.visible=t<59.35;
    mountain.visible=true;
    uniforms.clk.value=t;
    uniforms.sun.value.set(.012+.043*smooth((t-56.6)/1.07)-.091*smooth((t-58.25)/.88),
      lerp(.201,.82,smooth((t-56.05)/1.27))-.58*smooth((t-57.17)/1.68),-1).normalize();
    uniforms.storm.value=smooth((t-58.28)/.73);
    for(const fn of tick)fn(t);
  }};
}


// Skeletons are posed in local metres. The bind direction is +Z, with
// joints stored in shoulder/chest space and rigid boards below both feet.
function athlete(b,origin,s,kind,color,lean=0) {
  const [ox,oy,oz]=origin;
  const p=(x,y,z)=>[ox+s*(x+lean*y),oy+s*y,oz+s*z];
  const ell=(pos,w,h,d,tint,r=0)=>b.add('limb',...pos,w*s,h*s,d*s,tint,0,0,r);
  const link=(a,d,w,tint)=>b.line(a,d,w*s,tint,true);
  const climb=kind==='climb', hang=kind==='hang', surf=kind==='surf';
  const coat=kind==='cape';
  const clothing=0x141c2c,metal=0x585865;
  const hip=surf?.52:climb?.74:hang?.87:.69;
  const h=hip+.52;
  const cr=climb?.19:surf?.12:.1;
  ell(p(0,hip,.025),.174,.156,.136,clothing);
  link(p(0,hip-.02,.035),p(0,h,cr),.177,color);
  ell(p(0,h-.083,cr),.219,.158,.14,color);
  ell(p(0,h+.139,cr+.047),.127,.145,.135,surf?0xa06332:0xd5b88e);
  link(p(0,h-.024,cr),p(0,h+.162,cr+.03),.089,surf?0x904922:clothing);
  if(surf){
    ell(p(0,h+.216,cr+.026),.133,.108,.158,0x291e16);
    ell(p(0,h+.14,cr+.184),.025,.036,.027,0xa6643a);
    for(let i=-3;i<=3;i++)ell(p(i*.035,h+.249,cr+.03*cos(i)),.04,.079,.139,0x35200d,i*.12);
    ell(p(0,hip+.032,.023),.217,.12,.152,0x19243b);
    ell(p(0,hip+.117,.063),.202,.037,.153,0xeee1b9);
  }
  else {
    ell(p(0,h+.196,cr+.029),.144,.127,.146,clothing);
    ell(p(0,h+.152,cr+.16),.121,.057,.042,0x267a96);
    ell(p(0,h+.162,cr+.192),.106,.028,.012,0x84cdef);
    ell(p(0,h+.26,cr+.118),.13,.037,.121,0x343338);
    for(const e of [-1,1]){
      ell(p(.122*e,h+.134,cr+.021),.051,.089,.078,0x24252b);
      link(p(.139*e,h-.015,cr+.1),p(.092*e,hip+.05,.159),.025,0x333735);
    }
  }
  if(climb||hang||coat){
    ell(p(0,h-.18,cr-.194),.178,.287,.118,metal);
    for(let j=0;j<3;j++)ell(p(0,h-.16-j*.115,cr-.269),.161,.067,.055,0x162036);
    b.add('box',...p(0,hip+.065,.038),.414*s,.067*s,.32*s,0xb67d1e);
    for(const e of [-1,1]){
      ell(p(e*.173,h-.161,cr-.128),.068,.178,.115,0x4a443d);
      link(p(e*.19,hip+.087,.139),p(e*.119,hip-.096,.153),.023,0xa4702d);
      ell(p(e*.194,hip,.062),.043,.078,.062,0xad8033);
    }
  }
  for(const sign of [-1,1]){
    const hand=hang?p(sign*.04,h+.49,.18):
      climb||coat?(sign<0?p(-.27,h+.46,.34):p(.48,h+.23,.29)):
      surf?p(sign*.68,h+sign*.19,.22):p(sign*.5,h-.17,.31);
    const elbow=hang?p(sign*.182,h+.188,.176):
      climb||coat?p(sign*.39,h+.06,.18):p(sign*.44,h-.064,.074);
    const shoulder=p(.182*sign,h-.028,cr);
    link(shoulder,elbow,.078,color);
    link(elbow,hand,.066,color);
    ell(hand,.062,.086,.078,surf?0xb77643:clothing);
    ell(elbow,.069,.073,.072,color);
    ell(shoulder,.087,.088,.083,color);
    link(shoulder,p(sign*.323,h-.047,cr+.008),.086,color);
    if(kind==='ski'){
      b.line(hand,p(.61*sign,.05,-.72),s*.014,metal);
      ell(p(sign*.61,.1,-.68),.05,.021,.05,clothing);
    }
    const k=surf?p(.33*sign,.34,.16):climb||coat?p(.28*sign,.51,.39):
      hang?p(sign*.186,.561,.04):p(.185*sign,.39,.285);
    const foot=surf?p(sign*.39,.085,0):climb||coat?p(sign*.239,sign<0?.02:.27,.289):
      hang?p(sign*.377,.118,-.027):p(.176*sign,.107,0);
    link(p(sign*.092,hip,.04),k,.101,clothing);
    link(k,foot,.086,surf?0x9a582f:clothing);
    ell(k,.091,.094,.086,clothing);
    if(!surf){
      ell(p((foot[0]-ox)/s-.03, (foot[1]-oy)/s+.087,(foot[2]-oz)/s),.095,.105,.099,0x25242a);
      b.add('box',foot[0],foot[1]-.063*s,foot[2],.181*s,.043*s,.301*s,0x383437);
    }
    ell(foot,.089,.089,.171,surf?0x835336:0x15111b);
    if(kind==='ski')b.add('limb',...p(.176*sign,.032,.034),.071*s,.028*s,.967*s,color,.706);
  }
  if(surf){
    b.add('surfboard',...p(0,.024,.04),1.41*s,.041*s,.367*s,0xead6ae);
    b.add('surfboard',...p(0,.036,.04),1.39*s,.043*s,.052*s,color);
  }
  if(kind==='board')ell(p(0,.033,.05),.96,.044,.199,0x146759);
}

function playground(sea,slope,batch,rng,wave,tick){
  const b=batch(sea);
  // The looping red coaster beyond the opening of the wave.
  const track=[
    [19,4,-165],[28,13,-169],[43,1,-176],[52,1,-181],[65,18,-184],[51,33,-182],[36,18,-177],
    [49,1,-174],[73,12,-176],[92,8,-178],[105,28,-201],[75,5,-215],[41,13,-211],[19,4,-165]
  ].map(q=>vec(...q));
  track.pop();
  const rail=new T.CatmullRomCurve3(track,true,'catmullrom',.61);
  for(let i=0;i<152;i++){
    const a=rail.getPoint(i/152),z=rail.getPoint((i+1)/152);
    for(const s of [-1,1])b.line([a.x,a.y,a.z+s*.8],[z.x,z.y,z.z+s*.8],.193,0xfc3816);
    b.line([a.x,a.y,a.z-.96],[a.x,a.y,a.z+.96],.12,0xffae62);
    if(i%5===0&&a.y>6){
      b.line([a.x,a.y,a.z],[a.x-.4,0,a.z+2],.189,0xe4bd68);
      b.line([a.x,a.y,a.z],[a.x+.5,0,a.z-2],.189,0xe4bd68);
    }
  }
  // Cars follow arc length rather than control point index. A continuous
  // rail frame turns the seats upside down as they cross the loop.
  const railLength=rail.getLength();
  for(let j=0;j<7;j++){
    const coach=new T.Group();sea.add(coach);
    const a=batch(coach);
    a.add('box',0,.35,0,2.02,.57,1.96,j%2?0xd82219:0xf39b1b);
    for(const side of [-1,1]){
      a.add('box',0,.68,side*.895,1.99,.31,.16,0xd61721);
      a.add('box',-.63,1.06,side*.47,.25,.96,.75,0x273245,0,0,.11);
      a.add('limb',-.19,1.06,side*.46,.32,.52,.293,side>0?0x217ab2:0x2d313e);
      a.add('limb',-.15,1.66,side*.46,.206,.23,.21,0xb57d52);
      a.add('limb',-.17,1.78,side*.46,.214,.166,.213,0x43201d);
      a.line([-.13,1.24,side*.63],[.12,2.04,side*.83],.071,0xc67c56,true);
      a.add('mast',0,.132,side*.67,.23,.15,.23,0x232730,1.57);
    }
    a.finish();
    const frame=new T.Matrix4();
    tick.push(t=>{
      const f=((.256+(t-53.41)*.089-2.16*j/railLength)%1+1)%1;
      const dir=rail.getTangentAt(f),up=vec(0,0,1).cross(dir).normalize();
      coach.position.copy(rail.getPointAt(f));
      coach.quaternion.setFromRotationMatrix(frame.makeBasis(dir,up,dir.clone().cross(up)));
    });
  }
  for(let i=0;i<52;i++){
    const x=19+rng()*91,z=-161-rng()*71,h=6+rng()*8;
    b.add('mast',x,h*.48,z,.21,h,.21,i%2===0?0x53beae:0xe4b77d);
    b.add('box',x+1.18,h-.81,z,2.48,1.62,.071,i%2?0xd92132:0x15acaa);
    b.add('limb',x,h,z,.32,.33,.32,0xffbd51);
  }
  b.finish();

  let riderIndex=0;
  for(const [z,s,c] of [[-33,.887,0xd7f219],[-51,.838,0x6fb8cb],[-71,.826,0xe23828],[36,.861,0xf9faf8]]){
    const g=new T.Group();sea.add(g);
    const q=batch(g);
    athlete(q,[0,0,0],1.39,'surf',c,-.148);
    q.finish(1);
    const spray=wave.wake(riderIndex++,rng,z,s,wave.pt);
    const basis=new T.Matrix4();
    tick.push(t=>{
      const w=z+(t-52.5)*12;
      const coord=s+.025*sin(4*t+z);
      const [x,y,pz]=wave.pt(coord,w);
      const right=vec(...wave.pt(coord,w-1.64)).sub(vec(...wave.pt(coord,w+1.64))).normalize();
      const face=vec(...wave.pt(coord+.01,w)).sub(vec(...wave.pt(coord-.01,w))).normalize();
      const up=face.clone().cross(right).normalize();
      up.lerp(vec(0,1,0),.22).normalize();
      const side=right.clone().cross(up).normalize();
      right.crossVectors(up,side).normalize();
      g.position.set(x,y,pz).addScaledVector(up,.061);
      g.quaternion.setFromRotationMatrix(basis.makeBasis(right,up,side));
      spray(t);
    });
  }
}

function winter(slope,uniforms,rng,noise,batch,tick){
  slope.rotation.y=-.637;
  slope.position.set(356*sin(-.637),0,356*cos(.637)-356);
  const snow=new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:worldVertex,
    fragmentShader:shared+`
      varying vec3 p,n;
      varying vec2 st;
      void main(){
        vec3 N=normalize(n)*sign(dot(n,cameraPosition-p));
        vec2 uv=vec2(st.x,st.y);
        vec3 a=texture2D(grain,uv*.018).rgb;
        vec3 b=texture2D(grain,uv*.117).rgb;
        vec3 c=texture2D(grain,uv*.55).rgb;
        float lee=step(1500.,st.x);
        float snow=smoothstep(.436,.647,a.r*.38+b.g*.29+c.r*.19+N.y*.21-.043-lee*.146);
        float row=floor(uv.y*1.28);
        vec2 brick=fract(vec2(uv.y*1.28,(uv.x+row*.59)*.745));
        float joint=smoothstep(.005,.092,min(brick.x,brick.y));
        joint=mix(joint,.83,smoothstep(.17,1.13,fwidth(uv.x)+fwidth(uv.y)));
        float lines=texture2D(grain,vec2(uv.x*.39,uv.y*.021)).b;
        vec3 stone=mix(vec3(.177,.064,.048),vec3(.484,.235,.157),b.g)*(.47+.53*joint);
        float groove=texture2D(grain,vec2((uv.x+sin(uv.y*.19)*.69)*.158,uv.y*.006)).b;
        // Paired incisions through groomed snow catch light on the uphill rim.
        vec2 arc=vec2(.45,.25)*uv.y+vec2(.5,.1);
        vec2 runs=uv.x+vec2(2.05,1.56)*sin(arc*.71)+vec2(.7,.44)*sin(arc*1.281);
        vec2 pitch=vec2(4.7,6.27);
        vec2 rail=abs(fract(runs/pitch)-.5)*pitch-.146;
        float d=min(abs(rail.x),abs(rail.y));
        float cut=(1.-smoothstep(.018,.084,d))*(1.-smoothstep(.055,.23,fwidth(uv.x)));
        float tracks=smoothstep(.68,.93,groove)*.158+.327*cut;
        vec3 ice=vec3(.913,.944,.996)*(.727+c.g*.22+lines*.19-tracks);
        ice+=vec3(.086,.099,.11)*pow(max(0.,c.b),14.);
        vec3 base=mix(stone,ice,snow);
        vec3 tiny=normalize(N+(b-.49)*(.184-.12*snow)+(c-.43)*.053);
        float light=max(0.,dot(tiny,normalize(vec3(-.67,.69,.42))));
        float shade=smoothstep(-28.,7.,p.x-.31*(p.z+330.));
        vec3 c1=base*(vec3(.153,.184,.279)+vec3(1.43,1.25,1.17)*light*(.21+.79*shade)*(1.-lee*.94));
        gl_FragColor=vec4(air(c1,p),1.);
      `+out
  });
  const b=batch(slope),frost=randomStream(93781);
  for(const [x,z,h,r] of [[0,-356,97,114],[-92,-304,75,73],[139,-351,47,65],[-96,-430,91,102],[107,-426,71,117]]){
    for(let side=0;side<4;side++){
      const a=side*TAU/4;
      const g=grid(x===0?151:68,x===0?123:65,(u,v)=>{
        const dx=(2*u-1)*(1-v)*r,dz=(1-v)*r;
        const px=x+dx*cos(a)+dz*sin(a),pz=z+dz*cos(a)-dx*sin(a);
        const edge=smooth((abs(dx)-dz+6)/6);
        const wind=noise(px*.139,pz*.101)-.5;
        const py=v*h+(noise(px*.36,pz*.36)-.5)*.153+wind*(.24+edge*.62);
        return [px,py,pz,dx+(side===1?2048:0),py];
      });
      mesh(slope,g,snow);
      // Stepped retaining blocks and a cornice form the border between
      // adjacent pistes. Place each block relative to its own local incline.
      const courses=Math.ceil(r/1.66);
      for(let j=2;j<courses;j++){
        const d=(j+.5)*r/courses,w=1.52+.29*frost();
        const px=x+d*(cos(a)+sin(a)),pz=z+d*(cos(a)-sin(a)),py=h*(1-d/r);
        b.add('box',px,py-.91,pz,w*.86,.97,w*.86,j%4?0x945742:0x784535);
        if(frost()>.35)b.add('rock',px-.056,py-.097,pz,.74,.13+.24*frost(),1.13,0xeee6dc,0,a+1.29,.263);
      }
      if(side===1||side===3){
        for(let j=1;j<courses;j++){
          const d=j*r/courses,py=h*(1-d/r),w=d*.65;
          for(let k=0;k<Math.floor(d/4.1);k++){
            const u=(frost()*2-1)*w;
            const px=x+u*cos(a)+d*sin(a),pz=z+d*cos(a)-u*sin(a);
            const len=1.09+1.26*frost();
            b.add('box',px,py-.46,pz,len,.78,.99,0x885d51,0,a);
            if(frost()>.51)b.add('rock',px,py-.044,pz,len*.51,.16,.593,0xd6d7d3,0,a);
          }
        }
      }
    }
  }
  // Tile plinths and carved resort gates.
  const incline=z=>97*(1-(z+356)/114);
  for(const [x,z] of [[-26,-260],[-13,-296],[-12,-315],[-7.83,-339],[6.3,-326],[.82,-345.1]]){
    const y=incline(z);
    for(const side of [-1,1]){
      b.add('box',x+2.68*side,y+3.27,z,1.16,7.3,1.28,0xdbb689);
      b.add('box',x+2.68*side,y+5.11,z,1.37,.28,1.47,0x765835);
    }
    for(const side of [-1,1]){
      const xx=x+2.68*side;
      for(let j=0;j<6;j++){
        b.add('box',xx,y+.8*j+1.35,z,1.21,.065,1.34,0x846442);
        b.add('box',xx,y+.8*j+1.74,z+.66,.43,.24,.064,0xa78051,0,0,j%2?.49:-.49);
      }
      b.add('box',xx,y+5.98,z,1.86,.55,1.71,0xb08854);
      b.add('box',xx,y+.23,z,1.89,2.83,1.77,0xdfcaa3);
      b.add('box',xx,y+1.63,z,1.92,.131,1.8,0xebf2f7);
    }
    b.add('box',x,y+6.77,z,7.23,1.34,1.58,0xd1a577);
    b.add('box',x,y+7.04,z+.81,7.24,.18,.06,0x43668b);
    for(let k=-4;k<=4;k++)b.add('box',x+k*.62,y+6.62,z+.81,.36,.24,.065,k%2?0x814c32:0xa87841);
    b.add('box',x,y+7.48,z,7.62,.34,1.79,0xf9f3f0);
  }
  const races=Array.from({length:3},(_,index)=>{
    const riders=new T.Group();slope.add(riders);
    tick.push(t=>{
      const delta=(3.4+index*1.68)*Math.tanh(t-55.35);
      riders.position.set(.18*index*delta,-delta*97/114,delta);
    });
    return batch(riders);
  });
  for(let i=0;i<188;i++){
    const z=-252-rng()*93,x=(rng()-.5)*(z+356)*1.62;
    const y=incline(z);
    if((abs(x)<3&&z< -305)||abs(x)>z+348)continue;
    const s=.84+.46*rng();
    const team=races[i%3];
    athlete(team,[x,y+.03,z],s,'ski',[0xe93924,0x18223e,0x18657f,0xc94b18,0x262326,0x192130][i%6],(rng()-.5)*.43);
    team.add('limb',x+.36,y+.05,z+.14,.33,.026,1.11,0x626178,.706);
  }
  races.forEach(r=>r.finish());
  // Lift cables and enclosed gondolas.
  for(const sign of [-1,1]){
    // Offset the head station from the skier's take-off line. The fly-through
    // clears both pylons and the suspended cars all the way to the ridge.
    const station=sign*24;
    b.line([sign*22,18,-242],[station,114,-361],.052,0x322a28);
    b.add('mast',station,92,-361,.31,44,.31,0x5a544e);
    b.add('box',station,114,-361,4.17,.42,.58,0x493d32);
    for(const e of [-1,1]){
      b.line([station,110,-361],[station+e*1.93,114,-361],.124,0x635d5c);
      b.line([station,80,-361],[station+e*1.9,67,-360],.27,0x5a544e);
      for(let i=0;i<5;i++)b.add('mast',station+e*.39,114.15+.34*i,-361.34-.46*i,.29,.16,.29,0x26252c,0,0,1.57);
    }
    for(let i=0;i<4;i++){
      const car=new T.Group();slope.add(car);
      const shell=batch(car);
      const paint=0xbb1524,iron=0x2a2d34,glass=0x12394f;
      shell.line([0,0,0],[.43,-.47,0],.084,iron);
      shell.line([.43,-.47,0],[.43,-1.29,.03],.084,iron);
      shell.line([.43,-1.29,.03],[0,-1.69,.03],.087,iron);
      shell.add('box',0,-.08,0,.29,.28,.81,iron,.67);
      shell.add('box',0,-1.68,0,2.58,.21,2.57,0xdd2b26);
      shell.add('box',0,-1.79,0,2.72,.114,2.74,iron);
      shell.add('box',0,-3.37,0,2.6,.85,2.57,paint);
      shell.add('box',0,-3.84,0,2.47,.13,2.42,iron);
      shell.add('box',0,-3.55,0,2.63,.083,2.61,0xffab61);
      for(let j=0;j<4;j++){
        const a=j*TAU/4,c=cos(a),d=sin(a);
        for(const offset of [-1.22,-.41,.41,1.22]){
          const x=c*1.24+d*offset,z=-d*1.24+c*offset;
          shell.add('box',x,-2.4,z,.13,1.25,.114,iron,0,a);
        }
        for(const offset of [-.814,0,.814]){
          const x=c*1.24+d*offset,z=-d*1.24+c*offset;
          shell.add('box',x,-2.4,z,.084,1.18,.726,offset?glass:0x245268,0,a);
          shell.add('box',x+c*.05,-2.06,z-d*.05,.015,.24,.721,0x6386a1,0,a);
          shell.add('box',x+c*.05,-2.82,z-d*.05,.018,.25,.721,0x182539,0,a);
        }
        shell.add('box',1.33*c,-3.06,-1.33*d,.084,.056,2.58,0xe3d4c8,0,a);
        shell.add('box',1.33*c,-3.41,-1.33*d,.077,.83,.061,iron,0,a);
        shell.add('box',1.16*c,-3.932,-1.16*d,.16,.19,1.96,iron,0,a);
      }
      shell.finish();
      tick.push(t=>{
        const a=(i+.6)/4+sign*.045*Math.tanh((t-55.7)*.69);
        car.position.set(lerp(sign*22,station,a),18+96*a,-242-119*a);
        car.rotation.z=.057*sin(2.27*t+3.1*i+sign);
      });
    }
  }
  for(let i=0;i<1538;i++){
    const x=(rng()-.5)*418,z=-205-rng()*291;
    if(abs(x)<max(61,126-(abs(z+346)*.47)) || z> -327)continue;
    const h=3+rng()*8;
    b.add('fir',x,h*.41,z,h*.26,h,h*.26,0x1c2a2a);
    b.add('fir',x,h*.55,z,h*.198,h*.79,h*.198,0xffffff);
  }
  b.finish();
  const g=new T.Group();slope.add(g);
  const j=batch(g);
  athlete(j,[0,0,0],1.17,'board',0x252129,.14);j.finish();
  tick.push(t=>{
    const dt=t-56;
    const z=-349+dt*9;
    g.position.set(5.37+dt*12,incline(z)+4.58-5.1*dt*dt,z);
    g.rotation.set(-.45+dt*5.8,dt*5,-.42+dt*3.3);
    g.visible=abs(dt)<.99;
  });
}


function alpine(scene,uniforms,rng,noise,batch,tick){
  const {wall}=buildAlpine({scene,uniforms,shared,out,worldVertex,noise,batch,tick});
  const campers=batch(scene);
  athlete(campers,[1.1,212.4,-610],1.27,'cape',0x191924,-.08);
  athlete(campers,[2.48,210.71,-609.6],1.22,'climb',0x494332,-.2);
  campers.line([.683,214.51,-609.68],[wall(216,-610)+.24,216,-610],.024,0x20201c);
  campers.line([1.16,213.61,-610],[wall(214.5,-610),214.5,-610],.025,0x9e6526);
  const tip=[1.06,213.29,-609.99];
  campers.finish();
  const coat=grid(25,22,(u,v)=>[1.05+(u-.5)*(.48+v*.83)-.5*v,213.91-1.82*v,-610.13-.53*v+sin(u*19)*.073]);
  const cape=mesh(scene,coat,new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:`uniform float clk;varying vec3 p;
      void main(){p=position;
        p.x+=uv.y*.63*sin(clk*6.-uv.y*4.+uv.x);
        p.z+=uv.y*sin(clk*9.+uv.y*6.)*.33;
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
    fragmentShader:`varying vec3 p;
      void main(){vec3 normal=normalize(cross(dFdx(p),dFdy(p)));
        gl_FragColor=vec4(vec3(.002,.003,.004)+abs(normal.x)*vec3(.005,.009,.018),1.);
      `+out
  }));
  cape.frustumCulled=false;
  const climber=new T.Group();
  scene.add(climber);
  const pack=batch(climber);
  athlete(pack,[0,0,0],1.22,'hang',0xba3524,.04);
  pack.finish(2);
  const rope=mesh(scene,new T.CylinderGeometry(.015,.015,1,6),new T.MeshBasicMaterial({color:0x161722}));
  tick.push(t=>{
    const f=t-60.5;
    const x=1.16+.51*sin(f*3.28),z=-609.86-.25*cos(f*3.21);
    climber.position.set(x,207.77+.052*cos(4.3*f),z);
    climber.rotation.set(.018,.31*sin(f*4),.145*sin(3.28*f));
    const to=climber.localToWorld(vec(0,2.21,.12)),from=vec(...tip);
    rope.position.copy(from).lerp(to,.5);
    rope.scale.y=from.distanceTo(to);
    rope.quaternion.setFromUnitVectors(vec(0,1,0),to.sub(from).normalize());
  });
}

function squall(scene,uniforms,rng){
  const points=[],indices=[],phase=[],origins=[];
  for(let i=0;i<10504;i++){
    const p=vec((rng()-.58)*59,212+(rng()-.5)*42,-704+rng()*161);
    const r=.006+rng()**3*.017,d=.052+rng()**2*.31;
    const k=points.length/3;
    points.push(p.x-r,p.y,p.z,p.x+r,p.y,p.z,p.x,p.y+r,p.z+r,p.x+d,p.y+d*.96,p.z-d*.83);
    indices.push(k,k+1,k+3,k,k+2,k+3,k+1,k+2,k+3);
    const w=rng();phase.push(w,w,w,w);
    for(let j=0;j<4;j++)origins.push(p.x,p.y,p.z);
  }
  const g=geometry(points,indices);
  g.setAttribute('offset',new T.Float32BufferAttribute(phase,1));
  g.setAttribute('origin',new T.Float32BufferAttribute(origins,3));
  const flakes=mesh(scene,g,new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,
    vertexShader:`
      uniform float clk;
      attribute float offset;
      attribute vec3 origin;
      varying float a;
      void main(){
        float t=clk-59.;
        vec3 p=origin;
        p.x=mod(p.x+27.-t*(10.+4.*offset),59.)-33.;
        p.y=mod(p.y-191.-t*(9.+11.*offset),42.)+191.;
        p.z+=sin(t*4.+offset*31.)*.83;
        p+=position-origin;
        a=(.37+.56*offset)*(1.-smoothstep(17.,36.,distance(p,cameraPosition)));
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
      }`,
    fragmentShader:`
      uniform float storm;
      varying float a;
      void main(){
        gl_FragColor=vec4(.41,.54,.78,storm*a);
      `+out
  }));
  flakes.frustumCulled=false;
}


