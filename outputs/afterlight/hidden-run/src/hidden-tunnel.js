// The entire road is measured along the same centreline as the reverse driver.
// Survey coordinates are (right, elevation, station), in metres. The first
// 35 m continue the open cut at the start. The exit sky opens again at 1680.
import * as T from 'three'
import {randomStream,SplatBuilder} from './gaussian.js'
const {PI,cos,sin,hypot,abs}=Math
const {smoothstep:ss,lerp,clamp}=T.MathUtils
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
const DARK=0,IRON=1,HEAT=2,TRIM=3,CORE=4,LED=5,GLASS=6,PIPE=7,COLD=8,TURN=9,GRID=10,LAMP=11
const sides=[-1,1],mask=29

// Flat stamped parts share a packed surface profile and a metric UV frame.
// Profile seams are evaluated with pixel-footprint filtering, including the
// narrow phosphor edge on the real metal, without duplicate line geometry.
function shop(map=(x,y,s)=>[x,y,-s]){
  const pos=[],code=[],indices=[],uv=[]
  const P=(x,y,s)=>map(x,y,s)
  const distance=(a,b)=>hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])
  function quad(a,b,c,d,mat=0,tex){
    const i=pos.length/3,u=distance(a,b),v=distance(a,d)
    pos.push(...a,...b,...c,...d)
    if(tex)uv.push(...tex)
    else uv.push(0,0,u,v,u,0,u,v,u,v,u,v,0,v,u,v)
    code.push(mat,mat,mat,mat)
    indices.push(i,i+1,i+2,i,i+2,i+3)
  }
  function connect(a,b,m){
    for(let i=0;i<a.length;i++){
      const j=(i+1)%a.length
      quad(a[i],a[j],b[j],b[i],m)
    }
  }
  function box(x,y,s,w,h,z,mat){
    const corners=k=>[P(x-w/2,y-h/2,k),P(x+w/2,y-h/2,k),P(x+w/2,y+h/2,k),P(x-w/2,y+h/2,k)]
    const a=corners(s-z/2),b=corners(s+z/2)
    quad(...a,mat);quad(...b,mat);connect(a,b,mat)
  }
  function bar(a,b,r,mat,n=4,r2=r){
    const z=V(...b).sub(V(...a)).normalize()
    const x=V().crossVectors(z,abs(z.y)>.98?V(1,0,0):V(0,1,0)).normalize()
    const y=V().crossVectors(z,x)
    const ring=(c,R)=>Array.from({length:n},(_,i)=>{
      const q=2*PI*(i+.5)/n,p=V(...c).addScaledVector(x,cos(q)*R).addScaledVector(y,sin(q)*R)
      return P(p.x,p.y,p.z)
    })
    const A=ring(a,r),B=ring(b,r2)
    connect(A,B,mat)
    if(n===4){quad(...A,mat);quad(...B,mat)}
  }
  function face(a,b,c,d,m){quad(P(...a),P(...b),P(...c),P(...d),m)}
  function emit(){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3))
    g.setAttribute('tool',new T.Float32BufferAttribute(code,1))
    g.setAttribute('frame',new T.Float32BufferAttribute(uv,4))
    g.setIndex(indices)
    g.computeBoundingSphere()
    return g
  }
  return {P,box,bar,face,connect,quad,emit}
}
const structuralVertex=`
attribute float tool;
attribute vec4 frame;
varying vec3 p;
varying vec4 f;
varying float kind;
void main(){
  vec4 v=vec4(position,1.);
  #ifdef USE_INSTANCING
    v=instanceMatrix*v;
  #endif
  p=(modelMatrix*v).xyz;
  f=frame;kind=tool;
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`
const common=`
uniform float elapsed;
uniform vec3 chassis;
uniform float power;
uniform vec3 mist;
uniform vec3 axle;
varying vec3 p;
varying vec4 f;
float hash21(vec2 q){
  vec3 p3=fract(q.xyx*vec3(.1031,.1030,.0973));
  p3+=dot(p3,p3.yzx+33.33);
  return fract((p3.x+p3.y)*p3.z);
}
float lines(float q,float w){
  float a=max(.00001,fwidth(q));
  return (1.-smoothstep(w-a*.58,w+a*.58,abs(fract(q+.5)-.5)))*min(1.,w*2./a)
    *(1.-smoothstep(.33,.89,a));
}
vec3 atmosphere(vec3 color,float d){
  return mix(color,mist,1.-exp(-.000039*d*d));
}
vec3 electric=vec3(.005,1.,.218);
vec3 mint=vec3(.010,1.,.136);
vec3 jade=vec3(.062,.552,.40);
`
const structuralFragment=common+`
varying float kind;
void main(){
  vec3 ray=cameraPosition-p;
  float depth=length(ray);
  vec3 V=ray/max(.01,depth);
  vec3 n=normalize(cross(dFdx(p),dFdy(p)));
  vec3 r=reflect(-V,n);
  float fres=pow(1.-clamp(dot(n,V),0.,1.),3.);
  vec2 edge=min(f.xy,f.zw-f.xy);
  vec2 da=max(fwidth(f.xy),vec2(.0001));
  float w=kind>2.5?.010:.006;
  vec2 stripe=(1.-smoothstep(w-da*.62,w+da*.62,edge))*min(vec2(1.),w/da);
  float rim=max(stripe.x,stripe.y);
  float roll=exp(-25.*max(0.,min(edge.x,edge.y)));
  float brush=hash21(floor(f.xy*vec2(600.,6.)))-.5;
  float dirt=1.+.16*brush*(1.-smoothstep(.001,.008,da.x));
  float daylight=smoothstep(-.1,.97,r.y);
  float shine=pow(max(dot(r,normalize(vec3(.33,.73,.54))),0.),13.);
  float halo=pow(max(1.-abs(.21-r.y),0.),13.);
  vec3 sky=vec3(.4,.63,.74)*daylight + vec3(.27,.51,.48)*shine + jade*halo;
  vec3 P=p-chassis;
  float head=max(0.,dot(normalize(P),-axle));
  vec3 car=vec3(.43,.77,1.)*(pow(head,15.)*.48+power*.045)*exp(-length(P)*.21);
  vec3 c=(vec3(.003,.008,.008)+vec3(.004,.017,.012)*max(n.y,0.))+
      sky*(.024+.081*fres)*(.14+smoothstep(-10.,-3.,p.y)*.86)+car;
  // Trackside induction bars, phase-shifted LEDs and phosphor junctions.
  float sweep=pow(.5+.5*cos(p.y*2.6-elapsed*3.4),13.);
  float diode=1.-.66*lines(p.y*33.,.18);
  if(kind<.5)       c=c*.38+(.091*rim+.006*roll)*jade;
  else if(kind<1.5) c+=jade*(.14*rim+.02*roll);
  else if(kind<2.5) c=c*.5+(.51*rim+.045*roll)*electric;
  else if(kind<3.5) c=c*.65+(.84*rim+.094*roll)*mint;
  else if(kind<4.5) c+=electric*(.55+rim*.6+sweep*.95)*diode;
  else if(kind<5.5) c+=electric*(1.6+.85*rim+.26*cos(p.x*.34+p.z*.31+elapsed*4.));
  else if(kind<6.5) c+=jade*(rim+.085*roll+.02);
  else if(kind<7.5) c=c*1.5+jade*(rim*.13+roll*.035);
  else if(kind<8.5) c+=vec3(.11,1.,.82)*(.36+.3*rim+.19*sweep);
  else if(kind<9.5) {
    float pulse=.5+.5*cos(length(P)*.9-elapsed*5.);
    c+=mint*(.70+rim*.65+pulse*pulse*1.65)*diode;
  }
  else if(kind<10.5)c+=jade*(.07*roll+.66*rim)+jade*.23*lines(f.x*5.,.05);
  else c+=vec3(.16,1.,.17)*(diode*1.72+rim*1.3);
  c*=dirt;
  float frost=pow(max(0.,1.-abs(dot(r,normalize(vec3(.2,.09,.82))))),7.);
  if(kind<3.5||abs(kind-7.)<.5)c+=jade*(.036*roll+frost*.015);
  c*=mix(.27,1.,smoothstep(-22.,-8.,p.y));
  gl_FragColor=vec4(atmosphere(c,depth),1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`

