// Absolute film time, independent of chapter names and UI. Adjacent samples run
// on the same clock. The first column is the start of a lens overlap, not a cut.
const shots=[
  ['wear'], ['orbit',0], ['orbit',1], ['blocks',0], ['sport',1], ['sport',2],
  ['storm',3], ['rink'], ['aerial'], ['roulette'], ['core',1], ['city']
].map(([id,variant])=>({id,variant,key:id+(variant??'')}));
const joins=[
  [10.83,11.44], [15.56,16.18], [21.53,21.94], [27.61,27.92], [29.38,29.99],
  [36.12,36.98], [43.32,44.11], [49.69,50.31], [62.47,63.15], [74.28,75.02], [77.37,77.84]
];
export function route(id,t){
  if(id==='idle'||id==='walk')return {first:{id,key:id==='walk'?'city':'wear'}};
  for(let i=0;i<joins.length;i++){
    const [a,b]=joins[i];
    if(t<=a)return {first:shots[i]};
    if(t<b)return {first:shots[i],second:shots[i+1],kind:i,phase:(t-a)/(b-a)};
  }
  if(t>83.16){
    return {first:shots.at(-1),second:{id:'city',variant:'arrival',key:'arrival'},kind:11,phase:Math.min(1,(t-83.16)/.87)};
  }
  return {first:shots.at(-1)};
}