const deckFragment=common+`
uniform mat4 reflected;
uniform sampler2D plate;
uniform float coated;
uniform float progress;
void main(){
  vec3 ray=cameraPosition-p;
  float d=length(ray);
  vec3 V=ray/d;
  float x=f.x,s=f.y, transverse=abs(x);
  float fres=pow(1.-max(0.,V.y),4.);
  float grain=hash21(floor(f.xy*670.));
  float lateral=hash21(floor(f.xy*vec2(315.,4.)));
  float grit=.7*grain+.3*lateral-.5;
  grit*=1.-smoothstep(.0014,.03,fwidth(x));
  float facet=(abs(fract(x/.936+.5)-.5));
  float seam=max(lines(x/.936,.0034),lines(s/7.2,.00069));
  float wet=.7+.2*cos(x*4.3+s*.18)+grit*.18;
  vec4 uv=reflected*vec4(p,1.);
  vec2 Q=uv.xy/uv.w*.5+.5;
  Q+=grit*vec2(.002,.003);
  float blur=(.00068+fres*.00165)*wet;
  vec3 r=texture2D(plate,Q).rgb*.34;
  r+=texture2D(plate,Q+vec2(.00085,blur)).rgb*.21;
  r+=texture2D(plate,Q-vec2(.00085,blur)).rgb*.21;
  r+=texture2D(plate,Q+vec2(0.,blur*2.)).rgb*.12;
  r+=texture2D(plate,Q-vec2(0.,blur*2.)).rgb*.12;
  vec3 c=mix(vec3(.005,.012,.015),vec3(.025,.051,.046),wet*wet*.69);
  float rail=exp(-3.4*(2.9-transverse));
  c+=electric*.052*rail+electric*lines(x/.936,.0034)*.17;
  c+=electric*(.26+.14*power)*exp(-220.*abs(transverse-2.38));
  c+=r*(.142+.335*fres)*coated*(1.-smoothstep(26.,61.,abs(s-progress)));
  c*=max(.1,1.-seam*.7);
  // Low white headlights shine back towards the camera when reversing.
  vec3 pc=p-chassis;
  float dz=dot(pc,axle);
  float spill=clamp(-dz*.76-1.,0.,1.)*exp(min(0.,.23*(dz+2.5)));
  c+=vec3(.083,.119,.117)*spill*exp(-1.16*abs(transverse-.72));
  c+=vec3(.25,.017,.006)*smoothstep(1.55,2.1,dz)*exp(-abs(dz-2.1)*2.-abs(transverse-.88)*8.);
  c*=1.-.86*exp(-1.1*pow(abs(x),4.)-.044*pow(abs(dz),4.));
  c+=electric*.025*(.58+.42*cos(.52*s))*pow(transverse*.347,4.);
  // The last ramp has a segmented illuminated advance arrow embedded in the bed.
  if(s>=1662.){
    float row=(s+transverse*.59)/4.8;
    float arrow=(1.-smoothstep(.10,.13,abs(fract(row)-.5)))*(1.-smoothstep(1.84,1.9,transverse));
    float scan=pow(.5+.5*cos(row*1.39-elapsed*6.),4.);
    float grid=max(lines(x*4.,.022),lines(s*4.,.027));
    float amount=smoothstep(1662.,1680.,s)*(1.-smoothstep(1728.,1740.,s));
    c+=electric*amount*(arrow*(.096+.33*grid+scan*.67)+.07*grid);
    c+=vec3(.19,.20,.18)*smoothstep(1680.,1738.,s);
  }
  gl_FragColor=vec4(atmosphere(c,d),1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`