export const passage=`
  uniform sampler2D depth,otherDepth;
  uniform vec4 planes;
  uniform float phase;
  uniform int kind;
  uniform vec2 axis;
  uniform mat4 rays;
  uniform vec3 gate;
  float rangeAt(float d,vec2 nf){return nf.x/(1.-d+d*nf.x/nf.y);}
  float random3(vec3 p){
    p=fract(p*vec3(.1031,.103,.0973));p+=dot(p,p.yxz+33.33);
    return fract((p.x+p.y)*p.z);
  }
  float field(vec3 p){
    vec3 a=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    vec3 m=vec3(1.,0.,0.);
    return mix(mix(mix(random3(a),random3(a+m.xyy),f.x),
                   mix(random3(a+m.yxy),random3(a+m.xxy),f.x),f.y),
               mix(mix(random3(a+m.yyx),random3(a+m.xyx),f.x),
                   mix(random3(a+m.yxx),random3(a+m.xxx),f.x),f.y),f.z);
  }
  float cloud(vec2 p){
    vec3 v=vec3(p*3.3,clock*3.5);
    return field(v)*.56+field(v*2.1)*.26+field(v*4.3)*.13+field(v*9.1)*.05;
  }
  float soft(float v,float width){return smoothstep(-width,width,v);}
  void main(){
    vec3 a=texture2D(mainTex,u).rgb,b=texture2D(glowTex,u).rgb;
    float za=rangeAt(texture2D(depth,u).x,planes.xy);
    float zb=rangeAt(texture2D(otherDepth,u).x,planes.zw);
    vec2 p=(u-.5-axis)*vec2(pixel.y/pixel.x,1.);
    float t=phase, k=t*t*(3.-2.*t),w=k,r=length(p);
    float env=16.*t*t*(1.-t)*(1.-t);
    vec3 light=vec3(0.);
    if(kind==0){
      // Visor electronics power on inside the eyepiece, followed by the shutter.
      float edge=length(p*vec2(.41,1.66));
      w=soft(1.52*t-.19-edge,.17);
      a*=1.-.92*k;
      float led=exp(-abs(p.y)*19.-abs(p.x+.98-1.78*t)*2.3);
      light=vec3(.92,.001,.013)*env*led;
    }else if(kind==1){
      float fog=cloud(p/(.47+1.5*t))-.5;
      float edge=1.92*t-.34-r+.5*fog;
      w=soft(edge,.31);
      // A cold wave of scattered light travels out around a still-visible star.
      float wave=exp(-3.7*abs(edge));
      a*=1.-env*.76;
      light=(vec3(.009,.38,1.85)*wave*(1.12+fog)+
        vec3(.26,1.14,2.38)*exp(-r*2.6)*smoothstep(.22,.5,t))*env;
    }else if(kind==2){
      float hull=1.-smoothstep(5.,43.,za);
      w=soft(2.*t-.25-r*.84-.35*hull+.14*(1.-smoothstep(0.,30.,zb)),.21);
      float f=length(p-vec2(3.68*t-1.32,-.22+.32*t));
      light=env*vec3(.07,.33,.94)*(.5+4.*exp(-f*6.)+1.56*exp(-abs(p.y+.11)*29.));
    }else if(kind==3){
      vec2 h=abs(p-vec2(.02,.15));
      float arch=length(vec2(h.x*1.13,max(0.,p.y-.08)+h.y*.45));
      float solid=1.-smoothstep(3.,49.,za);
      w=soft(2.58*t-.21-arch-.54*solid,.238);
    }else if(kind==4){
      // Keep the close fibres as the seam sweeps left to right.
      float turf=1.-smoothstep(.13,20.,za);
      float edge=u.x-p.y*.18+.38*p.y*p.y+.16*turf;
      float seam=smoothstep(.01,.13,a.b-a.r);
      w=soft(1.61*t-.21-edge+.15*seam,.136);
      // Once the near eye is inside the seam, open pixels must show the
      // arena beyond the lip, including the corners below the passing rail.
      float gap=smoothstep(70.,142.,za);
      w=max(w,gap*smoothstep(.21,.49,t));
      w=max(w,smoothstep(.4,.65,t)*(1.-smoothstep(.002,.018,max(a.r,max(a.g,a.b)))));
      // Let the last strip of turf clear the eye before passing under the
      // surface, where the capsule is already behind the near clipping plane.
      float clearLip=smoothstep(.44,.71,t-.021*p.y);
      w=max(w,clearLip);
      // The bank of arena lights becomes visible below the projecting rail.
      float glint=exp(-abs(1.61*t-.21-edge+.15*seam)*8.);
      light=vec3(.021,.142,.314)*env*glint*(.17+.83*seam)*(1.-clearLip);
    }else if(kind==5){
      float rim=1.96*t*t-.19-r;
      float fog=cloud(p/(.49+t));
      w=soft(rim+.29*(fog-.5),.24);
      light=vec3(.12,.22,.36)*env*fog*(.34+1.79*exp(-abs(rim)*5.));
    }else if(kind==6){
      // Intersect each outgoing eye ray with the storm ring in world
      // space. The ice rink stays within the actual rim, even off-axis.
      vec3 dir=mat3(rays)*vec3(u*2.-1.,1.);
      vec2 hit=dir.xy*(gate.z/min(-.035,dir.z))-gate.xy;
      float fog=cloud(hit*.043);
      float edge=6.99-length(hit)+1.55*(fog-.5);
      float aperture=soft(edge,.56+2.02*t);
      w=mix(aperture,1.,smoothstep(-4.,1.,gate.z));
      w*=smoothstep(.0,.21,t);
      float mist=(1.-smoothstep(.41,.94,t))*(.38+.56*fog);
      b=mix(b,vec3(.014,.062,.105)*(.52+fog),mist);
      float closeUp=smoothstep(-15.,-4.,gate.z);
      // Fog rolls past the lens after the LED rim clears the view.
      a=mix(a,a/(1.+a*.82),closeUp);
      float haze=cloud(1.6*p+vec2(.32*t,.47*t));
      float scatter=smoothstep(.52,.79,t)*(1.-smoothstep(.8,1.,t));
      float side=smoothstep(.22,1.09,r);
      light=vec3(.29,.51,.78)*env*(.09+fog)*exp(-abs(edge)*.73)*(1.-w*.62);
      light+=vec3(.33,.46,.64)*scatter*haze*(.28+side*1.07);
    }else if(kind==7){
      vec2 q=p/(.23+t*t);
      float fog=cloud(q)-.5;
      float edge=1.81*t-.45-r+.63*fog;
      w=soft(edge,.33);
      float ripple=exp(-abs(edge)*8.);
      light=vec3(.8,.88,1.35)*(1.2+fog)*(.66*ripple+1.23*exp(-r*4.2))*env;
    }else if(kind==8){
      float fog=cloud(p+vec2(.53*t,-.29*t));
      float cliff=1.-smoothstep(2.,70.,za);
      w=soft(t*1.78-.76+p.x*.21-p.y*.18-.28*cliff+.57*(fog-.5),.24);
      light=env*vec3(.046,.062,.077)*fog;
    }else if(kind==9){
      float globe=1.-smoothstep(.1,68.,za);
      float openSpace=smoothstep(.6,125.,za);
      w=soft(t*1.92-.35-.68*r-.36*globe+.14*openSpace,.18);
    }
    // Make both endpoints exact, even while looking away from a portal.
    w=mix(w,k,1.-smoothstep(0.,.16,min(t,1.-t)));
    gl_FragColor=vec4(mix(a,b,w)+light,w);
  }
`;