const veilFragment=common+`
void main(){
  vec3 toEye=cameraPosition-p;
  float d=length(toEye);
  float x=f.x,s=f.y;
  vec2 uv=vec2(x*.36,s*.25);
  vec2 cell=floor(uv);
  float seed=hash21(cell);
  float pane=hash21(floor(uv*vec2(.25,.25)));
  float plate=max(lines(uv.x,.0065),lines(uv.y,.0055));
  float fiber=max(lines(uv.y*3.,.0048),lines(uv.x*3.,.0037));
  float span=max(lines(uv.y*.25,.0032),lines(uv.x*.33,.0028));
  float pulse=exp(-19.*abs(fract(s*.036-elapsed*.16)-.5));
  float edge=smoothstep(3.,11.2,abs(x));
  float slope=1.-abs(normalize(toEye).y);
  float fade=1.-smoothstep(65.,167.,d);
  float trace=lines((s+.38*cell.x-elapsed*6.)/18.,.0026);
  float spark=span*step(.635,seed)+trace*step(.91,seed);
  float bus=lines(uv.x*1.4-.037*floor(s*.03125),.007)*step(.51,seed);
  float panel=1.-smoothstep(.0,.085,abs(fract(uv.y+.5)-.5));
  float etch=.5*plate+.23*fiber+.37*span+.42*bus+.16*panel;
  float alpha=.107+.141*seed+.052*pane+.079*slope+.113*edge;
  alpha+=etch+.21*spark+(.07+etch*.15)*pulse;
  vec3 c=mix(vec3(.001,.149,.092),vec3(.001,.085,.060),slope);
  c+=electric*(1.62*etch+1.1*spark+.18*pulse);
  c+=jade*.18*step(.63,seed)*lines(uv.x*18.,.075);
  c*=1.+.12*edge;
  gl_FragColor=vec4(c,clamp(alpha*fade,0.,.86));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`

// An expansion bay sits between adjacent foundation rows. The travelling
// surface is narrow, with a deep machinery shaft visible past the twin rails.
function ribbedBay(){
  const B=shop(),{box,bar}=B
  // Outer flange and bonded central glass. Lamination split in the return leg.
  box(0,-2.43,0,.48,20.74,.58,DARK)
  for(const j of sides){
    box(.31*j,-2.43,0,.164,20.8,.84,IRON)
    box(.41*j,-1.64,0,.044,18.1,.45,HEAT)
    box(.439*j,-.31,0,.016,10.9,.13,CORE)
    box(.15*j,.67,.322,.135,11.65,.068,TRIM)
    for(const k of sides){
      bar([j*.405,-11,k*.39],[j*.405,7.91,k*.39],.026,PIPE,6)
      box(.293*j,6.95,k*.47,.046,1.65,.024,COLD)
    }
  }
  for(const y of [-8.6,-1.3,.53,5.93,7.58]){
    box(0,y,0,.98,.28,1.03,IRON)
    box(0,y+.126,0,.98,.033,1.04,HEAT)
    for(const k of sides)box(.51*k,y,0,.06,.14,.61,DARK)
  }
  for(const y of [-7.3,-5.27,-4.15,2.86,3.84,4.82]){
    box(0,y,0,.93,.065,.883,PIPE)
    box(0,y+.046,0,.922,.02,.875,HEAT)
  }
  return B.emit()
}
function latticeModule(){
  const B=shop(),{box,bar}=B
  // Measured outwards from a side pylon into the service gallery.
  box(2.72,6.64,0,5.53,.51,.63,IRON)
  box(2.72,6.98,0,5.53,.11,.76,PIPE)
  box(2.83,6.33,0,5.24,.087,.78,HEAT)
  box(2.81,6.26,0,4.14,.042,.16,COLD)
  box(2.4,-2.91,0,6.34,.37,.54,IRON)
  bar([.1,3.64,0],[2.88,6.52,0],.29,IRON)
  bar([3.27,6.42,0],[5.14,4.07,0],.34,HEAT)
  bar([.2,-6.14,0],[4.44,-2.9,0],.25,HEAT)
  for(const j of sides){
    bar([.41,3.51,j*.19],[3.01,6.27,j*.19],.048,HEAT)
    bar([.56,3.25,j*.19],[3.23,6.24,j*.19],.022,PIPE)
  }
  for(let i=0;i<4;i++){
    const x=1.12+1.04*i
    box(x,7.37,0,.73,.65,.95,DARK)
    box(x,7.65,0,.9,.16,1.1,HEAT)
    for(let j=0;j<3;j++)box(x-.185+j*.185,7.29,0,.055,.47,1.021,PIPE)
  }
  return B.emit()
}
function underBeam(){
  const B=shop(),{box,bar}=B
  for(const y of [-.46,-1.54]){
    box(0,y,0,12.96,.18,.41,IRON)
    box(0,y-.132,0,12.96,.045,.45,HEAT)
  }
  for(let k=-6;k<6;k++)bar([k,k%2?-1.46:-.51,0],[k+1,k%2?-.51:-1.46,0],.11,PIPE)
  for(const j of sides){
    box(2.91*j,-.66,0,.88,.86,.84,DARK)
    box(2.93*j,-.68,0,.98,.1,.9,HEAT)
    bar([2.62*j,-.48,0],[5.76*j,-4.87,0],.27,IRON)
    bar([2.34*j,-.47,0],[5.73*j,-5.23,0],.063,HEAT)
    bar([3.32*j,-.41,0],[6.45*j,-2.2,0],.09,PIPE)
  }
  return B.emit()
}
function crossing(){
  const B=shop(),{box,bar}=B
  for(const y of [6.65,7.71]){
    box(0,y,0,12.6,.13,.52,IRON)
    box(0,y+.094,0,12.6,.052,.63,HEAT)
  }
  for(let i=-6;i<6;i++){
    bar([i,i%2?6.7:7.66,0],[i+1,i%2?7.66:6.7,0],.123,IRON)
    bar([i,6.7,0],[i,7.67,0],.06,PIPE)
  }
  for(const j of sides){
    box(j*5.,6.37,0,2.37,.35,.58,DARK)
    box(j*5.,6.17,0,1.74,.041,.38,COLD)
    bar([j*4.52,6.48,0],[j*6.12,4.75,0],.18,HEAT)
  }
  return B.emit()
}
function spindle(){
  const B=shop(),{bar,box}=B
  // Fluted lamps below the bridge. Spindle is visible down to the flywheel.
  const post=(y0,y1,r,g,m)=>bar([0,y0,0],[0,y1,0],r,m,12,g)
  post(-7.,1.88,.181,.154,PIPE)
  for(const y of [-1.36,-.93,.03,.74,1.42,1.92,2.73]){
    post(y-.15,y,.243,.262,IRON)
    post(y,y+.03,.28,.23,TRIM)
  }
  post(1.51,1.79,.24,.5,IRON)
  post(1.77,2.8,.36,.36,DARK)
  post(2.79,2.87,.5,.17,PIPE)
  for(let i=0;i<8;i++){
    const t=PI*.25*i,x=cos(t)*.43,z=sin(t)*.43
    bar([x,1.67,z],[x,2.73,z],.085,TRIM,6)
    bar([x,2.73,z],[x,2.906,z],.085,LAMP,6,.002)
    bar([x,1.661,z],[x,1.51,z],.085,LED,6,.002)
    bar([1.17*x,1.763,1.17*z],[1.17*x,2.68,1.17*z],.023,LAMP)
    bar([x*.38,-1.23,z*.38],[x*.38,1.68,z*.38],.025,HEAT)
  }
  for(const y of [1.785,2.664]){
    post(y,y+.061,.554,.554,HEAT)
    post(y+.063,y+.092,.57,.57,LAMP)
  }
  bar([-.59,-.64,0],[.59,-.64,0],.632,IRON,12)
  for(const j of sides){
    bar([.55*j,-.64,0],[.69*j,-.64,0],.645,HEAT,12,.54)
    bar([.68*j,-.64,0],[.76*j,-.64,0],.545,IRON,12,.22)
    bar([.751*j,-.64,0],[.78*j,-.64,0],.22,LAMP,12,.01)
  }
  return B.emit()
}
function arrows(){
  const B=shop()
  // Front and rear caps plus the bevelled return. No alpha cards.
  function arrow(x,z,m,h){
    const seg=(k,y,d)=>B.P(x+(k-.5*abs(y))*.83,y*h,z+d)
    for(const sign of sides){
      for(const side of [-.056,.056]){
        B.quad(seg(.02,0,side),seg(.57,0,side),seg(.57,sign,side),seg(.02,sign,side),m)
      }
      for(const k of [.02,.57])B.quad(seg(k,0,-.056),seg(k,0,.056),seg(k,sign,.056),seg(k,sign,-.056),HEAT)
      B.quad(seg(.02,sign,.056),seg(.57,sign,.056),seg(.57,sign,-.056),seg(.02,sign,-.056),IRON)
    }
  }
  for(let k=-1;k<2;k++)arrow(.743*k,0,k===0?TURN:k<0?HEAT:CORE,k===0?.93:.71)
  return B.emit()
}
function wreckingBall(){
  const B=shop()
  // Radius 1.95 m, suspended beyond the transparent divider.
  const point=(j,i,r)=>[r*sin(j)*cos(i),-9.24+r*cos(j),r*sin(j)*sin(i)]
  const n=28
  for(let k=0;k<n;k++){
    const s=k*2*PI/n,e=(k+1)*2*PI/n
    for(let j=0;j<18;j++){
      const a=j*PI/18,b=(j+1)*PI/18,m=j===5||j===12?LED:k%7===1?TURN:DARK
      B.face(point(a,s,1.95),point(a,e,1.95),point(b,e,1.95),point(b,s,1.95),m)
    }
  }
  for(let j=0;j<5;j++)B.bar([0,-7.73+j*.21,0],[0,-7.52+j*.21,0],.53-.078*j,j%2?HEAT:IRON,10)
  for(let k=0;k<14;k++)B.bar([0,-k*.5,0],[0,-k*.5-.51,0],k%2?.091:.067,k%2?DARK:IRON,6)
  return B.emit()
}
function crane(){
  const B=shop(),{bar,box}=B
  for(const j of sides)for(const k of sides){
    bar([10.1+.74*j,-5,k*.74],[10.1+.74*j,25.3,k*.74],.13,HEAT)
    bar([-4,19.94+j*.72,k*.77],[15.4,19.94+j*.72,k*.77],.135,TRIM)
  }
  for(let i=0;i<19;i++)for(const j of sides){
    const x0=i-4,x1=i-3,y0=(i%2?-.72:.72),y1=-y0
    bar([x0,19.94+y0,.77*j],[x1,19.94+y1,.77*j],.072,IRON)
    bar([10.1+y0,i*1.34,.74*j],[10.1+y1,i*1.34+1.34,.74*j],.087,IRON)
    bar([10.1+.74*j,i*1.34,y0],[10.1+.74*j,i*1.34+1.34,y1],.087,HEAT)
  }
  for(const j of sides){
    bar([10.1,25,j*.5],[-3.71,20.29,j*.58],.046,IRON,6)
    bar([10.1,25,j*.5],[14.88,20.45,j*.58],.042,IRON,6)
  }
  box(10.1,18.24,0,2.37,1.7,2.3,DARK)
  box(13.68,18.91,0,2.86,1.59,1.92,HEAT)
  box(0,19.11,0,1.98,.73,2.01,IRON)
  box(0,18.73,0,1.58,.067,1.27,CORE)
  return B.emit()
}

// Build the continuous profiles separately from repeated machinery. Each
// expansion bay reaches the exact same survey point as its neighbour.
function civil(path,a,b){
  const B=shop((x,y,s)=>path.at(s,x,y).toArray()),{P,box,bar,quad,face}=B
  const D=shop(),G=shop()
  const section=(x,s)=>P(x,.032*ss(abs(x),1.08,2.72),s)
  const embed=(kit,x,u,z,v,h)=>{
    const corners=h===0?section:(x,s)=>P(x,h,s)
    kit.quad(corners(x,u),corners(z,u),corners(z,v),corners(x,v),0,
      [x,u,0,0,z,u,0,0,z,v,0,0,x,v,0,0])
  }
  const cuts=[-2.72,-1.19,1.19,2.72]
  for(let u=a;u<b;u+=2){
    const v=Math.min(u+2,b)
    for(let i=0;i<3;i++)embed(D,cuts[i],u,cuts[i+1],v,0)
    if(v>35&&u<1680)embed(G,-11.76,Math.max(u,35),11.76,Math.min(v,1680),8.02)
    // The shoulder is a folded extrusion. No floating vertex-coloured strips.
    for(const j of sides){
      const profile=[[2.72,.032],[2.76,.072,IRON],[2.81,.073,HEAT],[2.836,.049,IRON],
        [2.914,.049,LED],[2.93,.084,PIPE],[3.08,.084,IRON],[3.132,.004,PIPE],
        [3.132,-.107,DARK],[3.08,-.148,HEAT],[3.08,-.29,IRON],[3.113,-.312,PIPE],
        [3.113,-.355,TRIM],[3.045,-.412,IRON],[2.72,-.41,DARK]]
      for(let i=1;i<profile.length;i++){
        const [x,y]=profile[i-1],[X,Y,m]=profile[i]
        face([j*x,y,u],[j*X,Y,u],[j*X,Y,v],[j*x,y,v],m)
      }
      if(u<35||u>=1680&&u<1730){
        const d=u<35?6.38:5.32,top=u<35?9.72:Math.max(.7,-P(0,0,u)[1])
        const end=u<35?Math.min(35,v):v
        const next=u<35?9.72:Math.max(.7,-P(0,0,end)[1])
        face([j*d,-.61,u],[j*d,-.61,end],[j*d,next,end],[j*d,top,u],IRON)
        face([j*3.08,-.46,u],[j*d,-.46,u],[j*d,-.46,end],[j*3.08,-.46,end],DARK)
        face([j*d,top,u],[j*d,next,end],[j*(d+5.1),next,end],[j*(d+5.1),top,u],IRON)
        if(u===1680){
          // Closing jambs prevent a view through the pit into empty sky.
          box(j*9.62,-1.94,1680.28,8.63,23.85,.56,DARK)
          box(j*5.61,4.13,1680.18,.63,8.62,.88,HEAT)
          box(j*5.26,4.06,1679.81,.12,8.27,.17,LED)
          box(j*8.37,8.74,1679.84,6.37,.43,.61,HEAT)
          for(let i=0;i<4;i++){
            const x=j*(6.44+i*1.38)
            box(x,2.74,1679.74,.7,11,.54,IRON)
            box(x,2.74,1679.43,.15,11,.055,CORE)
            for(let k=0;k<4;k++)box(x,-1+k*2.1,1679.64,1.1,.238,.85,HEAT)
          }
          box(2.68*j,-6.77,1680.11,5.36,12.63,.22,DARK)
        }
        for(const y of [.25,.48,top*.89]){
          const w=y===.48?.041:.09
          const y1=y===top*.89?next*.89:y
          face([j*(d-.025),y,u],[j*(d-.025),y1,end],[j*(d-.025),y1+w,end],[j*(d-.025),y+w,u],y===.25?CORE:HEAT)
        }
      }
    }
    face([-2.72,-.41,u],[2.72,-.41,u],[2.72,-.41,v],[-2.72,-.41,v],DARK)
  }
  for(let u=a;u<Math.min(1680,b);u+=6){
    const v=Math.min(b,u+6,1680)
    for(const j of sides){
      const x=11.84*j
      // Compressed service floors on both sides of the exposed lane.
      const noise=sin(u*1.956+j)*.5+.5
      const cut=lerp(0,.70,noise)
      face([x,-14,u],[x,8,u],[x,8,v],[x,-14,v],DARK)
      face([0,-14,u],[x,-14,u],[x,-14,v],[0,-14,v],IRON)
      for(const y of [-10.6,-5.28,.51,4.49,7.63]){
        const k=(11.38-cut)*j,high=abs(y)<5.1
        box(k,y,(u+v)*.5,1.23,high?.34:.47,v-u,IRON)
        box(k-j*.7,y+.089,(u+v)*.5,.17,.067,v-u,high?HEAT:PIPE)
        if(high&&noise>.31)box(k-j*.51,y+.71,(u+v)*.5,.42,.68,v-u-.24,GRID)
      }
      for(let k=0;k<4;k++){
        const y=-1.63+k*.35,xx=(9.73+cut)*j
        bar([xx,y,u],[xx,y,v],.171,k===2?HEAT:PIPE,8)
      }
      bar([10.8*j,3.45,u],[10.8*j,3.45,v],.42,PIPE,8)
      for(let k=0;k<3;k++){
        const x=(7.39+k*.71)*j
        bar([x,7.46,u],[x,7.46,v],k===0?.162:.31,k===1?HEAT:PIPE,8)
      }
      for(const k of [-2.48,-1.48,-.38,.38,1.48,2.48]){
        if(noise>.18)box(11.37*j,2.08,(u+v)*.5+k,.43,2.5,.14,IRON)
      }
      box(8.61*j,-3.14,(u+v)*.5,4.92,.084,v-u,DARK)
      box(6.21*j,-2.24,(u+v)*.5,.054,.064,v-u,HEAT)
      box(6.21*j,-2.65,(u+v)*.5,.039,.029,v-u,PIPE)
      for(const y of [-8.43,-7.89,-7.51]){
        bar([4.41*j,y,u],[4.41*j,y,v],.18,abs(y+7.89)<.01?HEAT:PIPE,6)
      }
      if(u>=34){
        const side=7.91*j
        face([side,7.98,u],[x,7.98,u],[x,7.98,v],[side,7.98,v],DARK)
      }
      if(noise>.4)bar([10.13*j,-2.96,u],[10.13*j,3.64,v],.132,HEAT)
      // Insulated bus duct and inspection run beneath the road.
      for(const y of [-3.87,-4.27,-4.63])
        bar([2*j,y,u],[2*j,y,v],.162,y===-4.27?TRIM:PIPE,6)
    }
  }
  for(let s=a;s<b&&s<1730;s+=4)if(s<35||s>=1680){
    for(const j of sides){
      const x=s<35?5.86:4.94,h=s<35?9.74:Math.max(.64,-P(0,0,s)[1])
      box(x*j,h*.5,s,.49,h,.57,IRON)
      box((x-.279)*j,h*.5,s,.076,h,.265,CORE)
      for(let q=0;q<4;q++)box(x*j,h*.23*(q+1),s,.67,.067,.69,PIPE)
      if(s<35||s<1722){
        for(let q=1;q<5;q++){
          const y=h*.18*q
          bar([x*j,y,s],[x*j,y,s+3.9],.056,q===2?HEAT:PIPE,6)
          box(x*j,y,s+.07,.85,.092,.63,HEAT)
        }
        if(s<35){
          bar([j*x,4.8,s],[j*x,8.67,s+4],.13,HEAT)
          bar([j*x,1.,s],[j*x,4.87,s+4],.13,IRON)
        }
      }
    }
  }
  return [B.emit(),D.emit(),a<1680&&b>35?G.emit():null]
}

// Planar reflection of the actual car, signs and tunnel. The city is culled
// before drawing, and the road and bottom half of the machinery are clipped
// by the reflecting plane. The launch ramp switches to diffuse daylight.
function makeSilver(root,car,U){
  const camera=new T.PerspectiveCamera()
  camera.layers.set(mask)
  const rt=new T.WebGLRenderTarget(512,288,{type:T.HalfFloatType,depthBuffer:true})
  U.plate.value=rt.texture
  const n=V(0,1,0),d=V(),plane=new T.Plane(),q=new T.Vector4(),clip=new T.Vector4()
  const up=V(),source=new T.Quaternion()
  const pulled=[],saved=[],planePoint=V()
  function extra(o){
    if(o.isLight||o.isMesh&&o.material?.transparent!==true){
      pulled.push(o);saved.push(o.layers.mask);o.layers.enable(mask)
    }
  }
  function prepare(renderer,cam){
    if(!root.visible||U.progress.value>1728){U.coated.value=0;return}
    let scene=root
    while(scene.parent)scene=scene.parent
    U.coated.value=1-ss(U.progress.value,1656,1712)
    if(!scene.isScene||!U.coated.value){U.coated.value=0;return}
    cam.getWorldPosition(camera.position)
    planePoint.copy(U.chassis.value)
    if(camera.position.y-planePoint.y<.084){U.coated.value=0;return}
    camera.position.y=planePoint.y*2-camera.position.y
    cam.getWorldQuaternion(source)
    camera.up.copy(up.set(0,1,0).applyQuaternion(source).reflect(n))
    d.set(0,0,-1).applyQuaternion(source).reflect(n)
    camera.lookAt(d.add(camera.position))
    camera.near=cam.near;camera.far=cam.far
    camera.updateMatrixWorld()
    const matrix=camera.projectionMatrix.copy(cam.projectionMatrix)
    U.reflected.value.multiplyMatrices(matrix,camera.matrixWorldInverse)
    plane.setFromNormalAndCoplanarPoint(n,planePoint).applyMatrix4(camera.matrixWorldInverse)
    clip.set(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant)
    // Reflect the view frustum, then use the road as oblique near plane.
    q.set(Math.sign(clip.x),Math.sign(clip.y),1,1).applyMatrix4(camera.projectionMatrixInverse.copy(matrix).invert())
    const denom=clip.dot(q)
    if(denom<.0001){U.coated.value=0;return}
    clip.multiplyScalar(2/denom)
    const m=matrix.elements
    m[2]=clip.x;m[6]=clip.y;m[10]=clip.z+1.-.00033;m[14]=clip.w
    camera.projectionMatrixInverse.copy(matrix).invert()
    const target=renderer.getRenderTarget(),frame=renderer.getActiveCubeFace(),lod=renderer.getActiveMipmapLevel()
    const xr=renderer.xr.enabled,sh=renderer.shadowMap.autoUpdate,sn=renderer.shadowMap.needsUpdate
    const bg=scene.background
    try{
      car?.traverseVisible(extra)
      scene.traverseVisible(o=>{if(o.isLight)extra(o)})
      renderer.xr.enabled=false
      renderer.shadowMap.autoUpdate=false
      renderer.shadowMap.needsUpdate=false
      scene.background=U.mist.value
      renderer.setRenderTarget(rt)
      if(!renderer.autoClear)renderer.clear()
      renderer.render(scene,camera)
    }finally{
      for(let i=0;i<pulled.length;i++)pulled[i].layers.mask=saved[i]
      pulled.length=saved.length=0
      scene.background=bg
      renderer.xr.enabled=xr;renderer.shadowMap.autoUpdate=sh;renderer.shadowMap.needsUpdate=sn
      renderer.setRenderTarget(target,frame,lod)
    }
  }
  return {prepare,rt}
}

export function makeTunnel(parent,path,car){
  const root=new T.Group()
  root.name='Below grade / inspection galleries'
  parent.add(root)
  const U={
    elapsed:{value:0},chassis:{value:V()},power:{value:0},
    mist:{value:new T.Color(0x184341)},axle:{value:V(0,0,-1)},
    plate:{value:null},reflected:{value:new T.Matrix4()},
    coated:{value:0},progress:{value:0}
  }
  const material=(name,fragmentShader,transparent=false)=>{
    const mat=new T.ShaderMaterial({
      name,vertexShader:structuralVertex,fragmentShader,uniforms:U,
      side:T.DoubleSide,transparent,depthWrite:!transparent
    })
    mat.forceSinglePass=true
    return mat
  }
  const steel=material('Machined edge / phosphor profiles',structuralFragment)
  const deck=material('Black mirror / return lane',deckFragment)
  const veil=material('Translucent field boundary',veilFragment,true)
  const slabs=[],animated=[],modules=[]
  function mount(geometry,mat=steel){
    const o=new T.Mesh(geometry,mat)
    if(mat!==deck)o.layers.enable(mask)
    if(mat===veil)o.renderOrder=1
    root.add(o);return o
  }
  for(let s=0;s<path.length;s+=60){
    const end=Math.min(path.length,s+60)
    const [kit,floor,glass]=civil(path,s,end)
    const list=[mount(kit),mount(floor,deck)]
    if(glass)list.push(mount(glass,veil))
    slabs.push({list,start:s,end})
  }
  const orientation=(s)=>path.angle?path.angle(s):Math.atan2(path.at(s+1).x-path.at(s).x,path.at(s).z-path.at(s+1).z)
  function prefab(geo,name,range=190){
    const instances=[]
    modules.push({geo,name,instances,range})
    return (s,x=0,h=0,yaw=0,k=1)=>{
      const m=new T.Matrix4().makeRotationY(-orientation(s)+yaw)
      m.scale(V(k,k,k));m.setPosition(path.at(s,x,h))
      instances.push({m,s})
    }
  }
  const pier=prefab(ribbedBay(),'Recessed induction pylons')
  const gallery=prefab(latticeModule(),'Coolant gallery',134)
  const bracket=prefab(underBeam(),'Lane understructure',109)
  const overhead=prefab(crossing(),'Transfer truss')
  const spindleLamp=prefab(spindle(),'Bridge bearing beacons',116)
  const signal=prefab(arrows(),'Approach beacons',151)
  const derrick=prefab(crane(),'Surface works',208)
  const pendulum=wreckingBall()
  for(let s=36;s<=1678;s+=12){
    const ix=(s-36)/12
    for(const j of sides){
      pier(s,6.28*j)
      gallery(s,6.31*j,0,j>0?0:PI)
      if(s>194&&s<566&&ix%2===1)spindleLamp(s+3,4.39*j,.16+.4*sin(s*.11+j))
    }
    bracket(s)
    if(ix%4===1||s<181||s>=1582)overhead(s)
    const turn=orientation(s+11)-orientation(s-11)
    if(abs(turn)>.061&&s<1564){
      const side=Math.sign(turn)
      signal(s+2,-4.91*side,1.57,side>0?-.53:PI+.53,1.03)
      signal(s+2,-4.91*side,-1.07,side>0?-.53:PI+.53,.81)
    }
  }
  for(const s of [1566,1602,1638,1662,1674]){
    for(const j of sides)signal(s,j*4.74,1.65,j<0?-.20:PI+.20,1.02)
  }
  for(let i=0;i<4;i++){
    const s=602+45*i
    derrick(s,0,0,i%2===0?PI:0)
    const pivot=mount(pendulum)
    pivot.position.copy(path.at(s,0,18.96))
    pivot.rotation.order='YXZ'
    pivot.rotation.y=-orientation(s)
    animated.push({pivot,s,i})
  }
  for(const m of modules){
    const mesh=m.mesh=new T.InstancedMesh(m.geo,steel,m.instances.length)
    mesh.name=m.name
    mesh.layers.enable(mask)
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    root.add(mesh)
  }
  // Two blended sources sample the illuminated strips nearest the car.
  // Continuously varying intensity avoids temporal strobing at high speed.
  const spill=sides.map(j=>{
    const light=new T.PointLight(j<0?0x36ff88:0x4bffd4,15,10.5,1.82)
    root.add(light);return light
  })
  const {prepare,rt}=makeSilver(root,car,U)
  let previous=-1e4
  function update(t,s,speed=0){
    U.elapsed.value=t;U.progress.value=s;U.power.value=ss(abs(speed),0,36)
    U.chassis.value.copy(path.at(s,0,.008))
    const a=orientation(s)
    U.axle.value.set(sin(a),0,-cos(a))
    for(const {pivot,i,s:k} of animated){
      pivot.visible=abs(s-k)<194
      pivot.rotation.z=.615*sin(t*1.204+i*1.61)
    }
    for(let i=0;i<2;i++){
      const j=i*2-1
      const k=clamp(s+j*1.56,0,path.length)
      spill[i].position.copy(path.at(k,j*3.21,1.93))
      spill[i].intensity=(11.7+4.2*sin(.524*s+j*.78)+2.2*sin(.18*s))*(1.-ss(s,1642,1730))
    }
    if(abs(s-previous)<6)return
    previous=s
    for(const {start,end,list} of slabs){
      const active=start<s+229&&end>s-193
      for(const o of list)o.visible=active
    }
    for(const m of modules){
      let i=0
      for(const e of m.instances)if(abs(e.s-s)<m.range)m.mesh.setMatrixAt(i++,e.m)
      m.mesh.visible=i>0
      if(i>0){
        m.mesh.count=i
        m.mesh.instanceMatrix.needsUpdate=true
        m.mesh.computeBoundingSphere()
      }
    }
  }
  function dispose(){
    const shapes=new Set()
    root.traverse(o=>{if(o.geometry)shapes.add(o.geometry);if(o.isInstancedMesh)o.dispose()})
    for(const g of shapes)g.dispose()
    for(const mat of [steel,deck,veil])mat.dispose()
    rt.dispose();root.removeFromParent()
  }
  update(0,0)
  return {update,prepare,dispose,root}
}
